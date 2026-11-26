#!/usr/bin/env python3
"""Bước 9h (SOP v0.5): kiểm graph/v1/<cửa sổ>/ sau khi tải từ GCS về máy, bằng DuckDB.

So số dòng với qc/09q_qc_<dataset>.json (đo trên BigQuery), kiểm node_id duy nhất, mọi đầu mút cạnh có trong nodes,
và đủ cột theo maps/feature_policy.csv. edges (mọi cạnh) = edges_clean ∪ edges_junk (09g chỉ xuất hai phần này). Ghi qc/09h_verify_parquet_<dataset>.json.
  pip install duckdb
  python scripts/09h_verify_parquet.py graph/v1/main
"""
import csv
import json
import pathlib
import sys

import duckdb
import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / "graph" / "v1" / "main")
    cfg = yaml.safe_load(open(HERE / "config_main.yaml"))
    qc = json.loads((HERE / "qc" / f"09q_qc_{cfg['dataset']}.json").read_text())[0]
    con = duckdb.connect()
    for t in ("nodes", "edges_clean", "edges_junk", "labels"):
        con.execute(f"CREATE VIEW {t} AS SELECT * FROM read_parquet('{root / t}/*.parquet')")
    con.execute("CREATE VIEW edges AS SELECT * FROM edges_clean UNION ALL SELECT * FROM edges_junk")
    rep = {}
    rep["nodes"] = con.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
    rep["edges"] = con.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
    rep["edges_clean"] = con.execute("SELECT COUNT(*) FROM edges_clean").fetchone()[0]
    rep["edges_junk"] = con.execute("SELECT COUNT(*) FROM edges_junk").fetchone()[0]
    rep["labels"] = con.execute("SELECT COUNT(*) FROM labels").fetchone()[0]
    rep["match_bigquery"] = {"nodes": rep["nodes"] == qc["q5_nodes"], "edges": rep["edges"] == qc["n_edges"],
                             "edges_clean": rep["edges_clean"] == qc["n_edges_clean"]}
    rep["dup_node_id"] = con.execute("SELECT COUNT(*) - COUNT(DISTINCT node_id) FROM nodes").fetchone()[0]
    rep["edge_endpoint_not_in_nodes"] = con.execute(
        "SELECT COUNT(*) FROM edges e WHERE NOT EXISTS (SELECT 1 FROM nodes n WHERE n.address = e.src) "
        "OR NOT EXISTS (SELECT 1 FROM nodes n WHERE n.address = e.dst)").fetchone()[0]
    cols = {t: {r[0] for r in con.execute(f"DESCRIBE {t}").fetchall()} for t in ("nodes", "edges", "labels")}
    missing = [f"{r['file']}.{r['column']}" for r in csv.DictReader(open(HERE / "maps" / "feature_policy.csv"))
               if r["column"] not in cols[r["file"]] and r["column"] != "is_clean"]
    rep["columns_missing_vs_feature_policy"] = missing
    rep["ok"] = all(rep["match_bigquery"].values()) and rep["dup_node_id"] == 0 and \
        rep["edge_endpoint_not_in_nodes"] == 0 and not missing
    out = HERE / "qc" / f"09h_verify_parquet_{cfg['dataset']}.json"
    out.write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
