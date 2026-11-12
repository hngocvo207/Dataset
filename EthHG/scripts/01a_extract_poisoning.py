#!/usr/bin/env python3
"""Trích địa chỉ giả mạo (lookalike) từ dump PostgreSQL của Tsuchiya et al., không cần cài PostgreSQL.

Logic giống guidance.ipynb của tác giả: với các cạnh tiny, zero-value hoặc counterfeit,
lookalike là người nhận khi người gửi là nạn nhân, và là người gửi trong trường hợp ngược lại.
"""
import gzip
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "labels" / "raw" / "poisoning"
COPY = re.compile(r"^COPY\s+\S+\s+\((.+)\)\s+FROM\s+stdin;")
FLAGS = ("tiny_transfer", "zero_value_transfer", "counterfeit_token_transfer")


def main():
    lookalike, victims = set(), set()
    rows = attacks = skipped = 0
    with gzip.open(ROOT / "address_poisoning_ethereum.sql.gz", "rt", errors="replace") as f:
        for line in f:
            match = COPY.match(line)
            if match:
                columns = [c.strip().strip('"') for c in match.group(1).split(",")]
                break
        else:
            raise SystemExit("Không tìm thấy khối COPY trong dump.")
        index = {name: i for i, name in enumerate(columns)}
        for line in f:
            if line.startswith("\\."):
                break
            parts = line.rstrip("\n").split("\t")
            rows += 1
            if len(parts) != len(columns):
                skipped += 1
                continue
            if not any(parts[index[flag]] == "t" for flag in FLAGS):
                continue
            attacks += 1
            sender = parts[index["topics_from_addr"]].strip().lower()
            receiver = parts[index["topics_to_addr"]].strip().lower()
            if parts[index["is_sender_victim"]] == "t":
                victims.add(sender)
                lookalike.add(receiver)
            else:
                victims.add(receiver)
                lookalike.add(sender)

    (ROOT / "lookalike_addresses.txt").write_text("\n".join(sorted(lookalike)) + "\n")
    report = {"rows": rows, "attack_rows": attacks, "malformed_rows": skipped,
              "lookalike_addresses": len(lookalike), "victim_addresses": len(victims),
              "both_lookalike_and_victim": len(lookalike & victims), "columns": columns}
    (ROOT / "extract_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
