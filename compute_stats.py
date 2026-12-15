#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compute_stats.py — Thống kê đồ thị giao dịch (đồng nhãn & dị nhãn) theo phong cách
Table 1/2 của H2GB (Lin et al., KDD'25) và Table 3/4, Figure 1/2 của Kanezashi et al.
("Ethereum Fraud Detection with Heterogeneous Graph Neural Networks").

CẤU TRÚC ĐẦU VÀO (--root)
  <root>/B4E/graph.npz
  <root>/BitcoinL/graph.npz
  <root>/MulDiGraph/graph.npz          (addresses.txt.gz không cần)
  <root>/EthereumExt/types.npz         -> dùng chung graph của MulDiGraph
                                          (mặc định --ext EthereumExt=MulDiGraph)

  graph.npz : src, dst, edge_time, y, node_time, [edge_features], [node_features]
              (features chỉ đọc shape từ header, không nạp vào RAM)
  types.npz : node_type, [edge_type], [node_type_names], [edge_type_names]
              Nếu thiếu edge_type, kiểu cạnh được suy ra như Kanezashi:
              edge_type = (kiểu nguồn, kiểu đích).

ĐẦU RA (--out)
  table1_overview.{csv,md,tex}     Bảng tổng quan kiểu Table 1 của H2GB
  table2_heterophily.{csv,md,tex}  H_edge, H_node, H_adj, MLH, H² kiểu Table 2 của H2GB
  dataset_map.png                  Entropy kiểu node × H² (kiểu Figure 1 của H2GB)
  stats_all.json, NOTES.md         Toàn bộ số liệu + quy ước tính
  <dataset>/                       Bảng & hình chi tiết từng bộ:
      node_types.csv               (Table 3 Kanezashi, thêm cột liên quan fraud)
      edge_type_matrix.csv         (Table 4 Kanezashi)   + edge_type_heatmap.png
      edge_type_mapping.csv        edge_type id -> (src_type, dst_type), độ thuần
      metapath_heterophily.csv     H_edge/H_adj từng metapath độ dài 2 + metapath_hadj.png
      top_degree_nodes.csv         hub theo bậc            + top_degree.png (Fig 1/2 Kanezashi)
      degree_ccdf.png              CCDF bậc theo kiểu node
      schema.png                   sơ đồ mức kiểu (Figure 6 H2GB)
      node_types_bar.png
      temporal_edge_splits.csv     chẩn đoán rò rỉ: split theo thời gian CẠNH (kiểu Kanezashi),
                                   % node test đã thấy ở train
      inductive_splits.csv         split INDUCTIVE theo thời điểm xuất hiện đầu tiên của node
                                   (Mục 6.2 đề xuất, mặc định 70/10/20), cờ usable
      split_inductive.npz          (với --save-splits) mảng split của từng node để huấn luyện
      edges_per_period.csv         + edges_over_time.png
      step0_measures.csv           BƯỚC 0: H_adj, h_class (Lim), LI (Platonov), lift₊ cho toàn đồ
                                   thị và từng metapath × cận PU, kèm CI bootstrap và p hoán vị
      step0_forest.png             lift₊ và LI theo metapath với CI 95%

  table3_step0.{csv,md,tex}        Bảng Bước 0 (mức toàn đồ thị) cho mọi dataset × cận PU
  g0_summary.md                    Tóm tắt tín hiệu cho cổng G0 / giả thuyết H1
  type_names_template.json         Mẫu file tên kiểu khi dữ liệu chưa có tên (dùng với --type-names)

PHỤ THUỘC: numpy (bắt buộc); matplotlib (hình) và scipy (metapath chế độ exact) là tùy chọn.

VÍ DỤ
  python compute_stats.py --root data --out stats_out
  python compute_stats.py --root data --datasets MulDiGraph EthereumExt --task-types account
  python compute_stats.py --root data --metapath-mode paths --no-fig     # bộ rất lớn
  python compute_stats.py --root data --datasets BitcoinL --pu-bounds labeled --n-perm 20
  python compute_stats.py --root data --datasets EthereumS --time-unit EthereumS=raw
  python compute_stats.py --root data --hub-cap 100000 --save-splits
"""
import argparse
import csv
import json
import math
import os
import sys
import time
import zipfile

import numpy as np

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm
    HAS_MPL = True
except Exception:  # pragma: no cover
    HAS_MPL = False

try:
    import scipy.sparse as sp
    HAS_SCIPY = True
except Exception:  # pragma: no cover
    HAS_SCIPY = False

T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


# ----------------------------------------------------------------------------- I/O

def npz_shapes(path):
    """Đọc shape/dtype của từng mảng trong .npz từ header, không nạp dữ liệu."""
    out = {}
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if not name.endswith(".npy"):
                continue
            with zf.open(name) as f:
                ver = np.lib.format.read_magic(f)
                if ver == (1, 0):
                    shape, _, dtype = np.lib.format.read_array_header_1_0(f)
                elif ver == (2, 0):
                    shape, _, dtype = np.lib.format.read_array_header_2_0(f)
                else:
                    shape, _, dtype = np.lib.format._read_array_header(f, ver)
            out[name[:-4]] = (tuple(shape), str(dtype))
    return out


def load_npz(path, keys, allow_pickle=False):
    out = {}
    with np.load(path, allow_pickle=allow_pickle) as z:
        for k in keys:
            if k in z.files:
                out[k] = z[k]
    return out


def feat_dim(shape_dtype):
    if shape_dtype is None:
        return 0
    shape = shape_dtype[0]
    if len(shape) <= 1:
        return 1 if len(shape) == 1 else 0
    return int(np.prod(shape[1:]))


class Graph:
    """Container đơn giản cho một dataset."""


def _remap_types(raw, names):
    """Đưa id kiểu về 0..T-1, giữ tên theo id gốc."""
    vals = np.unique(raw)
    if len(vals) and vals[0] == 0 and vals[-1] == len(vals) - 1:
        mapped = raw
    else:
        mapped = np.searchsorted(vals, raw)
    out_names = []
    for v in vals:
        v = int(v)
        if names is not None and 0 <= v < len(names):
            out_names.append(str(names[v]))
        else:
            out_names.append(f"type_{v}")
    return mapped.astype(np.int64, copy=False), out_names


def load_dataset(name, root, ext_map, names_cfg):
    ddir = os.path.join(root, name)
    gpath = os.path.join(ddir, "graph.npz")
    tpath = os.path.join(ddir, "types.npz")
    base = None
    if not os.path.exists(gpath):
        base = ext_map.get(name)
        if base is None:
            raise FileNotFoundError(
                f"{name}: không có graph.npz và không có ánh xạ --ext {name}=<BASE>")
        gpath = os.path.join(root, base, "graph.npz")
        if not os.path.exists(gpath):
            raise FileNotFoundError(f"{name}: không tìm thấy graph của {base} tại {gpath}")

    g = Graph()
    g.name, g.base = name, base
    shapes = npz_shapes(gpath)
    arr = load_npz(gpath, ["src", "dst", "edge_time", "y", "node_time", "node_type", "edge_type"])
    g.src = np.asarray(arr["src"]).ravel().astype(np.int64, copy=False)
    g.dst = np.asarray(arr["dst"]).ravel().astype(np.int64, copy=False)
    g.E = len(g.src)
    g.edge_time = np.asarray(arr["edge_time"]).ravel() if "edge_time" in arr else None
    g.node_time = np.asarray(arr["node_time"]).ravel() if "node_time" in arr else None
    g.node_feat_dim = feat_dim(shapes.get("node_features"))
    g.edge_feat_dim = feat_dim(shapes.get("edge_features"))
    y_raw = arr.get("y")

    # ---- kiểu node / cạnh
    node_type = arr.get("node_type")
    edge_type = arr.get("edge_type")
    nt_names = et_names = None
    if os.path.exists(tpath):
        t = load_npz(tpath, ["node_type", "edge_type", "node_type_names", "edge_type_names"],
                     allow_pickle=True)
        node_type = t.get("node_type", node_type)
        edge_type = t.get("edge_type", edge_type)
        nt_names = t.get("node_type_names")
        et_names = t.get("edge_type_names")
    cfg = names_cfg.get(name, names_cfg) if isinstance(names_cfg, dict) else {}
    nt_names = cfg.get("node_type_names", nt_names)
    et_names = cfg.get("edge_type_names", et_names)

    # ---- số node
    cands = [int(max(g.src.max(), g.dst.max())) + 1 if g.E else 0]
    if g.node_time is not None:
        cands.append(len(g.node_time))
    if node_type is not None:
        cands.append(len(np.ravel(node_type)))
    if "node_features" in shapes:
        cands.append(shapes["node_features"][0][0])
    if y_raw is not None and len(np.ravel(y_raw) if np.ndim(y_raw) == 1 else y_raw) != g.E:
        cands.append(len(y_raw))
    g.N = int(max(cands))

    if node_type is not None:
        nt = np.asarray(node_type).ravel().astype(np.int64)
        if len(nt) < g.N:
            log(f"  ! {name}: node_type dài {len(nt)} < N={g.N}; phần thiếu gán kiểu mặc định")
            nt = np.concatenate([nt, np.full(g.N - len(nt), nt.max() + 1, np.int64)])
        g.node_type, g.nt_names = _remap_types(nt, nt_names)
    else:
        g.node_type, g.nt_names = np.zeros(g.N, np.int64), ["node"]
    g.T = len(g.nt_names)

    g.edge_type_given = edge_type is not None
    if edge_type is not None:
        et = np.asarray(edge_type).ravel().astype(np.int64)
        if len(et) != g.E:
            raise ValueError(f"{name}: edge_type dài {len(et)} != số cạnh {g.E}")
        g.edge_type, g.et_names = _remap_types(et, et_names)
    else:
        g.edge_type, g.et_names = None, None

    # ---- nhãn
    g.y, g.lab, g.classes, g.label_level = normalize_labels(y_raw, g.N, g.E)
    g.C = len(g.classes)
    return g


def normalize_labels(y_raw, N, E, unlabeled=(-1,)):
    if y_raw is None:
        return np.full(N, -1, np.int64), np.zeros(N, bool), np.array([]), "none"
    y = np.asarray(y_raw)
    if y.ndim == 2:
        if y.shape[1] == 1:
            y = y[:, 0]
        else:  # one-hot / multi-label -> argmax, hàng toàn 0 là chưa gán nhãn
            has = y.sum(axis=1) > 0
            y = np.where(has, y.argmax(axis=1), -1)
    y = y.ravel()
    level = "node"
    if len(y) == E and len(y) != N:
        level = "edge"
        n_target = E
    else:
        n_target = N
        if len(y) < N:
            log(f"  ! y dài {len(y)} < N={N}; node thiếu nhãn được coi là chưa gán nhãn")
    if np.issubdtype(y.dtype, np.floating):
        lab = ~np.isnan(y)
        y = np.where(lab, y, -1)
    y = y.astype(np.int64)
    lab = np.ones(len(y), bool)
    for u in unlabeled:
        lab &= y != u
    lab &= y >= 0
    if len(y) < n_target:
        y = np.concatenate([y, np.full(n_target - len(y), -1, np.int64)])
        lab = np.concatenate([lab, np.zeros(n_target - len(lab), bool)])
    classes = np.unique(y[lab])
    yy = np.full(len(y), -1, np.int64)
    yy[lab] = np.searchsorted(classes, y[lab])
    return yy, lab, classes, level


# ----------------------------------------------------------------------------- helpers

def human(n):
    n = float(n)
    for unit, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(n) >= div:
            return f"{n / div:.1f}{unit}"
    return f"{int(n)}"


def fmt_int(n):
    return f"{int(n):,}"


def fmt_f(x, nd=4):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def time_unit(t):
    """Đoán đơn vị timestamp: trả về số chia để về giây, hoặc None nếu không phải unix time."""
    med = float(np.median(t[:: max(1, len(t) // 100000)]))
    if 1e8 <= med <= 5e9:
        return 1
    if 1e11 <= med <= 5e12:
        return 1000
    if 1e14 <= med <= 5e15:
        return 1_000_000
    return None


def fmt_time(v, div):
    if div is None:
        return f"{v:g}"
    return str(np.datetime64(int(v // div), "s").astype("datetime64[D]"))


def measures_from_counts(E, same, D):
    """H_edge và H_adj (công thức trong Table 2 H2GB) từ số cạnh, số cạnh cùng lớp và
    tổng bậc theo lớp D_k (tổng D_k = 2E)."""
    if E <= 0:
        return float("nan"), float("nan")
    h_edge = 1.0 - same / E
    S = float(np.sum((np.asarray(D, float) / (2.0 * E)) ** 2))
    h_adj = float("nan") if S >= 1 else 1.0 - ((1.0 - h_edge) - S) / (1.0 - S)
    return float(h_edge), float(h_adj)


def write_table(rows, cols, base_path, caption=""):
    with open(base_path + ".csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    with open(base_path + ".md", "w", encoding="utf-8") as f:
        if caption:
            f.write(f"**{caption}**\n\n")
        f.write("| " + " | ".join(cols) + " |\n")
        f.write("|" + "|".join(["---"] * len(cols)) + "|\n")
        for r in rows:
            f.write("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n")

    def esc(s):
        s = str(s)
        for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"),
                     ("#", r"\#"), ("→", r"$\rightarrow$"), ("²", r"$^2$"), ("–", "--")):
            s = s.replace(a, b)
        return s

    with open(base_path + ".tex", "w", encoding="utf-8") as f:
        f.write("% cần \\usepackage{booktabs}\n\\begin{table*}[t]\n\\centering\n")
        if caption:
            f.write(f"\\caption{{{esc(caption)}}}\n")
        f.write("\\resizebox{\\textwidth}{!}{%\n")
        f.write("\\begin{tabular}{l" + "r" * (len(cols) - 1) + "}\n\\toprule\n")
        f.write(" & ".join(esc(c) for c in cols) + " \\\\\n\\midrule\n")
        for r in rows:
            f.write(" & ".join(esc(r.get(c, "")) for c in cols) + " \\\\\n")
        f.write("\\bottomrule\n\\end{tabular}}\n\\end{table*}\n")


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def save_fig(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


# ----------------------------------------------------------------------------- heterophily

def homogeneous_heterophily(g):
    """H_edge, H_node, H_adj trên đồ thị vô hướng đơn (bỏ đa cạnh, bỏ self-loop) cảm sinh
    bởi các node đã gán nhãn — tức là bỏ qua kiểu node/cạnh như H2GB làm với mô hình
    đồng nhãn."""
    res = dict(h_edge=float("nan"), h_node=float("nan"), h_adj=float("nan"), n_labeled_edges=0)
    if g.label_level != "node" or g.C < 2:
        return res
    m = g.lab[g.src] & g.lab[g.dst] & (g.src != g.dst)
    lo = np.minimum(g.src[m], g.dst[m])
    hi = np.maximum(g.src[m], g.dst[m])
    key = np.unique(lo * g.N + hi)
    del lo, hi, m
    if len(key) == 0:
        return res
    lo, hi = key // g.N, key % g.N
    yu, yv = g.y[lo], g.y[hi]
    diff = yu != yv
    E = len(key)
    D = np.bincount(yu, minlength=g.C) + np.bincount(yv, minlength=g.C)
    h_edge, h_adj = measures_from_counts(E, E - diff.sum(), D)
    a = np.concatenate([lo, hi])
    dd = np.concatenate([diff, diff]).astype(np.float64)
    cnt = np.bincount(a, minlength=g.N)
    cd = np.bincount(a, weights=dd, minlength=g.N)
    has = cnt > 0
    res.update(h_edge=h_edge, h_adj=h_adj, h_node=float((cd[has] / cnt[has]).mean()),
               n_labeled_edges=int(E))
    return res


def build_relations(g, add_reverse=False, mask=None):
    """Quan hệ chuẩn tắc (src_type, edge_type, dst_type) với cạnh đã khử trùng lặp.
    mask: (tùy chọn) mảng bool trên cạnh, chỉ giữ các cạnh True (dùng cho biến thể --hub-cap)."""
    nt = g.node_type
    src, dst = (g.src, g.dst) if mask is None else (g.src[mask], g.dst[mask])
    if g.T == 1 and g.edge_type is None:
        key = np.unique(src * g.N + dst)
        rels = [dict(name="edge", st=0, dt=0, s=key // g.N, d=key % g.N)]
    else:
        et = g.edge_type if g.edge_type is not None else np.zeros(g.E, np.int64)
        if mask is not None:
            et = et[mask]
        TT = g.T * g.T
        ckey = et * TT + nt[src] * g.T + nt[dst]
        order = np.argsort(ckey, kind="stable")
        ck = ckey[order]
        bounds = np.flatnonzero(np.diff(ck)) + 1
        starts = np.concatenate([[0], bounds])
        ends = np.concatenate([bounds, [len(ck)]])
        rels = []
        for a, b in zip(starts, ends):
            k = int(ck[a])
            e_id, st, dt_ = k // TT, (k % TT) // g.T, k % g.T
            idx = order[a:b]
            key = np.unique(src[idx] * g.N + dst[idx])
            if g.edge_type is not None:
                rname = g.et_names[e_id]
                if g.edge_type_given and rname.startswith("type_"):
                    rname = f"{g.nt_names[st]}-{g.nt_names[dt_]}"
            else:
                rname = f"{g.nt_names[st]}-{g.nt_names[dt_]}"
            rels.append(dict(name=rname, st=st, dt=dt_, s=key // g.N, d=key % g.N))
        del order, ck, ckey
    if add_reverse:
        rels += [dict(name="rev_" + r["name"], st=r["dt"], dt=r["st"], s=r["d"], d=r["s"])
                 for r in list(rels)]
    return rels


def metapath_paths(s1, d1, s2, d2, y, C, N):
    """Metapath độ dài 2, đếm theo SỐ ĐƯỜNG ĐI (O(E), không vật chất hoá đồ thị cảm sinh).
    Mỗi đường u->m->w đóng góp một cạnh (u, w); đường u->m->u bị loại."""
    A = np.bincount(d1, minlength=N).astype(np.float64)
    B = np.bincount(s2, minlength=N).astype(np.float64)
    total = float(A @ B)
    if total == 0:
        return 0.0, float("nan"), float("nan")
    ys1, yd2 = y[s1], y[d2]
    same, D = 0.0, np.zeros(C)
    for k in range(C):
        ak = np.bincount(d1, weights=(ys1 == k).astype(np.float64), minlength=N)
        bk = np.bincount(s2, weights=(yd2 == k).astype(np.float64), minlength=N)
        same += float(ak @ bk)
        D[k] = float(ak @ B) + float(A @ bk)
    common = np.intersect1d(s1 * N + d1, d2 * N + s2, assume_unique=True)
    if len(common):
        cu = np.bincount(y[common // N], minlength=C)
        total -= len(common)
        same -= len(common)
        D -= 2 * cu
    h_edge, h_adj = measures_from_counts(total, same, D)
    return total, h_edge, h_adj


def metapath_exact(s1, d1, s2, d2, y, C):
    """Metapath độ dài 2 đúng định nghĩa H2GB: cạnh (u, w) có mặt nếu tồn tại ít nhất một
    đường u->m->w (cặp phân biệt, u != w). Dùng nhân ma trận thưa."""
    U, ui = np.unique(s1, return_inverse=True)
    W, wi = np.unique(d2, return_inverse=True)
    M = np.unique(np.concatenate([d1, s2]))
    A1 = sp.csr_matrix((np.ones(len(s1), np.float32), (ui, np.searchsorted(M, d1))),
                       shape=(len(U), len(M)))
    A2 = sp.csr_matrix((np.ones(len(s2), np.float32), (np.searchsorted(M, s2), wi)),
                       shape=(len(M), len(W)))
    P = (A1 @ A2).tocoo()
    u, w = U[P.row], W[P.col]
    keep = u != w
    yu, yw = y[u[keep]], y[w[keep]]
    E = len(yu)
    D = np.bincount(yu, minlength=C) + np.bincount(yw, minlength=C)
    h_edge, h_adj = measures_from_counts(E, int((yu == yw).sum()), D)
    return float(E), h_edge, h_adj


def task_types(g, args):
    """Kiểu node làm đầu mút metapath (task entities)."""
    nt = g.node_type
    task = set()
    if args.task_types:
        for t in args.task_types:
            if t in g.nt_names:
                task.add(g.nt_names.index(t))
            elif t.isdigit() and int(t) < g.T:
                task.add(int(t))
        if not task:
            log(f"  ! --task-types {args.task_types} không khớp kiểu nào của {g.name}; dùng mặc định")
    if not task:
        pos_types = np.unique(nt[g.lab & (g.y == g.pos)]) if g.pos is not None else []
        task = set(int(t) for t in pos_types) or set(int(t) for t in np.unique(nt[g.lab]))
    return task


def metapath_pairs(rels, task, lab):
    """Gắn cạnh lọc theo nhãn (s1,d1: nguồn có nhãn; s2,d2: đích có nhãn) và liệt kê các cặp
    quan hệ (R1, R2) tạo metapath độ dài 2 nối hai kiểu nhiệm vụ."""
    for r in rels:
        m1 = lab[r["s"]]
        r["s1"], r["d1"] = r["s"][m1], r["d"][m1]
        m2 = lab[r["d"]]
        r["s2"], r["d2"] = r["s"][m2], r["d"][m2]
    return [(a, b) for a in rels for b in rels
            if a["dt"] == b["st"] and a["st"] in task and b["dt"] in task
            and len(a["s1"]) and len(b["s2"])]


def n_paths(a, b, N):
    A = np.bincount(a["d1"], minlength=N).astype(np.float64)
    B = np.bincount(b["s2"], minlength=N).astype(np.float64)
    return float(A @ B)


def per_middle_order(pairs, ests, args):
    """--step0-per-middle K: K metapath nhiều đường đi nhất của MỖI kiểu node trung gian, cộng
    --step0-max-metapaths lớn nhất chung. Metapath soi gương (b ngược, a ngược) cho cùng số đo vô
    hướng nên chỉ giữ một bản."""
    rev = lambda n: n[4:] if n.startswith("rev_") else "rev_" + n
    seen, n_mid, out = set(), {}, []
    for i in np.argsort(ests)[::-1]:
        a, b = pairs[i]
        if ests[i] == 0:
            break
        k = (a["st"], a["name"], a["dt"], b["name"], b["dt"])
        if (b["dt"], rev(b["name"]), a["dt"], rev(a["name"]), a["st"]) in seen:
            continue
        seen.add(k)
        c = n_mid.get(a["dt"], 0)
        if c < args.step0_per_middle or len(seen) <= args.step0_max_metapaths:
            out.append(i)
        n_mid[a["dt"]] = c + 1
    return out


def choose_mode(args, ests):
    """Một chế độ DUY NHẤT cho mọi metapath của một dataset, để giá trị trung bình không trộn
    hai định nghĩa (exact chỉ khi mọi metapath ≤ --max-pairs)."""
    mode = args.metapath_mode
    if mode == "auto":
        mode = "exact" if (HAS_SCIPY and ests and max(ests) <= args.max_pairs) else "paths"
    if mode == "exact" and not HAS_SCIPY:
        mode = "paths"
    return mode


def metapath_heterophily(g, args):
    if g.label_level != "node" or g.C < 2:
        return [], {}
    task = task_types(g, args)
    rels = build_relations(g, args.add_reverse)
    pairs = metapath_pairs(rels, task, g.lab)
    log(f"  metapath độ dài 2: {len(pairs)} (đầu mút: {[g.nt_names[t] for t in sorted(task)]})")
    ests = [n_paths(a, b, g.N) for a, b in pairs]
    mode = choose_mode(args, [e for e in ests if e > 0])
    rows = []
    for (a, b), est in zip(pairs, ests):
        if est == 0:
            continue
        if mode == "exact":
            E, he, ha = metapath_exact(a["s1"], a["d1"], b["s2"], b["d2"], g.y, g.C)
        else:
            E, he, ha = metapath_paths(a["s1"], a["d1"], b["s2"], b["d2"], g.y, g.C, g.N)
        if E <= 0:
            continue
        mp = (f"{g.nt_names[a['st']]} -[{a['name']}]-> {g.nt_names[a['dt']]} "
              f"-[{b['name']}]-> {g.nt_names[b['dt']]}")
        rows.append(dict(metapath=mp, mode=mode, n_paths=int(est), n_induced_edges=int(E),
                         h_edge=he, h_adj=ha))
    rows.sort(key=lambda r: -r["n_paths"])
    agg = {}
    if rows:
        he = np.array([r["h_edge"] for r in rows])
        ha = np.array([r["h_adj"] for r in rows])
        ha = ha[~np.isnan(ha)]
        agg = dict(n_metapaths=len(rows), mlh_mean=float(np.nanmean(he)), mlh_max=float(np.nanmax(he)),
                   h2_mean=float(ha.mean()) if len(ha) else float("nan"),
                   h2_max=float(ha.max()) if len(ha) else float("nan"),
                   h2_min=float(ha.min()) if len(ha) else float("nan"),
                   modes="/".join(sorted({r["mode"] for r in rows})))
    return rows, agg


# ----------------------------------------------------------------------------- Bước 0 (cổng G0)
#
# Mọi số đo đều suy ra từ ma trận đếm đối xứng Nsym[k, l] = số "đầu mút cạnh" thuộc lớp k có
# láng giềng lớp l (mỗi cạnh vô hướng đếm 2 lần). Ma trận này cộng dồn được từ đếm theo từng
# node (ego[v, l] = số láng giềng lớp l của v), nên bootstrap theo node rất rẻ.

STEP0_KEYS = ("h_adj", "h_class", "li", "lift_deg", "lift_node")
H2GB_REF = {"IEEE-CIS-G": 0.9846, "RCDD": 0.9776, "ogbn-mag": 0.8773, "PDNS": 0.7866}


def _xlogx_sum(p):
    p = np.asarray(p, float).ravel()
    p = p[p > 0]
    return float((p * np.log(p)).sum())


def measures_from_sym(Nsym, node_counts=None, pos=None, ego=None, ego_y=None, w=None):
    """H_edge, H_adj (H2GB), h_class (Lim et al. 2021, class-insensitive homophily),
    LI (Platonov et al. 2023, label informativeness theo cạnh), lift₊ theo bậc và lift₊ theo node."""
    nan = float("nan")
    out = dict(h_edge=nan, h_adj=nan, h_class=nan, li=nan, lift_deg=nan, lift_node=nan)
    Nsym = np.asarray(Nsym, float)
    C = Nsym.shape[0]
    tot = Nsym.sum()                       # = 2|E|
    if tot <= 0 or C < 2:
        return out
    D = Nsym.sum(axis=1)                   # tổng bậc theo lớp
    out["h_edge"], out["h_adj"] = measures_from_counts(tot / 2.0, np.trace(Nsym) / 2.0, D)
    if node_counts is not None and np.sum(node_counts) > 0:
        frac = np.asarray(node_counts, float) / np.sum(node_counts)
        hk = np.divide(np.diag(Nsym), D, out=np.zeros(C), where=D > 0)
        out["h_class"] = float(np.clip(hk - frac, 0, None).sum() / (C - 1))
    hm = _xlogx_sum(D / tot)
    if hm < 0:
        out["li"] = float(2.0 - _xlogx_sum(Nsym / tot) / hm)
    if pos is not None and D[pos] > 0:
        out["lift_deg"] = float((Nsym[pos, pos] / D[pos]) / (D[pos] / tot))
    if pos is not None and ego is not None and node_counts is not None and node_counts[pos] > 0:
        m = ego_y == pos
        rs = ego[m].sum(axis=1)
        ok = rs > 0
        if ok.any():
            r = ego[m][ok, pos] / rs[ok]
            ww = np.ones(len(r)) if w is None else w[m][ok]
            if ww.sum() > 0:
                pi = node_counts[pos] / np.sum(node_counts)
                out["lift_node"] = float((ww * r).sum() / ww.sum() / pi)
    return out


# Một "phạm vi" (scope) được mô tả bởi hàm ego_w(x): với x[v] = 1 nếu node v thuộc lớp l (0 nếu
# không), ego_w(x)[v] = số láng giềng lớp l của v. Tổng hàng ego_w(1) không phụ thuộc nhãn, nên khi
# hoán vị chỉ cần tính lại C−1 cột; Nsym cộng dồn trực tiếp từ ego.

def _csr(r, c, N):
    return sp.csr_matrix((np.ones(len(r), np.float64), (r, c)), shape=(N, N))


def _pair_scope(u, w, N):
    """Phạm vi dạng danh sách cặp (đồ thị đơn vô hướng, hoặc metapath chế độ exact)."""
    if HAS_SCIPY:
        A = _csr(u, w, N)
        A = (A + A.T).tocsr()

        def ego_w(x):
            return A @ x
    else:
        def ego_w(x):
            return np.bincount(u, weights=x[w], minlength=N) + np.bincount(w, weights=x[u], minlength=N)
    return ego_w, len(u)


def _paths_scope(s1, d1, s2, d2, N):
    """Phạm vi metapath chế độ paths (đếm theo số đường đi u->m->w, loại đường u->m->u)."""
    common = np.intersect1d(s1 * N + d1, d2 * N + s2, assume_unique=True)
    cu = common // N
    if HAS_SCIPY:
        R1, R2 = _csr(s1, d1, N), _csr(s2, d2, N)
        R1T, R2T = R1.T.tocsr(), R2.T.tocsr()

        def raw(x):
            return R1 @ (R2 @ x) + R2T @ (R1T @ x)
    else:
        def raw(x):
            b = np.bincount(s2, weights=x[d2], minlength=N)
            a = np.bincount(d1, weights=x[s1], minlength=N)
            return np.bincount(s1, weights=b[d1], minlength=N) + np.bincount(d2, weights=a[s2], minlength=N)

    def ego_w(x):
        e = raw(x)
        if len(cu):
            np.subtract.at(e, cu, 2.0 * x[cu])
        return e
    A = np.bincount(d1, minlength=N).astype(float)
    B = np.bincount(s2, minlength=N).astype(float)
    return ego_w, float(A @ B) - len(cu)


def _scope_tables(ego_w, rows, rowsum, y, C):
    """ego (chỉ trên các node của phạm vi) và Nsym cho nhãn y."""
    cols = [ego_w((y == l).astype(np.float64))[rows] for l in range(C - 1)]
    ego = np.column_stack(cols + [rowsum - np.sum(cols, axis=0)])
    ey = y[rows]
    Nsym = np.stack([np.bincount(ey, weights=ego[:, l], minlength=C) for l in range(C)], axis=1)
    return ego, ey, Nsym


def _permute_within(y, pool, types, rng):
    """Hoán vị nhãn trong pool, tách theo kiểu node (giữ nguyên cấu trúc và bậc)."""
    yp = y.copy()
    for t in np.unique(types[pool]):
        idx = pool[types[pool] == t]
        yp[idx] = y[idx][rng.permutation(len(idx))]
    return yp


def eval_scope(ego_w, y, pos, C, pool, types, args, rng):
    """Ước lượng điểm + CI bootstrap theo node (Poisson) + null hoán vị cho một phạm vi."""
    full = ego_w(np.ones(len(y)))
    rows = np.flatnonzero(full > 0)
    rowsum = full[rows]
    del full
    ego, ey, Nsym = _scope_tables(ego_w, rows, rowsum, y, C)
    nc = np.bincount(ey, minlength=C).astype(float)
    res = measures_from_sym(Nsym, nc, pos, ego, ey)
    res.update(n_nodes=int(len(rows)), n_pos_nodes=int(nc[pos]) if pos is not None else 0)
    # bootstrap theo node: mỗi node là một cụm (ego network của nó)
    boots = {k: [] for k in STEP0_KEYS}
    for _ in range(args.n_boot):
        wv = rng.poisson(1.0, len(ey)).astype(float)
        Nb = np.zeros((C, C))
        for l in range(C):
            Nb[:, l] = np.bincount(ey, weights=wv * ego[:, l], minlength=C)
        Nb = (Nb + Nb.T) / 2.0
        ncb = np.bincount(ey, weights=wv, minlength=C)
        mb = measures_from_sym(Nb, ncb, pos, ego, ey, wv)
        for k in STEP0_KEYS:
            boots[k].append(mb[k])
    for k in STEP0_KEYS:
        v = np.array(boots[k], float)
        v = v[~np.isnan(v)]
        res[k + "_lo"], res[k + "_hi"] = ((float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975)))
                                          if len(v) >= 10 else (float("nan"), float("nan")))
    # null: hoán vị nhãn trong pool -> mức "do mất cân bằng lớp + cấu trúc bậc" tạo ra
    nulls = {k: [] for k in ("h_adj", "h_class", "li", "lift_deg", "lift_node")}
    for _ in range(args.n_perm_scope):
        yp = _permute_within(y, pool, types, rng)
        egp, eyp, Np = _scope_tables(ego_w, rows, rowsum, yp, C)
        ncp = np.bincount(eyp, minlength=C).astype(float)
        mp = measures_from_sym(Np, ncp, pos, egp, eyp)
        for k in nulls:
            nulls[k].append(mp[k])
    for k, v in nulls.items():
        v = np.array(v, float)
        v = v[~np.isnan(v)]
        obs = res[k]
        if len(v) == 0 or math.isnan(obs):
            res[k + "_null"], res[k + "_p"] = float("nan"), float("nan")
            continue
        mu = float(v.mean())
        res[k + "_null"] = mu
        res[k + "_p"] = float((1 + np.sum(np.abs(v - mu) >= abs(obs - mu))) / (len(v) + 1))
    return res


def pu_bounds(g, which):
    """Hai cận PU của đề xuất: 'labeled' (chỉ node có nhãn) và 'benign' (node không nhãn -> âm).
    Dataset không có node không nhãn (nhãn gốc đã coi mọi node không nhãn là âm tính) chỉ có một
    cận, ghi là 'benign*'."""
    out = []
    has_unl = bool((~g.lab).any())
    if not has_unl:
        return [("benign*", g.y, g.lab)]
    if "labeled" in which:
        out.append(("labeled", g.y, g.lab))
    if "benign" in which and g.C == 2 and g.pos is not None:
        neg = 1 - g.pos
        out.append(("benign", np.where(g.lab, g.y, neg), np.ones(g.N, bool)))
    return out


def step0(g, args, outdir, deg, rng):
    """Bước 0 của đề xuất: số đo dị nhãn đã hiệu chỉnh mất cân bằng, theo toàn đồ thị và từng
    metapath độ dài 2, cho từng cận PU (và biến thể bỏ hub nếu có --hub-cap)."""
    if g.label_level != "node" or g.C < 2 or g.pos is None:
        return [], []
    variants = [("all", None)]
    if args.hub_cap:
        variants.append((f"deg<={args.hub_cap}", (deg[g.src] <= args.hub_cap) & (deg[g.dst] <= args.hub_cap)))
    task = task_types(g, args)
    nt = g.node_type
    rows = []
    # mặc định có quan hệ ngược: mẫu "nhiều phisher cùng nạp vào một sàn" (account -> X <- account)
    # chỉ xuất hiện khi metapath được đi ngược chiều cạnh
    reverse = args.add_reverse or not args.step0_directed
    for vname, emask in variants:
        rels = build_relations(g, reverse, emask)
        for bname, yb, labb in pu_bounds(g, args.pu_bounds):
            log(f"  Bước 0 [{vname} | {bname}]")
            # ---- toàn đồ thị (bỏ kiểu, vô hướng, đơn, không self-loop)
            m = labb[g.src] & labb[g.dst] & (g.src != g.dst)
            if emask is not None:
                m &= emask
            lo = np.minimum(g.src[m], g.dst[m])
            hi = np.maximum(g.src[m], g.dst[m])
            key = np.unique(lo * g.N + hi)
            del lo, hi, m
            if len(key):
                ego_w, ne = _pair_scope(key // g.N, key % g.N, g.N)
                pool = np.flatnonzero(labb)
                args.n_perm_scope = args.n_perm
                r = eval_scope(ego_w, yb, g.pos, g.C, pool, np.zeros(g.N, np.int8), args, rng)
                r.update(scope="graph", variant=vname, bound=bname, mode="simple", n_edges=ne)
                rows.append(r)
            del key
            # ---- metapath
            pairs = metapath_pairs(rels, task, labb)
            ests = [n_paths(a, b, g.N) for a, b in pairs]
            order = np.argsort(ests)[::-1][: args.step0_max_metapaths]
            if args.step0_per_middle:
                order = per_middle_order(pairs, ests, args)
            mode = choose_mode(args, [ests[i] for i in order if ests[i] > 0])
            pool = np.flatnonzero(labb & np.isin(nt, list(task)))
            args.n_perm_scope = args.n_perm_metapath
            for i in order:
                a, b = pairs[i]
                if ests[i] == 0:
                    continue
                if mode == "exact":
                    U, ui = np.unique(a["s1"], return_inverse=True)
                    W, wi = np.unique(b["d2"], return_inverse=True)
                    M = np.unique(np.concatenate([a["d1"], b["s2"]]))
                    A1 = sp.csr_matrix((np.ones(len(ui), np.float32), (ui, np.searchsorted(M, a["d1"]))),
                                       shape=(len(U), len(M)))
                    A2 = sp.csr_matrix((np.ones(len(wi), np.float32), (np.searchsorted(M, b["s2"]), wi)),
                                       shape=(len(M), len(W)))
                    P = (A1 @ A2).tocoo()
                    uu, ww = U[P.row], W[P.col]
                    keep = uu != ww
                    ego_w, ne = _pair_scope(uu[keep], ww[keep], g.N)
                    del P, A1, A2
                else:
                    ego_w, ne = _paths_scope(a["s1"], a["d1"], b["s2"], b["d2"], g.N)
                if ne <= 0:
                    continue
                r = eval_scope(ego_w, yb, g.pos, g.C, pool, nt, args, rng)
                r.update(scope=(f"{g.nt_names[a['st']]} -[{a['name']}]-> {g.nt_names[a['dt']]} "
                                f"-[{b['name']}]-> {g.nt_names[b['dt']]}"),
                         variant=vname, bound=bname, mode=mode, n_edges=int(ne))
                rows.append(r)
        del rels
    cols = ["scope", "variant", "bound", "mode", "n_edges", "n_nodes", "n_pos_nodes", "h_edge"]
    for k in STEP0_KEYS:
        cols += [k, k + "_lo", k + "_hi", k + "_null", k + "_p"]
    write_csv(os.path.join(outdir, "step0_measures.csv"), cols,
              [[(fmt_f(r.get(c), 6) if isinstance(r.get(c), float) else r.get(c, "")) for c in cols]
               for r in rows])
    return rows, cols


def g0_verdict(rows):
    """Tóm tắt tín hiệu cho H1 theo tiêu chí bác bỏ của đề xuất (Mục 5)."""
    out = {}
    for b in sorted({r["bound"] for r in rows}):
        mp = [r for r in rows if r["bound"] == b and r["scope"] != "graph" and r["variant"] == "all"]
        # lift₊ theo node (định nghĩa của đề xuất). lift₊ theo bậc bị chặn trên bởi 2|E|/D₊ nên yếu
        # khi chính các phisher chiếm phần lớn bậc của đồ thị cảm sinh.
        def _ok(r):
            lo, nl, p = r["lift_node_lo"], r.get("lift_node_null", float("nan")), r.get("lift_node_p", float("nan"))
            return (not math.isnan(lo) and lo > 1 and (math.isnan(nl) or lo > nl)
                    and not math.isnan(p) and p < 0.05)
        gathers = [r["scope"] for r in mp if _ok(r)]
        li_lo = [r["li_lo"] for r in mp if not math.isnan(r["li_lo"])]
        li_hi = [r["li_hi"] for r in mp if not math.isnan(r["li_hi"])]
        hc_lo = [r["h_class_lo"] for r in mp if not math.isnan(r["h_class_lo"])]
        hc_hi = [r["h_class_hi"] for r in mp if not math.isnan(r["h_class_hi"])]
        differs = bool((li_lo and li_hi and max(li_lo) > min(li_hi))
                       or (hc_lo and hc_hi and max(hc_lo) > min(hc_hi)))
        out[b] = dict(n_metapaths=len(mp), gathering=gathers, differs=differs)
    return out


# ----------------------------------------------------------------------------- split inductive

def first_appearance(g):
    """Thời điểm cạnh đầu tiên của mỗi node (inf nếu node không có cạnh)."""
    t = g.edge_time
    f = np.full(g.N, np.inf)
    srt = bool(np.all(t[1:] >= t[:-1])) if len(t) > 1 else True
    order = None if srt else np.argsort(t, kind="stable")
    ts = t if order is None else t[order]
    for arr in (g.src, g.dst):
        a = arr if order is None else arr[order]
        u, idx = np.unique(a, return_index=True)
        f[u] = np.minimum(f[u], ts[idx].astype(float))
    return f


def inductive_split(g, args, outdir, div):
    """Mục 6.2 của đề xuất: xếp node theo thời điểm xuất hiện đầu tiên, mỗi node thuộc đúng một
    tập; cắt theo phân vị số node (mặc định 70/10/20)."""
    if args.node_time_source == "node_time" and g.node_time is not None and len(g.node_time) == g.N:
        f = g.node_time.astype(float)
    else:
        f = first_appearance(g)
        if g.node_time is not None and len(g.node_time) == g.N:
            iso = np.isinf(f)
            f[iso] = g.node_time[iso]
    valid = np.isfinite(f)
    cuts = np.quantile(f[valid], np.cumsum(args.split_ratios)[:-1])
    split = np.full(g.N, -1, np.int8)
    split[valid] = np.searchsorted(cuts, f[valid], side="left").astype(np.int8)
    names = ["train", "val", "test"] if len(args.split_ratios) == 3 else \
        [f"s{i}" for i in range(len(args.split_ratios))]
    et = g.edge_time
    rows = []
    for i, nm in enumerate(names):
        m = split == i
        tf, tt = (f[m].min(), f[m].max()) if m.any() else (float("nan"), float("nan"))
        row = dict(split=nm, t_from=fmt_time(tf, div) if m.any() else "", t_to=fmt_time(tt, div) if m.any() else "",
                   n_nodes=int(m.sum()), n_labeled=int((m & g.lab).sum()))
        if g.label_level == "node" and g.pos is not None:
            npos = int((m & g.lab & (g.y == g.pos)).sum())
            row.update(n_positive=npos,
                       pct_positive_of_labeled=f"{100 * npos / max(1, row['n_labeled']):.4f}",
                       usable="yes" if (i == 0 or npos >= args.min_pos) else f"NO (<{args.min_pos} dương)")
        if et is not None and m.any():
            row["edges_available_at_end"] = int((et <= tt).sum())
        rows.append(row)
    cols = list(dict.fromkeys(c for r in rows for c in r))
    write_csv(os.path.join(outdir, "inductive_splits.csv"), cols, [[r.get(c, "") for c in cols] for r in rows])
    if args.save_splits:
        np.savez_compressed(os.path.join(outdir, "split_inductive.npz"), split=split,
                            first_time=f, cuts=cuts, names=np.array(names))
    for r in rows[1:]:
        if str(r.get("usable", "yes")).startswith("NO"):
            log(f"  ! split '{r['split']}' chỉ có {r.get('n_positive')} node dương — không dùng được để đánh giá")
    return rows


# ----------------------------------------------------------------------------- per-dataset

def analyze(g, args, outdir):
    os.makedirs(outdir, exist_ok=True)
    S = dict(dataset=g.name, base_graph=g.base)
    figs = HAS_MPL and not args.no_fig

    # ---------- nhãn
    ylab = g.y[g.lab]
    counts = np.bincount(ylab, minlength=g.C) if g.C else np.array([])
    g.pos = None
    if g.C >= 2:
        if args.pos_label in g.classes.tolist():
            g.pos = int(np.searchsorted(g.classes, args.pos_label))
        else:
            g.pos = int(np.argmin(counts))
    imb = "–"
    if g.C == 2 and counts.min() > 0:
        r = counts.max() / counts.min()
        imb = f"{r:,.0f}:1" if r >= 10 else f"{r:.1f}:1"
    n_lab = int(g.lab.sum())
    n_target = g.N if g.label_level == "node" else g.E
    S.update(label_level=g.label_level, n_labeled=n_lab,
             pct_labeled=100.0 * n_lab / max(1, n_target),
             classes=g.classes.tolist(), class_counts=counts.tolist(), imbalance=imb,
             positive_class=None if g.pos is None else g.classes[g.pos].item())

    # ---------- cấu trúc
    g.indeg = np.bincount(g.dst, minlength=g.N)
    g.outdeg = np.bincount(g.src, minlength=g.N)
    deg = g.indeg + g.outdeg
    S.update(n_nodes=g.N, n_edges=g.E, node_feat_dim=g.node_feat_dim, edge_feat_dim=g.edge_feat_dim,
             self_loops=int((g.src == g.dst).sum()), isolated_nodes=int((deg == 0).sum()),
             mean_degree=float(deg.mean()), max_in_degree=int(g.indeg.max()),
             max_out_degree=int(g.outdeg.max()))
    if not args.skip_unique:
        up = int(len(np.unique(g.src * g.N + g.dst)))
        S.update(unique_pairs=up, multi_edge_ratio=g.E / max(1, up))

    # ---------- kiểu node / cạnh
    nt = g.node_type
    tcount = np.bincount(nt, minlength=g.T)
    p = tcount[tcount > 0] / g.N
    S["type_entropy"] = float(-(p * np.log(p)).sum() / math.log(g.T)) if g.T > 1 else 0.0
    S["n_node_types"] = g.T
    TT = g.T * g.T
    pair = nt[g.src] * g.T + nt[g.dst]
    mat = np.bincount(pair, minlength=TT).reshape(g.T, g.T)
    if g.edge_type is not None:
        S["n_edge_types"] = int(len(g.et_names))
    else:
        S["n_edge_types"] = int((mat > 0).sum()) if g.T > 1 else 1
    S["edge_type_cells_nonzero"] = f"{int((mat > 0).sum())}/{TT}"

    pos_flag = (g.lab & (g.y == g.pos)).astype(np.float64) if (g.pos is not None and g.label_level == "node") \
        else np.zeros(g.N)
    inc = np.bincount(nt[g.src], minlength=g.T) + np.bincount(nt[g.dst], minlength=g.T)
    inc_pos = (np.bincount(nt[g.src], weights=pos_flag[g.dst], minlength=g.T)
               + np.bincount(nt[g.dst], weights=pos_flag[g.src], minlength=g.T))
    base = inc_pos.sum() / max(1, inc.sum())
    rows = []
    for t in np.argsort(-tcount):
        m = nt == t
        nl = int((m & g.lab).sum()) if g.label_level == "node" else 0
        npos = int(pos_flag[m].sum())
        fr = inc_pos[t] / inc[t] if inc[t] else float("nan")
        rows.append([t, g.nt_names[t], int(tcount[t]), f"{100 * tcount[t] / g.N:.2f}",
                     f"{g.indeg[m].mean():.2f}", f"{g.outdeg[m].mean():.2f}", int(deg[m].max()),
                     nl, npos, f"{100 * npos / nl:.2f}" if nl else "",
                     fmt_f(fr), fmt_f(fr / base, 3) if base > 0 else ""])
    write_csv(os.path.join(outdir, "node_types.csv"),
              ["type_id", "node_type", "n_nodes", "pct", "mean_in_deg", "mean_out_deg", "max_deg",
               "n_labeled", "n_positive", "pct_positive_of_labeled", "frac_incident_edges_to_positive",
               "lift_pos_neighbor"],
              rows)
    # entropy của phân bố quan hệ chuẩn tắc (src_type, edge_type, dst_type): đo dị loại ở mức cạnh
    rc = (np.bincount(g.edge_type * TT + pair, minlength=len(g.et_names) * TT)
          if g.edge_type is not None else mat.ravel())
    rc = rc[rc > 0]
    S["n_relations"] = int(len(rc))
    S["rel_entropy"] = float(-_xlogx_sum(rc / rc.sum()) / math.log(len(rc))) if len(rc) > 1 else 0.0
    S["pct_edges_non_dominant_rel"] = float(100 * (1 - rc.max() / rc.sum())) if len(rc) else 0.0
    S["self_loop_pct"] = 100.0 * S["self_loops"] / max(1, g.E)
    S["type_names_missing"] = bool(g.T > 1 and any(n.startswith("type_") for n in g.nt_names))
    write_csv(os.path.join(outdir, "edge_type_matrix.csv"), ["source\\target"] + g.nt_names,
              [[g.nt_names[i]] + mat[i].tolist() for i in range(g.T)])
    if g.edge_type is not None:
        R = len(g.et_names)
        ck = np.bincount(g.edge_type * TT + pair, minlength=R * TT).reshape(R, TT)
        mrows = []
        for e in range(R):
            tot = ck[e].sum()
            j = int(ck[e].argmax())
            mrows.append([e, g.et_names[e], int(tot), g.nt_names[j // g.T], g.nt_names[j % g.T],
                          f"{ck[e, j] / tot:.4f}" if tot else ""])
        write_csv(os.path.join(outdir, "edge_type_mapping.csv"),
                  ["edge_type_id", "edge_type", "n_edges", "dominant_src_type", "dominant_dst_type",
                   "purity"], mrows)
    del pair

    # ---------- hub
    k = min(args.topk, g.N)
    top = np.argpartition(-deg, k - 1)[:k]
    top = top[np.argsort(-deg[top])]
    lab_str = lambda v: (str(g.classes[g.y[v]]) if g.label_level == "node" and g.lab[v] else "")
    write_csv(os.path.join(outdir, "top_degree_nodes.csv"),
              ["rank", "node_id", "node_type", "in_deg", "out_deg", "total_deg", "label"],
              [[i + 1, int(v), g.nt_names[nt[v]], int(g.indeg[v]), int(g.outdeg[v]), int(deg[v]),
                lab_str(v)] for i, v in enumerate(top)])

    # ---------- heterophily
    log("  heterophily (đồng nhãn)…")
    S.update(homogeneous_heterophily(g))
    if not args.skip_metapath:
        log("  heterophily theo metapath…")
        mp_rows, agg = metapath_heterophily(g, args)
        S.update(agg)
        write_csv(os.path.join(outdir, "metapath_heterophily.csv"),
                  ["metapath", "mode", "n_paths", "n_induced_edges", "h_edge", "h_adj"],
                  [[r["metapath"], r["mode"], r["n_paths"], r["n_induced_edges"],
                    fmt_f(r["h_edge"]), fmt_f(r["h_adj"])] for r in mp_rows])
    else:
        mp_rows = []

    # ---------- thời gian
    split_cum = np.cumsum(args.split_ratios)[:-1]
    S["split"] = "/".join(str(int(round(100 * r))) for r in args.split_ratios)
    if g.edge_time is not None and g.E:
        log("  thống kê thời gian…")
        t = g.edge_time
        div = args.time_unit_map[g.name] if g.name in args.time_unit_map else time_unit(t)
        S.update(time_unit={1: "s", 1000: "ms", 1_000_000: "us"}.get(div, "raw"),
                 time_min=fmt_time(t.min(), div), time_max=fmt_time(t.max(), div))
        q = np.quantile(t, split_cum)
        split = np.zeros(g.E, np.int8)
        for qq in q:
            split += (t > qq).astype(np.int8)
        names = ["train", "val", "test"][: len(args.split_ratios)] if len(args.split_ratios) <= 3 \
            else [f"s{i}" for i in range(len(args.split_ratios))]
        active = []
        srows = []
        for i, nm in enumerate(names):
            m = split == i
            act = np.zeros(g.N, bool)
            act[g.src[m]] = True
            act[g.dst[m]] = True
            active.append(act)
            row = dict(split=nm, n_edges=int(m.sum()), t_from=fmt_time(t[m].min(), div) if m.any() else "",
                       t_to=fmt_time(t[m].max(), div) if m.any() else "", active_nodes=int(act.sum()))
            if g.label_level == "node":
                al = act & g.lab
                row["active_labeled"] = int(al.sum())
                row["active_positive"] = int((al & (g.y == g.pos)).sum()) if g.pos is not None else 0
                row["pct_positive"] = f"{100 * row['active_positive'] / max(1, row['active_labeled']):.3f}"
            elif g.label_level == "edge":
                el = m & g.lab
                row["active_labeled"] = int(el.sum())
                row["active_positive"] = int((el & (g.y == g.pos)).sum()) if g.pos is not None else 0
                row["pct_positive"] = f"{100 * row['active_positive'] / max(1, row['active_labeled']):.3f}"
            if i > 0:
                seen = active[0] & act
                row["pct_nodes_seen_in_train"] = f"{100 * seen.sum() / max(1, act.sum()):.2f}"
                if g.label_level == "node" and g.pos is not None:
                    ap = act & g.lab & (g.y == g.pos)
                    row["pct_positive_seen_in_train"] = f"{100 * (ap & active[0]).sum() / max(1, ap.sum()):.2f}"
            srows.append(row)
        S["temporal_edge_splits"] = srows
        if len(srows) >= 2 and "pct_nodes_seen_in_train" in srows[-1]:
            S["pct_test_nodes_seen_in_train"] = float(srows[-1]["pct_nodes_seen_in_train"])
        cols = list(dict.fromkeys(c for r in srows for c in r))
        write_csv(os.path.join(outdir, "temporal_edge_splits.csv"), cols,
                  [[r.get(c, "") for c in cols] for r in srows])
        del split, active

        if div is not None:
            sec = (t // div).astype(np.int64)
            per = sec.astype("datetime64[s]").astype("datetime64[M]")
            pu, pc = np.unique(per, return_counts=True)
            plabels = [str(x) for x in pu]
            del sec, per
        else:
            pc, edges_ = np.histogram(t, bins=50)
            plabels = [f"{edges_[i]:g}" for i in range(len(pc))]
        write_csv(os.path.join(outdir, "edges_per_period.csv"), ["period", "n_edges"],
                  list(zip(plabels, pc.tolist())))
        if figs:
            fig_time(os.path.join(outdir, "edges_over_time.png"), plabels, pc, div, q, g.name)

    # ---------- split inductive (Mục 6.2)
    if g.edge_time is not None and g.E:
        log("  split inductive theo thời điểm xuất hiện đầu tiên…")
        irows = inductive_split(g, args, outdir, div)
        S["inductive_splits"] = irows
        if irows and "n_positive" in irows[-1]:
            S["ind_test_pos"] = irows[-1]["n_positive"]
            S["ind_val_pos"] = irows[1]["n_positive"] if len(irows) > 2 else None
            S["ind_usable"] = all(not str(r.get("usable", "yes")).startswith("NO") for r in irows)

    # ---------- Bước 0
    s0_rows = []
    if not args.skip_step0:
        rng = np.random.default_rng(args.seed)
        s0_rows, _ = step0(g, args, outdir, deg, rng)
        S["step0"] = [r for r in s0_rows if r["scope"] == "graph"]
        S["step0_metapaths"] = [r for r in s0_rows if r["scope"] != "graph"]
        S["g0"] = g0_verdict(s0_rows)

    # ---------- hình
    if figs:
        log("  vẽ hình…")
        try:
            fig_degree(outdir, g, deg, top)
            if g.T > 1:
                fig_node_types(os.path.join(outdir, "node_types_bar.png"), g, tcount)
                fig_heatmap(os.path.join(outdir, "edge_type_heatmap.png"), g, mat)
                fig_schema(os.path.join(outdir, "schema.png"), g, tcount, mat)
            if len(mp_rows) > 1:
                fig_metapath(os.path.join(outdir, "metapath_hadj.png"), g, mp_rows, args.topk_metapath)
            if s0_rows:
                fig_step0(os.path.join(outdir, "step0_forest.png"), g, s0_rows)
        except Exception as ex:  # hình không được làm hỏng số liệu
            log(f"  ! lỗi khi vẽ hình: {ex}")
    return S


# ----------------------------------------------------------------------------- figures

def type_colors(T):
    cmap = plt.get_cmap("tab10" if T <= 10 else "tab20")
    return [cmap(i % cmap.N) for i in range(T)]


def fig_node_types(path, g, tcount):
    order = np.argsort(-tcount)
    fig, ax = plt.subplots(figsize=(7, 0.35 * g.T + 1.2))
    ax.barh([g.nt_names[i] for i in order][::-1], tcount[order][::-1], color="#4C72B0")
    ax.set_xscale("log")
    for i, v in enumerate(tcount[order][::-1]):
        ax.text(v, i, f" {v:,} ({100 * v / g.N:.2f}%)", va="center", fontsize=8)
    ax.set_xlabel("Số node (thang log)")
    ax.set_title(f"{g.name}: phân bố kiểu node")
    save_fig(fig, path)


def fig_heatmap(path, g, mat):
    fig, ax = plt.subplots(figsize=(1.0 * g.T + 2.5, 0.85 * g.T + 2))
    data = np.ma.masked_where(mat == 0, mat)
    im = ax.imshow(data, norm=LogNorm(vmin=max(1, data.min()), vmax=max(2, mat.max())), cmap="viridis")
    ax.set_xticks(range(g.T), g.nt_names, rotation=45, ha="right")
    ax.set_yticks(range(g.T), g.nt_names)
    ax.set_xlabel("Đích")
    ax.set_ylabel("Nguồn")
    if g.T <= 14:
        thr = math.sqrt(max(1, data.min()) * max(2, mat.max()))
        for i in range(g.T):
            for j in range(g.T):
                if mat[i, j]:
                    ax.text(j, i, human(mat[i, j]), ha="center", va="center", fontsize=7,
                            color="black" if mat[i, j] > thr else "white")
                else:
                    ax.text(j, i, "·", ha="center", va="center", fontsize=8, color="#999")
    fig.colorbar(im, ax=ax, label="Số cạnh (thang log)")
    ax.set_title(f"{g.name}: số cạnh theo (kiểu nguồn, kiểu đích) — {int((mat > 0).sum())}/{g.T * g.T} ô khác 0")
    save_fig(fig, path)


def fig_schema(path, g, tcount, mat):
    T = g.T
    ang = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, T, endpoint=False)
    pos = np.c_[np.cos(ang), np.sin(ang)]
    lmax = math.log10(max(2, tcount.max()) + 1)
    sizes = 250 + 2200 * np.log10(tcount + 1) / lmax
    emax = math.log10(max(2, mat.max()) + 1)
    cols = type_colors(T)
    fig, ax = plt.subplots(figsize=(8.5, 8.5))
    for i in range(T):
        for j in range(T):
            c = mat[i, j]
            if c == 0 or i == j:
                continue
            ax.annotate("", xy=pos[j], xytext=pos[i],
                        arrowprops=dict(arrowstyle="-|>", color=cols[i], alpha=0.55,
                                        lw=0.4 + 4.0 * math.log10(c + 1) / emax,
                                        connectionstyle="arc3,rad=0.12",
                                        shrinkA=math.sqrt(sizes[i]) / 2, shrinkB=math.sqrt(sizes[j]) / 2))
    ax.scatter(pos[:, 0], pos[:, 1], s=sizes, c=cols, edgecolors="black", zorder=3)
    for i in range(T):
        txt = f"{g.nt_names[i]}\n{tcount[i]:,}"
        if mat[i, i]:
            txt += f"\n↺ {human(mat[i, i])}"
        ax.text(*(pos[i] * 1.22), txt, ha="center", va="center", fontsize=8)
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(-1.5, 1.5)
    ax.axis("off")
    ax.set_title(f"{g.name}: schema mức kiểu (kích thước node ∝ log #node, độ dày cạnh ∝ log #cạnh)")
    save_fig(fig, path)


def fig_degree(outdir, g, deg, top):
    nt = g.node_type
    cols = type_colors(g.T)
    # Figure 1/2 Kanezashi: top-k theo in/out-degree, tô màu theo kiểu
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, d, title in ((axes[0], g.indeg, "In-degree"), (axes[1], g.outdeg, "Out-degree")):
        k = len(top)
        tt = np.argpartition(-d, k - 1)[:k]
        tt = tt[np.argsort(-d[tt])]
        for t in np.unique(nt[tt]):
            m = nt[tt] == t
            ax.scatter(np.flatnonzero(m) + 1, d[tt][m], s=12, color=cols[t], label=g.nt_names[t])
        if g.label_level == "node" and g.pos is not None:
            m = g.lab[tt] & (g.y[tt] == g.pos)
            if m.any():
                ax.scatter(np.flatnonzero(m) + 1, d[tt][m], s=40, facecolors="none", edgecolors="red",
                           label=f"nhãn {g.classes[g.pos]}")
        ax.set_yscale("log")
        ax.set_xlabel("Hạng")
        ax.set_ylabel(title)
        ax.set_title(f"{title} của top-{k} node")
        ax.legend(fontsize=7)
    fig.suptitle(g.name)
    save_fig(fig, os.path.join(outdir, "top_degree.png"))
    # CCDF theo kiểu
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for t in np.argsort(-np.bincount(nt, minlength=g.T))[:8]:
        d = deg[nt == t]
        d = d[d > 0]
        if len(d) == 0:
            continue
        v, c = np.unique(d, return_counts=True)
        ccdf = 1.0 - np.concatenate([[0], np.cumsum(c)[:-1]]) / len(d)
        ax.loglog(v, ccdf, marker=".", ms=3, lw=1, color=cols[t], label=f"{g.nt_names[t]} (n={len(d):,})")
    ax.set_xlabel("Bậc (in + out)")
    ax.set_ylabel("P(bậc ≥ x)")
    ax.set_title(f"{g.name}: CCDF bậc theo kiểu node")
    ax.legend(fontsize=7)
    save_fig(fig, os.path.join(outdir, "degree_ccdf.png"))


def fig_time(path, labels, counts, div, q, name):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    x = np.arange(len(counts))
    ax.bar(x, counts, width=1.0, color="#4C72B0")
    step = max(1, len(labels) // 12)
    ax.set_xticks(x[::step], [labels[i] for i in range(0, len(labels), step)], rotation=45, ha="right")
    ax.set_ylabel("Số cạnh")
    if div is not None:
        qm = [str(np.datetime64(int(v // div), "s").astype("datetime64[M]")) for v in q]
        for v, lab in zip(qm, ("train | val", "val | test")):
            if v in labels:
                xi = labels.index(v)
                ax.axvline(xi, color="red", ls="--", lw=1)
                ax.text(xi, ax.get_ylim()[1] * 0.95, " " + lab, color="red", fontsize=8, va="top")
    ax.set_title(f"{name}: số cạnh theo {'tháng' if div else 'khoảng thời gian'} (vạch đỏ: mốc chia split)")
    save_fig(fig, path)


def fig_metapath(path, g, rows, k):
    rows = [r for r in rows if not math.isnan(r["h_adj"])][:k]
    rows = sorted(rows, key=lambda r: r["h_adj"])
    fig, ax = plt.subplots(figsize=(9, 0.32 * len(rows) + 1.5))
    vals = [r["h_adj"] for r in rows]
    ax.barh(range(len(rows)), vals, color=["#55A868" if v < 1 else "#C44E52" for v in vals])
    ax.set_yticks(range(len(rows)), [r["metapath"] for r in rows], fontsize=7)
    ax.axvline(1.0, color="black", ls="--", lw=1)
    ax.set_xlabel("H_adj trên đồ thị cảm sinh từ metapath (<1: nghiêng về homophily, ≥1: heterophily)")
    ax.set_title(f"{g.name}: H_adj của {len(rows)} metapath nhiều đường đi nhất")
    save_fig(fig, path)


def fig_map(path, stats, ext_map):
    """Kiểu Figure 1 của H2GB. Trục hoành dùng entropy của QUAN HỆ (src_type, edge_type, dst_type)
    vì entropy kiểu node gần 0 với dữ liệu Ethereum (99,95% node là 'account')."""
    pts = {s["dataset"]: s for s in stats if not math.isnan(s.get("h2_mean", float("nan")))}
    if not pts:
        return
    fig, ax = plt.subplots(figsize=(8, 5.5))
    seen = {}
    for nm, s in pts.items():
        x, y = s.get("rel_entropy", 0.0), s["h2_mean"]
        lo, hi = s.get("h2_min", y), s.get("h2_max", y)
        ax.errorbar(x, y, yerr=[[max(0, y - lo)], [max(0, hi - y)]], fmt="none", ecolor="gray", lw=1, capsize=3)
        ax.scatter(x, y, s=60 + 40 * math.log10(s["n_edges"] + 1), alpha=0.75, edgecolors="black", zorder=3)
        k = (round(x, 3), round(y, 2))                     # các điểm gần trùng: xếp nhãn so le
        n = seen.get(k, 0)
        seen[k] = n + 1
        ax.annotate(nm, (x, y), xytext=(8, 4 - 11 * n), textcoords="offset points", fontsize=9)
    for ext, base in ext_map.items():
        if ext in pts and base in pts:
            ax.annotate("", xy=(pts[ext].get("rel_entropy", 0), pts[ext]["h2_mean"]),
                        xytext=(pts[base].get("rel_entropy", 0), pts[base]["h2_mean"]),
                        arrowprops=dict(arrowstyle="->", color="gray", ls="--"))
    xmax = max(0.05, max(s.get("rel_entropy", 0) for s in pts.values()) * 1.25)
    for i, (nm, v) in enumerate(sorted(H2GB_REF.items(), key=lambda kv: -kv[1])):
        ax.axhline(v, color="#999", lw=0.7, ls=":")
        ax.text(xmax, v, f" {nm} (H2GB)", fontsize=7, color="#666", ha="left",
                va="bottom" if i % 2 == 0 else "top")
    ax.set_xlim(-0.02, xmax)
    ax.set_xlabel("Mức dị loại: entropy chuẩn hóa của phân bố quan hệ (kiểu nguồn, kiểu cạnh, kiểu đích)")
    ax.set_ylabel("H² index (mean; vạch: min–max qua metapath)")
    ax.set_title("Bản đồ dataset (kích thước ∝ log #cạnh; mũi tên: trước → sau dị nhãn hóa)")
    save_fig(fig, path)


def fig_step0(path, g, rows):
    """Forest plot cho cổng G0: lift₊ theo node (thang log) và LI với CI 95%, theo phạm vi × cận PU."""
    rows = [r for r in rows if not math.isnan(r.get("lift_node", float("nan"))) and r["lift_node"] > 0]
    if not rows:
        return
    bounds = sorted({r["bound"] for r in rows})
    marks = dict(zip(bounds, ["o", "s", "^", "D"]))
    cols = dict(zip(bounds, ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]))
    labels = list(dict.fromkeys(f"{r['scope']} [{r['variant']}]" if r["variant"] != "all" else r["scope"]
                                for r in rows))
    ypos = {lab: i for i, lab in enumerate(labels[::-1])}
    fig, axes = plt.subplots(1, 2, figsize=(13, 0.42 * len(labels) + 2), sharey=True)
    off = {b: (j - (len(bounds) - 1) / 2) * 0.22 for j, b in enumerate(bounds)}
    for r in rows:
        lab = f"{r['scope']} [{r['variant']}]" if r["variant"] != "all" else r["scope"]
        yv = ypos[lab] + off[r["bound"]]
        for ax, k in ((axes[0], "lift_node"), (axes[1], "li")):
            v, lo, hi = r[k], r[k + "_lo"], r[k + "_hi"]
            if math.isnan(v):
                continue
            err = None if math.isnan(lo) else [[max(0, v - lo)], [max(0, hi - v)]]
            ax.errorbar(v, yv, xerr=err, fmt=marks[r["bound"]], color=cols[r["bound"]], ms=5, capsize=2,
                        label=r["bound"])
            nl = r.get(k + "_null", float("nan"))
            if not math.isnan(nl):
                ax.plot([nl], [yv], "|", color="black", ms=8)
    axes[0].set_xscale("log")
    from matplotlib.ticker import LogLocator, NullFormatter, FuncFormatter
    axes[0].xaxis.set_major_locator(LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    axes[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axes[0].xaxis.set_minor_formatter(NullFormatter())
    axes[0].axvline(1.0, color="black", ls="--", lw=1)
    axes[0].set_xlabel("lift₊ theo node (>1: phisher gom lại; vạch đen: null hoán vị)")
    axes[1].axvline(0.0, color="black", ls="--", lw=1)
    axes[1].set_xlabel("Label informativeness (0: nhãn láng giềng không mang thông tin)")
    axes[0].set_yticks(range(len(labels)), labels[::-1], fontsize=7)
    h, l = axes[0].get_legend_handles_labels()
    uniq = dict(zip(l, h))
    axes[0].legend(uniq.values(), uniq.keys(), fontsize=8, title="cận PU")
    fig.suptitle(f"{g.name}: Bước 0 — lift₊ và LI theo phạm vi (CI 95% bootstrap theo node)")
    save_fig(fig, path)


# ----------------------------------------------------------------------------- main

NOTES = """# Quy ước tính số liệu (compute_stats.py)

- **#Nodes (types) / #Edges (types)**: như Table 1 của H2GB. Số cạnh đếm cả đa cạnh (mỗi giao dịch
  là một cạnh). Nếu không có `edge_type`, số kiểu cạnh = số cặp (kiểu nguồn, kiểu đích) khác 0
  (cách của Kanezashi et al.).
- **#C (ratio)**: số lớp; với bài toán nhị phân ghi tỷ lệ lớp đa số : lớp thiểu số như H2GB.
- **H_edge, H_node, H_adj**: tính trên đồ thị vô hướng đơn (bỏ đa cạnh, bỏ self-loop) cảm sinh bởi
  các node đã gán nhãn, bỏ qua kiểu node/cạnh. H_adj = 1 − ((1 − H_edge) − Σ_k (D_k/2|E|)²) /
  (1 − Σ_k (D_k/2|E|)²), trong đó D_k là tổng bậc của các node lớp k (công thức Table 2 H2GB).
  H_adj có thể > 1.
- **MLH, H²**: trung bình (và max) của H_edge, H_adj trên các đồ thị cảm sinh từ metapath có hướng
  độ dài 2 A −R1→ B −R2→ C, với A, C là kiểu node nhiệm vụ (mặc định: các kiểu có node nhãn dương;
  đổi bằng `--task-types`). Quan hệ là bộ ba chuẩn tắc (src_type, edge_type, dst_type), cạnh đã khử
  trùng lặp; cạnh cảm sinh (u, w) yêu cầu u ≠ w và cả hai đầu mút có nhãn.
  - chế độ `exact`: cạnh (u, w) có mặt nếu tồn tại ít nhất một đường đi (đúng định nghĩa H2GB).
  - chế độ `paths`: mỗi đường đi đóng góp một cạnh (trọng số theo số đường đi) — xấp xỉ, chi phí O(|E|),
    dùng khi số đường đi vượt `--max-pairs`. Cột `mode` cho biết chế độ đã dùng.
  - với đồ thị đồng nhãn chỉ có một metapath node→node→node, nên H² = H_adj trên đồ thị 2-hop.
  - mọi metapath của một dataset dùng CHUNG một chế độ (exact chỉ khi mọi metapath ≤ `--max-pairs`).
- **Entropy kiểu node**: entropy Shannon của phân bố kiểu node chia cho log(T); 0 với đồ thị đồng nhãn.
- **Entropy quan hệ** (`rel_entropy`, trục hoành của dataset_map): entropy của phân bố cạnh theo quan
  hệ chuẩn tắc (kiểu nguồn, kiểu cạnh, kiểu đích), chia cho log(số quan hệ khác 0). Đo dị loại ở mức
  cạnh; có ý nghĩa hơn entropy kiểu node khi gần như mọi node cùng một kiểu.
- **lift_pos_neighbor** (node_types.csv): tỷ lệ láng giềng là node dương của các node kiểu t, chia cho
  tỷ lệ chung trên toàn đồ thị. >1: kiểu t hay nối với phisher hơn trung bình.
- **Split chẩn đoán rò rỉ** (`temporal_edge_splits.csv`): cắt theo phân vị của `edge_time`. Node
  "active" trong split nếu có ít nhất một cạnh trong split. `pct_nodes_seen_in_train` = % node active
  ở split đó đã active ở train (vấn đề rò rỉ minh họa ở Figure 4 của Kanezashi et al.).
- **Split inductive** (`inductive_splits.csv`, Mục 6.2 của đề xuất): node xếp theo thời điểm cạnh đầu
  tiên (hoặc `node_time` với `--node-time-source node_time`), cắt theo phân vị số node (mặc định
  70/10/20); mỗi node thuộc đúng một tập. `usable = NO` khi val/test có ít hơn `--min-pos` node dương.
  `edges_available_at_end` = số cạnh có t ≤ thời điểm cuối của split (đồ thị được phép dùng).

## Bước 0 (step0_measures.csv, table3_step0, g0_summary.md)

Mọi số đo tính từ ma trận Nsym[k,l] = số đầu mút cạnh lớp k có láng giềng lớp l (mỗi cạnh vô hướng
đếm hai lần), trên (a) toàn đồ thị bỏ kiểu (đơn, vô hướng, không self-loop) và (b) đồ thị cảm sinh từ
từng metapath độ dài 2 (cùng định nghĩa như H²).
- **H_adj**: như H2GB. ≈1 nghĩa là trộn nhãn ngang ngẫu nhiên; <1 đồng nhãn; >1 dị nhãn.
- **h_class** (Lim et al. 2021, class-insensitive homophily): (1/(C−1)) Σ_k max(0, h_k − |C_k|/n), với
  h_k = Nsym[k,k]/D_k và |C_k|/n là tỷ lệ lớp k trong các node của phạm vi. 0 = không đồng nhãn.
- **LI** (Platonov et al. 2023, label informativeness theo cạnh): I(y_u; y_v)/H(y_v)
  = 2 − H(Nsym/2|E|) / H(D/2|E|). 0 = nhãn láng giềng không cho thông tin gì về nhãn node.
- **lift₊ theo bậc** (`lift_deg`): (Nsym[+,+]/D₊) / (D₊/2|E|) — tỷ lệ láng giềng dương của các node
  dương so với kỳ vọng theo mô hình cấu hình (giữ bậc). >1: phisher gom lại.
- **lift₊ theo node** (`lift_node`): trung bình trên các node dương của (số láng giềng dương / bậc),
  chia cho tỷ lệ node dương trong phạm vi.
- **Cận PU**: `labeled` = chỉ node có nhãn; `benign` = node không nhãn coi là âm tính. `benign*` =
  dataset không có node không nhãn (nhãn gốc đã coi mọi node không nhãn là âm tính), chỉ có một cận.
- **CI 95%**: bootstrap theo node (Poisson, `--n-boot` lần); mỗi node mang theo toàn bộ ego của nó.
  CI phản ánh độ bất định do mẫu node, không do cấu trúc đồ thị.
- **Null / p**: hoán vị nhãn giữa các node trong phạm vi (tách theo kiểu node), giữ nguyên cấu trúc
  và bậc (`--n-perm`, `--n-perm-metapath` lần). `_null` = trung bình null; `_p` = p hai phía.
  Đây là phép thử "dị nhãn có vượt mức do mất cân bằng lớp tạo ra không".
- **Biến thể `deg<=K`** (với `--hub-cap K`): bỏ mọi cạnh chạm node có bậc > K, để kiểm tra kết quả
  không do vài hub chi phối.
- **Metapath trong Bước 0** mặc định có thêm quan hệ ngược (`rev_…`), để bắt được mẫu
  account → X ← account (nhiều phisher cùng gửi tiền vào một sàn). Bảng 2 (H²) giữ cách cũ, chỉ theo
  chiều cạnh, trừ khi có `--add-reverse`. `--step0-directed` tắt quan hệ ngược ở Bước 0.
- **g0_summary.md**: metapath "gom phisher" = lift₊ theo node có CI dưới > 1, lớn hơn null, và
  p < 0.05. Không dùng lift₊ theo bậc làm tiêu chí vì nó bị chặn trên bởi 2|E|/D₊ khi phisher chiếm
  phần lớn bậc. "Khác biệt giữa các meta-relation" = CI của LI hoặc h_class giữa hai metapath không
  chồng nhau. Đây là tín hiệu để thảo luận ở cổng G0, không thay cho đánh giá của nhóm.
"""


def discover(root, ext_map):
    names = []
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d)
        if not os.path.isdir(p):
            continue
        if os.path.exists(os.path.join(p, "graph.npz")):
            names.append(d)
        elif os.path.exists(os.path.join(p, "types.npz")):
            if d in ext_map:
                names.append(d)
            else:
                log(f"! bỏ qua {d}: chỉ có types.npz, thêm --ext {d}=<BASE> để dùng graph của BASE")
    return names


def to_jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, float) and math.isnan(o):
        return None
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="thư mục chứa các thư mục dataset")
    ap.add_argument("--out", default="stats_out", help="thư mục đầu ra")
    ap.add_argument("--datasets", nargs="*", help="chỉ chạy các dataset này (mặc định: tất cả)")
    ap.add_argument("--ext", action="append", default=[],
                    help="NAME=BASE: dataset NAME chỉ có types.npz, dùng graph.npz của BASE "
                         "(mặc định EthereumExt=MulDiGraph)")
    ap.add_argument("--type-names", help="file JSON tên kiểu: {\"node_type_names\": [...], "
                                         "\"edge_type_names\": [...]} hoặc {\"<dataset>\": {...}}")
    ap.add_argument("--pos-label", type=int, default=1, help="giá trị nhãn lớp dương/fraud (mặc định 1)")
    ap.add_argument("--split", default="70,10,20",
                    help="tỷ lệ split (mặc định 70,10,20 như Mục 6.2 của đề xuất)")
    ap.add_argument("--node-time-source", choices=["first_edge", "node_time"], default="first_edge",
                    help="thời điểm xuất hiện của node cho split inductive (mặc định: cạnh đầu tiên)")
    ap.add_argument("--min-pos", type=int, default=30,
                    help="số node dương tối thiểu để val/test được coi là dùng được")
    ap.add_argument("--save-splits", action="store_true", help="lưu split_inductive.npz cho từng dataset")
    ap.add_argument("--time-unit", action="append", default=[],
                    help="NAME=s|ms|us|raw: ép đơn vị thời gian cho một dataset (vd EthereumS=raw)")
    ap.add_argument("--pu-bounds", default="labeled,benign",
                    help="cận PU cho Bước 0: labeled, benign hoặc cả hai (mặc định)")
    ap.add_argument("--n-boot", type=int, default=100, help="số lần bootstrap theo node (0 = bỏ CI)")
    ap.add_argument("--n-perm", type=int, default=99,
                    help="số lần hoán vị cho mức toàn đồ thị (p nhỏ nhất = 1/(n+1))")
    ap.add_argument("--n-perm-metapath", type=int, default=49,
                    help="số lần hoán vị cho mỗi metapath (≥ 39 mới có thể đạt p < 0.025)")
    ap.add_argument("--step0-directed", action="store_true",
                    help="Bước 0 chỉ dùng metapath theo chiều cạnh (mặc định có thêm quan hệ ngược)")
    ap.add_argument("--step0-max-metapaths", type=int, default=30,
                    help="chỉ tính Bước 0 cho N metapath nhiều đường đi nhất")
    ap.add_argument("--step0-per-middle", type=int, default=0,
                    help="thêm N metapath lớn nhất của mỗi kiểu node trung gian (0 = tắt); bỏ bản soi gương")
    ap.add_argument("--hub-cap", type=int, default=0,
                    help="thêm biến thể bỏ cạnh chạm node có bậc > K (0 = không)")
    ap.add_argument("--skip-step0", action="store_true", help="bỏ qua Bước 0")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--task-types", nargs="*", help="kiểu node làm đầu mút metapath (tên hoặc id)")
    ap.add_argument("--metapath-mode", choices=["auto", "exact", "paths"], default="auto")
    ap.add_argument("--max-pairs", type=float, default=5e7,
                    help="chế độ auto: dùng exact khi số đường đi ≤ ngưỡng này")
    ap.add_argument("--add-reverse", action="store_true", help="thêm quan hệ ngược khi liệt kê metapath")
    ap.add_argument("--skip-metapath", action="store_true", help="bỏ qua MLH/H² (nhanh hơn)")
    ap.add_argument("--skip-unique", action="store_true", help="bỏ qua đếm cặp (src,dst) duy nhất")
    ap.add_argument("--topk", type=int, default=100, help="số hub cho top_degree (mặc định 100)")
    ap.add_argument("--topk-metapath", type=int, default=25)
    ap.add_argument("--no-fig", action="store_true", help="không vẽ hình")
    args = ap.parse_args(argv)

    ext_map = {"EthereumExt": "MulDiGraph"}
    for e in args.ext:
        k, _, v = e.partition("=")
        ext_map[k.strip()] = v.strip()
    ratios = np.array([float(x) for x in args.split.split(",")])
    args.split_ratios = ratios / ratios.sum()
    units = {"s": 1, "ms": 1000, "us": 1_000_000, "raw": None}
    args.time_unit_map = {}
    for e in args.time_unit:
        k, _, v = e.partition("=")
        if v.strip() not in units:
            sys.exit(f"--time-unit {e}: đơn vị phải là một trong {list(units)}")
        args.time_unit_map[k.strip()] = units[v.strip()]
    args.pu_bounds = [b.strip() for b in args.pu_bounds.split(",") if b.strip()]
    args.n_perm_scope = args.n_perm
    names_cfg = {}
    if args.type_names:
        with open(args.type_names, encoding="utf-8") as f:
            names_cfg = json.load(f)
    if not HAS_MPL and not args.no_fig:
        log("! chưa cài matplotlib — chỉ xuất bảng, không vẽ hình")
    if not HAS_SCIPY and args.metapath_mode != "paths":
        log("! chưa cài scipy — metapath sẽ dùng chế độ 'paths'")

    names = args.datasets or discover(args.root, ext_map)
    if not names:
        sys.exit(f"Không tìm thấy dataset nào trong {args.root}")
    os.makedirs(args.out, exist_ok=True)

    all_stats = []
    template = {}
    for nm in names:
        log(f"== {nm}")
        try:
            g = load_dataset(nm, args.root, ext_map, names_cfg)
            log(f"  N={g.N:,}  E={g.E:,}  node types={g.T}  nhãn={g.label_level} C={g.C}")
            S = analyze(g, args, os.path.join(args.out, nm))
            all_stats.append(S)
            if S.get("type_names_missing"):
                template[nm] = {"node_type_names": list(g.nt_names)}
                log(f"  ! {nm}: chưa có tên kiểu node — điền type_names_template.json rồi chạy lại với --type-names")
            del g
        except Exception as ex:
            log(f"!! {nm} lỗi: {ex}")
            import traceback
            traceback.print_exc()

    # ---------- bảng tổng hợp
    t1 = []
    for s in all_stats:
        nf = s["node_feat_dim"] or "–"
        ef = s["edge_feat_dim"] or "–"
        C = len(s["classes"])
        t1.append({
            "Dataset": s["dataset"],
            "#Nodes (types)": f"{fmt_int(s['n_nodes'])} ({s['n_node_types']})",
            "#Edges (types)": f"{fmt_int(s['n_edges'])} ({s['n_edge_types']})",
            "#Feat (node/edge)": f"{nf}/{ef}",
            "% Labeled": f"{s['pct_labeled']:.2f}" + ("*" if s["pct_labeled"] >= 99.999 else ""),
            "#C (ratio)": f"{C} ({s['imbalance']})" if C == 2 else str(C),
            "Multi-edge": f"{s['multi_edge_ratio']:.2f}" if "multi_edge_ratio" in s else "–",
            "Self-loop %": f"{s['self_loop_pct']:.2f}",
            "Time span": f"{s['time_min']} → {s['time_max']}" if "time_min" in s else "–",
            "Split (inductive)": (f"{s['split']} | val/test pos {s.get('ind_val_pos', '–')}/{s.get('ind_test_pos', '–')}"
                                  + ("" if s.get("ind_usable", True) else " ⚠")) if "time_min" in s else "–",
            "Leak: % test seen in train": fmt_f(s.get("pct_test_nodes_seen_in_train"), 2),
        })
    cols1 = list(t1[0].keys()) if t1 else []
    write_table(t1, cols1, os.path.join(args.out, "table1_overview"),
                "Statistics of datasets. #C is the number of classes, with imbalance ratios for binary "
                "classification. * all nodes labeled: unlabeled nodes were set to the negative class in the "
                "source (PU benign bound). ⚠ val or test split has fewer positives than --min-pos.")
    t2 = [{
        "Dataset": s["dataset"],
        "H_edge": fmt_f(s.get("h_edge")), "H_node": fmt_f(s.get("h_node")), "H_adj": fmt_f(s.get("h_adj")),
        "MLH (mean)": fmt_f(s.get("mlh_mean")), "H² (mean)": fmt_f(s.get("h2_mean")),
        "H² (max)": fmt_f(s.get("h2_max")), "#metapaths": s.get("n_metapaths", "–"),
        "Type entropy": fmt_f(s.get("type_entropy"), 3), "Rel. entropy": fmt_f(s.get("rel_entropy"), 3),
        "mode": s.get("modes", "–"),
    } for s in all_stats]
    cols2 = list(t2[0].keys()) if t2 else []
    write_table(t2, cols2, os.path.join(args.out, "table2_heterophily"),
                "Heterophily measures. Values near 0 indicate homophily; around or above 1 indicate heterophily.")

    # ---------- Bảng 3: Bước 0 ở mức toàn đồ thị
    def ci(r, k, nd=3):
        v, lo, hi = r.get(k, float("nan")), r.get(k + "_lo", float("nan")), r.get(k + "_hi", float("nan"))
        if v is None or math.isnan(v):
            return "–"
        s_ = f"{v:.{nd}f}"
        if not math.isnan(lo):
            s_ += f" [{lo:.{nd}f}, {hi:.{nd}f}]"
        p = r.get(k + "_p", float("nan"))
        if p is not None and not math.isnan(p):
            s_ += f" (p={p:.2g})"
        return s_
    t3 = []
    for s in all_stats:
        for r in s.get("step0", []):
            t3.append({"Dataset": s["dataset"], "Bound": r["bound"], "Variant": r["variant"],
                       "#pos nodes": r["n_pos_nodes"], "H_adj": ci(r, "h_adj"), "h_class (Lim)": ci(r, "h_class"),
                       "LI": ci(r, "li"), "lift₊ (deg)": ci(r, "lift_deg", 2), "lift₊ (node)": ci(r, "lift_node", 2)})
    if t3:
        write_table(t3, list(t3[0].keys()), os.path.join(args.out, "table3_step0"),
                    "Step 0 imbalance-adjusted measures on the type-agnostic graph, with 95% node-bootstrap CI "
                    "and two-sided label-permutation p-values.")
    # ---------- tóm tắt G0
    lines = ["# Tín hiệu cho cổng G0 (giả thuyết H1)\n",
             "Tiêu chí (Mục 5): H1 bị bác bỏ nếu h_class và LI gần như bằng nhau trên mọi meta-relation, "
             "ổn định qua hai cận PU. 'Gom phisher' = lift₊ theo node có CI dưới > 1, lớn hơn null hoán vị, "
             "và p < 0.05. Metapath có `rev_` đi ngược chiều cạnh (vd account → sàn ← account: các "
             "tài khoản cùng gửi tiền vào một sàn). Cột chi tiết ở `<dataset>/step0_measures.csv`.\n"]
    for s in all_stats:
        if not s.get("g0"):
            continue
        lines.append(f"\n## {s['dataset']}\n")
        for b, v in s["g0"].items():
            lines.append(f"- **{b}**: {v['n_metapaths']} metapath; khác biệt rõ giữa các meta-relation: "
                         f"{'có' if v['differs'] else 'không'}; metapath gom phisher: "
                         + (", ".join(f"`{x}`" for x in v["gathering"]) if v["gathering"] else "không có"))
        consistent = [x for x in set.intersection(*[set(v["gathering"]) for v in s["g0"].values()])] \
            if s["g0"] else []
        lines.append(f"- Ổn định qua mọi cận PU: " + (", ".join(f"`{x}`" for x in consistent) if consistent
                                                       else "không có metapath nào"))
    with open(os.path.join(args.out, "g0_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if template:
        with open(os.path.join(args.out, "type_names_template.json"), "w", encoding="utf-8") as f:
            json.dump(template, f, indent=2, ensure_ascii=False)
    with open(os.path.join(args.out, "stats_all.json"), "w", encoding="utf-8") as f:
        json.dump(all_stats, f, indent=2, ensure_ascii=False, default=to_jsonable)
    with open(os.path.join(args.out, "NOTES.md"), "w", encoding="utf-8") as f:
        f.write(NOTES)
    if HAS_MPL and not args.no_fig:
        try:
            fig_map(os.path.join(args.out, "dataset_map.png"), all_stats, ext_map)
        except Exception as ex:
            log(f"! lỗi vẽ dataset_map: {ex}")
    log(f"Xong. Kết quả ở {os.path.abspath(args.out)}")


if __name__ == "__main__":
    main()