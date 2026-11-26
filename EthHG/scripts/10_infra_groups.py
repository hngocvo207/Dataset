#!/usr/bin/env python3
"""Bước 10 (chuẩn bị, SOP v0.5, D7): gom seed dương thành nhóm hạ tầng từ qc/09q_pos_shared_nb_<dataset>.json.

Hai seed dương cùng chạm một láng giềng không phải hub (contract drainer, ví gom tiền, ví cấp vốn...) thuộc cùng nhóm
(thành phần liên thông, union-find). Chỉ dùng để BÁO CÁO: AUPRC riêng cho dương ở test có / không có dương ở train
cùng nhóm. Không dùng làm đặc trưng, không dùng để chọn mô hình.
Ghi qc/10_infra_groups.csv (address, infra_group, group_size) và qc/10_infra_groups_summary.json.
"""
import argparse
import collections
import csv
import json
import pathlib

import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config_main.yaml"))
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    pairs = json.loads((HERE / "qc" / f"09q_pos_shared_nb_{cfg['dataset']}.json").read_text())
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    by_nb = collections.defaultdict(list)
    for p in pairs:
        by_nb[p["nb"]].append(p["pos"])
    for nb, ps in by_nb.items():
        for q in ps[1:]:
            union(ps[0], q)
    members = collections.defaultdict(list)
    for x in {p["pos"] for p in pairs}:
        members[find(x)].append(x)
    groups = sorted(members.values(), key=lambda g: (-len(g), min(g)))
    out = HERE / "qc" / "10_infra_groups.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["address", "infra_group", "group_size"])
        for gid, g in enumerate(groups):
            for a in sorted(g):
                w.writerow([a, gid, len(g)])
    sizes = [len(g) for g in groups]
    summary = {"pos_in_groups": sum(sizes), "groups": len(groups), "largest": sizes[:10],
               "shared_neighbors": len(by_nb)}
    (HERE / "qc" / "10_infra_groups_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
