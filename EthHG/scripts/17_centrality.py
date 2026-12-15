"""Nhóm centrality thay cho 8 centrality trên đồ thị con 2 bước của mã cũ (quyết định 15/12/2026).

Tính MỘT LẦN trên toàn đồ thị tại mỗi t*, chỉ dùng cạnh sạch có ts <= t*:
  katz         x = 1 + alpha * A^T x (cạnh vào, beta = 1, không chuẩn hoá, nên so được giữa các mốc)
  eigenvector  vector riêng trội của A^T (như networkx), chuẩn L2
  clustering   hệ số cụm của networkx trên đồ thị vô hướng đơn
  in/out/any_neighbors  số láng giềng khác nhau; chia (N-1) là ra in/out/degree centrality, N ở summary.
Bỏ betweenness và closeness. Đồ thị đơn có hướng, KHÔNG trọng số (bản cũ lấy ETH làm trọng số cho
eigenvector; ở đây phần lớn cạnh là token, không có ETH), bỏ self-loop.
Thuật toán không hội tụ thì DỪNG, không ghi 0 như bản cũ.

alpha = 0,5 / lambda_max(train) dùng chung cho mọi mốc, nên không lấy thông tin tương lai và cùng
thang đo. Mốc nào có alpha * lambda_max >= 0,95 thì dừng để xem lại.

Ra: graph/v1/main/features/cent_<tập>.parquet, qc/17_centrality_summary.json. `--test` so với networkx.
"""
import ctypes as C
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"; OUT = G / "features"; W = ROOT / "graph/v1/g0"
SO = W / "centrality.so"
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC", str(ROOT / "scripts/17_centrality.c"), "-o", str(SO), "-lm"], check=True)
L = C.CDLL(str(SO))
P = lambda a: a.ctypes.data_as(C.c_void_p)
t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:7.1f}s] {m}", flush=True)

def csr(r, c, n):
    """CSR từ cặp (r, c) duy nhất."""
    k = r.astype(np.int64) * n + c; k.sort()
    return np.concatenate([[0], np.cumsum(np.bincount(k // n, minlength=n))]).astype(np.int64), (k % n).astype(np.int32)

def compute(s, d, n, alpha=None):
    ip, ix = csr(d, s, n)
    eig, lam = np.empty(n), C.c_double()
    it_e = L.eigvec(C.c_int64(n), P(ip), P(ix), P(eig), C.byref(lam), 20000, C.c_double(1e-11))
    if it_e < 0: raise RuntimeError(f"eigenvector không hội tụ, lambda ~ {lam.value}")
    a = alpha or 0.5 / lam.value
    if a * lam.value >= 0.95: raise RuntimeError(f"alpha*lambda = {a*lam.value:.3f} quá gần 1")
    kz = np.empty(n)
    it_k = L.katz(C.c_int64(n), P(ip), P(ix), P(kz), C.c_double(a), 5000, C.c_double(1e-10))
    if it_k < 0: raise RuntimeError("katz không hội tụ")
    u = np.unique(np.minimum(s, d).astype(np.int64) * n + np.maximum(s, d)); lo, hi = u // n, u % n
    up, ux = csr(np.concatenate([lo, hi]), np.concatenate([hi, lo]), n)
    deg = np.diff(up); tri = np.empty(n, np.int64)
    L.triangles(C.c_int64(n), P(up), P(ux), P(tri))
    cl = np.where(deg > 1, 2.0 * tri / np.maximum(deg * (deg - 1), 1), 0.0)
    return dict(katz=kz, eigenvector=eig, clustering=cl, in_neighbors=np.bincount(d, minlength=n),
                out_neighbors=np.bincount(s, minlength=n), any_neighbors=deg), \
        dict(nodes=n, edges=len(s), lambda_max=lam.value, alpha=a, iter_eig=it_e, iter_katz=it_k, triangles=int(tri.sum() // 3))

def test():
    import networkx as nx
    for seed in range(5):
        g = nx.gnp_random_graph(400, 0.02, seed=seed, directed=True)
        g.add_edges_from((0, i) for i in range(1, 200)); g.add_edges_from((i, 1) for i in range(2, 300))
        e = np.array(g.edges()); f, i = compute(e[:, 0], e[:, 1], 400)
        ref = dict(katz=nx.katz_centrality(g, alpha=i["alpha"], normalized=False, tol=1e-12, max_iter=9999),
                   eigenvector=nx.eigenvector_centrality(g, tol=1e-12, max_iter=99999), clustering=nx.clustering(nx.Graph(g)))
        for k, r in ref.items():
            print(seed, k, "lệch lớn nhất", np.abs(f[k] - np.array([r[v] for v in range(400)])).max())
        assert i["triangles"] == sum(nx.triangles(nx.Graph(g)).values()) // 3

def main():
    import duckdb
    c = duckdb.connect(str(W / "ends.duckdb"), read_only=True)
    c.execute(f"SET memory_limit='12GB'; SET threads=8; SET temp_directory='{W}/tmp17'; SET preserve_insertion_order=false")
    T = {k: v["unix"] for k, v in json.load(open(ROOT / "qc/12_split_summary.json"))["t_star"].items()}
    N = c.execute("SELECT count(*) FROM n").fetchone()[0]
    S, F = {}, {}
    for sc in ("tx", "all"):
        z = c.execute(f"SELECT s, d, min(ts)::INT ts FROM e WHERE s<>d {'AND tx' if sc == 'tx' else ''} GROUP BY 1, 2").fetchnumpy()
        s, d, ts = (np.asarray(z[k]) for k in ("s", "d", "ts")); log(f"{sc}: {len(s):,} cặp")
        alpha = None
        for sp, t in T.items():
            m = ts <= t; a, b = s[m], d[m]
            keep = np.zeros(N, bool); keep[a] = True; keep[b] = True
            new = np.cumsum(keep, dtype=np.int32) - 1
            f, i = compute(new[a], new[b], int(keep.sum()), alpha)
            alpha = alpha or i["alpha"]
            S[f"{sc}_{sp}"] = i; F[sc, sp] = (np.flatnonzero(keep).astype(np.int32), f); log(f"{sc} {sp}: {i}")
        del s, d, ts, z
    import pickle
    pickle.dump((S, F), open(W / "centrality_cache.pkl", "wb"), protocol=4)
    o = duckdb.connect(); o.execute(f"ATTACH '{W}/ends.duckdb' AS x (READ_ONLY)")
    for sp in T:
        sel = []
        for sc in ("tx", "all"):
            ids, f = F[sc, sp]
            np_tab = {"i": ids, **f}
            o.execute(f"CREATE OR REPLACE TABLE t_{sc} AS SELECT * FROM np_tab")
            dflt = dict(katz=1.0)          # node không có cạnh (hoặc chỉ self-loop): katz = beta = 1
            sel += [f"coalesce(t_{sc}.{k}, {dflt.get(k, 0)}) {sc}_{k}" for k in f]
        p = OUT / f"cent_{sp}.parquet"
        o.execute(f"""COPY (SELECT n.address, {', '.join(sel)} FROM '{OUT}/f18_{sp}.parquet' b JOIN x.n n USING(address)
            LEFT JOIN t_all USING(i) LEFT JOIN t_tx USING(i) ORDER BY n.address) TO '{p}' (FORMAT parquet)""")
        q = [r[0] for r in o.execute(f"DESCRIBE SELECT * FROM '{p}'").fetchall()[1:]]
        rows = o.execute(f"""SELECT s.label IS NOT NULL, count(*), count(f.address), {', '.join(f'median({k})' for k in q)}
            FROM '{G}/split/seeds.parquet' s LEFT JOIN '{p}' f USING(address) WHERE s.split='{sp}' GROUP BY 1""").fetchall()
        S[f"median_{sp}"] = {("pos" if r[0] else "unlabeled"): dict(zip(["n", "has_edge"] + q, r[1:])) for r in rows}
        # phải trùng tập node với 18 đặc trưng
        S[f"median_{sp}"]["nodes_mismatch_f18"] = o.execute(f"SELECT count(*) FROM '{p}' a FULL JOIN '{OUT}/f18_{sp}.parquet' b USING(address) WHERE a.address IS NULL OR b.address IS NULL").fetchone()[0]
        log(f"đã ghi {p.name}")
    json.dump(S, open(ROOT / "qc/17_centrality_summary.json", "w"), indent=1, default=float); log("XONG")

if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
