"""Lift phish–phish của từng metapath đến từ bao nhiêu node trung gian? (bản EthHG_train)

CI bootstrap của compute_stats.py coi các node độc lập. Nếu vài node trung gian tạo ra phần lớn cặp
phish–phish thì cỡ mẫu hiệu dụng nhỏ hơn nhiều và CI quá hẹp. Đếm số đường u->m->w với u, w đều là
phish (kể cả hai chiều), rồi lấy tỉ trọng của các m lớn nhất. lift_labeled phải khớp cột lift_node
(cận labeled) của compute_stats.py; lift_labeled_drop_top5 tính lại sau khi bỏ 5 m có nhiều cặp nhất."""
import json, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; W = ROOT / "graph/v1/g0/EthHG_train"
g, t = np.load(W / "graph.npz"), np.load(W / "types.npz")
s, d, y = g["src"], g["dst"], g["y"]; nt, et = t["node_type"], t["edge_type"]; N = len(y)
NT, ET = list(t["node_type_names"]), list(t["edge_type_names"])
# (hướng, etype, kiểu trung gian, hướng, etype): "out" = phish gửi tới m, "in" = m gửi tới phish
MP = [("in", "eth_transfer", "eoa"), ("out", "eth_transfer", "eoa"), ("in", "internal", "contract_other"), ("out", "call_other", "contract_other"),
      ("out", "call_nft_ops", "nft"), ("out", "call_approve_permit", "nft"), ("in", "eth_transfer", "exchange"), ("out", "call_other", "bridge"),
      ("in", "internal", "bridge"), ("in", "internal", "mixer"), ("out", "call_swap", "dex"), ("out", "call_transfer", "erc20"), ("out", "call_approve_permit", "erc20")]
R = []
for way, e, mid in MP:
    a, m = (s, d) if way == "out" else (d, s)
    k = (et == ET.index(e)) & (nt[m] == NT.index(mid)) & (y[a] == 1)
    c = np.bincount(m[k], minlength=N).astype(float); p = c * (c - 1)      # cặp phish cùng chạm m theo một kiểu
    o = np.sort(p)[::-1]; T = o.sum()
    L = (et == ET.index(e)) & (nt[m] == NT.index(mid)) & (y[a] >= 0) & (nt[a] == NT.index("eoa"))
    aa, mm = a[L], m[L]; big = np.argsort(p)[::-1][:5]
    def lift(drop):
        z = ~np.isin(mm, drop); u, w = aa[z], mm[z]; ps = (y[u] == 1).astype(float)
        al, po = np.bincount(w, minlength=N), np.bincount(w, weights=ps, minlength=N)
        tot = np.bincount(u, weights=al[w] - 1, minlength=N); pos = np.bincount(u, weights=po[w] - ps, minlength=N)
        k2 = tot > 0; ph = k2 & (y == 1); r = pos[ph] / tot[ph]
        if not len(r): return None, 0
        return float(r.mean() / (ph.sum() / k2.sum())), int(ph.sum())
    l0, n0 = lift([]); l5, n5 = lift(big)
    R.append(dict(lift_labeled=l0, n_phish=n0, lift_labeled_drop_top5=l5, n_phish_drop_top5=n5, metapath=f"phish {'→' if way=='out' else '←'} {mid} ({e})", mids_with_2plus=int((c >= 2).sum()), phish_touching=int(len(np.unique(a[k]))),
                  top1=o[0]/T if T else None, top5=o[:5].sum()/T if T else None, mids_effective=float(T**2/(o**2).sum()) if T else None))
    print(R[-1])
json.dump(R, open(ROOT / "qc/18_g0_concentration.json", "w"), indent=1, ensure_ascii=False)
