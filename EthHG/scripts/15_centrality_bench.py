"""Đo thử chi phí 8 đặc trưng centrality (đồ thị con BFS 2 bước như select_add_features.py).
Chỉ đo trên mẫu seed tập train, cạnh sạch ts <= t*_train. Không ghi đặc trưng."""
import json, pathlib, sys, time
import numpy as np, scipy.sparse as sp
ROOT = pathlib.Path(__file__).resolve().parents[1]
z = np.load(ROOT / "graph/v1/g0/EthHG_train/graph.npz")
s, d, y = z["src"], z["dst"], z["y"]; N = len(y)
A = sp.csr_matrix((np.ones(len(s), np.float32), (s, d)), shape=(N, N)); A.sum_duplicates()
B = (A + A.T).tocsr(); B.setdiag(0); B.eliminate_zeros()
nd = np.diff(B.indptr); rng = np.random.default_rng(0)
def ball(v):
    n1 = B.indices[B.indptr[v]:B.indptr[v+1]]
    m = np.zeros(N, bool); m[v] = True; m[n1] = True
    for u in n1: m[B.indices[B.indptr[u]:B.indptr[u+1]]] = True
    return np.flatnonzero(m)
out = {}; small = []
for name, lab in (("pos", 1), ("unlabeled", 0)):
    ids = rng.choice(np.flatnonzero(y == lab), 300, replace=False); sz = []
    for v in ids:
        if nd[v] > 5000: sz.append(N); continue
        b = ball(v); sz.append(len(b))
        if len(b) <= 20000: small.append((v, b))
    sz = np.array(sz)
    out[name] = dict(quantiles_10_25_50_75_90=np.quantile(sz, [.1,.25,.5,.75,.9]).astype(int).tolist(),
                     pct_over_10k=float((sz > 1e4).mean()*100), pct_over_100k=float((sz > 1e5).mean()*100))
print(json.dumps(out, indent=1))
import networkx as nx
src = (ROOT.parents[1] / "Dynamic_Feature/Dataset/select_add_features.py").read_text()
import ast; from collections import defaultdict
ns = {"nx": nx, "np": np, "defaultdict": defaultdict}
for f in ast.parse(src).body:
    if isinstance(f, ast.FunctionDef) and f.name == "extract_centrality_features":
        for a in f.args.args: a.annotation = None
        exec(compile(ast.Module([f], []), "ref", "exec"), ns)
small.sort(key=lambda x: len(x[1])); T = []
for k in np.linspace(0, len(small)-1, 12).astype(int):
    v, b = small[k]; S = A[b][:, b].tocoo()
    G = nx.DiGraph(); G.add_nodes_from(range(len(b))); G.add_edges_from(zip(S.row.tolist(), S.col.tolist()))
    t = time.time(); r = ns["extract_centrality_features"](G, int(np.searchsorted(b, v)))
    T.append(dict(nodes=len(b), edges=S.nnz, sec=round(time.time()-t, 2), katz=r["katz_centrality"], eig=r["eigenvector_centrality"], bet=r["betweenness_centrality"], clo=r["closeness_centrality"])); print(T[-1], flush=True)
# một ca quanh trung vị của seed phish (~290k node): thời gian dựng đồ thị + tính
for v in rng.permutation(np.flatnonzero(y == 1)):
    if nd[v] > 5000: continue
    b = ball(v)
    if 2.5e5 < len(b) < 3.3e5: break
t = time.time(); S = A[b][:, b].tocoo(); G = nx.DiGraph(); G.add_nodes_from(range(len(b))); G.add_edges_from(zip(S.row.tolist(), S.col.tolist()))
t1 = time.time(); r = ns["extract_centrality_features"](G, int(np.searchsorted(b, v)))
out["median_case"] = dict(nodes=len(b), edges=S.nnz, build_sec=round(t1-t, 1), sec=round(time.time()-t1, 1), values=r); print(out["median_case"], flush=True)
out["timing"] = T
json.dump(out, open(ROOT / "qc/15_centrality_bench.json", "w"), indent=1)
