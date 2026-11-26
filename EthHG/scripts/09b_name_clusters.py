#!/usr/bin/env python3
"""Bước 9b (SOP v0.5): đặt tên cụm contract (quy tắc 8 của gán loại node) từ qc/09b_contract_clusters_<dataset>.json.

- Cụm khớp maps/cluster_rules.csv (interface đã kiểm bằng keccak256) được đặt tên tự động.
- 60 cụm lớn nhất chưa có tên: tra tên selector qua openchain (cần Internet) để người soát đặt tên tay trong cột
  cluster_name (để trống = không áp quy tắc 8, contract thành contract_other). Đặt tên tay chỉ theo interface, KHÔNG
  theo nhãn phishing (chống rò rỉ nhãn).
- Ghi maps/contract_clusters.csv và qc/09b_name_clusters_summary.json. Tải lên BigQuery (bảng phải tồn tại, kể cả rỗng):
   bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 --allow_quoted_newlines \\
     ethhg_shared.contract_clusters maps/contract_clusters.csv sighash_cluster:STRING,cluster_name:STRING,\\
n_contracts:INT64,rule:STRING,needs_review:BOOL,sample_addresses:STRING,selector_names:STRING
Nếu đã có maps/contract_clusters.csv với tên đặt tay, giữ nguyên tên tay (cột rule = manual).
  python scripts/09b_name_clusters.py [--offline]
"""
import argparse
import csv
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]
UA = {"User-Agent": "ethhg-sop/0.5 (research)"}


def names(selectors):
    out = {}
    for i in range(0, len(selectors), 100):
        url = "https://api.openchain.xyz/signature-database/v1/lookup?" + urllib.parse.urlencode(
            {"function": ",".join(selectors[i:i + 100]), "filter": "true"})
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            data = json.load(r)
        for sel, items in (data.get("result", {}).get("function") or {}).items():
            if items:
                out[sel] = items[0]["name"].split("(", 1)[0]
        time.sleep(0.5)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config_main.yaml"))
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    clusters = json.loads((HERE / "qc" / f"09b_contract_clusters_{cfg['dataset']}.json").read_text())
    rules = list(csv.DictReader(open(HERE / "maps" / "cluster_rules.csv")))
    out_path = HERE / "maps" / "contract_clusters.csv"
    manual = {}
    if out_path.exists():
        for r in csv.DictReader(open(out_path)):
            if r.get("rule") == "manual" and r.get("cluster_name"):
                manual[r["sighash_cluster"]] = r["cluster_name"]

    rows = []
    for c in clusters:
        sels = set((c.get("sighashes_sorted") or "").split(","))
        name, rule, review = "", "", "false"
        if c["sighash_cluster"] in manual:
            name, rule = manual[c["sighash_cluster"]], "manual"
        else:
            for r in rules:
                all_of = [s for s in r["all_of"].split(";") if s]
                any_of = [s for s in r["any_of"].split(";") if s]
                if all(s in sels for s in all_of) and (not any_of or any(s in sels for s in any_of)):
                    name, rule, review = r["cluster_name"], f"iface:{r['note']}", r["needs_review"]
                    break
        rows.append({"sighash_cluster": c["sighash_cluster"], "cluster_name": name, "n_contracts": c["n_contracts"],
                     "rule": rule, "needs_review": review if name else "true",
                     "sample_addresses": c.get("sample_addresses", ""), "selector_names": ""})

    if not args.offline:
        unnamed = [r for r in rows if not r["cluster_name"]][:60]
        allsel = sorted({s for c in clusters if c["sighash_cluster"] in {u["sighash_cluster"] for u in unnamed}
                         for s in (c.get("sighashes_sorted") or "").split(",") if s})
        try:
            nm = names(allsel)
        except Exception as e:  # noqa: BLE001
            print("openchain lỗi:", e, file=sys.stderr)
            nm = {}
        by_id = {c["sighash_cluster"]: c for c in clusters}
        for u in unnamed:
            sels = [s for s in (by_id[u["sighash_cluster"]].get("sighashes_sorted") or "").split(",") if s]
            u["selector_names"] = ";".join(nm.get(s, s) for s in sels)[:1000]

    with out_path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else
                           ["sighash_cluster", "cluster_name", "n_contracts", "rule", "needs_review",
                            "sample_addresses", "selector_names"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    tot = sum(int(r["n_contracts"]) for r in rows)
    named = sum(int(r["n_contracts"]) for r in rows if r["cluster_name"])
    summary = {"clusters": len(rows), "contracts_in_clusters": tot, "contracts_named": named,
               "by_name": {n: sum(int(r["n_contracts"]) for r in rows if r["cluster_name"] == n)
                           for n in sorted({r["cluster_name"] for r in rows if r["cluster_name"]})}}
    (HERE / "qc" / "09b_name_clusters_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
