#!/usr/bin/env python3
"""Chạy các file trong sql/ bằng DuckDB và ghi log vào runs.jsonl.

File có dòng `-- @per_day <phạm vi>` chạy một lần cho mỗi ngày, mỗi ngày ghi ra một Parquet.
Ngày đã có file được bỏ qua, nên có thể dừng rồi chạy lại mà không tải lại dữ liệu.
Phạm vi: window = [T0, T1), prewindow = [HISTORY_START, T0), history = [HISTORY_START, T1).

Ví dụ:
  python scripts/run_sql.py --dry-run sql/03a_tx_day.sql
  python scripts/run_sql.py sql/03a_tx_day.sql sql/03b_internal_day.sql
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys
import time

import duckdb
import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]
PLACEHOLDER = re.compile(r"\{([A-Z][A-Z0-9_]*)\}")
RETRIES = 4


def load_config(path):
    path = pathlib.Path(path).resolve()
    cfg = yaml.safe_load(path.read_text())
    work = (path.parent / cfg.get("workdir", ".")).resolve()
    params = {k: str(v) for k, v in cfg["params"].items()}
    params["WORK"] = str(work)
    return cfg, params, work


def fill(sql, params):
    missing = sorted(set(PLACEHOLDER.findall(sql)) - params.keys())
    if missing:
        raise SystemExit(f"Thiếu tham số: {missing}")
    return PLACEHOLDER.sub(lambda m: params[m.group(1)], sql)


def date_range(scope, params):
    start, end = {
        "window": (params["T0"], params["T1"]),
        "prewindow": (params["HISTORY_START"], params["T0"]),
        "history": (params["HISTORY_START"], params["T1"]),
    }[scope]
    day, end = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
    while day < end:
        yield day.isoformat()
        day += dt.timedelta(days=1)


def connect(database, cfg, params):
    con = duckdb.connect(database)
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute(f"SET s3_region='{params['S3_REGION']}'; SET threads={int(cfg.get('threads', 8))};")
    con.execute(f"SET temp_directory='{params['WORK']}/work/duckdb_tmp';")
    return con


def log_run(work, record):
    with open(work / "runs.jsonl", "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_day(con, template, params, out_dir, day):
    """Ghi vào file tạm rồi đổi tên, nên file đích luôn đầy đủ."""
    target = out_dir / f"date={day}.parquet"
    tmp = out_dir / f".date={day}.{os.getpid()}.tmp"
    sql = fill(template, {**params, "DAY": day, "OUT": str(tmp)})
    for attempt in range(RETRIES):
        cursor = con.cursor()
        try:
            cursor.execute(sql)
            os.replace(tmp, target)
            return day, "ok", None
        except duckdb.Error as err:
            if "No files found" in str(err):
                return day, "missing", None
            if attempt == RETRIES - 1:
                tmp.unlink(missing_ok=True)
                return day, "failed", str(err)[:300]
            time.sleep(5 * 2**attempt)
        finally:
            cursor.close()


def run_per_day(path, template, scope, output, cfg, params, work, dry_run):
    out_dir = work / output
    days = list(date_range(scope, params))
    todo = [d for d in days if not (out_dir / f"date={d}.parquet").exists()]
    print(f"{path.name}: {len(days)} ngày, còn {len(todo)} ngày cần chạy, ghi vào {output}/", flush=True)
    if dry_run or not todo:
        return True
    out_dir.mkdir(parents=True, exist_ok=True)
    con = connect(":memory:", cfg, params)
    started = time.time()
    results = []
    with cf.ThreadPoolExecutor(int(cfg.get("jobs", 4))) as pool:
        jobs = [pool.submit(run_day, con, template, params, out_dir, d) for d in todo]
        for i, job in enumerate(cf.as_completed(jobs), 1):
            results.append(job.result())
            if i % 10 == 0 or i == len(todo):
                rate = i / (time.time() - started)
                print(f"  {i}/{len(todo)}  còn khoảng {(len(todo) - i) / rate / 3600:.1f} giờ", flush=True)
    con.close()
    failed = [r for r in results if r[1] == "failed"]
    missing = [r[0] for r in results if r[1] == "missing"]
    log_run(work, {
        "file": path.name,
        "sql_sha256": hashlib.sha256(template.encode()).hexdigest(),
        "scope": scope,
        "days_ok": sum(r[1] == "ok" for r in results),
        "days_missing": missing,
        "days_failed": [r[0] for r in failed],
        "seconds": round(time.time() - started, 1),
        "finished_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    for day, _, err in failed:
        print(f"  LỖI {day}: {err}", file=sys.stderr)
    if missing:
        print(f"  Nguồn không có dữ liệu cho {len(missing)} ngày: {missing[:5]}", flush=True)
    if scope == "window" and missing:
        print("  LỖI: ngày trong cửa sổ không được phép thiếu dữ liệu.", file=sys.stderr)
        return False
    return not failed


def run_once(path, template, cfg, params, work, dry_run):
    sql = fill(template, params)
    if dry_run:
        print(f"{path.name}: sẽ chạy trên work/ethhg.duckdb")
        return True
    con = connect(str(work / "work" / "ethhg.duckdb"), cfg, params)
    started = time.time()
    result = con.execute(sql)
    rows = result.fetchall() if result.description else []
    names = [c[0] for c in result.description] if result.description else []
    con.close()
    shown = [dict(zip(names, row)) for row in rows[:20]]
    log_run(work, {
        "file": path.name,
        "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
        "result": shown,
        "seconds": round(time.time() - started, 1),
        "finished_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    print(f"{path.name}: xong sau {time.time() - started:.0f}s {shown}", flush=True)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    ap.add_argument("--dry-run", action="store_true", help="chỉ báo việc sẽ làm, không tải dữ liệu")
    args = ap.parse_args()

    cfg, params, work = load_config(args.config)
    (work / "work" / "duckdb_tmp").mkdir(parents=True, exist_ok=True)
    for name in args.files:
        path = pathlib.Path(name)
        template = path.read_text()
        scope = re.search(r"^-- @per_day (\w+)", template, re.M)
        output = re.search(r"^-- @output (\S+)", template, re.M)
        if scope and output:
            ok = run_per_day(path, template, scope.group(1), output.group(1), cfg, params, work, args.dry_run)
        else:
            ok = run_once(path, template, cfg, params, work, args.dry_run)
        if not ok:
            raise SystemExit(f"Dừng tại {path.name}. Chạy lại lệnh để thử lại các ngày lỗi.")


if __name__ == "__main__":
    main()
