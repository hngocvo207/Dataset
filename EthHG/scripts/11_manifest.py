#!/usr/bin/env python3
"""Gộp manifest.json cho cửa sổ chính (SOP Mục 6): nguồn, cửa sổ, tham số, nhãn, số dòng, chi phí, hash.

Đọc config_main.yaml, qc/*.json, runs_<dataset>.jsonl, maps/ và graph/v1/main/. Không gọi BigQuery.
Chi phí tính theo GB bị tính phí trong runs_*.jsonl × đơn giá niêm yết; chưa đối chiếu trang billing, và không gồm
các truy vấn chạy bằng `bq query` hay `bq load`.
  python scripts/11_manifest.py
"""
import collections
import datetime
import hashlib
import json
import pathlib
import subprocess

import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]
GRAPH = HERE / "graph" / "v1" / "main"
USD_PER_TIB = 6.25


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def qc(name):
    return json.loads((HERE / "qc" / name).read_text())


def main():
    cfg = yaml.safe_load((HERE / "config_main.yaml").read_text())
    ds = cfg["dataset"]
    runs = [json.loads(x) for x in (HERE / f"runs_{ds}.jsonl").read_text().splitlines() if x.strip()]
    by_day = collections.defaultdict(lambda: [0, 0.0])
    last = {}
    for r in runs:
        d = by_day[r["finished_at"][:10]]
        d[0] += 1
        d[1] += r["gb_billed"]
        last[r["file"]] = {k: r.get(k) for k in ("job_id", "finished_at", "sql_sha256", "gb_billed")}
    total = sum(r["gb_billed"] for r in runs)
    frozen = {}
    for line in (HERE / "qc" / "freeze_v1_hashes.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            h, f = line.split()
            frozen[f] = {"sha256": h, "unchanged": sha(HERE / f) == h}
    q, v = qc(f"09q_qc_{ds}.json")[0], qc(f"09h_verify_parquet_{ds}.json")
    blk = qc(f"02d_block_range_{ds}.json")[0]
    files = {}
    for d in sorted(p for p in GRAPH.iterdir() if p.is_dir()):
        fs = list(d.glob("*.parquet"))
        files[d.name] = {"files": len(fs), "bytes": sum(f.stat().st_size for f in fs)}
    git = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    m = {
        "name": "EthHG", "version": cfg["version"], "window": "main",
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "git_parent_commit": git,
        "source": {"chain_data": cfg["params"]["SRC"], "project": cfg["project"], "location": "US",
                   "trial_expires": "2027-02", "budget_alert": "50.000 VND"},
        "time_window": {"T0": cfg["params"]["T0"], "T1": cfg["params"]["T1"], **blk},
        "params": cfg["params"],
        "param_changes": "PROCESS_LOG_EthHG.md (#14–#56); ngưỡng đóng băng sau 7f vòng 3 (#55)",
        "labels": {
            **qc("labels.json"),
            "origins": {
                "scamsniffer": {"url": "https://github.com/scamsniffer/scam-database", "license": "GPL-3.0",
                                "downloaded": "2026-11-03"},
                "poisoning": {"url": "https://kilthub.cmu.edu/articles/dataset/"
                                     "Blockchain_Address_Poisoning_Companion_Dataset_/29212703/1",
                              "license": "CC BY-NC-ND 4.0", "downloaded": "2026-11-03",
                              "extract_report": json.loads((HERE / "labels/raw/poisoning/extract_report.json")
                                                           .read_text())},
                "entity_labels": {"brianleect/etherscan-labels": "923aba7", "dawsbot/eth-labels": "d9b21ae",
                                  "license": "nguồn gốc Etherscan, chưa xác minh điều khoản"}},
        },
        "rows": {"bigquery": {"nodes": q["q5_nodes"], "edges": q["n_edges"], "edges_clean": q["n_edges_clean"]},
                 "parquet": {k: v[k] for k in ("nodes", "edges", "edges_clean", "edges_junk", "labels")},
                 "match": v["ok"]},
        "parquet_files": files,
        "bigquery_usage": {
            "runs": len(runs), "gb_billed": round(total, 1),
            "usd_list_price": round(total * 1e9 / 2**40 * USD_PER_TIB, 2), "usd_per_tib": USD_PER_TIB,
            "note": "Tính từ runs_*.jsonl, chưa đối chiếu billing; chưa trừ miễn phí 1 TiB/tháng và tín dụng.",
            "by_day_utc": {k: {"runs": a, "gb_billed": round(b, 1)} for k, (a, b) in sorted(by_day.items())}},
        "last_run_per_sql": dict(sorted(last.items())),
        "frozen_files": frozen,
        "maps_after_stage_c": {f"maps/{f}": sha(HERE / "maps" / f)
                               for f in ("method_groups.csv", "contract_clusters.csv")},
    }
    (HERE / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({"runs": len(runs), "gb": m["bigquery_usage"]["gb_billed"],
                      "usd": m["bigquery_usage"]["usd_list_price"], "files": files,
                      "frozen_ok": all(x["unchanged"] for x in frozen.values()), "match": v["ok"]}, indent=1))


if __name__ == "__main__":
    main()
