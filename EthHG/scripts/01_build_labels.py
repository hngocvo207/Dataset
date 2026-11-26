#!/usr/bin/env python3
"""Bước 1: chuẩn hoá và hợp nhãn thành labels/labels.csv.

Cột: address, label_type, sources, first_listed.
first_listed (v0.5, D3): chỉ có cho địa chỉ ScamSniffer nằm trong blacklist/archive/ (2022-05-31 .. 2023-01-09),
lấy từ labels/raw/scamsniffer/archive_first_listed_<commit>.csv do 01c_scamsniffer_first_listed.py tạo. Các địa chỉ
khác để trống: lịch sử git chỉ cho biết chúng lên danh sách trước 02/12/2023. MulDiGraph, B4E, poisoning: để trống.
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

    listed_csv = RAW / "scamsniffer" / f"archive_first_listed_{commit}.csv"
    if not listed_csv.exists():
        raise SystemExit(f"Thiếu {listed_csv.name}: chạy scripts/01c_scamsniffer_first_listed.py trước")
    with listed_csv.open() as fh:
        first_listed = {r["address"]: r["first_listed"] for r in csv.DictReader(fh)}
    qc["first_listed"] = {"file": listed_csv.name,
                          "sha256": hashlib.sha256(listed_csv.read_bytes()).hexdigest()}

    out = ROOT / "labels" / "labels.csv"
    counts = {}
    with out.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["address", "label_type", "sources", "first_listed"])
        for address in sorted(set().union(*members.values())):
            names = [n for n in sources if address in members[n]]
            label_type = "phish" if any(sources[n][0] == "phish" for n in names) else "poisoning"
            listed = first_listed.get(address, "") if "scamsniffer" in names else ""
            writer.writerow([address, label_type, "|".join(names), listed])
            counts[label_type] = counts.get(label_type, 0) + 1
            if listed:
                counts["scamsniffer_with_first_listed"] = counts.get("scamsniffer_with_first_listed", 0) + 1

    qc["merged_by_label_type"] = counts
    qc["overlap"] = {f"{a}&{b}": len(members[a] & members[b]) for a, b in itertools.combinations(sources, 2)}
    qc["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (ROOT / "qc").mkdir(exist_ok=True)
    (ROOT / "qc" / "labels.json").write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(qc, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
