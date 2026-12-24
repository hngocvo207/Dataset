#!/usr/bin/env python3
"""P2a (RUNBOOK_paper Mục 6.1): phát hiện sớm, cổng G2. Chỉ chấm TẬP VAL; tập test chưa dùng.

Đối tượng: seed của tập chia chính thức (graph/v1/main/split/seeds.parquet), tập train và val, first_seen_global
  >= 01/01/2023 (đồ thị chỉ có cạnh 2023). Mọi nguồn nhãn (ScamSniffer, MulDiGraph/B4E). Bỏ seed không nhãn thuộc
  danh sách DaaS (như P2b). Thêm affiliate DaaS ngoài seed xuất hiện lần đầu trong khoảng val (chỉ để đo phát hiện
  trước giao dịch chia tiền đầu tiên; không vào train, không vào số đo G2).
Gốc thời gian t0 = cạnh sạch đầu tiên của ví (graph/v1/g0/ends.duckdb, bảng đầy đủ, không khử trùng).
Mốc h ∈ {1 giờ, 1 ngày, 7 ngày, 30 ngày}: chỉ dùng cạnh ts <= t0 + h; ví chỉ được tính ở mốc h khi t0 + h <= t*
  của tập chứa nó. Mỗi mốc train một mô hình riêng chỉ thấy h đầu của mỗi ví train (qc/22_prereg.json câu 8).
Đặc trưng:
  - của ví: 36 đặc trưng (18 công thức của 14_features18.py × phạm vi tx/all) trên cạnh ts <= t0 + h;
  - của láng giềng: ảnh chụp 18 đặc trưng (phạm vi all) của mọi node tại cuối tháng liền trước tháng chứa t0,
    graph/v1/main/features/snap_YYYYMM.parquet (tính một lần). KHÔNG dùng f18_<tập>.parquet.
Mô hình (cấu hình viết tay của scripts/21_cross_source.py, không chỉnh; 5 seed):
  chỉ-bậc, LightGBM, LightGBM + đặc trưng láng giềng (trung bình và lớn nhất), GraphSAGE 2 bước (điều kiện
  ts <= t0 + h áp cho cả hai bước). Tham chiếu: LightGBM train trên cạnh đầy đủ (f18_train) chấm ví val ở mốc h.
G2 (RUNBOOK_paper Mục 3): AUROC trên val của mô hình tốt nhất trừ chỉ-bậc ở mốc 1 ngày; khoảng tin cậy 95% bootstrap
  theo băng (gangs.parquet của P1), ghép cặp. Đi tiếp: cận dưới > 0,05; thu hẹp: chỉ đạt ở mốc 7 ngày; dừng: không
  đạt cả ở 7 ngày. "Mô hình tốt nhất" chọn theo AUROC val ở mốc 1 ngày trong 3 mô hình có học (ghi rõ: chọn và đo trên
  cùng tập val, như định nghĩa của cổng).
RA: qc/23_early.json, qc/23_early.md.
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/23_early.py [--no-gnn] [--seeds 5]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import time

import duckdb
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_lib import auroc, group_bootstrap, measure, place  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"
G0 = ROOT / "graph/v1/g0"
XS = ROOT / "graph/v1/xsource"
H = {"1h": 3600, "1d": 86400, "7d": 7 * 86400, "30d": 30 * 86400}
Y2023 = 1672531200
FEATS = ["out_degree", "in_degree", "direction_ratio", "max_out_amount", "min_out_amount", "avg_out_amount",
         "max_in_amount", "min_in_amount", "avg_in_amount", "account_balance", "lifetime_days", "active_days",
         "freq_out_short", "freq_in_short", "freq_out_long", "freq_in_long", "short_long_out_ratio", "short_long_in_ratio"]
MONTHS = [(2023, m) for m in range(1, 6)]          # ảnh chụp cuối 01..05/2023; trước đó (12/2022) là 0 vì đồ thị chỉ có 2023

ap = argparse.ArgumentParser()
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
ap.add_argument("--seeds", type=int, default=5)
ap.add_argument("--epochs", type=int, default=15)
ap.add_argument("--threads", type=int, default=16)
ap.add_argument("--mem", default="30GB")
ap.add_argument("--no-gnn", action="store_true")
A = ap.parse_args()
D = pathlib.Path(A.daas).resolve()
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def month_end(y, m):
    nxt = datetime.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=datetime.timezone.utc)
    return int(nxt.timestamp()) - 1


def rd(f):
    return (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
            f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")


def feat_sql(where, src="inc"):
    """Cùng 18 công thức với 14_features18.py / feat_sql của 21, tính trên bảng src."""
    return f"""WITH x AS (SELECT k, o, ts, amt FROM {src} WHERE {where}),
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


def squash(x):
    return (np.sign(x) * np.log1p(np.abs(x))).astype(np.float32)


# ---------------------------------------------------------------- dữ liệu
def snapshots(c, N):
    """Ảnh chụp 18 đặc trưng (phạm vi all) của mọi node tại cuối mỗi tháng; trả mảng (len(MONTHS)+1, N, 18), chỉ số 0 = 12/2022."""
    F = np.zeros((len(MONTHS) + 1, N, 18), np.float32)
    for j, (y, m) in enumerate(MONTHS, 1):
        f = G / "features" / f"snap_{y}{m:02d}.parquet"
        if not f.exists():
            t = month_end(y, m)
            c.execute(f"""CREATE OR REPLACE TEMP VIEW snap_src AS
                SELECT s k, true o, ts, amt FROM x.main.e WHERE ts <= {t} UNION ALL SELECT d, false, ts, amt FROM x.main.e WHERE ts <= {t}""")
            c.execute(f"COPY ({feat_sql('true', 'snap_src')}) TO '{f}' (FORMAT parquet)")
            log(f"ảnh chụp {y}-{m:02d} xong")
        q = c.execute(f"SELECT k, {', '.join(FEATS)} FROM '{f}'").fetchnumpy()
        F[j, q["k"]] = squash(np.stack([np.asarray(q[x], np.float64) for x in FEATS], 1))
    m, s = F[1:].reshape(-1, 18).mean(0), F[1:].reshape(-1, 18).std(0) + 1e-6
    return np.clip((F - m) / s, -8, 8).astype(np.float32)


def targets(c, T):
    sp = f"'{G}/split/seeds.parquet'"
    c.execute(f"""CREATE TABLE tg0 AS
        SELECT s.address, s.split, coalesce(s.label, 0)::INT y, s.source_group src, s.first_seen fs, s.t_star::BIGINT tstar
        FROM {sp} s WHERE s.split IN ('train', 'val') AND s.first_seen >= {Y2023}
          AND NOT (s.label IS NULL AND s.address IN ({rd('operator_accounts')} UNION {rd('affiliate_accounts')} UNION {rd('profit_sharing_contracts')}))
        UNION ALL
        SELECT r.address, 'daas_val', 1, 'daas', epoch(n.first_seen_global)::BIGINT, {T['val']}
        FROM read_csv('{XS}/daas_in_graph.csv') r JOIN '{G}/nodes/*.parquet' n USING(address)
        WHERE r.role = 'affiliate' AND r.trang_thai = 'ngoai_seed_chua_nhan' AND n.ntype = 'eoa'
          AND epoch(n.first_seen_global) > {T['train']} AND epoch(n.first_seen_global) <= {T['val']}""")
    c.execute("""CREATE TABLE tg AS SELECT (row_number() OVER (ORDER BY split, address) - 1)::INT k, tg0.*, n.i FROM tg0 JOIN x.main.n n USING(address)""")
    c.execute("""CREATE TABLE t0 AS SELECT k, min(ts) t0 FROM (
        SELECT tg.k, e.ts FROM x.main.e e JOIN tg ON e.s = tg.i UNION ALL SELECT tg.k, e.ts FROM x.main.e e JOIN tg ON e.d = tg.i) GROUP BY k""")
    c.execute(f"""CREATE TABLE inc AS SELECT q.*, t0.t0, (q.nb = q.i) self FROM (
        SELECT tg.k, tg.i, e.d nb, true o, e.ts, e.tx, e.amt FROM x.main.e e JOIN tg ON e.s = tg.i
        UNION ALL SELECT tg.k, tg.i, e.s, false, e.ts, e.tx, e.amt FROM x.main.e e JOIN tg ON e.d = tg.i) q
        JOIN t0 USING(k) WHERE q.ts <= t0.t0 + {H['30d']}""")
    d = c.execute("""SELECT tg.k, tg.i, tg.split, tg.y, tg.tstar, tg.fs, coalesce(t0.t0, -1) t0, tg.address FROM tg LEFT JOIN t0 USING(k) ORDER BY k""").fetchnumpy()
    return {k: np.asarray(v) for k, v in d.items()}


def own_features(c, n, h):
    X = np.zeros((n, 36), np.float32)
    for j, sc in enumerate(("tx", "true")):
        q = c.execute(feat_sql(f"ts <= t0 + {h} AND {sc}")).fetchnumpy()
        X[q["k"], 18 * j:18 * j + 18] = np.stack([np.asarray(q[f], np.float64) for f in FEATS], 1)
    return X


def nb_features(c, n, h, mon, F):
    """Trung bình và lớn nhất của ảnh chụp láng giềng (tháng trước t0) trên láng giềng thấy được tới t0 + h."""
    q = c.execute(f"SELECT DISTINCT k, nb FROM inc WHERE ts <= t0 + {h} AND NOT self ORDER BY k").fetchnumpy()
    k, nb = np.asarray(q["k"]), np.asarray(q["nb"])
    out = np.zeros((n, 36), np.float32)
    if len(k):
        V = F[mon[k], nb]
        starts = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
        out[k[starts], :18] = np.add.reduceat(V, starts, 0) / np.diff(np.r_[starts, len(k)])[:, None]
        out[k[starts], 18:] = np.maximum.reduceat(V, starts, 0)
    return out


# ---------------------------------------------------------------- mô hình
def fit_lgbm(X, tr, y, seed):
    import lightgbm as lgb
    p = dict(objective="binary", learning_rate=0.03, num_leaves=31, min_child_samples=20, feature_fraction=0.8,
             bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, num_threads=A.threads, verbose=-1, seed=seed)
    return lgb.train(p, lgb.Dataset(X[tr], label=y), num_boost_round=300).predict(X)


class Graph:
    """CSR hai chiều từ edges_dedup (không rác), láng giềng mỗi hàng xếp theo ts (như lớp Graph của 21)."""

    def __init__(self, c, N):
        f = G0 / "edges_dedup.parquet"
        et = [r[0] for r in c.execute(f"SELECT DISTINCT etype FROM '{f}' WHERE NOT junk ORDER BY 1").fetchall()]
        self.n_et = 2 * len(et)
        q = c.execute(f"""SELECT a, b, t, ts FROM (
            SELECT s a, d b, (list_position({et!r}, etype)-1)::TINYINT t, ts::INT ts FROM '{f}' WHERE NOT junk
            UNION ALL SELECT d, s, (list_position({et!r}, etype)-1+{len(et)})::TINYINT, ts::INT FROM '{f}' WHERE NOT junk)
            ORDER BY a, ts""").fetchnumpy()
        row = q["a"]
        self.nb, self.et, self.ts = q["b"], q["t"], q["ts"]
        self.ptr = np.concatenate([[0], np.cumsum(np.bincount(row, minlength=N))]).astype(np.int64)
        del row, q
        log(f"đồ thị GNN: {N:,} node, {len(self.nb):,} cạnh có hướng")

    def upto(self, rows, cut):
        """Số cạnh có ts <= cut ở đầu mỗi hàng (hàng đã xếp theo ts)."""
        out = np.empty(len(rows), np.int64)
        for j, (r, t) in enumerate(zip(rows, cut)):
            a, b = self.ptr[r], self.ptr[r + 1]
            out[j] = np.searchsorted(self.ts[a:b], t, "right")
        return out


def fit_sage(gr, Z, F, mon, node, cut, tr, y, score_idx, seed, K1=15, K2=8, Hd=64, bs=512):
    """GraphSAGE 2 bước như 21, nhưng mỗi ví có mốc cắt riêng cut[k] = t0 + h áp cho cả hai bước,
    và đặc trưng láng giềng lấy từ ảnh chụp tháng trước t0 của ví đó."""
    import torch
    import torch.nn as nn
    torch.manual_seed(seed)
    torch.set_num_threads(A.threads)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    rng = np.random.default_rng(seed)

    class Net(nn.Module):
        def __init__(s):
            super().__init__()
            s.e = nn.Embedding(gr.n_et, 8)
            s.m2 = nn.Sequential(nn.Linear(18 + 9, Hd), nn.ReLU())
            s.m1 = nn.Sequential(nn.Linear(18 + 9 + Hd, Hd), nn.ReLU())
            s.o = nn.Sequential(nn.Linear(36 + 2 * Hd, Hd), nn.ReLU(), nn.Dropout(0.3), nn.Linear(Hd, 1))

        def forward(s, x, f1, e1, d1, f2, e2, d2, k1, k2):
            # k1, k2: mặt nạ 0/1, láng giềng có cạnh <= mốc thì 1; láng giềng bị che không đóng góp gì
            h2 = (s.m2(torch.cat([f2, s.e(e2), d2[..., None]], -1)) * k2[..., None]).sum(2) / k2.sum(2, keepdim=True).clamp(min=1)
            h1 = s.m1(torch.cat([f1, s.e(e1), d1[..., None], h2], -1)) * k1[..., None]
            mean = h1.sum(1) / k1.sum(1, keepdim=True).clamp(min=1)
            return s.o(torch.cat([x, mean, h1.amax(1)], -1)).squeeze(-1)

    def batch(k):
        i, t, mo = node[k], cut[k], mon[k]
        c1 = gr.upto(i, t)
        p1 = gr.ptr[i][:, None] + (rng.random((len(k), K1)) * c1[:, None]).astype(np.int64)
        b1 = gr.nb[p1]
        c2 = gr.upto(b1.ravel(), np.repeat(t, K1)).reshape(b1.shape)
        p2 = gr.ptr[b1][..., None] + (rng.random((*b1.shape, K2)) * c2[..., None]).astype(np.int64)
        b2 = gr.nb[p2]
        # hàng rỗng (c = 0) sẽ chỉ sang cạnh ngoài mốc hoặc hàng khác: che bằng mặt nạ, không để lộ thông tin
        k1 = np.broadcast_to((c1 > 0)[:, None], b1.shape).astype(np.float32)
        k2 = np.broadcast_to(((c2 > 0) & (k1 > 0))[..., None], b2.shape).astype(np.float32)
        age = lambda p, tt: np.log1p(np.maximum(tt - gr.ts[p], 0) / 86400.0).astype(np.float32) / 3
        a = (Z[k], F[mo[:, None], b1] * k1[..., None], gr.et[p1].astype(np.int64) * (k1 > 0), age(p1, t[:, None]) * k1,
             F[mo[:, None, None], b2] * k2[..., None], gr.et[p2].astype(np.int64) * (k2 > 0), age(p2, t[:, None, None]) * k2, k1, k2)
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
    out = np.full(len(node), np.nan)
    with torch.no_grad():
        for b in range(0, len(score_idx), 2048):
            k = score_idx[b:b + 2048]
            out[k] = np.mean([torch.sigmoid(net(*batch(k))).cpu().numpy() for _ in range(3)], 0)
    return out


# ---------------------------------------------------------------- số đo
def paired_diff_ci(a, b, P, Q, groups, n=1000, seed=0):
    """CI 95% của AUROC(a) - AUROC(b), lấy mẫu lại phish theo băng và nền theo từng ví, ghép cặp."""
    rng = np.random.default_rng(seed)
    ug, inv = np.unique(groups, return_inverse=True)
    idx = [np.flatnonzero(inv == g) for g in range(len(ug))]
    out = np.empty(n)
    for r in range(n):
        pp = P[np.concatenate([idx[g] for g in rng.integers(0, len(ug), len(ug))])]
        qq = Q[rng.integers(0, len(Q), len(Q))]
        out[r] = place(a[pp], a[qq]).mean() - place(b[pp], b[qq]).mean()
    return [float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))]


def main():
    T = {k: v["unix"] for k, v in json.loads((ROOT / "qc/12_split_summary.json").read_text())["t_star"].items()}
    c = duckdb.connect()
    tmp = G0 / "_tmp23"
    tmp.mkdir(exist_ok=True)
    c.execute(f"SET threads={A.threads}; SET memory_limit='{A.mem}'; SET TimeZone='UTC'; SET temp_directory='{tmp}'; SET preserve_insertion_order=false")
    c.execute(f"ATTACH '{G0}/ends.duckdb' AS x (READ_ONLY)")
    N = c.execute("SELECT count(*) FROM x.main.n").fetchone()[0]
    d = targets(c, T)
    n = len(d["k"])
    split, y, t0, tstar = d["split"].astype(str), d["y"].astype(int), d["t0"].astype(np.int64), d["tstar"].astype(np.int64)
    R = {"t_star": T, "doi_tuong": {}, "khong_co_canh": {}}
    for s in ("train", "val", "daas_val"):
        m = split == s
        R["doi_tuong"][s] = {"phish": int((m & (y == 1)).sum()), "khong_nhan": int((m & (y == 0)).sum())}
        R["khong_co_canh"][s] = int((m & (t0 < 0)).sum())
    log("đối tượng", R["doi_tuong"], "không có cạnh", R["khong_co_canh"])
    # tháng của ảnh chụp: cuối tháng liền trước tháng chứa t0 (01/2023 -> 0 = 12/2022)
    mon = np.zeros(n, np.int64)
    ok = t0 > 0
    mm = np.array([datetime.datetime.fromtimestamp(int(t), datetime.timezone.utc).month if t > 0 else 1 for t in t0])
    mon[ok] = np.clip(mm[ok] - 1, 0, len(MONTHS))
    F = snapshots(c, N)
    log("ảnh chụp láng giềng sẵn sàng")
    gr = None if A.no_gnn else Graph(c, N)
    bands = dict(c.execute(f"SELECT address, band FROM '{XS}/gangs.parquet'").fetchall())
    band = np.array([bands.get(a, -1 - k) for k, a in enumerate(d["address"])], np.int64)
    # mốc giao dịch chia tiền đầu tiên cho DaaS val
    c.execute(f"CREATE TABLE dtx AS {rd('profit_sharing_transactions')}")
    ps = dict(c.execute(f"""SELECT a, min(ts) FROM (SELECT src a, ts FROM '{G}/edges_clean/*.parquet' WHERE lower(tx_hash) IN (SELECT a FROM dtx)
        UNION ALL SELECT dst, ts FROM '{G}/edges_clean/*.parquet' WHERE lower(tx_hash) IN (SELECT a FROM dtx)) GROUP BY a""").fetchall())
    ps_t = np.array([ps.get(a, -1) for a in d["address"]], np.int64)

    # tham chiếu: LightGBM train trên cạnh đầy đủ (f18_train, tại t*train)
    q = c.execute(f"""SELECT tg.k, {', '.join('f.tx_' + x for x in FEATS)}, {', '.join('f.all_' + x for x in FEATS)}
        FROM tg JOIN '{G}/features/f18_train.parquet' f USING(address) WHERE tg.split = 'train'""").fetchnumpy()
    Xfull = np.zeros((n, 36), np.float32)
    Xfull[q["k"]] = np.stack([np.asarray(q[f"{p}_{x}"], np.float64) for p in ("tx", "all") for x in FEATS], 1)

    R["moc"], scores = {}, {}
    for hn, h in H.items():
        el = ok & (t0 + h <= tstar)
        tr = np.flatnonzero(el & (split == "train"))
        va = np.flatnonzero(el & (split == "val"))
        dv = np.flatnonzero(el & (split == "daas_val"))
        X = own_features(c, n, h)
        XN = np.c_[X, nb_features(c, n, h, mon, F)]
        S = {"chi_bac": (X[:, 18] + X[:, 19]).astype(float)}
        S["lgbm"] = np.mean([fit_lgbm(X, tr, y[tr], s) for s in range(A.seeds)], 0)
        S["lgbm_lang_gieng"] = np.mean([fit_lgbm(XN, tr, y[tr], s) for s in range(A.seeds)], 0)
        Xtr = Xfull.copy()
        Xtr[va], Xtr[dv] = X[va], X[dv]                           # train ở t*train, chấm val ở mốc h
        trf = np.flatnonzero((split == "train") & ok & (Xfull.sum(1) != 0))
        S["tham_chieu_lgbm_canh_day_du"] = np.mean([fit_lgbm(Xtr, trf, y[trf], s) for s in range(A.seeds)], 0)
        log(f"{hn}: LightGBM xong ({len(tr):,} train, {len(va):,} val, {len(dv)} DaaS val)")
        if gr is not None:
            Z = np.clip((squash(X) - squash(X[tr]).mean(0)) / (squash(X[tr]).std(0) + 1e-6), -8, 8).astype(np.float32)
            node, cut = d["i"].astype(np.int64), t0 + h
            sc_idx = np.r_[va, dv]
            S["sage"] = np.nanmean([fit_sage(gr, Z, F, mon, node, cut, tr, y[tr], sc_idx, s) for s in range(A.seeds)], 0)
            log(f"{hn}: GraphSAGE xong")
        scores[hn] = (S, va, dv, X)
        P, Q = va[y[va] == 1], va[y[va] == 0]
        deg = X[:, 18] + X[:, 19]
        R["moc"][hn] = {"so_vi": {"train_phish": int((y[tr] == 1).sum()), "train_khong_nhan": int((y[tr] == 0).sum()),
                                  "val_phish": int(len(P)), "val_khong_nhan": int(len(Q)), "daas_val": int(len(dv))}, "mo_hinh": {}}
        for m, s in S.items():
            r = measure(s[P], s[Q], deg[P], deg[Q])
            r["ci_bang_auroc"], r["so_bang"] = group_bootstrap(s[P], s[Q], band[P], auroc, 1000, 0)
            R["moc"][hn]["mo_hinh"][m] = r

    # tập ví chung cho cả bốn mốc (= đủ điều kiện ở mốc 30 ngày)
    common = scores["30d"][1]
    R["tap_chung"] = {"val_phish": int((y[common] == 1).sum()), "val_khong_nhan": int((y[common] == 0).sum()), "auroc": {}}
    for hn in H:
        S = scores[hn][0]
        P, Q = common[y[common] == 1], common[y[common] == 0]
        R["tap_chung"]["auroc"][hn] = {m: auroc(s[P], s[Q]) for m, s in S.items()}

    # G2
    learned = [m for m in ("lgbm", "lgbm_lang_gieng", "sage") if m in scores["1d"][0]]
    G2 = {}
    for hn in ("1d", "7d"):
        S, va, _, _ = scores[hn]
        P, Q = va[y[va] == 1], va[y[va] == 0]
        diffs = {m: {"chenh_auroc": auroc(S[m][P], S[m][Q]) - auroc(S["chi_bac"][P], S["chi_bac"][Q]),
                     "ci_bang": paired_diff_ci(S[m], S["chi_bac"], P, Q, band[P])} for m in learned}
        G2[hn] = diffs
    best = max(learned, key=lambda m: R["moc"]["1d"]["mo_hinh"][m]["auroc"])
    pass1 = G2["1d"][best]["ci_bang"][0] > 0.05
    best7 = max(learned, key=lambda m: R["moc"]["7d"]["mo_hinh"][m]["auroc"])
    pass7 = G2["7d"][best7]["ci_bang"][0] > 0.05
    R["G2"] = {"phep_do": "AUROC val: mô hình tốt nhất trừ chỉ-bậc; CI 95% bootstrap theo băng, ghép cặp, 1.000 lần",
               "mo_hinh_tot_nhat_1d": best, "chenh_1d": G2["1d"][best], "mo_hinh_tot_nhat_7d": best7, "chenh_7d": G2["7d"][best7],
               "tat_ca": G2, "nhanh": "di_tiep" if pass1 else ("thu_hep" if pass7 else "dung"),
               "nguong": "đi tiếp: cận dưới > 0,05 ở mốc 1 ngày; thu hẹp: chỉ đạt ở mốc 7 ngày; dừng: không đạt cả ở 7 ngày",
               "ghi_chu": "Mô hình tốt nhất chọn theo AUROC val, rồi đo trên cùng tập val (định nghĩa của cổng)."}

    # PHÂN TÍCH SAU (không thuộc ngưỡng G2): phish val không chung hạ tầng với train (cột infra_shared_with_train của 12_split)
    shared = dict(c.execute(f"SELECT address, coalesce(infra_shared_with_train, false) FROM '{G}/split/seeds.parquet' WHERE split = 'val' AND label = 1").fetchall())
    ns = np.array([split[k] == "val" and y[k] == 1 and not shared.get(d["address"][k], False) for k in range(n)])
    R["phan_tich_sau_khong_chung_ha_tang"] = {"ghi_chu": "Mô tả sau khi thấy kết quả; không thuộc ngưỡng G2. infra_shared_with_train tính trên cả năm (09q).", "moc": {}}
    for hn in ("1h", "1d", "7d"):
        S, va, _, _ = scores[hn]
        P, Q = va[(y[va] == 1) & ns[va]], va[y[va] == 0]
        r = {"n_phish": int(len(P)), "chua_ket_luan": len(P) < 50, "auroc": {m: auroc(s[P], s[Q]) for m, s in S.items()}}
        if len(P) >= 10:
            r["chenh_sage_tru_bac"] = {"gia_tri": r["auroc"].get("sage", np.nan) - r["auroc"]["chi_bac"],
                                       "ci_bang": paired_diff_ci(S[best], S["chi_bac"], P, Q, band[P])} if "sage" in S else None
        R["phan_tich_sau_khong_chung_ha_tang"]["moc"][hn] = r
    # lưu điểm (có địa chỉ, graph/ không lên git)
    import pyarrow as pa
    cols = {"address": d["address"], "split": split, "y": y, "t0": t0}
    for hn in H:
        for m, s in scores[hn][0].items():
            cols[f"{m}_{hn}"] = np.where(np.isin(np.arange(n), np.r_[scores[hn][1], scores[hn][2]]), s, np.nan)
    c.register("sc23", pa.table(cols))
    c.execute(f"COPY sc23 TO '{XS}/scores_early.parquet' (FORMAT parquet)")
    # DaaS: phát hiện trước giao dịch chia tiền đầu tiên (mô hình tốt nhất ở 1 ngày, ngưỡng FPR 1% của nền val ở từng mốc)
    dv_all = np.flatnonzero((split == "daas_val") & ok & (ps_t > 0))
    first_hit = np.full(n, -1, np.int64)
    for hn, h in H.items():
        S, va, dv, _ = scores[hn]
        thr = np.quantile(S[best][va[y[va] == 0]], 0.99)
        for k in dv:
            if first_hit[k] < 0 and S[best][k] > thr:
                first_hit[k] = t0[k] + h
    before = [k for k in dv_all if 0 < first_hit[k] < ps_t[k]]
    R["DaaS_truoc_chia_tien"] = {"mo_hinh": best, "so_DaaS_val_co_giao_dich_chia_tien": int(len(dv_all)),
                                 "phat_hien_truoc_giao_dich_dau": int(len(before)),
                                 "ti_le": len(before) / len(dv_all) if len(dv_all) else None,
                                 "som_hon_trung_vi_ngay": float(np.median([(ps_t[k] - first_hit[k]) / 86400 for k in before])) if before else None,
                                 "ghi_chu": "Chỉ xét các mốc h có t0 + h <= t*(val); ví phát hiện ở mốc đầu tiên vượt ngưỡng."}
    log("G2", json.dumps(R["G2"]["nhanh"]), best, R["G2"]["chenh_1d"])
    txt = json.dumps(R, ensure_ascii=False, indent=1, default=float) + "\n"
    if re.search(r"0x[0-9a-f]{40}", txt):
        sys.exit("DỪNG: còn địa chỉ đầy đủ trong qc")
    (ROOT / "qc/23_early.json").write_text(txt)
    (ROOT / "qc/23_early.md").write_text(report(R))
    log("Xong. Đọc qc/23_early.md")


def report(R):
    f = lambda v: "–" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    ci = lambda v: f"[{v[0]:.3f}; {v[1]:.3f}]"
    g = R["G2"]
    L = ["# P2a: phát hiện sớm và cổng G2", "", "Tạo bởi `scripts/23_early.py`; chỉ tập val. Số liệu đầy đủ trong `qc/23_early.json`.", "",
         "## Cổng G2", "",
         f"- Mốc 1 ngày: mô hình tốt nhất `{g['mo_hinh_tot_nhat_1d']}`, chênh AUROC so với chỉ-bậc {g['chenh_1d']['chenh_auroc']:.3f}, CI theo băng {ci(g['chenh_1d']['ci_bang'])}.",
         f"- Mốc 7 ngày: `{g['mo_hinh_tot_nhat_7d']}`, chênh {g['chenh_7d']['chenh_auroc']:.3f}, CI {ci(g['chenh_7d']['ci_bang'])}.",
         f"- Nhánh: **{g['nhanh']}** ({g['nguong']}). {g['ghi_chu']}", "",
         "## Theo mốc (val)", "", "| Mốc | Mô hình | n phish | n nền | AUROC | CI băng | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% |",
         "|---|---|---:|---:|---:|---|---:|---:|---:|"]
    for hn, d in R["moc"].items():
        for m, r in d["mo_hinh"].items():
            L.append(f"| {hn} | {m} | {r['n_pos']} | {r['n_nen']} | {f(r['auroc'])} | {ci(r['ci_bang_auroc'])} | {f(r.get('auroc_khop_bac'))} | {f(r['auprc_1_100'])} | {f(r['recall_fpr1'])} |")
    L += ["", f"## Tập ví chung cho cả bốn mốc ({R['tap_chung']['val_phish']} phish, {R['tap_chung']['val_khong_nhan']} nền): AUROC", "",
          "| Mốc | " + " | ".join(R["tap_chung"]["auroc"]["1h"]) + " |", "|---|" + "---:|" * len(R["tap_chung"]["auroc"]["1h"]),
          *[f"| {hn} | " + " | ".join(f"{v:.3f}" for v in d.values()) + " |" for hn, d in R["tap_chung"]["auroc"].items()], "",
          "## DaaS: phát hiện trước giao dịch chia tiền đầu tiên", "", "```", json.dumps(R["DaaS_truoc_chia_tien"], ensure_ascii=False, indent=1, default=float), "```",
          "", "## Phân tích sau: phish val không chung hạ tầng với train (không thuộc ngưỡng G2)", "", "```",
          json.dumps(R["phan_tich_sau_khong_chung_ha_tang"], ensure_ascii=False, indent=1, default=float), "```",
          "", f"Đối tượng: {R['doi_tuong']}; không có cạnh: {R['khong_co_canh']}.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
