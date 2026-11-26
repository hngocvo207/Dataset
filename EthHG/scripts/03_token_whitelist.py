#!/usr/bin/env python3
"""Dựng maps/token_whitelist.csv từ các token list công khai đã tải về labels/raw/token_lists/.

Token list công khai viết địa chỉ theo checksum (hoa thường lẫn lộn), trong khi BigQuery lưu chữ
thường. Nếu không chuẩn hoá, token thật như USDT sẽ bị xếp thành fake_token mà không báo lỗi.

Cột name (thêm 12/11/2026) phục vụ quy tắc mạo danh của 03a: token ngoài danh mục có symbol hoặc name
trùng một token trong danh mục. maps/token_whitelist_extra.csv có cột address, symbol, name (name có thể trống).
"""
import csv
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "labels" / "raw" / "token_lists"
EXTRA = ROOT / "maps" / "token_whitelist_extra.csv"
ADDRESS = re.compile(r"^0x[0-9a-f]{40}$")
CANARY = {
    "USDT": "0xdac17f958d2ee523a2206206994597c13d831ec7",
    "USDC": "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
    "DAI": "0x6b175474e89094c44da98b954eedeac495271d0f",
    "WETH": "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2",
}


def main():
    tokens = {}
    report = {}
    for path in sorted(RAW.glob("*.json")):
        items = [t for t in json.loads(path.read_text())["tokens"] if t.get("chainId") == 1]
        kept = 0
        for item in items:
            address = item["address"].strip().lower()
            if ADDRESS.match(address):
                entry = tokens.setdefault(address, {"symbol": item["symbol"].strip(), "name": (item.get("name") or "").strip(), "source": set()})
                entry["source"].add(path.stem)
                kept += 1
        report[path.stem] = {"chain1": len(items), "kept": kept,
                             "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    if EXTRA.exists():
        with EXTRA.open() as f:
            for row in csv.DictReader(f):
                address = row["address"].strip().lower()
                if not ADDRESS.match(address):
                    raise SystemExit(f"Địa chỉ sai định dạng trong {EXTRA.name}: {address}")
                entry = tokens.setdefault(address, {"symbol": row["symbol"].strip(), "name": (row.get("name") or "").strip(), "source": set()})
                entry["source"].add("extra")

    for symbol, address in CANARY.items():
        if address not in tokens:
            raise SystemExit(f"Thiếu {symbol} trong danh mục, dừng lại.")

    out = ROOT / "maps" / "token_whitelist.csv"
    with out.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["address", "symbol", "name", "source"])
        for address in sorted(tokens):
            entry = tokens[address]
            writer.writerow([address, entry["symbol"], entry["name"], "|".join(sorted(entry["source"]))])
    report["total"] = len(tokens)
    (ROOT / "qc").mkdir(exist_ok=True)
    (ROOT / "qc" / "token_whitelist.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
