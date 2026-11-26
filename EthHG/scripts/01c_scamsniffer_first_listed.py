#!/usr/bin/env python3
"""Bước 1c (SOP v0.5, quyết định D3, PROCESS_LOG #53): ngày lên danh sách của địa chỉ ScamSniffer.

Lịch sử git của scamsniffer/scam-database bắt đầu 02/12/2023, nhưng thư mục blacklist/archive/ của commit đầu tiên
đã có file theo ngày từ 2022-05-31. Trường "address" của các file này có dữ liệu tới 2023-01-09, sau đó chỉ còn domain.
Script lấy ngày SỚM NHẤT một địa chỉ xuất hiện trong archive, tại đúng commit đã dùng cho nhãn
(labels/raw/scamsniffer/commit.txt), và ghi labels/raw/scamsniffer/archive_first_listed_<commit>.csv.

Địa chỉ không có trong archive: first_listed để trống. Nếu archive đủ, các địa chỉ này lên danh sách trong khoảng
2023-01-10 .. 2023-12-02; đây là giả định, chưa kiểm chứng (ghi trong qc_report.md).

Dùng:
  git clone https://github.com/scamsniffer/scam-database.git /tmp/scam-database
  python scripts/01c_scamsniffer_first_listed.py /tmp/scam-database
"""
import csv
import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "labels" / "raw" / "scamsniffer"
ADDRESS = re.compile(r"^0x[0-9a-f]{40}$")
NAME = re.compile(r"^blacklist/archive/(\d{4}-\d{2}-\d{2})\.json$")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    repo = pathlib.Path(sys.argv[1])
    commit = (OUT_DIR / "commit.txt").read_text().strip()
    files = [f for f in git(repo, "ls-tree", "-r", "--name-only", commit, "blacklist/archive").decode().splitlines()
             if NAME.match(f)]
    first = {}
    per_file = {}
    for f in sorted(files):
        day = NAME.match(f).group(1)
        try:
            data = json.loads(git(repo, "show", f"{commit}:{f}"))
        except json.JSONDecodeError:
            per_file[day] = "bad_json"
            continue
        n = 0
        for a in data.get("address") or []:
            a = str(a).strip().lower()
            if ADDRESS.match(a):
                n += 1
                first.setdefault(a, day)
        per_file[day] = n

    labels_json = OUT_DIR / f"all_{commit}.json"
    in_all = {str(a).strip().lower() for a in json.loads(labels_json.read_text())["address"]}
    out = OUT_DIR / f"archive_first_listed_{commit}.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["address", "first_listed", "in_all_json"])
        for a, d in sorted(first.items(), key=lambda x: (x[1], x[0])):
            w.writerow([a, d, a in in_all])
    days_with_addr = sorted(d for d, n in per_file.items() if isinstance(n, int) and n > 0)
    report = {
        "commit": commit,
        "archive_files": len(files),
        "archive_days_with_addresses": len(days_with_addr),
        "first_day_with_addresses": days_with_addr[0] if days_with_addr else None,
        "last_day_with_addresses": days_with_addr[-1] if days_with_addr else None,
        "unique_addresses": len(first),
        "in_all_json": sum(1 for a in first if a in in_all),
        "all_json_addresses": len({a for a in in_all if ADDRESS.match(a)}),
        "csv": out.name,
        "csv_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
    }
    (ROOT / "qc" / "01c_scamsniffer_first_listed.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
