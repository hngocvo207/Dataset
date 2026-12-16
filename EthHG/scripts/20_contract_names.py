"""Tra tên contract đã verify (getsourcecode, API tương thích Etherscan của Routescan) cho:
  - tối đa 3 contract đích nhiều lượt gọi nhất của mỗi methodId needs_review (qc/20_method_evidence.json) chưa có nhãn;
  - 2 địa chỉ mẫu của mỗi cụm contract (maps/contract_clusters.csv).
Ghi qc/20_contract_names.json (cache: chạy lại chỉ tra địa chỉ còn thiếu).

Chạy: .venv/bin/python scripts/20_contract_names.py
"""
import ast, csv, json, os, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "qc/20_contract_names.json")
API = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"

ev = json.load(open(os.path.join(ROOT, "qc/20_method_evidence.json")))
want = []
for r in ev:
    top = r["top"] if isinstance(r["top"], list) else ast.literal_eval(r["top"])
    k = 0
    for t in top:
        if t["entity_type"] or (t["ntype"] == "eoa"):
            continue
        want.append(t["dst"])
        k += 1
        if k == 3:
            break
for r in csv.DictReader(open(os.path.join(ROOT, "maps/contract_clusters.csv"))):
    want.extend(r["sample_addresses"].split(",")[:2])
want = list(dict.fromkeys(a.strip().lower() for a in want if a.strip()))

names = json.load(open(OUT)) if os.path.exists(OUT) else {}
for i, a in enumerate(want):
    if a in names:
        continue
    q = API + "?" + urllib.parse.urlencode({"module": "contract", "action": "getsourcecode", "address": a})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={"User-Agent": "ethhg-qc/0.1"}), timeout=60) as resp:
                j = json.load(resp)
            res = (j.get("result") or [{}])[0]
            names[a] = {"name": res.get("ContractName") or "", "proxy": res.get("Proxy") or "",
                        "implementation": res.get("Implementation") or ""}
            break
        except Exception as e:  # noqa
            print("retry", a, e, flush=True)
            time.sleep(10 * (attempt + 1))
    if i % 10 == 0:
        json.dump(names, open(OUT, "w"), indent=1)
        print(i, len(want), flush=True)
    time.sleep(1.5)
json.dump(names, open(OUT, "w"), indent=1)
print("xong", len(names), "địa chỉ,", sum(1 for v in names.values() if v["name"]), "có tên")
