"""QC #8: đối chiếu 20 địa chỉ mẫu (qc/09q_manual_sample_ethhg_main.json) với explorer độc lập.

Etherscan web chỉ hiện 25 giao dịch gần nhất và không lọc theo cửa sổ; Etherscan API cần khoá và SOP không dùng nó.
Vì vậy dùng API tương thích Etherscan của Routescan (indexer độc lập, không cần khoá) để lấy đủ giao dịch trong cửa sổ
[block_start, block_end]. Blockscout đã thử nhưng giới hạn 10 lượt gọi mỗi ~20 phút khi không có khoá.

Với mỗi địa chỉ và mỗi loại cạnh, lấy các mục của explorer có đối tác nằm trong node_set (đồ thị chỉ giữ cạnh có cả
hai đầu trong node_set, xem 07a–07c), rồi xem bao nhiêu mục có trong đồ thị (edges_clean ∪ edges_junk).
Đạt khi thiếu ≤ 20% ở mỗi loại cạnh (gộp trên 20 địa chỉ). So khớp:
  tx       : (tx_hash, src, dst)          etype eth_transfer / call_* / create
  internal : (tx_hash, src, dst, value)   etype internal / create; explorer không có trace_id
  token    : (tx_hash, src, dst, token)   etype erc20_transfer / nft_transfer; đếm theo bội số

Chạy: .venv/bin/python scripts/19_qc8_crosscheck.py   (bước 1 đọc ~129 GB parquet, có cache)
"""
import collections, json, os, sys, time, urllib.request, urllib.parse

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "graph/v1/main")
QC = os.path.join(ROOT, "qc")
SAMPLE = os.path.join(QC, "09q_manual_sample_ethhg_main.json")
GRAPH_CACHE = os.path.join(QC, "19_qc8_graph_edges.parquet")
EXPL_CACHE = os.path.join(QC, "19_qc8_explorer_raw.json")
OUT_JSON = os.path.join(QC, "19_qc8_result.json")
OUT_CSV = os.path.join(QC, "19_qc8_by_address.csv")
B0, B1 = (lambda r: (r["block_start"], r["block_end"]))(json.load(open(os.path.join(QC, "02d_block_range_ethhg_main.json")))[0])
API = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"
MAX_MISS = 0.20

sample = json.load(open(SAMPLE))
labels = {}
for r in sample:
    labels[r["address"]] = r["label"]
addrs = sorted(labels)
assert len(addrs) == 20, len(addrs)


# ---------- 1. cạnh trong đồ thị ----------
def graph_edges():
    if os.path.exists(GRAPH_CACHE):
        return pq.read_table(GRAPH_CACHE)
    cols = ["src", "dst", "etype", "tx_hash", "sub_id", "block_number", "value_eth", "amount_raw",
            "token_address", "junk_reason"]
    aset = pa.array(addrs)
    parts = []
    for sub in ("edges_clean", "edges_junk"):
        d = ds.dataset(os.path.join(G, sub), format="parquet")
        flt = pc.field("src").isin(aset) | pc.field("dst").isin(aset)
        t = d.to_table(columns=cols, filter=flt)
        parts.append(t)
        print(f"{sub}: {t.num_rows} cạnh", flush=True)
    t = pa.concat_tables(parts)
    pq.write_table(t, GRAPH_CACHE)
    return t


# ---------- 2. explorer ----------
def api(params):
    q = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(10):
        try:
            req = urllib.request.Request(q, headers={"User-Agent": "ethhg-qc/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.load(r)
            if j.get("status") == "1" or j.get("message", "").lower().startswith("no "):
                return j.get("result") or []
            if isinstance(j.get("result"), list) and not j["result"]:
                return []
            raise RuntimeError(str(j)[:300])
        except Exception as e:  # noqa
            print("  retry", attempt, params.get("action"), params.get("address"), e, flush=True)
            time.sleep(min(300, 15 * 2 ** attempt))  # 429: lùi dần
    raise RuntimeError("API lỗi: " + q)


def fetch_all(action, address):
    """Lấy hết theo trang; chia khoảng block nếu một trang đầy."""
    out, lo = [], B0
    while True:
        res = api({"module": "account", "action": action, "address": address, "startblock": lo,
                   "endblock": B1, "sort": "asc", "page": 1, "offset": 10000})
        out.extend(res)
        if len(res) < 10000:
            break
        lo = int(res[-1]["blockNumber"])  # trang đầy: đi tiếp từ block cuối, khử trùng sau
        out = [x for x in out if int(x["blockNumber"]) < lo]
        time.sleep(0.3)
    return out


ACTIONS = ["txlist", "txlistinternal", "tokentx", "tokennfttx", "token1155tx"]


def explorer():
    raw = json.load(open(EXPL_CACHE)) if os.path.exists(EXPL_CACHE) else {}
    for a in addrs:
        for act in ACTIONS:
            k = f"{a}|{act}"
            if k in raw:
                continue
            raw[k] = fetch_all(act, a)
            print(f"{a} {act}: {len(raw[k])}", flush=True)
            json.dump(raw, open(EXPL_CACHE, "w"))
            time.sleep(1)
    return raw


def main():
    g = graph_edges().to_pylist()
    raw = explorer()
    nodes = ds.dataset(os.path.join(G, "nodes"), format="parquet").to_table(columns=["address"]).column(0)
    node_set = set(nodes.to_pylist())

    # khoá của cạnh đồ thị
    gk = collections.Counter()
    for e in g:
        et = e["etype"]
        if et in ("internal",) or (et == "create" and e["sub_id"]):
            fam = "internal"
            key = (e["tx_hash"], e["src"], e["dst"])
        elif et in ("erc20_transfer", "nft_transfer"):
            fam = et
            key = (e["tx_hash"], e["src"], e["dst"], (e["token_address"] or "").lower())
        else:
            fam = "tx"
            key = (e["tx_hash"], e["src"], e["dst"])
        gk[(fam,) + key] += 1

    res = collections.defaultdict(lambda: {"explorer_in_nodeset": 0, "found": 0, "explorer_all": 0})
    per_addr = []
    missing_examples = collections.defaultdict(list)
    for a in addrs:
        used = collections.Counter()
        row = {"address": a, "label": labels[a]}
        items = []
        for x in raw[f"{a}|txlist"]:
            dst = (x.get("to") or x.get("contractAddress") or "").lower()
            items.append(("tx", x["hash"].lower(), x["from"].lower(), dst))
        for x in raw[f"{a}|txlistinternal"]:
            if x.get("isError") not in (None, "0"):
                continue
            typ = (x.get("callType") or x.get("type") or "call").lower()
            is_create = typ.startswith("create")
            dst = (x.get("to") or x.get("contractAddress") or "").lower()
            if typ not in ("call", "create", "create2", "selfdestruct", "suicide"):
                continue  # delegatecall/staticcall: 07b loại
            if not is_create and int(x.get("value") or 0) == 0:
                continue  # INTERNAL_ZERO_VALUE = FALSE
            items.append(("internal", (x.get("hash") or x["transactionHash"]).lower(), x["from"].lower(), dst))
        for act, fam in (("tokentx", "erc20_transfer"), ("tokennfttx", "nft_transfer"), ("token1155tx", "nft_transfer")):
            for x in raw[f"{a}|{act}"]:
                items.append((fam, x["hash"].lower(), x["from"].lower(), x["to"].lower(),
                              x["contractAddress"].lower()))
        for it in items:
            fam, src, dst = it[0], it[2], it[3]
            other = dst if src == a else src
            res[fam]["explorer_all"] += 1
            row[f"{fam}_all"] = row.get(f"{fam}_all", 0) + 1
            if other not in node_set or (src != a and dst != a):
                continue
            res[fam]["explorer_in_nodeset"] += 1
            row[f"{fam}_exp"] = row.get(f"{fam}_exp", 0) + 1
            if used[it] < gk[it]:
                used[it] += 1
                res[fam]["found"] += 1
                row[f"{fam}_found"] = row.get(f"{fam}_found", 0) + 1
            elif len(missing_examples[fam]) < 15:
                missing_examples[fam].append({"address": a, "tx_hash": it[1], "src": src, "dst": dst})
        # cạnh đồ thị không có ở explorer
        gmine = collections.Counter({k: v for k, v in gk.items() if a in (k[2], k[3])})
        exp_c = collections.Counter(i for i in items)
        extra = sum(max(0, v - exp_c.get(k, 0)) for k, v in gmine.items())
        row["graph_edges"] = sum(gmine.values())
        row["graph_not_in_explorer"] = extra
        per_addr.append(row)

    summary = {}
    ok_all = True
    for fam, r in sorted(res.items()):
        n, f = r["explorer_in_nodeset"], r["found"]
        miss = (n - f) / n if n else 0.0
        r["missing_share"] = round(miss, 4)
        r["pass"] = miss <= MAX_MISS
        ok_all &= r["pass"]
        summary[fam] = r
    out = {"source": API, "block_range": [B0, B1], "threshold_missing": MAX_MISS, "by_family": summary,
           "graph_edges_total": len(g), "graph_not_in_explorer_total": sum(r["graph_not_in_explorer"] for r in per_addr),
           "ok": ok_all, "missing_examples": missing_examples}
    json.dump(out, open(OUT_JSON, "w"), indent=1, ensure_ascii=False)
    keys = sorted({k for r in per_addr for k in r})
    keys = ["address", "label"] + [k for k in keys if k not in ("address", "label")]
    with open(OUT_CSV, "w") as f:
        f.write(",".join(keys) + "\n")
        for r in per_addr:
            f.write(",".join(str(r.get(k, 0) if r.get(k) is not None else "") for k in keys) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "missing_examples"}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
