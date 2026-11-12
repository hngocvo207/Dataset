#!/usr/bin/env python3
"""Bước 2: ước lượng mật độ nhãn theo tháng bằng dữ liệu đã có, không cần tải thêm.

Đầu vào: labels_phish.csv, giao dịch phisher của B4E, đồ thị MulDiGraph.
Đầu ra:  labels/label_density.csv và 5 cửa sổ 12 tháng tốt nhất.

Giới hạn: B4E dừng ở 02/2022 và MulDiGraph dừng ở 01/2019, nên hoạt động của nhãn sau các mốc
này không được đếm. Con số là ước lượng để mentor duyệt, không phải số đo trên toàn chuỗi.
"""
import collections
import csv
import datetime as dt
import gzip
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATASET = ROOT.parents[1]
WINDOW_MONTHS = 12


def main():
    csv.field_size_limit(10**9)
    with open(ROOT / "labels" / "labels_phish.csv") as f:
        labels = {row["address"] for row in csv.DictReader(f)}

    active = collections.defaultdict(set)
    for name in ["phisher_transaction_in.csv", "phisher_transaction_out.csv"]:
        with open(DATASET / "raw" / "B4E" / name) as f:
            for row in csv.reader(f):
                sender, receiver, ts = row[5].lower(), row[6].lower(), int(row[11])
                month = dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m")
                for address in (sender, receiver):
                    if address in labels:
                        active[month].add(address)

    graph = np.load(DATASET / "heterogenous" / "MulDiGraph" / "graph.npz", allow_pickle=False)
    with gzip.open(DATASET / "heterogenous" / "MulDiGraph" / "addresses.txt.gz", "rt") as f:
        addresses = [line.strip().lower() for line in f]
    is_label = np.array([a in labels for a in addresses])
    months = np.array(graph["edge_time"], dtype="datetime64[s]").astype("datetime64[M]").astype(int)
    for nodes in (graph["src"], graph["dst"]):
        mask = is_label[nodes]
        for month, node in np.unique(np.stack([months[mask], nodes[mask]], axis=1), axis=0):
            active[str(np.datetime64(int(month), "M"))].add(addresses[int(node)])

    first, last = min(active), max(active)
    axis = [str(m) for m in np.arange(np.datetime64(first), np.datetime64(last) + np.timedelta64(1, "M"))]
    counts = [len(active.get(m, ())) for m in axis]
    with open(ROOT / "labels" / "label_density.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["month", "active_labeled"])
        writer.writerows(zip(axis, counts))

    windows = [(sum(counts[i:i + WINDOW_MONTHS]), axis[i], axis[i + WINDOW_MONTHS - 1])
               for i in range(len(axis) - WINDOW_MONTHS + 1)]
    for total, start, end in sorted(windows, reverse=True)[:5]:
        print(f"{start} -> {end}: tổng trượt {total}")


if __name__ == "__main__":
    main()
