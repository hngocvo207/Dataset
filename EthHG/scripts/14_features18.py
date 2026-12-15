"""18 trong 26 đặc trưng (12 cơ bản + 6 tần suất) tại t* của từng tập, từ edges_clean có ts <= t*.

Định nghĩa theo Dynamic_Feature/Dataset/select_add_features.py: đếm từng cạnh song song, self-loop
tính cả hai phía, mốc cửa sổ 30/180 ngày là giao dịch cuối của node (ở đây: cuối cùng <= t*).
Khác bản gốc: không làm tròn 6 chữ số; giao dịch lỗi vẫn được đếm nhưng số ETH chuyển = 0.

Hai phạm vi:
  tx_*   chỉ giao dịch ngoài (e_tx) — gần nhất với MulDiGraph/B4E.
  all_*  mọi cạnh sạch; số tiền chỉ lấy ETH (e_tx và e_internal), vì value_eth của token là lượng token.
Cột age_days = t* - first_seen_global, không thuộc 26 đặc trưng; dành cho baseline chỉ-tuổi (QC #23).

Ra: graph/v1/main/features/f18_<tập>.parquet (mọi node) và qc/14_features_summary.json.
Node không phải seed chỉ có cạnh nằm trong node_set, nên đặc trưng của chúng là phần quan sát được.
"""
import json
import pathlib
import sys
import time

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"
OUT = G / "features"; OUT.mkdir(exist_ok=True)
DB = ROOT / "graph/v1/g0/ends.duckdb"
DB.unlink(missing_ok=True)
c = duckdb.connect(str(DB))
c.execute(f"SET memory_limit='20GB'; SET threads=12; SET temp_directory='{ROOT}/graph/v1/g0/tmp14'; SET preserve_insertion_order=false; SET TimeZone='UTC'")
t0 = time.time()
log = lambda m: print(f"[{time.time()-t0:7.1f}s] {m}", flush=True)
T = {k: v["unix"] for k, v in json.load(open(ROOT / "qc/12_split_summary.json"))["t_star"].items()}

c.execute(f"CREATE TABLE n AS SELECT (row_number() OVER (ORDER BY address)-1)::INT i, address, epoch(first_seen_global)::BIGINT fs FROM '{G}/nodes/*.parquet'")
c.execute(f"""CREATE TABLE e AS SELECT a.i s, b.i d, ts::INT ts, src_table='e_tx' tx,
  CASE WHEN src_table='e_token' THEN NULL WHEN coalesce(is_error::INT,0)=1 THEN 0 ELSE value_eth END::DOUBLE amt
  FROM '{G}/edges_clean/*.parquet' x JOIN n a ON a.address=x.src JOIN n b ON b.address=x.dst""")
log("bảng cạnh: %s" % c.execute("SELECT count(*) FROM e").fetchone()[0])

def agg(t, scope):
    w = f"ts<={t}" + (" AND tx" if scope == "tx" else "")
    p = scope + "_"
    return f"""
    WITH x AS (SELECT s i, true o, ts, amt FROM e WHERE {w} UNION ALL SELECT d, false, ts, amt FROM e WHERE {w}),
    r AS (SELECT i, max(ts) hi, min(ts) lo, count(*) k, count(DISTINCT ts//86400) ad FROM x GROUP BY i),
    a AS (SELECT x.i, count(*) FILTER (o) od, count(*) FILTER (NOT o) idg,
      max(amt) FILTER (o) mxo, min(amt) FILTER (o) mno, avg(amt) FILTER (o) avo, sum(amt) FILTER (o) smo,
      max(amt) FILTER (NOT o) mxi, min(amt) FILTER (NOT o) mni, avg(amt) FILTER (NOT o) avi, sum(amt) FILTER (NOT o) smi,
      count(*) FILTER (o AND ts>=hi-30*86400) os, count(*) FILTER (NOT o AND ts>=hi-30*86400) si,
      count(*) FILTER (o AND ts>=hi-180*86400) ol, count(*) FILTER (NOT o AND ts>=hi-180*86400) il
      FROM x JOIN r USING(i) GROUP BY x.i)
    SELECT i, od {p}out_degree, idg {p}in_degree, od/(od+idg+1e-9) {p}direction_ratio,
      coalesce(mxo,0) {p}max_out_amount, coalesce(mno,0) {p}min_out_amount, coalesce(avo,0) {p}avg_out_amount,
      coalesce(mxi,0) {p}max_in_amount, coalesce(mni,0) {p}min_in_amount, coalesce(avi,0) {p}avg_in_amount,
      coalesce(smi,0)-coalesce(smo,0) {p}account_balance,
      (hi-lo)//86400 {p}lifetime_days, ad {p}active_days,
      os/30 {p}freq_out_short, si/30 {p}freq_in_short, ol/180 {p}freq_out_long, il/180 {p}freq_in_long,
      (os/30)/(ol/180+1e-9) {p}short_long_out_ratio, (si/30)/(il/180+1e-9) {p}short_long_in_ratio
    FROM a JOIN r USING(i)"""

S = {"t_star": T}
for sp, t in T.items():
    for sc in ("tx", "all"):
        c.execute(f"CREATE OR REPLACE TEMP TABLE f_{sc} AS {agg(t, sc)}")
    cols = [r[0] for r in c.execute("DESCRIBE f_tx").fetchall()[1:]] + [r[0] for r in c.execute("DESCRIBE f_all").fetchall()[1:]]
    sel = ", ".join(f"coalesce({k},0) {k}" for k in cols)
    f = OUT / f"f18_{sp}.parquet"
    c.execute(f"""COPY (SELECT n.address, CASE WHEN fs<={t} THEN ({t}-fs)/86400.0 END age_days,
        f_tx.i IS NOT NULL has_tx, {sel}
        FROM f_all JOIN n USING(i) LEFT JOIN f_tx USING(i) ORDER BY address) TO '{f}' (FORMAT parquet)""")
    q = f"""SELECT s.label IS NOT NULL pos, count(*) n, count(f.address) has_any, sum(coalesce(has_tx,false)::INT) has_tx,
        count(*) FILTER (f.address IS NOT NULL AND isnan(all_account_balance)) nan,
        median(age_days) med_age, {", ".join(f"median({k}) {k}" for k in cols)}
        FROM '{G}/split/seeds.parquet' s LEFT JOIN '{f}' f USING(address) WHERE s.split='{sp}' GROUP BY 1 ORDER BY 1 DESC"""
    rr = c.execute(q); names = [x[0] for x in rr.description]
    S[sp] = {("pos" if r[0] else "unlabeled"): dict(zip(names[1:], r[1:])) for r in rr.fetchall()}
    S[sp]["nodes_with_features"] = c.execute(f"SELECT count(*) FROM '{f}'").fetchone()[0]
    log(f"{sp}: {S[sp]['nodes_with_features']:,} node")
json.dump(S, open(ROOT / "qc/14_features_summary.json", "w"), indent=1, default=float)
