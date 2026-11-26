#!/usr/bin/env python3
"""Bước 9a (SOP v0.5): dựng maps/method_groups.csv từ qc/09a_method_rank_<dataset>.json.

1. Lấy top-K methodId phủ METHOD_COVERAGE lượt gọi (09a_method_rank.sql đã cắt sẵn, kèm ít nhất 500 dòng đầu).
2. Tra chữ ký: maps/method_groups_seed.csv trước (selector đã biết, gồm họ approve/permit được thêm CHỦ ĐỘNG dù không lọt
   top-K, theo SOP 9a.4), rồi openchain (api.openchain.xyz), rồi 4byte.directory. Cần Internet, chạy trên server.
3. Gán nhóm theo tên hàm (quy tắc REGEX bên dưới, ưu tiên approve_permit > transfer > nft_ops > swap > deposit_withdraw).
   Một selector có nhiều chữ ký mà nhóm khác nhau, hoặc không tra được, hoặc khớp quy tắc "cần soát" → needs_review=true.
4. Ghi maps/method_groups.csv và qc/09a_method_groups_summary.json. Soát các dòng needs_review rồi tải lên BigQuery:
   bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 ethhg_shared.method_groups \\
     maps/method_groups.csv method_id:STRING,signature:STRING,method_group:STRING,source:STRING,n_calls:INT64,\\
rk:INT64,needs_review:BOOL,alt_signatures:STRING
MethodId không có trong bảng được 09e_edges.sql gán 'other'.
  python scripts/09a_method_groups.py [--offline]
"""
import argparse
import csv
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

import yaml

HERE = pathlib.Path(__file__).resolve().parents[1]
UA = {"User-Agent": "ethhg-sop/0.5 (research; contact via repo)"}

RULES = [  # (nhóm, regex trên tên hàm, cần soát)
    ("approve_permit", r"^(approve|increaseAllowance|decreaseAllowance|setApprovalForAll|permit\w*|\w*[Pp]ermit\w*)$", False),
    ("transfer", r"^(transfer|transferFrom|transferAndCall|safeTransferETH)$", False),
    ("nft_ops", r"^(safeTransferFrom|safeBatchTransferFrom|safeMint\w*|mint\w*|publicMint\w*|\w*[Mm]int)$", False),
    ("nft_ops", r"^(fulfill\w*Order\w*|fulfillAvailable\w*|matchOrders|matchAdvancedOrders|atomicMatch_)$", False),
    ("swap", r"^(swap\w*|exactInput\w*|exactOutput\w*|unoswap\w*|uniswapV3Swap\w*|clipperSwap\w*|fillOrderRFQ\w*|"
             r"sellTo\w*|transformERC20|fillOtcOrder\w*|sellEthForToken\w*|sellTokenForEth\w*)$", False),
    ("swap", r"^(execute|multicall)$", True),
    ("deposit_withdraw", r"^(deposit\w*|withdraw\w*|stake\w*|unstake\w*|redeem\w*|submit|wrap\w*|unwrap\w*|"
                         r"bridge\w*|depositETH\w*|requestWithdraw\w*)$", False),
    ("other", r"^(claim\w*|register\w*|commit|setApproval)$", True),
]


def classify(sig):
    name = sig.split("(", 1)[0]
    for group, rx, review in RULES:
        if re.match(rx, name):
            return group, review
    return "other", False


def lookup_openchain(selectors):
    out = {}
    for i in range(0, len(selectors), 100):
        chunk = selectors[i:i + 100]
        url = "https://api.openchain.xyz/signature-database/v1/lookup?" + urllib.parse.urlencode(
            {"function": ",".join(chunk), "filter": "true"})
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        for sel, items in (data.get("result", {}).get("function") or {}).items():
            out[sel] = [it["name"] for it in (items or []) if it.get("name")]
        time.sleep(0.5)
    return out


def lookup_4byte(sel):
    url = "https://www.4byte.directory/api/v1/signatures/?" + urllib.parse.urlencode(
        {"hex_signature": sel, "ordering": "created_at"})
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    time.sleep(0.3)
    return [x["text_signature"] for x in data.get("results", [])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config_main.yaml"))
    ap.add_argument("--offline", action="store_true", help="không tra mạng; chỉ dùng bảng seed")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    rank = json.loads((HERE / "qc" / f"09a_method_rank_{cfg['dataset']}.json").read_text())
    cov = float(cfg["params"]["METHOD_COVERAGE"])
    top = [r for r in rank if float(r["cum_share"]) - float(r["share"]) < cov]
    total = int(rank[0]["total_calls"]) if rank else 0

    seed = {}
    with open(HERE / "maps" / "method_groups_seed.csv") as fh:
        for r in csv.DictReader(fh):
            seed[r["method_id"].lower()] = r

    wanted = [r["method_id"].lower() for r in top]
    for sel, r in seed.items():  # SOP 9a.4: luôn thêm họ approve/permit dù không lọt top-K
        if r["always_include"].lower() == "true" and sel not in wanted:
            wanted.append(sel)
    n_by = {r["method_id"].lower(): (int(r["n"]), int(r["rk"])) for r in rank}

    sigs = {}
    if not args.offline:
        try:
            sigs = lookup_openchain([s for s in wanted])
        except Exception as e:  # noqa: BLE001
            print("openchain lỗi:", e, file=sys.stderr)
        for sel in wanted:
            if not sigs.get(sel):
                try:
                    sigs[sel] = lookup_4byte(sel)
                except Exception as e:  # noqa: BLE001
                    print("4byte lỗi", sel, e, file=sys.stderr)
                    sigs[sel] = []

    rows, mismatch = [], []
    for sel in wanted:
        found = sigs.get(sel) or []
        if sel in seed:
            sig, src = seed[sel]["signature"], "seed"
            group, review = seed[sel]["method_group"], False
            if found and sig not in found:
                mismatch.append(sel)
                review = True
        elif found:
            sig, src = found[0], "openchain/4byte"
            group, review = classify(sig)
            alt_groups = {classify(s)[0] for s in found[1:5]}
            if alt_groups - {group}:
                review = True
        else:
            sig, src, group, review = "", "unresolved", "other", True
        n, rk = n_by.get(sel, (0, 0))
        added = "" if rk and (sel in [r["method_id"].lower() for r in top]) else "added:permit_family"
        rows.append({"method_id": sel, "signature": sig, "method_group": group,
                     "source": src if not added else f"{src};{added}", "n_calls": n, "rk": rk,
                     "needs_review": str(review).lower(),
                     "alt_signatures": "|".join(s for s in found if s != sig)[:500]})

    out = HERE / "maps" / "method_groups.csv"
    with out.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    covered = sum(r["n_calls"] for r in rows)
    summary = {
        "methods": len(rows), "top_k": len(top), "total_calls": total,
        "coverage_of_calls": round(covered / total, 4) if total else None,
        "needs_review": sum(r["needs_review"] == "true" for r in rows),
        "unresolved": sum(r["source"].startswith("unresolved") for r in rows),
        "seed_signature_mismatch": mismatch,
        "by_group": {g: sum(r["n_calls"] for r in rows if r["method_group"] == g)
                     for g in sorted({r["method_group"] for r in rows})},
    }
    (HERE / "qc" / "09a_method_groups_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
