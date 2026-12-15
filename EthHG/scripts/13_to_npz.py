"""Đổi đồ thị EthHG sang graph.npz/types.npz cho ../compute_stats.py (cổng G0).

Cạnh được khử trùng theo (src, dst, etype), giữ ts nhỏ nhất. compute_stats.py đo trên đồ thị đơn
nên số đo dị nhãn không đổi; riêng bậc và số cạnh trong stats là số CẶP, không phải số giao dịch.

Các bản (thư mục graph/v1/g0/<tên>/):
  EthHG_train      cạnh ts <= t*_train, nhãn = seed tập train. Bản DUY NHẤT được dùng để chọn kiến trúc.
  EthHG_full       cả cửa sổ, nhãn = mọi seed. Chỉ để mô tả.
  EthHG_homo       như full nhưng bỏ kiểu, để so với MulDiGraph/B4E.
  EthHG_allphish   như full, cộng phish ngoài seed. Các node này vào đồ thị VÌ kề seed nên dự kiến
                   làm lift tăng giả; kết quả 15/12: không tăng (g0_report.md Mục 5). Chỉ để xem độ nhạy.
  EthHG_junk       như full, cộng cạnh rác (ablation).
Nhãn: 1 = phish, 0 = seed chưa gán nhãn (PU, không phải âm tính thật), -1 = node khác.
"""
import json
import pathlib
import sys
import time

import duckdb
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"
OUT = ROOT / "graph/v1/g0"
OUT.mkdir(parents=True, exist_ok=True)
DEDUP = OUT / "edges_dedup.parquet"
c = duckdb.connect()
c.execute(f"SET memory_limit='36GB'; SET temp_directory='{OUT}/tmp'; SET preserve_insertion_order=false; SET TimeZone='UTC'")
t0 = time.time()
log = lambda m: print(f"[{time.time()-t0:7.1f}s] {m}", flush=True)

c.execute(f"CREATE TABLE n AS SELECT (row_number() OVER (ORDER BY address)-1)::INT i, address, ntype FROM '{G}/nodes/*.parquet'")
N = c.execute("SELECT count(*) FROM n").fetchone()[0]
if not DEDUP.exists():
    for part, junk in (("edges_clean", False), ("edges_junk", True)):
        c.execute(f"""CREATE TABLE {part} AS SELECT a.i s, b.i d, etype, min(ts)::BIGINT ts, count(*)::BIGINT m
            FROM '{G}/{part}/*.parquet' e JOIN n a ON a.address=e.src JOIN n b ON b.address=e.dst GROUP BY ALL""")
        got = c.execute(f"SELECT sum(m) FROM {part}").fetchone()[0]
        raw = c.execute(f"SELECT count(*) FROM '{G}/{part}/*.parquet'").fetchone()[0]
        assert got == raw, f"{part}: {got} != {raw} — có cạnh không khớp node"
        log(f"{part}: {raw:,} cạnh thô")
    c.execute(f"COPY (SELECT *, false junk FROM edges_clean UNION ALL SELECT *, true FROM edges_junk) TO '{DEDUP}' (FORMAT parquet)")
log("đã khử trùng")

split = json.load(open(ROOT / "qc/12_split_summary.json"))
T_TRAIN = split["t_star"]["train"]["unix"]
ntn = [r[0] for r in c.execute("SELECT ntype FROM n GROUP BY 1 ORDER BY count(*) DESC").fetchall()]
etn = [r[0] for r in c.execute(f"SELECT etype FROM '{DEDUP}' GROUP BY 1 ORDER BY count(*) DESC").fetchall()]
nt = np.empty(N, np.int8)
d = c.execute("SELECT i, ntype FROM n").fetchnumpy()
lut = {x: k for k, x in enumerate(ntn)}
nt[d["i"]] = np.fromiter((lut[x] for x in d["ntype"]), np.int8, N)

seeds = c.execute(f"SELECT n.i, s.label, s.split FROM '{G}/split/seeds.parquet' s JOIN n USING(address)").fetchnumpy()
lab1 = np.nan_to_num(np.ma.filled(seeds["label"].astype(float), np.nan), nan=0).astype(np.int8)
sp = seeds["split"].astype(str)
y_seed = np.full(N, -1, np.int8); y_seed[seeds["i"]] = lab1
y_train = np.full(N, -1, np.int8); m = sp == "train"; y_train[seeds["i"][m]] = lab1[m]
y_all = y_seed.copy()
y_all[c.execute(f"SELECT DISTINCT n.i FROM '{G}/labels/*.parquet' l JOIN n USING(address) WHERE label=1").fetchnumpy()["i"]] = 1

def emit(name, where, y, typed=True):
    e = c.execute(f"SELECT s,d,list_position({etn!r},etype)::TINYINT-1 AS t,ts FROM (SELECT s,d,etype,min(ts) ts FROM '{DEDUP}' WHERE {where} GROUP BY ALL) ORDER BY ts").fetchnumpy()
    s, t = e["s"].astype(np.int32), e["d"].astype(np.int32)
    keep = np.zeros(N, bool); keep[s] = True; keep[t] = True        # bỏ node chưa có cạnh trong phạm vi
    new = np.cumsum(keep, dtype=np.int32) - 1
    p = OUT / name; p.mkdir(exist_ok=True)
    np.savez(p / "graph.npz", src=new[s], dst=new[t], edge_time=e["ts"].astype(np.int64), y=y[keep])
    if typed:
        np.savez(p / "types.npz", node_type=nt[keep], edge_type=e["t"].astype(np.int8),
                 node_type_names=np.array(ntn), edge_type_names=np.array(etn))
    yy = y[keep]
    info = dict(nodes=int(keep.sum()), edges=len(s), pos=int((yy == 1).sum()), unlabeled=int((yy == 0).sum()),
                pos_dropped_no_edge=int(((y == 1) & ~keep).sum()))
    log(f"{name}: {info}")
    return info

R = {"t_star_train": T_TRAIN, "etypes": etn, "ntypes": ntn}
R["EthHG_train"] = emit("EthHG_train", f"NOT junk AND ts<={T_TRAIN}", y_train)
R["EthHG_full"] = emit("EthHG_full", "NOT junk", y_seed)
R["EthHG_homo"] = emit("EthHG_homo", "NOT junk", y_seed, typed=False)
R["EthHG_allphish"] = emit("EthHG_allphish", "NOT junk", y_all)
R["EthHG_junk"] = emit("EthHG_junk", "true", y_seed)
json.dump(R, open(ROOT / "qc/13_g0_inputs.json", "w"), indent=1, ensure_ascii=False)
