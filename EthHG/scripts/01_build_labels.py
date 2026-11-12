#!/usr/bin/env python3
"""Bước 1: chuẩn hoá và hợp nhãn thành labels/labels.csv.

Cột: address, label_type, sources, first_listed.
first_listed để trống cho mọi nguồn hiện có. Toàn bộ địa chỉ ScamSniffer đã có từ commit đầu tiên
(02/12/2023), nên lịch sử git chỉ cho biết chúng lên danh sách trước ngày đó.
"""
import csv
import hashlib
import itertools
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "labels" / "raw"
ADDRESS = re.compile(r"^0x[0-9a-f]{40}$")
ZERO = "0x" + "0" * 40


def from_text(path):
    return path.read_text(errors="replace").splitlines()


def from_scamsniffer(path):
    return json.loads(path.read_text())["address"]


def load(raw_items):
    lines = [str(x).strip().lower() for x in raw_items if str(x).strip()]
    valid = {x for x in lines if ADDRESS.match(x)}
    had_zero = ZERO in valid
    valid.discard(ZERO)
    return valid, {
        "lines": len(lines),
        "unique_valid": len(valid),
        "zero_address_removed": had_zero,
        "invalid_lines": sum(1 for x in lines if not ADDRESS.match(x)),
        "duplicate_lines": len(lines) - len(set(lines)),
    }


def main():
    commit = (RAW / "scamsniffer" / "commit.txt").read_text().strip()
    sources = {
        "muldi": ("phish", RAW / "phisher_account_muldi.txt", from_text),
        "b4e": ("phish", RAW / "phisher_account_b4e.txt", from_text),
        "scamsniffer": ("phish", RAW / "scamsniffer" / f"all_{commit}.json", from_scamsniffer),
        "poisoning": ("poisoning", RAW / "poisoning" / "lookalike_addresses.txt", from_text),
    }
    qc = {"scamsniffer_commit": commit, "sources": {}}
    members = {}
    for name, (label_type, path, reader) in sources.items():
        members[name], stats = load(reader(path))
        stats.update(file=path.name, label_type=label_type,
                     sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        qc["sources"][name] = stats

    out = ROOT / "labels" / "labels.csv"
    counts = {}
    with out.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["address", "label_type", "sources", "first_listed"])
        for address in sorted(set().union(*members.values())):
            names = [n for n in sources if address in members[n]]
            label_type = "phish" if any(sources[n][0] == "phish" for n in names) else "poisoning"
            writer.writerow([address, label_type, "|".join(names), ""])
            counts[label_type] = counts.get(label_type, 0) + 1

    qc["merged_by_label_type"] = counts
    qc["overlap"] = {f"{a}&{b}": len(members[a] & members[b]) for a, b in itertools.combinations(sources, 2)}
    qc["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (ROOT / "qc").mkdir(exist_ok=True)
    (ROOT / "qc" / "labels.json").write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(qc, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
