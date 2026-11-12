#!/usr/bin/env python3
"""Bước 1 của SOP: chuẩn hoá và hợp nhãn phishing.

Đầu vào:  labels/raw/phisher_account_{muldi,b4e}.txt
Đầu ra:   labels/labels_phish.csv (address, sources), labels/labels_qc.json

Khi có SPN: thêm một dòng vào SOURCES, chạy lại, rồi làm theo Bước 1 của SOP.
"""
import csv
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT.parent / "labels" / "raw"
SOURCES = {
    "muldi": RAW / "phisher_account_muldi.txt",
    "b4e": RAW / "phisher_account_b4e.txt",
}
ADDRESS = re.compile(r"^0x[0-9a-f]{40}$")


def main():
    sources_of = {}
    qc = {"sources": {}}
    for name, path in SOURCES.items():
        lines = [x.strip() for x in path.read_text(errors="replace").splitlines()]
        lines = [x for x in lines if x]
        lowered = [x.lower() for x in lines]
        valid = {x for x in lowered if ADDRESS.match(x)}
        invalid = sorted({x for x in lowered if not ADDRESS.match(x)})
        for address in valid:
            sources_of.setdefault(address, set()).add(name)
        qc["sources"][name] = {
            "file": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "lines": len(lines),
            "unique_valid": len(valid),
            "invalid_lines": sum(1 for x in lowered if not ADDRESS.match(x)),
            "invalid_examples": invalid[:10],
            "duplicate_lines_after_lowercase": len(lowered) - len(set(lowered)),
        }

    out = ROOT / "labels" / "labels_phish.csv"
    with out.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["address", "sources"])
        for address in sorted(sources_of):
            writer.writerow([address, "|".join(sorted(sources_of[address]))])

    counts = {}
    for names in sources_of.values():
        key = "|".join(sorted(names))
        counts[key] = counts.get(key, 0) + 1
    qc["merged_unique"] = len(sources_of)
    qc["by_source_set"] = counts
    qc["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (ROOT / "labels" / "labels_qc.json").write_text(json.dumps(qc, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(qc, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
