"""Hiệu chỉnh lấy mẫu cho số đo dị nhãn mức đồ thị (cổng G0).

Seed phish được lấy TOÀN BỘ, seed unlabeled chỉ là tỉ lệ f của cohort. Trên đồ thị con seed–seed,
cạnh phish–phish giữ đủ, phish–unlabeled giữ f, unlabeled–unlabeled giữ f^2. H_adj tính thẳng trên đó
nghiêng về đồng nhãn. Ở đây chia lại cho xác suất giữ (Horvitz–Thompson): E10/f, E00/f^2.
f = số seed unlabeled / số EOA không phải phish của cohort (dùng chung cho mọi bản, vì 05b lấy mẫu đều)."""
import json, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
M = {r["first_month"][:7]: (int(r["eoa"]), int(r["pos"])) for r in json.load(open(ROOT / "qc/05q_label_maturity_ethhg_main.json"))}
tot = sum(e - p for e, p in M.values())
f = 253100 / tot
def meas(e11, e10, e00):
    E = e11 + e10 + e00; D1, D0 = 2*e11 + e10, 2*e00 + e10
    h = (e11 + e00) / E; s = (D1/(2*E))**2 + (D0/(2*E))**2
    return dict(H_edge=1-h, H_adj=(1-h)/(1-s), share_phish_endpoints_phish_neighbor=2*e11/D1, lift_deg=(2*e11/D1)/(D1/(2*E)))
out = {"cohort_unlabeled": tot, "f": f}
for name in ("EthHG_train", "EthHG_full"):
    z = np.load(ROOT / f"graph/v1/g0/{name}/graph.npz"); s, d, y = z["src"].astype(np.int64), z["dst"].astype(np.int64), z["y"]; N = len(y)
    m = (y[s] >= 0) & (y[d] >= 0) & (s != d); k = np.unique(np.minimum(s[m], d[m])*N + np.maximum(s[m], d[m])); a, b = y[k//N], y[k % N]
    e = [int(((a == 1) & (b == 1)).sum()), int((a != b).sum()), int(((a == 0) & (b == 0)).sum())]
    # mọi láng giềng của phish: phần nào là phish (không phụ thuộc f)
    m = (s != d) & ((y[s] == 1) | (y[d] == 1)); k = np.unique(np.minimum(s[m], d[m])*N + np.maximum(s[m], d[m])); a, b = y[k//N], y[k % N]
    out[name] = dict(E_pp=e[0], E_pu=e[1], E_uu=e[2], raw=meas(*e), corrected=meas(e[0], e[1]/f, e[2]/f**2),
                     phish_all_neighbors=dict(pairs=len(k), phish_phish=int(((a == 1) & (b == 1)).sum())))
json.dump(out, open(ROOT / "qc/16_g0_sampling_correction.json", "w"), indent=1); print(json.dumps(out, indent=1))
