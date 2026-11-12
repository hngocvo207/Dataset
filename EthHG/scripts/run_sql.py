#!/usr/bin/env python3
"""Chạy các file trong sql/ trên BigQuery: dry-run, báo chi phí, xác nhận, rồi mới chạy.

Ví dụ:
  python scripts/run_sql.py --dry-run sql/02a_label_activity.sql
  python scripts/run_sql.py --config config_oot2024.yaml sql/03c_ev_window.sql
"""
import argparse
import datetime
import hashlib
import json
import pathlib
import re
import sys

import yaml
from google.cloud import bigquery

HERE = pathlib.Path(__file__).resolve().parents[1]
PLACEHOLDER = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
USD_PER_TIB = 6.25


def fill(sql, params):
    names = set(PLACEHOLDER.findall(sql))
    missing = sorted(names - params.keys())
    if missing:
        raise SystemExit(f"Thiếu tham số: {missing}")
    empty = sorted(n for n in names if params[n] == "")
    if empty:
        raise SystemExit(f"Tham số chưa được chốt trong config: {empty}")
    return PLACEHOLDER.sub(lambda m: params[m.group(1)], sql)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--config", default=str(HERE / "config_main.yaml"))
    ap.add_argument("--dry-run", action="store_true", help="chỉ báo dung lượng, không chạy")
    ap.add_argument("--yes", action="store_true", help="bỏ qua bước xác nhận")
    ap.add_argument("--max-gb", type=float, default=4000, help="từ chối chạy nếu quét nhiều hơn mức này")
    ap.add_argument("--show", type=int, default=60, help="số dòng kết quả in ra")
    args = ap.parse_args()

    cfg = yaml.safe_load(open(args.config))
    client = bigquery.Client(project=cfg["project"], location="US")
    params = {k: "" if v is None else str(v) for k, v in cfg["params"].items()}
    params.update(P=cfg["project"], BUCKET=cfg["bucket"], DS=cfg["dataset"], SH=cfg["shared"], VER=cfg["version"])
    log_path = HERE / f"runs_{cfg['dataset']}.jsonl"

    total_gb = 0.0
    for name in args.files:
        path = pathlib.Path(name)
        sql = fill(path.read_text(), params)
        dry = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
        gb = dry.total_bytes_processed / 1e9
        total_gb += gb
        usd = dry.total_bytes_processed / 2**40 * USD_PER_TIB
        print(f"[{cfg['dataset']}] {path.name}: sẽ quét {gb:,.1f} GB (~${usd:,.2f})", flush=True)
        if args.dry_run:
            continue
        if gb > args.max_gb:
            raise SystemExit(f"Dừng: vượt --max-gb {args.max_gb:,.0f}.")
        if not args.yes and input("Chạy? [y/N] ").strip().lower() != "y":
            continue
        cap = int(dry.total_bytes_processed * 1.2) + 10**9
        job = client.query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
        rows = job.result()
        output = []
        if job.statement_type == "SELECT":
            output = [dict(r) for r in rows]
            for row in output[:args.show]:
                print("  ", {k: str(v) for k, v in row.items()}, flush=True)
            out = HERE / "qc" / f"{path.stem}_{cfg['dataset']}.json"
            out.parent.mkdir(exist_ok=True)
            out.write_text(json.dumps(output, default=str, ensure_ascii=False, indent=1) + "\n")
        rec = {
            "config": pathlib.Path(args.config).name,
            "file": path.name,
            "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
            "gb_processed": round(gb, 3),
            "gb_billed": round((job.total_bytes_billed or 0) / 1e9, 3),
            "job_id": job.job_id,
            "rows_affected": job.num_dml_affected_rows,
            "result_rows": len(output),
            "finished_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        with open(log_path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("   xong:", {k: rec[k] for k in ("gb_billed", "job_id")}, flush=True)
    if args.dry_run and len(args.files) > 1:
        print(f"Tổng: {total_gb:,.1f} GB (~${total_gb * 1e9 / 2**40 * USD_PER_TIB:,.2f})")


if __name__ == "__main__":
    sys.exit(main())
