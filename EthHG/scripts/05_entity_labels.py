#!/usr/bin/env python3
"""Dựng maps/entity_labels.csv từ hai bản nhãn công khai đã ghim commit trong labels/raw/entity_lists/.

Nhãn dùng cho loại node (Bước 9b) và để loại ví sàn khỏi seed không nhãn (Bước 5), không dùng làm
nhãn phishing. Dữ liệu nguồn lẫn nhiều rác: nhóm bilaxy có thẻ "Binance Dep:", nhóm deribit có
"Gate Dep:". Vì vậy không ánh xạ theo tên nhãn đơn thuần; với sàn, tên thẻ phải chứa tên sàn.
"""
import csv
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "labels" / "raw" / "entity_lists"
ADDRESS = re.compile(r"^0x[0-9a-f]{40}$")
LICENSE = "MIT (repo); nhan goc tu Etherscan, dieu khoan chua xac minh"

# Nhãn sàn -> chuỗi bắt buộc có trong tên thẻ (chữ thường).
EXCHANGES = {
    "binance": "binance", "coinbase": "coinbase", "kraken": "kraken", "huobi": "huobi", "okx": "okx",
    "bitfinex": "bitfinex", "kucoin": "kucoin", "gate-io": "gate", "crypto-com": "crypto.com",
    "ascendex": "ascendex", "tidex": "tidex", "cex-io": "cex.io", "bitget": "bitget", "deribit": "deribit",
    "bilaxy": "bilaxy", "bitflyer": "bitflyer", "bithumb": "bithumb", "bitmart": "bitmart", "bitmex": "bitmex",
    "bitstamp": "bitstamp", "bittrex": "bittrex", "blofin-exchange": "blofin", "btcturk": "btcturk",
    "coincheck": "coincheck", "coinex": "coinex", "coinone": "coinone", "delta-exchange": "delta",
    "ftx": "ftx", "gemini": "gemini", "hitbtc": "hitbtc", "hotbit": "hotbit", "korbit": "korbit", "mexc": "mexc",
    "paribu": "paribu", "poloniex": "poloniex", "upbit": "upbit", "zb-com": "zb",
    # Thêm 12/11/2026 sau khi soát qc/05q_unlabeled_hubs: các sàn này có hub lớn chưa có nhãn.
    "bitvavo": "bitvavo", "changenow": "changenow", "coinhako": "coinhako", "coinlist": "coinlist",
    "coinw": "coinw", "hoo-com": "hoo.com", "latoken": "latoken", "maskex": "maskex", "paxos": "paxos",
    "revolut": "revolut", "shakepay": "shakepay", "uphold": "uphold",
}
BRIDGES = {"bridge", "hop-protocol", "across-protocol", "multichain", "synapse", "celer-network", "connext",
           "wormhole", "stargate", "allbridge", "axelar", "debridge", "layerzero"}
DEXES = {"dex", "0x-protocol", "1inch", "cow-protocol", "paraswap", "airswap", "kyberswap", "sushiswap", "balancer",
         "curve-fi", "curve-finance", "bancor", "pancakeswap", "maverick", "dex-ag", "idex", "mcdex"}
MIXERS = {"tornado-cash", "mixer", "ethereum-mixer"}
PRIORITY = ["mixer", "bridge", "exchange", "dex"]

# Thẻ không phải thực thể vận hành: vesting, token, quản trị, địa chỉ nạp tiền của người dùng...
REJECT_ALL = re.compile(r"vest|deployer|\btoken\b|airdrop|team|treasury|timelock|multisig|multi-sig|governance|"
                        r"\bgov\b|exploit|hack|fake|phish|shareholder|\bdep:|charity|old contract")
REJECT_EXCHANGE = re.compile(r"swap|router|\bdex\b|mining|commerce|blacklist|launchpool|staking|wallet:|nft|"
                             r"contract|bridge|\bpay\b")   # \bpay: chặn "Binance Pay" nhưng không chặn tên sàn "Shakepay"
CANARY = {
    "exchange": ["0x28c6c06298d514db089934071355e5743bf21d60", "0xa9d1e08c7793af67e9d92fe308d5697fb81d3e43",
                 "0x2910543af39aba0cd09dbb2d50200b3e800a63d2"],
    "dex": ["0x7a250d5630b4cf539739df2c5dacb4c659f2488d", "0xe592427a0aece92de3edee1f18e0157c05861564"],
    "mixer": ["0x12d66f87a04a9e220743712ce6d9bb1b5616b8fc", "0x47ce0c6ed5b0ce3d3a51fdb1c52dc66a7c3c2936"],
    "bridge": ["0xb8901acb165ed027e32754e0ffe830802919727f", "0x4dbd4fc535ac27206064b68ffcf827b0a60bab3f"],
}


def classify(label, name):
    """Trả về loại thực thể của một cặp (nhãn, tên thẻ), hoặc None nếu không nhận."""
    text = name.strip().lower()
    if not text or REJECT_ALL.search(text):
        return None
    if label in MIXERS:
        return "mixer"
    if label in BRIDGES:
        return "bridge"
    if label in EXCHANGES:
        return "exchange" if EXCHANGES[label] in text and not REJECT_EXCHANGE.search(text) else None
    if label in DEXES:
        return "dex"
    return None


def read_sources():
    pairs = []
    commit = (RAW / "brianleect" / "commit.txt").read_text().strip()
    for address, item in json.loads((RAW / "brianleect" / "combinedAccountLabels.json").read_text()).items():
        for label in item.get("labels", []):
            pairs.append((address.lower(), label, item.get("name") or "", f"brianleect@{commit[:7]}"))
    commit = (RAW / "dawsbot" / "commit.txt").read_text().strip()
    csv.field_size_limit(10**8)
    with open(RAW / "dawsbot" / "accounts.csv") as f:
        for row in csv.DictReader(f):
            if row["chainId"] == "1":
                pairs.append((row["address"].lower(), row["label"], row["nameTag"], f"dawsbot@{commit[:7]}"))
    return pairs


def main():
    found = {}
    pairs = read_sources()
    for address, label, name, source in pairs:
        entity = classify(label, name)
        if entity and ADDRESS.match(address):
            found.setdefault(address, {}).setdefault(entity, []).append((name.strip(), source))

    with open(ROOT / "labels" / "labels.csv") as f:
        phish = {row["address"] for row in csv.DictReader(f) if row["label_type"] == "phish"}
    conflicts = sorted(set(found) & phish)

    rows = []
    multi_type = 0
    for address in sorted(set(found) - phish):
        types = found[address]
        multi_type += len(types) > 1
        entity = next(t for t in PRIORITY if t in types)
        names = types[entity]
        sources = "|".join(sorted({s for _, s in names}))
        rows.append([address, entity, names[0][0], sources, LICENSE])

    # Nhãn thêm tay (12/11/2026): hub lớn có thẻ trong hai repo nhưng ở nhóm chưa ánh xạ, xem qc/05q_unlabeled_hubs_review.csv.
    # Loại mới: service (cổng thanh toán, cờ bạc, nhà phát hành stablecoin), infra (MEV builder, L2 batcher/operator).
    extra_path = ROOT / "maps" / "entity_labels_extra.csv"
    manual = 0
    if extra_path.exists():
        have = {r[0] for r in rows}
        with extra_path.open() as f:
            for item in csv.DictReader(f):
                address = item["address"].strip().lower()
                if not ADDRESS.match(address):
                    raise SystemExit(f"Địa chỉ sai định dạng trong entity_labels_extra.csv: {address}")
                if address in phish:
                    raise SystemExit(f"Địa chỉ thêm tay trùng nhãn phish: {address}")
                if address in have:
                    continue
                rows.append([address, item["entity_type"].strip(), item["name"].strip(), "manual@2026-11-12", LICENSE])
                manual += 1
        rows.sort(key=lambda r: r[0])

    by_address = {r[0]: r[1] for r in rows}
    for entity, addresses in CANARY.items():
        for address in addresses:
            if by_address.get(address) != entity:
                raise SystemExit(f"Địa chỉ đối chứng sai: {address} = {by_address.get(address)}, cần {entity}")

    out = ROOT / "maps" / "entity_labels.csv"
    with out.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["address", "entity_type", "name", "source", "license"])
        writer.writerows(rows)

    counts = {}
    for row in rows:
        counts[row[1]] = counts.get(row[1], 0) + 1
    report = {"input_pairs": len(pairs), "entities": len(rows), "manual_extra": manual, "by_type": counts,
              "multi_type_addresses": multi_type, "phish_conflicts_removed": conflicts}
    (ROOT / "qc" / "entity_labels.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
