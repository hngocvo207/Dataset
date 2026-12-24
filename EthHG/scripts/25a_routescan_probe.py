#!/usr/bin/env python3
"""Thử nghiệm cho G3 (câu 13, phản hồi 22/12): API Routescan có đủ để đếm EOA DaaS xuất hiện lần đầu năm 2024 không,
thay vì chạy BigQuery. KHÔNG phải phép đếm G3 chính thức: chỉ 100 địa chỉ, để đo độ tin cậy, tốc độ và độ đúng.

Cách làm:
  - Lấy mẫu tất định 100 địa chỉ từ affiliate + operator của DaaS (thứ tự theo hash(address || SALT)).
  - Mỗi địa chỉ gọi 4 API kiểu Etherscan của Routescan (txlist, txlistinternal, tokentx, tokennfttx), sort=asc, offset=1:
    lấy bản ghi sớm nhất. Hoạt động đầu tiên = sớm nhất trong 4 loại. Affiliate thường nhận tiền qua internal hoặc token,
    nên chỉ xem txlist sẽ đánh giá muộn.
  - Kiểm độ đúng: với địa chỉ có trong EthHG, so với first_seen_global (lấy từ BigQuery). Hai nguồn phải trùng ngày,
    hoặc Routescan sớm hơn (EthHG chỉ biết các loại sự kiện đã đưa vào đồ thị).
RA: graph/v1/xsource/routescan_probe.parquet (có địa chỉ, KHÔNG lên git), qc/25a_routescan_probe.json (chỉ số tổng hợp).
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/25a_routescan_probe.py --daas ../DaaS_dataset
"""
import argparse
import datetime
import json
import pathlib
import time
import urllib.parse
import urllib.request

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = "https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api"   # như scripts/19_qc8_crosscheck.py
ACTIONS = ("txlist", "txlistinternal", "tokentx", "tokennfttx")
SALT = "ethhg-g3-probe"

ap = argparse.ArgumentParser()
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
ap.add_argument("--n", type=int, default=100)
ap.add_argument("--sleep", type=float, default=0.3)
ap.add_argument("--chi-tinh-lai", action="store_true", help="không gọi API; tính lại JSON từ parquet đã lưu")
A = ap.parse_args()
D = pathlib.Path(A.daas).resolve()
stats = {"goi": 0, "thu_lai": 0, "loi_cuoi": 0, "thoi_gian_cho_api_s": 0.0}


def api(params):
    q = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(6):
        stats["goi"] += 1
        t = time.time()
        try:
            req = urllib.request.Request(q, headers={"User-Agent": "ethhg-qc/0.1"})
            with urllib.request.urlopen(req, timeout=60) as r:
                j = json.load(r)
            stats["thoi_gian_cho_api_s"] += time.time() - t
            if j.get("status") == "1":
                return j.get("result") or []
            if j.get("message", "").lower().startswith("no ") or (isinstance(j.get("result"), list) and not j["result"]):
                return []
            raise RuntimeError(str(j)[:200])
        except Exception as e:  # noqa: BLE001
            stats["thu_lai"] += 1
            print("  thử lại", attempt, params["action"], params["address"][:10], str(e)[:120], flush=True)
            time.sleep(min(120, 10 * 2 ** attempt))
    stats["loi_cuoi"] += 1
    return None


def main():
    c = duckdb.connect()
    c.execute("SET TimeZone='UTC'")
    rd = lambda f: (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
                    f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")
    pool = c.execute(f"""SELECT a, min(r) role FROM (SELECT a, 'operator' r FROM ({rd('operator_accounts')})
                         UNION ALL SELECT a, 'affiliate' FROM ({rd('affiliate_accounts')})) GROUP BY a""").fetchall()
    sample = c.execute(f"""SELECT a, role FROM (SELECT unnest(?) a, unnest(?) role)
                           ORDER BY hash(a || '{SALT}'), a LIMIT {A.n}""", [[p[0] for p in pool], [p[1] for p in pool]]).fetchall()
    out = ROOT / "graph/v1/xsource/routescan_probe.parquet"
    old = json.loads((ROOT / "qc/25a_routescan_probe.json").read_text()) if A.chi_tinh_lai else None
    if A.chi_tinh_lai:
        rows = c.execute(f"SELECT * FROM '{out}'").to_arrow_table().to_pylist()
        el = old["tong_thoi_gian_s"]
        for k in ("goi", "thu_lai", "loi_cuoi"):
            stats[k] = old[{"goi": "so_lan_goi_api", "thu_lai": "so_lan_thu_lai", "loi_cuoi": "so_lan_goi_that_bai_han"}[k]]
    else:
        rows = collect(sample)
        el = time.time() - T0[0]
    summarize(c, rows, el, len(pool), len(sample), old)


T0 = [0.0]


def collect(sample):
    T0[0] = time.time()
    t0, rows = T0[0], []
    for k, (addr, role) in enumerate(sample):
        first = {}
        for act in ACTIONS:
            res = api({"module": "account", "action": act, "address": addr, "startblock": 0, "endblock": 99999999,
                       "sort": "asc", "page": 1, "offset": 1})
            first[act] = None if res is None else (int(res[0]["timeStamp"]) if res else -1)
            time.sleep(A.sleep)
        ok = all(v is not None for v in first.values())
        ts = [v for v in first.values() if v and v > 0]
        rows.append({"address": addr, "role": role, "ok": ok, "first_ts": min(ts) if ts else None,
                     **{f"first_{a}": first[a] for a in ACTIONS}})
        if (k + 1) % 20 == 0:
            print(f"{k + 1}/{len(sample)} địa chỉ, {time.time() - t0:.0f}s", flush=True)
    return rows


def summarize(c, rows, el, n_pool, n_sample, old):
    import pyarrow as pa
    c.register("r", pa.Table.from_pylist(rows))
    out = ROOT / "graph/v1/xsource/routescan_probe.parquet"
    if old is None:
        c.execute(f"COPY (SELECT * FROM r) TO '{out}' (FORMAT parquet)")
    year = dict(c.execute("""SELECT coalesce(strftime(to_timestamp(first_ts),'%Y'),'khong_co_hoat_dong') y, count(*)
                             FROM r WHERE ok GROUP BY 1 ORDER BY 1""").fetchall())
    # So bằng giây epoch (first_seen_global là TIMESTAMP không múi giờ, theo UTC). Bản 22/12 05:49 so TIMESTAMPTZ theo
    # múi giờ máy với TIMESTAMP nên báo nhầm 5/11 lệch; đã sửa.
    cmp = c.execute(f"""SELECT count(*) n,
          count(*) FILTER (abs(r.first_ts - epoch(p.first_seen_global)) < 60) trung_toi_phut,
          count(*) FILTER (r.first_ts <= epoch(p.first_seen_global) - 60) routescan_som_hon,
          count(*) FILTER (r.first_ts >= epoch(p.first_seen_global) + 60) routescan_muon_hon
        FROM r JOIN '{ROOT}/graph/v1/main/nodes/*.parquet' p ON p.address = r.address WHERE r.ok AND r.first_ts IS NOT NULL""").fetchone()
    per = el / max(1, n_sample)
    res = {"ngay_chay_utc": old["ngay_chay_utc"] if old else datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"),
           "so_dia_chi_thu": n_sample, "dia_chi_lay_du_4_api": sum(bool(r["ok"]) for r in rows),
           "so_lan_goi_api": stats["goi"], "so_lan_thu_lai": stats["thu_lai"], "so_lan_goi_that_bai_han": stats["loi_cuoi"],
           "tong_thoi_gian_s": round(el, 1), "giay_moi_dia_chi": round(per, 2),
           "uoc_thoi_gian_toan_bo_gio": round(per * n_pool / 3600, 2), "so_dia_chi_toan_bo": n_pool,
           "nam_hoat_dong_dau_tien_trong_mau": year,
           "doi_chieu_EthHG_first_seen_global": dict(zip(("n", "trung_toi_phut", "routescan_som_hon", "routescan_muon_hon"), cmp)),
           "ghi_chu": "Mẫu 100 địa chỉ, không đại diện để ước số EOA mới năm 2024 cho G3; chỉ để đánh giá API. Thời gian gồm 0,3 giây nghỉ sau mỗi lần gọi."}
    (ROOT / "qc/25a_routescan_probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
