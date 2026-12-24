#!/usr/bin/env python3
"""Thí nghiệm chéo nguồn nhãn: huấn luyện trên ScamSniffer, kiểm tra trên DaaS (không tốn BigQuery).

Câu hỏi: mô hình học hành vi phishing, hay chỉ học kiểu phishing mà ScamSniffer gắn nhãn?

VÌ SAO KHÔNG SO THẲNG ĐƯỢC
  Seed có đủ mọi cạnh trong cửa sổ. Ví DaaS hầu hết KHÔNG phải seed, nên đồ thị chỉ giữ các cạnh tới node khác
  trong node_set. So thẳng thì điểm tụt vì thiếu cạnh, không phải vì khác nguồn nhãn.
CÁCH XỬ LÝ
  1. Cùng một quy tắc quan sát ("che") cho MỌI tài khoản i: chỉ giữ cạnh tới nb khi nb là seed khác i, hoặc nb kề
     ít nhất một seed khác i. Tức là giả vờ i không phải seed.
  2. Mỗi nguồn phish có nhóm nền cùng cách chọn mẫu:
        SS (seed ScamSniffer)  <->  U1 (seed không nhãn)
        DA (DaaS ngoài seed)   <->  U2 (EOA ngoài seed, rút ngẫu nhiên, cùng khoảng first_seen)
  3. Có mô hình đối chứng huấn luyện trên chính DaaS: phân biệt "khác nguồn" với "DaaS vốn khó hơn".
  4. Báo riêng DaaS đã có giao dịch chia tiền trước t* (DA_active): phân biệt "khác nguồn" với "chưa kịp phạm tội".
  5. Mọi đặc trưng và cạnh chỉ dùng ts <= t*. Ví DaaS bị loại khỏi mọi nhóm nền.

KHOẢNG THỜI GIAN (theo first_seen; không dùng val để chỉnh tham số nên gộp val + test)
  train: 2022-01-01 .. t*(train)      đặc trưng tại t*(train)
  test : t*(train)  .. t*(test)       đặc trưng tại t*(test)
  late : t*(test)   .. t*(test_late)  đặc trưng tại t*(test_late); nhãn ScamSniffer chưa chín, chỉ tham khảo

CHẠY (từ thư mục EthHG/, sau khi đã chạy 12, 13, 14)
  git clone https://github.com/blocksecteam/DaaS_dataset ../../DaaS_dataset
  pip install duckdb numpy pyarrow scikit-learn lightgbm torch
  python scripts/21_cross_source.py --daas ../../DaaS_dataset --stage count   # đếm trước, rất nhanh
  python scripts/21_cross_source.py --daas ../../DaaS_dataset                 # chạy toàn bộ

RA: graph/v1/xsource/{count.json, daas_in_graph.csv, scores.parquet} và qc/21_cross_source.{json,md}
Đây là thí nghiệm CHẨN ĐOÁN dữ liệu. Không dùng kết quả để chọn kiến trúc, vì có đọc nhãn val/test.
"""
import argparse
import json
import pathlib
import sys
import time

import duckdb
import numpy as np

COHORT = "2022-01-01 00:00:00"
WINS = ("train", "test", "late")
MIN_N = 50          # ít hơn số này thì không kết luận
DROP = 0.05         # chốt TRƯỚC khi chạy: cận dưới 95% của mức giảm AUROC phải vượt ngưỡng này
MODELS = {"lgbm": "LightGBM", "sage": "GraphSAGE"}

ap = argparse.ArgumentParser()
ap.add_argument("--daas", required=True, help="thư mục repo DaaS_dataset")
ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parents[1]), help="thư mục EthHG")
ap.add_argument("--stage", choices=["count", "all"], default="all")
ap.add_argument("--threads", type=int, default=12)
ap.add_argument("--mem", default="20GB")
ap.add_argument("--bg", type=int, default=60000, help="số EOA nền U2 mỗi khoảng thời gian")
ap.add_argument("--seeds", type=int, default=5, help="số lần lặp mô hình")
ap.add_argument("--epochs", type=int, default=15)
ap.add_argument("--no-gnn", action="store_true")
ap.add_argument("--no-active", action="store_true", help="bỏ bước quét tx_hash trong edges_clean")
A = ap.parse_args()

ROOT = pathlib.Path(A.root).resolve()
DAAS = pathlib.Path(A.daas).resolve()
G = ROOT / "graph/v1/main"
G0 = ROOT / "graph/v1/g0"
OUT = ROOT / "graph/v1/xsource"
t0 = time.time()


def log(m):
    print(f"[{time.time()-t0:7.1f}s] {m}", flush=True)


def need(p, how):
    if not list(p.parent.glob(p.name)):
        sys.exit(f"Thiếu {p}. {how}")


# ---------------------------------------------------------------- 1. bảng nền và đếm
def base_tables(c, T):
    need(G / "nodes" / "*.parquet", "Cần tải đồ thị về trước.")
    need(G / "split" / "seeds.parquet", "Chạy scripts/12_split.py trước.")
    for f in ("affiliate_accounts", "operator_accounts", "profit_sharing_contracts", "profit_sharing_transactions"):
        need(DAAS / f"{f}.log", "Kiểm tra lại --daas.")
    # Cùng cách đánh chỉ số với 13_to_npz.py và 14_features18.py
    c.execute(f"""CREATE OR REPLACE TABLE n AS SELECT (row_number() OVER (ORDER BY address)-1)::INT i, address, ntype,
                  epoch(first_seen_global)::BIGINT fs FROM '{G}/nodes/*.parquet'""")
    rd = lambda f: (f"SELECT DISTINCT lower(trim(a)) address FROM read_csv('{DAAS}/{f}.log', header=false, "
                    f"delim='|', columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")
    c.execute(f"""CREATE OR REPLACE TABLE daas AS SELECT address, min(role) AS role FROM (
        SELECT address, '1_operator' role FROM ({rd('operator_accounts')})
        UNION ALL SELECT address, '2_affiliate' FROM ({rd('affiliate_accounts')})
        UNION ALL SELECT address, '3_contract' FROM ({rd('profit_sharing_contracts')})) GROUP BY 1""")
    c.execute(f"CREATE OR REPLACE TABLE dtx AS SELECT address AS tx_hash FROM ({rd('profit_sharing_transactions')})")
    c.execute(f"CREATE OR REPLACE TABLE lb AS SELECT address, label FROM '{G}/labels/*.parquet'")
    c.execute(f"""CREATE OR REPLACE TABLE sd AS SELECT n.i, s.address, coalesce(s.label,0)::INT y, s.source_group sg,
                  coalesce(s.infra_shared_with_train,false) shared, s.split FROM '{G}/split/seeds.parquet' s JOIN n USING(address)""")
    win = (f"CASE WHEN fs < epoch(TIMESTAMP '{COHORT}') THEN 'truoc_2022' WHEN fs <= {T['train']} THEN 'train' "
           f"WHEN fs <= {T['test']} THEN 'test' WHEN fs <= {T['late']} THEN 'late' ELSE 'khong_ro' END")
    c.execute(f"CREATE OR REPLACE TABLE nw AS SELECT i, address, ntype, fs, {win} AS win FROM n")


def stage_count(c):
    c.execute("""CREATE OR REPLACE TABLE din AS SELECT d.address, substr(d.role,3) AS role, nw.i, nw.ntype, nw.win,
        CASE WHEN sd.y=1 THEN 'seed_phish' WHEN sd.y=0 THEN 'seed_khong_nhan'
             WHEN lb.label=1 THEN 'phish_ngoai_seed' ELSE 'ngoai_seed_chua_nhan' END AS trang_thai
        FROM daas d JOIN nw USING(address) LEFT JOIN sd USING(address) LEFT JOIN lb USING(address)""")
    tot = dict(c.execute("SELECT substr(role,3), count(*) FROM daas GROUP BY 1").fetchall())
    rows = c.execute("SELECT role, ntype='eoa' eoa, trang_thai, win, count(*) n FROM din GROUP BY ALL ORDER BY ALL").fetchall()
    cont = dict(c.execute("""SELECT sd.split, count(*) FROM din JOIN sd USING(i) WHERE sd.y=0 GROUP BY 1""").fetchall())
    c.execute(f"COPY (SELECT * EXCLUDE(i) FROM din ORDER BY role, trang_thai, win, address) TO '{OUT}/daas_in_graph.csv' (HEADER)")
    res = {"daas_total": tot, "trong_do_thi": sum(r[4] for r in rows),
           "seed_khong_nhan_thuc_ra_la_daas": {"tong": sum(cont.values()), "theo_tap": cont},
           "chi_tiet": [dict(zip(("role", "eoa", "trang_thai", "win", "n"), r)) for r in rows]}
    use = {w: sum(r[4] for r in rows if r[1] and r[0] != "contract" and r[2] == "ngoai_seed_chua_nhan" and r[3] == w) for w in WINS}
    res["dung_duoc_trong_thi_nghiem"] = use
    (OUT / "count.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    log(f"DaaS trong danh sách: {tot}; có trong đồ thị: {res['trong_do_thi']:,}")
    log(f"Seed 'không nhãn' thực ra là DaaS: {sum(cont.values())} {cont}")
    log(f"EOA DaaS mới, dùng được cho thí nghiệm: {use}")
    if use["test"] < MIN_N:
        log(f"CẢNH BÁO: chỉ có {use['test']} ví ở khoảng test (< {MIN_N}); script vẫn chạy nhưng sẽ không kết luận.")
    return res


# ---------------------------------------------------------------- 2. đối tượng, quy tắc che, đặc trưng
def targets(c, T):
    tcase = " ".join(f"WHEN '{w}' THEN {T[w]}" for w in WINS)
    c.execute(f"""CREATE OR REPLACE TABLE tg AS SELECT *, (CASE win {tcase} END)::BIGINT t, (row_number() OVER (ORDER BY grp, win, i)-1)::INT k
      FROM (
        SELECT sd.i, nw.win, nw.fs, 'SS' grp, true is_seed, sd.shared FROM sd JOIN nw USING(i)
          WHERE sd.y=1 AND sd.sg IN ('scamsniffer','both')
        UNION ALL SELECT sd.i, nw.win, nw.fs, CASE WHEN d.address IS NULL THEN 'U1' ELSE 'DU' END, true, false
          FROM sd JOIN nw USING(i) LEFT JOIN daas d ON d.address=nw.address WHERE sd.y=0
        UNION ALL SELECT i, win, fs, 'DA', false, false FROM din
          JOIN nw USING(i, win) WHERE din.ntype='eoa' AND role<>'contract' AND trang_thai='ngoai_seed_chua_nhan'
        UNION ALL SELECT i, win, fs, 'U2', false, false FROM (
          SELECT nw.*, row_number() OVER (PARTITION BY win ORDER BY hash(address || 'ethhg-xsource'), address) r
          FROM nw WHERE ntype='eoa' AND win IN {WINS}
            AND NOT EXISTS (SELECT 1 FROM lb WHERE lb.address=nw.address)
            AND NOT EXISTS (SELECT 1 FROM daas WHERE daas.address=nw.address)) WHERE r <= {A.bg}
      ) WHERE win IN {WINS}""")
    log("đối tượng: " + str(c.execute("SELECT grp, win, count(*) FROM tg GROUP BY ALL ORDER BY ALL").fetchall()))


def edge_source(c):
    """Dùng lại bảng cạnh của 14_features18.py nếu còn; nếu không thì dựng lại theo đúng định nghĩa đó."""
    f = G0 / "ends.duckdb"
    if f.exists():
        c.execute(f"ATTACH '{f}' AS x (READ_ONLY)")
        a = c.execute("SELECT count(*), count(*) FILTER (o.i <> p.i) FROM x.main.n o JOIN n p USING(address)").fetchone()
        if a == (c.execute("SELECT count(*) FROM n").fetchone()[0], 0):
            log("dùng lại graph/v1/g0/ends.duckdb")
            return "x.main.e"
        log("ends.duckdb không khớp chỉ số node, dựng lại bảng cạnh")
    need(G / "edges_clean" / "*.parquet", "Cần tải đồ thị về trước.")
    c.execute(f"""CREATE OR REPLACE TABLE e AS SELECT a.i s, b.i d, ts::INT ts, src_table='e_tx' tx,
      CASE WHEN src_table='e_token' THEN NULL WHEN coalesce(is_error::INT,0)=1 THEN 0 ELSE value_eth END::DOUBLE amt
      FROM '{G}/edges_clean/*.parquet' z JOIN n a ON a.address=z.src JOIN n b ON b.address=z.dst""")
    log("đã dựng bảng cạnh")
    return "e"


FEATS = ["out_degree", "in_degree", "direction_ratio", "max_out_amount", "min_out_amount", "avg_out_amount",
         "max_in_amount", "min_in_amount", "avg_in_amount", "account_balance", "lifetime_days", "active_days",
         "freq_out_short", "freq_in_short", "freq_out_long", "freq_in_long", "short_long_out_ratio", "short_long_in_ratio"]


def feat_sql(where):
    """Cùng 18 công thức với 14_features18.py, tính trên bảng inc."""
    return f"""WITH x AS (SELECT k, o, ts, amt FROM inc WHERE {where}),
    r AS (SELECT k, max(ts) hi, min(ts) lo, count(DISTINCT ts//86400) ad FROM x GROUP BY k),
    a AS (SELECT x.k, count(*) FILTER (o) od, count(*) FILTER (NOT o) idg,
      max(amt) FILTER (o) mxo, min(amt) FILTER (o) mno, avg(amt) FILTER (o) avo, sum(amt) FILTER (o) smo,
      max(amt) FILTER (NOT o) mxi, min(amt) FILTER (NOT o) mni, avg(amt) FILTER (NOT o) avi, sum(amt) FILTER (NOT o) smi,
      count(*) FILTER (o AND ts>=hi-30*86400) os, count(*) FILTER (NOT o AND ts>=hi-30*86400) si,
      count(*) FILTER (o AND ts>=hi-180*86400) ol, count(*) FILTER (NOT o AND ts>=hi-180*86400) il
      FROM x JOIN r USING(k) GROUP BY x.k)
    SELECT k, od out_degree, idg in_degree, od/(od+idg+1e-9) direction_ratio,
      coalesce(mxo,0) max_out_amount, coalesce(mno,0) min_out_amount, coalesce(avo,0) avg_out_amount,
      coalesce(mxi,0) max_in_amount, coalesce(mni,0) min_in_amount, coalesce(avi,0) avg_in_amount,
      coalesce(smi,0)-coalesce(smo,0) account_balance, (hi-lo)//86400 lifetime_days, ad active_days,
      os/30 freq_out_short, si/30 freq_in_short, ol/180 freq_out_long, il/180 freq_in_long,
      (os/30)/(ol/180+1e-9) short_long_out_ratio, (si/30)/(il/180+1e-9) short_long_in_ratio FROM a JOIN r USING(k)"""


def features(c, E):
    c.execute(f"""CREATE OR REPLACE TABLE ns AS SELECT nb, count(*)::INT ks FROM (
        SELECT DISTINCT nb, s FROM (SELECT d nb, s FROM {E} WHERE s IN (SELECT i FROM sd)
                                    UNION ALL SELECT s, d FROM {E} WHERE d IN (SELECT i FROM sd)) WHERE nb<>s) GROUP BY 1""")
    log("đã đếm seed kề mỗi node")
    c.execute(f"""CREATE OR REPLACE TABLE inc AS
      SELECT q.*, q.nb<>q.i AND (z.i IS NOT NULL OR coalesce(ns.ks,0) - q.is_seed::INT >= 1) AS keep FROM (
        SELECT tg.k, tg.i, tg.is_seed, e.d nb, true o, e.ts, e.tx, e.amt FROM {E} e JOIN tg ON e.s=tg.i WHERE e.ts<=tg.t
        UNION ALL
        SELECT tg.k, tg.i, tg.is_seed, e.s, false, e.ts, e.tx, e.amt FROM {E} e JOIN tg ON e.d=tg.i WHERE e.ts<=tg.t) q
      LEFT JOIN sd z ON z.i=q.nb LEFT JOIN ns ON ns.nb=q.nb""")
    cov = c.execute("""SELECT grp, win, count(DISTINCT k) n_co_canh, count(DISTINCT k) FILTER (keep) n_sau_che, avg(keep::INT) ti_le_canh_giu
                       FROM inc JOIN tg USING(k) GROUP BY ALL ORDER BY ALL""").fetchall()
    for r in cov:
        log("  che %-3s %-5s: %7d ví có cạnh, %7d ví còn cạnh, giữ %.1f%% cạnh" % (r[0], r[1], r[2], r[3], 100 * r[4]))
    n = c.execute("SELECT count(*) FROM tg").fetchone()[0]
    X = {}
    for mode, w in (("full", "true"), ("mask", "keep")):
        M = np.zeros((n, 36), np.float32)
        for j, sc in enumerate(("tx", "true")):
            q = c.execute(feat_sql(f"{w} AND {sc}")).fetchnumpy()
            M[q["k"], 18 * j:18 * j + 18] = np.stack([np.asarray(q[f], np.float64) for f in FEATS], 1)
        X[mode] = M
    # Tự kiểm: ở chế độ đầy đủ, seed train phải khớp f18_train.parquet của bước 14
    f = G / "features" / "f18_train.parquet"
    if f.exists():
        q = c.execute(f"""SELECT tg.k, f.all_out_degree a, f.all_in_degree b, f.all_active_days d, f.tx_out_degree e FROM tg JOIN n USING(i)
                          JOIN '{f}' f USING(address) WHERE tg.is_seed AND tg.win='train'""").fetchnumpy()
        got = X["full"][q["k"]][:, [18, 19, 29, 0]]
        bad = int((np.abs(got - np.stack([q["a"], q["b"], q["d"], q["e"]], 1)) > 0.5).any(1).sum())
        if bad:
            sys.exit(f"DỪNG: {bad}/{len(q['k'])} seed train có đặc trưng khác f18_train.parquet.")
        log(f"tự kiểm: {len(q['k']):,} seed train khớp f18_train.parquet")
    return X, [dict(zip(("grp", "win", "co_canh", "con_canh_sau_che", "ti_le_canh_giu"), r)) for r in cov]


def active(c):
    c.execute(f"""CREATE OR REPLACE TABLE act AS WITH h AS (
        SELECT src, dst, ts FROM '{G}/edges_clean/*.parquet' WHERE lower(tx_hash) IN (SELECT tx_hash FROM dtx)),
      p AS (SELECT src a, ts FROM h UNION ALL SELECT dst, ts FROM h)
      SELECT DISTINCT tg.k FROM p JOIN n ON n.address=p.a JOIN tg USING(i) WHERE tg.grp IN ('DA','DU') AND p.ts<=tg.t""")
    return c.execute("SELECT k FROM act").fetchnumpy()["k"]


# ---------------------------------------------------------------- 3. mô hình
def fit_lgbm(X, tr, y, seed):
    import lightgbm as lgb
    p = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_child_samples=20, feature_fraction=0.8,
             bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, num_threads=A.threads, verbose=-1, seed=seed)
    return lgb.train(p, lgb.Dataset(X[tr], label=y), num_boost_round=300).predict(X)


class Graph:
    """CSR hai chiều, láng giềng xếp theo ts, nên phần ts <= t* luôn là đoạn đầu của mỗi hàng."""

    def __init__(self, c, T, tg):
        f = G0 / "edges_dedup.parquet"
        N = self.N = c.execute("SELECT count(*) FROM n").fetchone()[0]
        et = [r[0] for r in c.execute(f"SELECT DISTINCT etype FROM '{f}' WHERE NOT junk ORDER BY 1").fetchall()]
        self.n_et = 2 * len(et)
        q = c.execute(f"""SELECT a, b, t, ts FROM (
            SELECT s a, d b, (list_position({et!r}, etype)-1)::TINYINT t, ts::INT ts FROM '{f}' WHERE NOT junk
            UNION ALL SELECT d, s, (list_position({et!r}, etype)-1+{len(et)})::TINYINT, ts::INT FROM '{f}' WHERE NOT junk)
            ORDER BY a, ts""").fetchnumpy()
        row = q["a"]
        self.nb, self.et, self.ts = q["b"], q["t"], q["ts"]
        self.ptr = np.concatenate([[0], np.cumsum(np.bincount(row, minlength=N))]).astype(np.int64)
        self.deg = {w: np.bincount(row[self.ts <= T[w]], minlength=N) for w in WINS}
        del row, q
        log(f"đồ thị GNN: {N:,} node, {len(self.nb):,} cạnh có hướng")
        isseed = np.zeros(N, bool)
        isseed[c.execute("SELECT i FROM sd").fetchnumpy()["i"]] = True
        ks = np.zeros(N, np.int32)
        q = c.execute("SELECT nb, ks FROM ns").fetchnumpy()
        ks[q["nb"]] = q["ks"]
        # Láng giềng bước 1 của từng đối tượng sau khi che, cùng quy tắc với bảng inc
        idx, cnt = [], np.zeros(len(tg["i"]), np.int64)
        for k, (i, w) in enumerate(zip(tg["i"], tg["win"])):
            a = np.arange(self.ptr[i], self.ptr[i] + self.deg[w][i])
            b = self.nb[a]
            a = a[(b != i) & (isseed[b] | (ks[b] - int(isseed[i]) >= 1))]
            idx.append(a)
            cnt[k] = len(a)
        self.hop1, self.h1ptr, self.h1cnt = np.concatenate(idx), np.concatenate([[0], np.cumsum(cnt)]), cnt
        # Đặc trưng của node láng giềng tại t* (cột all_* của bước 14)
        self.F = {}
        for w, fn in (("train", "train"), ("test", "test"), ("late", "test_late")):
            q = c.execute(f"SELECT n.i, {', '.join('f.all_' + x for x in FEATS)} FROM '{G}/features/f18_{fn}.parquet' f JOIN n USING(address)").fetchnumpy()
            M = np.zeros((N, 18), np.float32)
            M[q["i"]] = squash(np.stack([np.asarray(q["all_" + x], np.float64) for x in FEATS], 1))
            self.F[w] = M
        m, s = self.F["train"].mean(0), self.F["train"].std(0) + 1e-6
        for w in WINS:
            self.F[w] = np.clip((self.F[w] - m) / s, -8, 8)
        log("đã nạp đặc trưng láng giềng")


def squash(x):
    return (np.sign(x) * np.log1p(np.abs(x))).astype(np.float32)


def fit_sage(gr, X, tg, tr, y, seed, K1=15, K2=8, H=64, bs=512):
    """GraphSAGE 2 bước, lấy mẫu láng giềng có hoàn lại; chỉ cần torch, không cần PyG/DGL."""
    import torch
    import torch.nn as nn
    torch.manual_seed(seed)
    torch.set_num_threads(A.threads)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    rng = np.random.default_rng(seed)
    Z = squash(X)
    mu, sd_ = Z[tr].mean(0), Z[tr].std(0) + 1e-6
    Z = np.clip((Z - mu) / sd_, -8, 8)
    win, tstar = tg["win"], tg["t"]

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.e = nn.Embedding(gr.n_et, 8)
            s.m2 = nn.Sequential(nn.Linear(18 + 9, H), nn.ReLU())
            s.m1 = nn.Sequential(nn.Linear(18 + 9 + H, H), nn.ReLU())
            s.o = nn.Sequential(nn.Linear(36 + 2 * H, H), nn.ReLU(), nn.Dropout(0.3), nn.Linear(H, 1))

        def forward(s, x, f1, e1, d1, f2, e2, d2):
            h2 = s.m2(torch.cat([f2, s.e(e2), d2[..., None]], -1)).mean(2)
            h1 = s.m1(torch.cat([f1, s.e(e1), d1[..., None], h2], -1))
            return s.o(torch.cat([x, h1.mean(1), h1.amax(1)], -1)).squeeze(-1)

    def batch(k):                       # mọi k trong một lô thuộc cùng một khoảng thời gian
        w, t = win[k[0]], int(tstar[k[0]])
        p1 = gr.hop1[gr.h1ptr[k][:, None] + (rng.random((len(k), K1)) * gr.h1cnt[k][:, None]).astype(np.int64)]
        b1 = gr.nb[p1]
        p2 = gr.ptr[b1][..., None] + (rng.random((*b1.shape, K2)) * gr.deg[w][b1][..., None]).astype(np.int64)
        b2 = gr.nb[p2]
        age = lambda p: np.log1p((t - gr.ts[p]) / 86400.0).astype(np.float32) / 3
        a = (Z[k], gr.F[w][b1], gr.et[p1].astype(np.int64), age(p1), gr.F[w][b2], gr.et[p2].astype(np.int64), age(p2))
        return [torch.from_numpy(np.ascontiguousarray(v)).to(dev) for v in a]

    net = Net().to(dev)
    opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-4)
    pos, neg = tr[y == 1], tr[y == 0]
    for _ in range(A.epochs):
        k = np.concatenate([pos, rng.choice(neg, min(len(neg), 10 * len(pos)), replace=False)])
        rng.shuffle(k)
        lab = np.isin(k, pos).astype(np.float32)
        net.train()
        for b in range(0, len(k), bs):
            if len(k[b:b + bs]) < 2:
                continue
            loss = nn.functional.binary_cross_entropy_with_logits(net(*batch(k[b:b + bs])), torch.from_numpy(lab[b:b + bs]).to(dev))
            opt.zero_grad()
            loss.backward()
            opt.step()
    net.eval()
    out = np.full(len(win), np.nan)
    with torch.no_grad():
        for w in ("test", "late"):
            ks = np.flatnonzero((win == w) & (gr.h1cnt > 0))
            for b in range(0, len(ks), 2048):
                k = ks[b:b + 2048]
                out[k] = np.mean([torch.sigmoid(net(*batch(k))).cpu().numpy() for _ in range(3)], 0)
    return out


# ---------------------------------------------------------------- 4. số đo
def place(a, b):
    """Tỉ lệ phần tử của b nhỏ hơn mỗi phần tử của a (hòa tính 1/2)."""
    s = np.sort(b)
    return (np.searchsorted(s, a, "left") + np.searchsorted(s, a, "right")) / (2 * len(s))


def measure(s, P, Q, deg):
    """P, Q: chỉ số phish và nền. AUPRC quy về tỉ lệ 1:100 để hai nhóm có số phish khác nhau vẫn so được."""
    from sklearn.metrics import average_precision_score
    vp, vq = place(s[P], s[Q]), 1 - place(s[Q], s[P])
    r = {"n_pos": len(P), "n_nen": len(Q), "auroc": float(vp.mean())}
    se = (vp.var(ddof=1) / len(P) + vq.var(ddof=1) / len(Q)) ** 0.5
    r["auroc_ci"] = [float(max(0, vp.mean() - 1.96 * se)), float(min(1, vp.mean() + 1.96 * se))]
    w = np.concatenate([np.full(len(P), len(Q) / 100 / len(P)), np.ones(len(Q))])
    r["auprc_1_100"] = float(average_precision_score(np.r_[np.ones(len(P)), np.zeros(len(Q))], np.r_[s[P], s[Q]], sample_weight=w))
    r["recall_fpr1"] = float((s[P] > np.quantile(s[Q], 0.99)).mean())
    b = np.floor(np.log2(deg + 1)).astype(int)      # AUROC chỉ so với nền cùng nhóm bậc
    v = [place(s[P[b[P] == j]], s[Q[b[Q] == j]]) for j in np.unique(b[P]) if (b[Q] == j).sum() >= 20]
    r["auroc_khop_bac"] = float(np.concatenate(v).mean()) if v else None
    return r, vp, vq


def diff(a, b, same_pos=False, same_neg=False):
    """AUROC(a) - AUROC(b) và khoảng tin cậy 95% kiểu DeLong."""
    (ra, pa, qa), (rb, pb, qb) = a, b
    va = (pa - pb).var(ddof=1) / len(pa) if same_pos else pa.var(ddof=1) / len(pa) + pb.var(ddof=1) / len(pb)
    vb = (qa - qb).var(ddof=1) / len(qa) if same_neg else qa.var(ddof=1) / len(qa) + qb.var(ddof=1) / len(qb)
    d, se = ra["auroc"] - rb["auroc"], (va + vb) ** 0.5
    return [float(d), float(d - 1.96 * se), float(d + 1.96 * se)]


def verdict(R):
    """R: kết quả của một mô hình ở khoảng test. Quy tắc chốt trước khi xem số."""
    n = R["SS->DA|U2"]["n_pos"] if "SS->DA|U2" in R else 0
    if n < MIN_N or R.get("SS->SS|U1", {}).get("n_pos", 0) < MIN_N:
        return "CHƯA KẾT LUẬN", f"Chỉ có {n} ví DaaS dùng được ở khoảng test (cần ≥ {MIN_N}). Cần dựng v2."
    d1, d2 = R["giam_nen_rieng"], R["giam_nen_U1"]
    if d1[1] > DROP and d2[1] > DROP:
        why = []
        da = R.get("giam_DA_active")
        if da is None:
            why.append("chưa đủ ví có giao dịch chia tiền trước t* để loại trừ yếu tố thời điểm")
        elif da[1] <= DROP:
            why.append("mức giảm không còn rõ khi chỉ xét ví đã chia tiền trước t*, nên có thể do thời điểm")
        g = R.get("loi_khi_train_DaaS")
        if g is None:
            why.append("không đủ ví DaaS ở khoảng train để biết DaaS có vốn khó hơn không")
        elif g[1] <= 0:
            why.append("mô hình train trên chính DaaS cũng không tốt hơn, nên có thể DaaS vốn khó hơn")
        if why:
            return "CÓ GIẢM, CHƯA RÕ NGUYÊN NHÂN", "; ".join(why).capitalize() + "."
        return "GIẢM RÕ DO NGUỒN NHÃN", "Giảm ở cả hai nhóm nền, vẫn giảm với ví đã hoạt động, và train trên DaaS thì nhận ra được."
    if d1[2] < DROP and d2[2] < DROP:
        return "KHÔNG GIẢM ĐÁNG KỂ", ("Nhưng DaaS trong đồ thị là các ví gần seed (dễ nhất), nên chưa suy ra được cho mọi ví DaaS.")
    return "KHÔNG NHẤT QUÁN", "Hai nhóm nền cho kết quả khác nhau hoặc khoảng tin cậy quá rộng."


# ---------------------------------------------------------------- 5. chạy
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "work.duckdb").unlink(missing_ok=True)
    c = duckdb.connect(str(OUT / "work.duckdb"))
    c.execute(f"SET memory_limit='{A.mem}'; SET threads={A.threads}; SET temp_directory='{OUT}/tmp'; "
              "SET preserve_insertion_order=false; SET TimeZone='UTC'")
    ts = json.load(open(ROOT / "qc/12_split_summary.json"))["t_star"]
    T = {"train": ts["train"]["unix"], "test": ts["test"]["unix"], "late": ts["test_late"]["unix"]}
    base_tables(c, T)
    cnt = stage_count(c)
    if A.stage == "count":
        return
    gnn = not A.no_gnn
    if gnn:
        try:
            import torch  # noqa: F401
            need(G0 / "edges_dedup.parquet", "Chạy scripts/13_to_npz.py trước, hoặc thêm --no-gnn.")
            need(G / "features" / "f18_test_late.parquet", "Chạy scripts/14_features18.py trước, hoặc thêm --no-gnn.")
        except ImportError:
            sys.exit("Chưa có torch. Cài torch hoặc thêm --no-gnn.")
    targets(c, T)
    X, cov = features(c, edge_source(c))
    tg = c.execute("SELECT i, win, grp, t, fs, shared FROM tg ORDER BY k").fetchnumpy()
    tg = {a: np.asarray(v) for a, v in tg.items()}
    grp, win = tg["grp"].astype(str), tg["win"].astype(str)
    tg["win"] = win
    act = np.zeros(len(grp), bool)
    if not A.no_active:
        act[active(c)] = True
        log(f"DaaS đã có giao dịch chia tiền trước t*: {int((act & (grp == 'DA') & (win == 'test')).sum())} ví ở khoảng test")
    degm, degf = X["mask"][:, 18] + X["mask"][:, 19], X["full"][:, 18] + X["full"][:, 19]
    I = lambda g, w, m, d=degm: np.flatnonzero((grp == g) & (win == w) & m & (d > 0))
    yes = np.ones(len(grp), bool)
    gr = Graph(c, T, tg) if gnn else None
    if gnn and ((gr.h1cnt > 0) != (degm > 0)).any():     # hai cách tính quy tắc che phải cho cùng kết quả
        sys.exit(f"DỪNG: {int(((gr.h1cnt > 0) != (degm > 0)).sum())} ví có kết quả che khác nhau giữa GNN và bảng đặc trưng. "
                 "Nhiều khả năng edges_dedup.parquet và edges_clean không cùng phiên bản.")

    S = {"bac": {"SS": degm.astype(float)}, "tuoi": {"SS": (tg["t"] - tg["fs"]).astype(float)}}
    runs = {}
    for m in (["lgbm", "sage"] if gnn else ["lgbm"]):
        S[m] = {}
        for src, bg in (("SS", "U1"), ("DA", "U2")):
            P, Q = I(src, "train", yes), I(bg, "train", yes)
            if len(P) < MIN_N:
                log(f"{m}: bỏ mô hình train trên {src}, chỉ có {len(P)} ví")
                continue
            tr, y = np.r_[P, Q], np.r_[np.ones(len(P)), np.zeros(len(Q))]
            runs[m, src] = [fit_lgbm(X["mask"], tr, y, s) if m == "lgbm" else fit_sage(gr, X["mask"], tg, tr, y, s) for s in range(A.seeds)]
            S[m][src] = np.mean(runs[m, src], 0)
            log(f"{m}: train trên {src} ({len(P):,} phish, {len(Q):,} nền) xong")
    # Tham chiếu: quan sát đầy đủ, chỉ seed
    P, Q = I("SS", "train", yes, degf), I("U1", "train", yes, degf)
    full = np.mean([fit_lgbm(X["full"], np.r_[P, Q], np.r_[np.ones(len(P)), np.zeros(len(Q))], s) for s in range(A.seeds)], 0)

    R = {"tham_so": {k: str(v) for k, v in vars(A).items()}, "nguong": {"MIN_N": MIN_N, "DROP": DROP}, "t_star": T, "dem": cnt, "che": cov, "ket_qua": {}}
    for w in ("test", "late"):
        R["ket_qua"][w] = {}
        sets = {"SS": I("SS", w, yes), "SS_moi": I("SS", w, ~tg["shared"].astype(bool)), "DA": I("DA", w, yes), "DA_active": I("DA", w, act)}
        bgs = {"U1": I("U1", w, yes), "U2": I("U2", w, yes)}
        for m in S:
            r, raw = {}, {}
            for src in S[m]:
                for a, b in (("SS", "U1"), ("SS_moi", "U1"), ("SS", "U2"), ("DA", "U2"), ("DA", "U1"), ("DA_active", "U2"), ("DA_active", "U1")):
                    if len(sets[a]) < 10 or len(bgs[b]) < 100:
                        continue
                    key = f"{src}->{a}|{b}"
                    raw[key] = measure(S[m][src], sets[a], bgs[b], degm)
                    r[key] = raw[key][0]
                    if (m, src) in runs:
                        r[key]["auroc_sd_giua_cac_lan"] = float(np.std([place(x[sets[a]], x[bgs[b]]).mean() for x in runs[m, src]]))
            g = raw.get
            if g("SS->SS|U1") and g("SS->DA|U2"):
                r["giam_nen_rieng"] = diff(g("SS->SS|U1"), g("SS->DA|U2"))
                r["giam_nen_U1"] = diff(g("SS->SS|U1"), g("SS->DA|U1"), same_neg=True)
                if g("SS->DA_active|U2") and len(sets["DA_active"]) >= MIN_N:
                    r["giam_DA_active"] = diff(g("SS->SS|U1"), g("SS->DA_active|U2"))
                if g("DA->DA|U2"):
                    r["loi_khi_train_DaaS"] = diff(g("DA->DA|U2"), g("SS->DA|U2"), same_pos=True, same_neg=True)
            if m in MODELS and w == "test":
                r["ket_luan"], r["ly_do"] = verdict(r)
            R["ket_qua"][w][m] = r
        P, Q, D = I("SS", w, yes, degf), I("U1", w, yes, degf), I("DU", w, yes, degf)
        ref = {}
        if len(P) >= 10 and len(Q) >= 100:
            a = measure(full, P, Q, degf)
            ref["SS->SS|U1"] = a[0]
            DA = I("DA", w, yes, degf)
            if len(DA) >= 10:       # so thẳng: DaaS thiếu cạnh nên mức giảm này KHÔNG dùng để kết luận
                b = measure(full, DA, Q, degf)
                ref["SS->DA|U1"], ref["giam_so_thang"] = b[0], diff(a, b, same_neg=True)
            if len(D) >= 10:
                ref["SS->DU|U1"] = measure(full, D, Q, degf)[0]
        R["ket_qua"][w]["lgbm_quan_sat_day_du"] = ref

    (ROOT / "qc/21_cross_source.json").write_text(json.dumps(R, ensure_ascii=False, indent=1, default=float) + "\n")
    cols = {"k": np.arange(len(grp)), "act": act, "deg_mask": degm, **{f"{m}_{s}": v for m in S for s, v in S[m].items()}}
    import pyarrow as pa
    c.register("sc", pa.table({a: pa.array(v) for a, v in cols.items()}))
    c.execute(f"COPY (SELECT n.address, tg.grp, tg.win, sc.* EXCLUDE(k) FROM sc JOIN tg USING(k) JOIN n USING(i)) TO '{OUT}/scores.parquet' (FORMAT parquet)")
    (ROOT / "qc/21_cross_source.md").write_text(report(R))
    log("Xong. Đọc qc/21_cross_source.md")
    for m in MODELS:
        if m in R["ket_qua"]["test"]:
            log(f"{MODELS[m]}: {R['ket_qua']['test'][m]['ket_luan']} — {R['ket_qua']['test'][m]['ly_do']}")


def report(R):
    f = lambda x: "–" if x is None else f"{x:.3f}"
    d = lambda x: "–" if x is None else f"{x[0]:+.3f} [{x[1]:+.3f}; {x[2]:+.3f}]"
    L = ["# Thí nghiệm chéo nguồn nhãn: ScamSniffer → DaaS", "", "Sinh bởi `scripts/21_cross_source.py`. Không sửa tay.", "", "## Kết luận tự động", ""]
    K = R["ket_qua"]["test"]
    for m, nm in MODELS.items():
        if m in K:
            L.append(f"- **{nm}: {K[m]['ket_luan']}.** {K[m]['ly_do']}")
    c = R["dem"]
    L += ["", f"Ngưỡng chốt trước: giảm AUROC có cận dưới 95% > {DROP}, đúng ở cả hai nhóm nền, mỗi nhóm ít nhất {MIN_N} ví.", "",
          "## DaaS trong đồ thị", "",
          f"- Có trong đồ thị: {c['trong_do_thi']:,} / {sum(c['daas_total'].values()):,} địa chỉ DaaS.",
          f"- Seed “không nhãn” thực ra là DaaS: {c['seed_khong_nhan_thuc_ra_la_daas']['tong']} (đã loại khỏi nhóm nền).",
          f"- EOA DaaS mới, dùng được: {', '.join(f'{k} {v:,}' for k, v in c['dung_duoc_trong_thi_nghiem'].items())}."]
    nm = {"SS": "ScamSniffer", "SS_moi": "ScamSniffer, không chung hạ tầng với train", "DA": "DaaS", "DA_active": "DaaS đã chia tiền trước t*"}
    ten = {**MODELS, "bac": "Chỉ bậc", "tuoi": "Chỉ tuổi"}
    for w, tt in (("test", "Kết quả chính (first_seen từ t* train tới hết 08/2023)"), ("late", "Tham khảo: 09–12/2023, nhãn ScamSniffer chưa chín")):
        L += ["", f"## {tt}", "", "| Mô hình | Train | Test | Nền | Số phish | AUROC [95%] | AUROC khớp bậc | AUPRC ở 1:100 | Recall ở FPR 1% |", "|---|---|---|---|---:|---|---:|---:|---:|"]
        for m in ("lgbm", "sage", "bac", "tuoi"):
            for k, r in R["ket_qua"][w].get(m, {}).items():
                if k not in (("SS->SS|U1", "SS->SS_moi|U1", "SS->DA|U2", "SS->DA|U1", "SS->DA_active|U2", "DA->DA|U2")
                             if m in MODELS else ("SS->SS|U1", "SS->DA|U2")):
                    continue
                s, rest = k.split("->")
                a, b = rest.split("|")
                tr = "không huấn luyện" if m in ("bac", "tuoi") else nm[s]
                L.append(f"| {ten[m]} | {tr} | {nm[a]} | {b} | {r['n_pos']:,} | {f(r['auroc'])} [{f(r['auroc_ci'][0])}; {f(r['auroc_ci'][1])}] | {f(r['auroc_khop_bac'])} | {f(r['auprc_1_100'])} | {f(r['recall_fpr1'])} |")
        L += ["", "Mức giảm AUROC = điểm trên ScamSniffer trừ điểm trên DaaS, cùng mô hình train trên ScamSniffer. Mọi cặp còn lại nằm trong file JSON.",
              "", "| Mô hình | Giảm, nền riêng | Giảm, cùng nền U1 | Giảm, DaaS đã hoạt động | Lợi khi train trên DaaS |", "|---|---|---|---|---|"]
        for m in ("lgbm", "sage", "bac", "tuoi"):
            r = R["ket_qua"][w].get(m, {})
            if "giam_nen_rieng" in r:
                L.append(f"| {ten[m]} | {d(r['giam_nen_rieng'])} | {d(r['giam_nen_U1'])} | {d(r.get('giam_DA_active'))} | {d(r.get('loi_khi_train_DaaS'))} |")
    z = R["ket_qua"]["test"]["lgbm_quan_sat_day_du"]
    if "SS->SS|U1" in z:
        L += ["", f"Tham chiếu: LightGBM khi quan sát đầy đủ (không che) đạt AUROC {f(z['SS->SS|U1']['auroc'])} trên ScamSniffer." +
              (f" Trên {z['SS->DU|U1']['n_pos']} seed “không nhãn” thực ra là DaaS: {f(z['SS->DU|U1']['auroc'])}." if "SS->DU|U1" in z else "")]
    if "giam_so_thang" in z:
        k = R["ket_qua"]["test"]["lgbm"]
        L += ["", "## So thẳng và so công bằng (LightGBM, cùng nền U1, khoảng test)", "",
              "| Cách so | ScamSniffer | DaaS | Mức giảm [95%] |", "|---|---:|---:|---|",
              f"| So thẳng (ScamSniffer đủ cạnh, DaaS thiếu cạnh) | {f(z['SS->SS|U1']['auroc'])} | {f(z['SS->DA|U1']['auroc'])} | {d(z['giam_so_thang'])} |"]
        if "giam_nen_U1" in k:
            L += [f"| So công bằng (hai nhóm quan sát như nhau) | {f(k['SS->SS|U1']['auroc'])} | {f(k['SS->DA|U1']['auroc'])} | {d(k['giam_nen_U1'])} |"]
        L += ["", "Chỉ dùng dòng “so công bằng” để kết luận. Chênh lệch giữa hai dòng cho biết việc thiếu cạnh ảnh hưởng tới đâu."]
    L += ["", "## Cách đọc và giới hạn", "",
          "- “Che” = chỉ giữ cạnh mà một ví ngoài seed cũng sẽ có trong đồ thị. Nhờ vậy ScamSniffer và DaaS được quan sát như nhau.",
          "- U1 = seed không nhãn. U2 = EOA ngoài seed rút ngẫu nhiên. Cả hai vẫn có thể lẫn phisher chưa biết.",
          "- DaaS trong đồ thị là các ví gần seed. Nếu điểm vẫn giảm thì kết luận mạnh; nếu không giảm thì kết luận yếu.",
          "- DaaS dùng ScamSniffer làm một phần danh sách gốc, nên hai nguồn không độc lập hoàn toàn.",
          "- Các ví cùng băng drainer không độc lập với nhau, nên khoảng tin cậy hẹp hơn thực tế.",
          "- “DaaS đã chia tiền trước t*” là cận dưới: chỉ đếm giao dịch có mặt trong đồ thị."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()