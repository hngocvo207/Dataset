#!/usr/bin/env python3
"""G3 (RUNBOOK_paper P3a, câu 13): đếm EOA DaaS xuất hiện lần đầu năm 2024 bằng API Routescan thay cho BigQuery.
USER 22/12b: chạy đủ 6.143 địa chỉ (operator ∪ affiliate), có cả ERC-1155; ngày xuất hiện đầu = sớm nhất qua mọi loại
giao dịch; đếm trước và sau L1.

Pha B (chạy trước, nhỏ): L1 cho năm 2024.
  - L1 (qc/22_prereg.json, bản chính "theo kề"): bỏ ví cùng kề với một phish train một node contract/operator DaaS.
  - Tập S = node contract/operator DaaS có cạnh sạch với phish train (seed ScamSniffer khoảng train của script 21,
    1.769 ví) với ts <= t*(train). Tính từ đồ thị 2023 (graph/v1/main/edges_clean).
  - Đồ thị không có cạnh 2024, nên lấy mọi giao dịch năm 2024 của từng node trong S qua Routescan (5 loại như pha A),
    ghi đối tác và thời điểm tiếp xúc đầu tiên. Một EOA DaaS mới bị L1 loại nếu tiếp xúc một node S trước cuối cửa sổ.
  - Giới hạn: Routescan gồm cả chuyển token rác (đồ thị EthHG đã lọc), nên có thể loại thừa; ghi lại trong JSON.
Pha A: mỗi địa chỉ gọi txlist, txlistinternal, tokentx, tokennfttx, token1155tx (sort=asc, offset=1). Nếu ngày đầu
  rơi vào 2024 thì gọi thêm eth_getCode để kiểm tra là EOA (mã rỗng, hoặc mã ủy quyền EIP-7702 0xef0100…).
Tóm tắt: đếm theo tháng năm 2024; chọn cửa sổ theo RUNBOOK_paper 7.1 (3 tháng liên tiếp trong 2024 có nhiều EOA DaaS
  mới nhất, bằng nhau lấy cửa sổ muộn hơn); đếm trước và sau L1 cho mọi cửa sổ.

Chạy lại được: kết quả ghi dần vào graph/v1/xsource/routescan_fs/*.jsonl; chạy lại thì bỏ qua phần đã xong, làm lại phần lỗi.
RA: graph/v1/xsource/routescan_fs/ (có địa chỉ, KHÔNG lên git), qc/25b_routescan_firstseen.json (chỉ số đếm).
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/25b_routescan_firstseen.py [--pha B A T] [--workers 2]
"""
import argparse
import calendar
import datetime
import json
import pathlib
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"   # như scripts/19 và 25a
ACTIONS = ("txlist", "txlistinternal", "tokentx", "tokennfttx", "token1155tx")
OUT = ROOT / "graph/v1/xsource/routescan_fs"
T_TRAIN = 1685456651                      # t*(train), như scripts/21_cross_source.py
Y0 = 1704067200                           # 2024-01-01 00:00:00 UTC
Y1 = 1735689599                           # 2024-12-31 23:59:59 UTC
SALT = "ethhg-g3-probe"                   # cùng thứ tự với 25a

ap = argparse.ArgumentParser()
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
ap.add_argument("--pha", nargs="+", default=["B", "A", "T"])
ap.add_argument("--workers", type=int, default=2)
ap.add_argument("--min-gap", type=float, default=0.5, help="khoảng tối thiểu giữa hai lần gọi API (giây), mọi luồng")
A = ap.parse_args()
D = pathlib.Path(A.daas).resolve()
OUT.mkdir(parents=True, exist_ok=True)

lock, wlock = threading.Lock(), threading.Lock()
st = {"goi": 0, "thu_lai": 0, "that_bai": 0, "last": 0.0, "loi_lien_tiep": 0}


def log(*a):
    print(datetime.datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def call(params, tries=6):
    """Trả về dict JSON hoặc None nếu thất bại sau `tries` lần."""
    q = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(tries):
        with lock:
            wait = st["last"] + A.min_gap - time.time()
            if wait > 0:
                time.sleep(wait)
            st["last"] = time.time()
            st["goi"] += 1
        try:
            req = urllib.request.Request(q, headers={"User-Agent": "ethhg-qc/0.1"})
            with urllib.request.urlopen(req, timeout=90) as r:
                j = json.load(r)
            if "jsonrpc" in j:
                if "result" in j and isinstance(j["result"], str):
                    st["loi_lien_tiep"] = 0
                    return j
                raise RuntimeError(str(j)[:200])
            if j.get("status") == "1" or (j.get("message", "").lower().startswith("no ")
                                          or (isinstance(j.get("result"), list) and not j["result"])):
                st["loi_lien_tiep"] = 0
                return j
            raise RuntimeError(str(j)[:200])
        except Exception as e:  # noqa: BLE001
            with lock:
                st["thu_lai"] += 1
                st["loi_lien_tiep"] += 1
                many = st["loi_lien_tiep"]
            msg = str(e)[:160]
            pause = 1800 if many >= 20 else min(900, 15 * 2 ** attempt)
            log("  thử lại", attempt, params.get("action"), str(params.get("address", ""))[:10], msg, f"nghỉ {pause}s")
            time.sleep(pause)
    with lock:
        st["that_bai"] += 1
    return None


def done_keys(path, key):
    got = {}
    if path.exists():
        for line in path.read_text().splitlines():
            r = json.loads(line)
            got[r[key]] = r
    return got


def append(path, rec):
    with wlock, path.open("a") as f:
        f.write(json.dumps(rec) + "\n")


def lists(c):
    rd = lambda f: (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
                    f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")
    c.execute(f"""CREATE OR REPLACE TABLE dl AS SELECT a, 'operator' r FROM ({rd('operator_accounts')})
        UNION ALL SELECT a, 'affiliate' FROM ({rd('affiliate_accounts')})
        UNION ALL SELECT a, 'contract' FROM ({rd('profit_sharing_contracts')})""")


# ---------------- Pha B: L1 cho 2024 ----------------
def block_at(ts, closest):
    j = call({"module": "block", "action": "getblocknobytime", "timestamp": ts, "closest": closest})
    if j is None:
        raise SystemExit("DỪNG: không lấy được số block theo thời gian")
    return int(j["result"])


def pha_b(c):
    sfile = OUT / "l1_nodes.json"
    if not sfile.exists():
        log("tính tập S từ đồ thị 2023")
        c.execute("CREATE OR REPLACE TABLE trp AS SELECT address a FROM 'graph/v1/xsource/scores.parquet' WHERE win='train' AND grp='SS'")
        n_trp = c.execute("SELECT count(*) FROM trp").fetchone()[0]
        if n_trp != 1769:
            raise SystemExit(f"DỪNG: phish train = {n_trp}, khác 1.769 của script 21")
        S = [r[0] for r in c.execute(f"""SELECT DISTINCT x FROM (
            SELECT dst x FROM 'graph/v1/main/edges_clean/*.parquet' WHERE ts <= {T_TRAIN} AND src IN (SELECT a FROM trp)
                AND dst IN (SELECT a FROM dl WHERE r IN ('operator','contract'))
            UNION ALL SELECT src FROM 'graph/v1/main/edges_clean/*.parquet' WHERE ts <= {T_TRAIN} AND dst IN (SELECT a FROM trp)
                AND src IN (SELECT a FROM dl WHERE r IN ('operator','contract'))) ORDER BY 1""").fetchall()]
        roles = dict(c.execute("SELECT a, string_agg(r, '+' ORDER BY r) FROM dl WHERE a IN (SELECT unnest(?)) GROUP BY 1", [S]).fetchall())
        sfile.write_text(json.dumps({"S": S, "vai_tro": roles}, indent=1) + "\n")
    S = json.loads(sfile.read_text())["S"]
    log(f"S có {len(S)} node")
    b0, b1 = block_at(Y0, "after"), block_at(Y1, "before")
    path = OUT / "l1_contacts.jsonl"
    done = {k for k, r in done_keys(path, "key").items() if r["ok"]}
    for node in S:
        for act in ACTIONS:
            key = f"{node}|{act}"
            if key in done:
                continue
            cp, cur, ok, n_rec, seen = {}, b0, True, 0, set()
            sizes = [10000, 1000, 200]      # trang lớn bị 502 với node nhiều giao dịch (máy chủ quá thời gian)
            while True:
                j = None
                while sizes:
                    size = sizes[0]
                    j = call({"module": "account", "action": act, "address": node, "startblock": cur, "endblock": b1,
                              "sort": "asc", "page": 1, "offset": size}, tries=2 if len(sizes) > 1 else 6)
                    if j is not None:
                        break
                    log(f"  bỏ cỡ trang {size} cho {node[:10]} {act}")
                    sizes = sizes[1:]           # giữ cỡ nhỏ cho các trang sau của cùng node và loại
                if j is None:
                    ok = False
                    break
                res = j.get("result") or []
                for x in res:
                    sig = (x.get("hash"), x.get("traceId"), x.get("logIndex"), x.get("from"), x.get("to"),
                           x.get("value"), x.get("tokenID"), x.get("contractAddress"))
                    if sig in seen:
                        continue
                    seen.add(sig)
                    n_rec += 1
                    t = int(x["timeStamp"])
                    for o in (x.get("from"), x.get("to") or x.get("contractAddress")):
                        o = (o or "").lower()
                        if o and o != node:
                            cp[o] = min(cp.get(o, t), t)
                if len(res) < size:
                    break
                last = int(res[-1]["blockNumber"])
                cur = last if last > cur else cur + 1     # giữ block cuối để không sót, chống lặp vô hạn
            append(path, {"key": key, "node": node, "action": act, "ok": ok, "n_ban_ghi": n_rec, "doi_tac": cp})
            log(f"B {node[:10]} {act}: {n_rec} bản ghi, {len(cp)} đối tác, ok={ok}")


# ---------------- Pha A: ngày xuất hiện đầu ----------------
def one(a, role):
    rec = {"a": a, "role": role, "ok": True, "first": {}}
    for act in ACTIONS:
        j = call({"module": "account", "action": act, "address": a, "sort": "asc", "page": 1, "offset": 1})
        if j is None:
            rec["ok"] = False
            rec["first"][act] = None
            continue
        res = j.get("result") or []
        rec["first"][act] = int(res[0]["timeStamp"]) if res else -1     # -1: không có bản ghi loại này
    ts = [t for t in rec["first"].values() if t is not None and t >= 0]
    rec["fs"] = min(ts) if ts else None
    rec["code"] = None
    if rec["ok"] and rec["fs"] is not None and Y0 <= rec["fs"] <= Y1:
        j = call({"module": "proxy", "action": "eth_getCode", "address": a, "tag": "latest"})
        if j is None:
            rec["ok"] = False
        else:
            code = j["result"]
            rec["code"] = "rong" if code in ("0x", "") else ("eip7702" if code.lower().startswith("0xef0100") else "contract")
    return rec


def pha_a(c):
    pool = c.execute("""SELECT a, min(r) FROM dl WHERE r IN ('operator','affiliate') GROUP BY a
                        ORDER BY hash(a || ?), a""", [SALT]).fetchall()
    path = OUT / "firstseen.jsonl"
    done = {k for k, r in done_keys(path, "a").items() if r["ok"]}
    todo = [p for p in pool if p[0] not in done]
    log(f"A: {len(pool)} địa chỉ, đã xong {len(done)}, còn {len(todo)}")
    t0 = time.time()
    with ThreadPoolExecutor(A.workers) as ex:
        def safe(p):
            try:
                return one(*p)
            except Exception as e:  # noqa: BLE001  (dữ liệu lạ: ghi lỗi, lần chạy sau làm lại)
                log("  lỗi", p[0][:10], str(e)[:160])
                return {"a": p[0], "role": p[1], "ok": False, "first": {}, "fs": None, "code": None}
        for k, rec in enumerate(ex.map(safe, todo)):
            append(path, rec)
            if (k + 1) % 50 == 0:
                el = time.time() - t0
                log(f"A {k + 1}/{len(todo)}, {el / (k + 1):.2f}s/địa chỉ, còn ~{el / (k + 1) * (len(todo) - k - 1) / 3600:.1f} giờ, "
                    f"gọi {st['goi']}, thử lại {st['thu_lai']}, thất bại {st['that_bai']}")


# ---------------- Tóm tắt ----------------
def month_end(y, m):
    return int(datetime.datetime(y, m, calendar.monthrange(y, m)[1], 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())


def tom_tat(c):
    fsr = done_keys(OUT / "firstseen.jsonl", "a")
    n_pool = c.execute("SELECT count(DISTINCT a) FROM dl WHERE r IN ('operator','affiliate')").fetchone()[0]
    ok = [r for r in fsr.values() if r["ok"]]
    res = {"ngay_tom_tat_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
           "so_dia_chi": n_pool, "da_lay_du": len(ok), "loi": len(fsr) - len(ok), "chua_lam": n_pool - len(fsr)}
    yrs = {}
    for r in ok:
        y = "khong_co_giao_dich" if r["fs"] is None else str(datetime.datetime.fromtimestamp(r["fs"], datetime.timezone.utc).year)
        yrs[y] = yrs.get(y, 0) + 1
    res["nam_xuat_hien_dau"] = dict(sorted(yrs.items()))
    # loại giao dịch nào cho ngày đầu (để thấy ERC-1155 có đóng góp không)
    src = {}
    for r in ok:
        if r["fs"] is not None:
            for act in ACTIONS:
                if r["first"].get(act) == r["fs"]:
                    src[act] = src.get(act, 0) + 1
    res["loai_giao_dich_cho_ngay_dau"] = src
    new = [r for r in ok if r["fs"] is not None and Y0 <= r["fs"] <= Y1]
    res["moi_2024"] = {"tong": len(new), "theo_ma": {k: sum(r["code"] == k for r in new) for k in ("rong", "eip7702", "contract")}}
    eoa = [r for r in new if r["code"] in ("rong", "eip7702")]
    res["moi_2024"]["eoa_theo_vai_tro"] = {k: sum(r["role"] == k for r in eoa) for k in ("operator", "affiliate")}

    # L1: thời điểm tiếp xúc đầu với một node S trong 2024
    cont, okB, nB = {}, True, 0
    lp = OUT / "l1_contacts.jsonl"
    if lp.exists():
        recs = done_keys(lp, "key")
        nB = len(recs)
        okB = all(r["ok"] for r in recs.values())
        for r in recs.values():
            for o, t in r["doi_tac"].items():
                cont[o] = min(cont.get(o, t), t)
    S = json.loads((OUT / "l1_nodes.json").read_text()) if (OUT / "l1_nodes.json").exists() else {"S": [], "vai_tro": {}}
    res["L1"] = {"so_node_S": len(S["S"]), "vai_tro_node_S": {k: sum(v == k for v in S["vai_tro"].values()) for k in set(S["vai_tro"].values())},
                 "pha_B_xong": nB == len(S["S"]) * len(ACTIONS) and okB,
                 "ghi_chu": "S = node contract/operator DaaS có cạnh sạch với phish train (1.769) trước t*(train). "
                            "Ví bị loại nếu có giao dịch 2024 (Routescan, 5 loại) với một node S trước cuối cửa sổ. Routescan gồm cả token rác."}
    months = {}
    for m in range(1, 13):
        lo = int(datetime.datetime(2024, m, 1, tzinfo=datetime.timezone.utc).timestamp())
        months[m] = [r for r in eoa if lo <= r["fs"] <= month_end(2024, m)]
    res["eoa_moi_theo_thang_2024"] = {f"2024-{m:02d}": len(v) for m, v in months.items()}
    wins = []
    for m in range(1, 11):
        end = month_end(2024, m + 2)
        rs = months[m] + months[m + 1] + months[m + 2]
        after = [r for r in rs if not (r["a"] in cont and cont[r["a"]] <= end)]
        wins.append({"cua_so": f"2024-{m:02d}..2024-{m + 2:02d}", "truoc_L1": len(rs), "sau_L1": len(after),
                     "sau_L1_affiliate": sum(r["role"] == "affiliate" for r in after)})
    res["cua_so_3_thang"] = wins
    best = max(wins, key=lambda w: (w["truoc_L1"], w["cua_so"]))     # bằng nhau: lấy cửa sổ muộn hơn
    res["cua_so_chon"] = {**best, "quy_tac": "RUNBOOK_paper 7.1: nhiều EOA DaaS mới nhất (trước L1), bằng nhau lấy cửa sổ muộn hơn"}

    def nhanh(n):
        return "di_tiep" if n >= 300 else ("thu_hep" if n >= 150 else "dung")
    res["G3_tham_khao"] = {"truoc_L1": nhanh(best["truoc_L1"]), "sau_L1": nhanh(best["sau_L1"]),
                           "ghi_chu": "Ngưỡng 300/150 chưa được mentor duyệt (câu 15). Chưa chốt dùng số trước hay sau L1 để quyết G3."}
    # đối chiếu với EthHG cho địa chỉ có trong đồ thị
    c = c.cursor()                     # kết nối mới: tránh lỗi "unfinished result" khi register
    c.register("fs", __import__("pyarrow").Table.from_pylist([{"a": r["a"], "fs": r["fs"]} for r in ok if r["fs"] is not None]))
    cmp = c.execute("""SELECT count(*), count(*) FILTER (abs(fs.fs - epoch(n.first_seen_global)) < 60),
                       count(*) FILTER (fs.fs <= epoch(n.first_seen_global) - 60), count(*) FILTER (fs.fs >= epoch(n.first_seen_global) + 60)
                       FROM fs JOIN 'graph/v1/main/nodes/*.parquet' n ON n.address = fs.a WHERE n.first_seen_global IS NOT NULL""").fetchone()
    res["doi_chieu_EthHG_first_seen_global"] = dict(zip(("n", "trung_toi_phut", "routescan_som_hon", "routescan_muon_hon"), cmp))
    res["api"] = {"so_lan_goi_lan_chay_nay": st["goi"], "thu_lai": st["thu_lai"], "that_bai": st["that_bai"]}
    txt = json.dumps(res, ensure_ascii=False, indent=1) + "\n"
    assert not re.search(r"0x[0-9a-f]{40}", txt), "còn địa chỉ đầy đủ trong file công khai"
    (ROOT / "qc/25b_routescan_firstseen.json").write_text(txt)
    print(txt)


def main():
    c = duckdb.connect()
    c.execute("SET threads=16; SET memory_limit='30GB'; SET TimeZone='UTC'")
    lists(c)
    if "B" in A.pha:
        pha_b(c)
    if "A" in A.pha:
        pha_a(c)
    if "T" in A.pha:
        tom_tat(c)


if __name__ == "__main__":
    import os
    os.chdir(ROOT)
    main()
