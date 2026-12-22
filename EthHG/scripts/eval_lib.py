#!/usr/bin/env python3
"""Thư viện số đo dùng chung cho Nhóm 3 (Bài 1). Các script 22+ import file này; chạy trực tiếp để tự kiểm.

Quy ước: điểm càng cao càng nghi ngờ. P, Q là mảng điểm của phish và của nền (không nhãn).
Mọi định nghĩa lấy từ ĐX v2 §6.4 và giữ nguyên cách tính của scripts/21_cross_source.py để số liệu so được:
  - AUROC + khoảng tin cậy 95% theo phương sai thành phần (kiểu DeLong), như hàm measure() của 21.
  - AUPRC quy về tỉ lệ 1:100 bằng trọng số mẫu, như 21.
  - Recall ở FPR 1% và 0,1%: ngưỡng là phân vị 99% / 99,9% của điểm nền.
  - AUROC khớp bậc: chỉ so phish với nền cùng nhóm floor(log2(bậc+1)), nhóm nền < 20 ví thì bỏ, như 21.
  - Precision quy về tỉ lệ thật pi = 1/13.800 (ĐX v2 §6.1, §6.4): TPR*pi / (TPR*pi + FPR*(1-pi)).
  - precision@100 ở tỉ lệ 1:100 (kỳ vọng, theo trọng số như AUPRC).
Bootstrap theo băng: hàm group_bootstrap() nhận nhãn nhóm của từng phish. Định nghĩa băng còn chờ quyết định
(xem RUNBOOK_bai1.md), nên script gọi phải tự truyền nhóm và ghi rõ đã dùng nhóm nào.
"""
import numpy as np

PI_REAL = 1 / 13800
RATIO = 100


def place(a, b):
    """Tỉ lệ phần tử của b nhỏ hơn mỗi phần tử của a (hòa tính 1/2)."""
    s = np.sort(b)
    return (np.searchsorted(s, a, "left") + np.searchsorted(s, a, "right")) / (2 * len(s))


def auroc(P, Q):
    return float(place(P, Q).mean())


def auroc_ci(P, Q):
    vp, vq = place(P, Q), 1 - place(Q, P)
    se = (vp.var(ddof=1) / len(P) + vq.var(ddof=1) / len(Q)) ** 0.5
    m = vp.mean()
    return [float(max(0, m - 1.96 * se)), float(min(1, m + 1.96 * se))]


def auprc_ratio(P, Q, ratio=RATIO):
    from sklearn.metrics import average_precision_score
    w = np.r_[np.full(len(P), len(Q) / ratio / len(P)), np.ones(len(Q))]
    return float(average_precision_score(np.r_[np.ones(len(P)), np.zeros(len(Q))], np.r_[P, Q], sample_weight=w))


def recall_at_fpr(P, Q, fpr):
    return float((P > np.quantile(Q, 1 - fpr)).mean())


def precision_real(tpr, fpr, pi=PI_REAL):
    d = tpr * pi + fpr * (1 - pi)
    return float(tpr * pi / d) if d > 0 else None


def precision_at_k(P, Q, k=100, ratio=RATIO):
    """Precision kỳ vọng trong top-k khi phish được hạ trọng số về tỉ lệ 1:ratio."""
    wp = len(Q) / ratio / len(P)
    s = np.r_[P, Q]
    w = np.r_[np.full(len(P), wp), np.ones(len(Q))]
    y = np.r_[np.ones(len(P)), np.zeros(len(Q))]
    o = np.argsort(-s, kind="stable")
    cw = np.cumsum(w[o])
    j = int(np.searchsorted(cw, k))          # số phần tử (có trọng số) đầu tiên đủ k
    j = min(j + 1, len(o))
    return float((w[o][:j] * y[o][:j]).sum() / w[o][:j].sum())


def auroc_matched_degree(P, Q, degP, degQ, min_bg=20):
    bp, bq = np.floor(np.log2(degP + 1)).astype(int), np.floor(np.log2(degQ + 1)).astype(int)
    v = [place(P[bp == j], Q[bq == j]) for j in np.unique(bp) if (bq == j).sum() >= min_bg]
    return float(np.concatenate(v).mean()) if v else None


def measure(P, Q, degP=None, degQ=None):
    P, Q = np.asarray(P, float), np.asarray(Q, float)
    r = {"n_pos": int(len(P)), "n_nen": int(len(Q)), "auroc": auroc(P, Q), "auroc_ci": auroc_ci(P, Q),
         "auprc_1_100": auprc_ratio(P, Q)}
    for name, f in (("fpr1", 0.01), ("fpr01", 0.001)):
        t = recall_at_fpr(P, Q, f)
        r[f"recall_{name}"] = t
        r[f"precision_thuc_{name}"] = precision_real(t, f)
    r["precision_at_100"] = precision_at_k(P, Q)
    if degP is not None:
        r["auroc_khop_bac"] = auroc_matched_degree(P, Q, np.asarray(degP), np.asarray(degQ))
    r["chua_ket_luan"] = len(P) < 50          # ĐX v2 §6.4: nhóm dưới 50 phish ghi "chưa kết luận"
    return r


def group_bootstrap(P, Q, groups, stat=auroc, n=1000, seed=0):
    """Khoảng tin cậy 95% khi lấy mẫu lại phish theo nhóm (băng), nền lấy mẫu lại từng ví.
    groups: nhãn nhóm của từng phần tử P (phish không thuộc nhóm nào thì truyền nhãn riêng cho từng ví)."""
    rng = np.random.default_rng(seed)
    P, Q, groups = np.asarray(P, float), np.asarray(Q, float), np.asarray(groups)
    ug, inv = np.unique(groups, return_inverse=True)
    idx = [np.flatnonzero(inv == g) for g in range(len(ug))]
    out = np.empty(n)
    for b in range(n):
        pick = rng.integers(0, len(ug), len(ug))
        pb = P[np.concatenate([idx[g] for g in pick])]
        qb = Q[rng.integers(0, len(Q), len(Q))]
        out[b] = stat(pb, qb)
    return [float(np.quantile(out, 0.025)), float(np.quantile(out, 0.975))], int(len(ug))


def _selftest():
    rng = np.random.default_rng(1)
    P, Q = rng.normal(1, 1, 300), rng.normal(0, 1, 30000)
    r = measure(P, Q, rng.integers(1, 100, 300), rng.integers(1, 100, 30000))
    assert 0.74 < r["auroc"] < 0.80, r            # lý thuyết Phi(1/sqrt2) = 0.760
    assert r["auroc_ci"][0] < r["auroc"] < r["auroc_ci"][1]
    assert abs(auroc(Q[:300], Q[300:]) - 0.5) < 0.05
    ci, ng = group_bootstrap(P, Q, np.arange(300), n=200)
    assert ci[0] < r["auroc"] < ci[1] and ng == 300
    # precision quy đổi: TPR 0,617 ở FPR 1% -> khoảng 0,4% ở 1:13.800 (ĐX v2 §6.4)
    assert abs(precision_real(0.617, 0.01) - 0.0045) < 0.0005
    print("eval_lib selftest OK", {k: r[k] for k in ("auroc", "auprc_1_100", "recall_fpr1", "precision_at_100")})


if __name__ == "__main__":
    _selftest()
