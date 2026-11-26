#!/usr/bin/env python3
"""Điền N_NEG = SEED_NEG_RATIO × tổng eoa_usable_cohort của phish vào config, đọc từ qc/05a_count_pos_<dataset>.json.

Chạy ngay sau 05a và trước 05b (RUNBOOK_v0.5.md). Giữ nguyên các dòng khác của file config.
  python scripts/set_n_neg.py                      # config_main.yaml
  python scripts/set_n_neg.py --config config_oot2024.yaml
"""
import argparse
import json
import pathlib
import re

import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config_main.yaml"))
    args = ap.parse_args()
    path = pathlib.Path(args.config)
    cfg = yaml.safe_load(path.read_text())
    qc = HERE / "qc" / f"05a_count_pos_{cfg['dataset']}.json"
    rows = json.loads(qc.read_text())
    pos = sum(int(r["eoa_usable_cohort"]) for r in rows if r["label_type"] == "phish")
    ratio = int(cfg["params"]["SEED_NEG_RATIO"])
    n_neg = ratio * pos
    text = path.read_text()
    new, k = re.subn(r"^(\s*N_NEG:\s*)[^#\n]*(#.*)?$",
                     lambda m: f"{m.group(1)}{n_neg:<18} # = SEED_NEG_RATIO × {pos} seed dương (05a, set_n_neg.py)",
                     text, count=1, flags=re.M)
    if k != 1:
        raise SystemExit("Không tìm thấy dòng N_NEG trong config")
    path.write_text(new)
    print(f"seed dương = {pos}; N_NEG = {ratio} × {pos} = {n_neg} → {path.name}")


if __name__ == "__main__":
    main()
