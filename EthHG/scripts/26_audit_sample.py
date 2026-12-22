#!/usr/bin/env python3
"""P4 (RUNBOOK_paper Mục 8): lấy mẫu ví để USER soát nhãn bằng người. Đợt 1 = mọi nhóm trừ "không nhãn, điểm cao nhất"
(nhóm đó cần mô hình tốt nhất trên val ở P2b, sẽ thêm ở đợt 2 với cùng script, --dot 2).

Nhóm (hạt giống cố định, thứ tự = sha256(địa chỉ || SALT || nhóm)):
  ss_test   70  phish ScamSniffer tập test chính thức (graph/v1/main/split), phân tầng theo băng (gangs.parquet của P1):
                đi theo thứ tự ngẫu nhiên, nhận ví khi băng của nó chưa đủ 5 ví. Phish không có trong gangs là băng lẻ.
  daas      30  ngẫu nhiên trong số DaaS affiliate dùng ở P1 (khoảng test của 21, có >= 1 cạnh sạch trước t*(test)).
  khong_nhan 100 seed không nhãn tập test chính thức, ngẫu nhiên; bỏ ví thuộc danh sách DaaS và ví đã vào nhóm khác.
  hub_ngoai_nhan 11 ví ngoài nhãn của nhóm hub (qc/22_prereg.json: đưa vào mẫu soát).
Một ví rơi vào nhiều nhóm thì giữ ở nhóm đầu theo thứ tự trên.

RA:
  audit/batch_XX.csv (KHÔNG lên git: có địa chỉ DaaS lẫn trong mẫu; repo công khai) chỉ có địa chỉ và cột trống;
  ĐÁP ÁN lưu NGOÀI repo: ~/Desktop/ngocvo/EthHG_audit_private/audit_key_dotN.csv (không cho USER xem trước khi soát xong);
  qc/26_audit_sample_dotN.json: số ví mỗi nhóm, số lô, SHA-256 của file đáp án và từng file lô. Không có địa chỉ.
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/26_audit_sample.py --dot 1
"""
import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
PRIV = pathlib.Path.home() / "Desktop/ngocvo/EthHG_audit_private"
SALT = "ethhg-audit-2026-12"
T_TEST = 1693526399
HUB_B613 = "0xb613db4e13ed468dfcf88d269a0af3d7a4df1ef5"
HUB_7DBF = "0x7dbffd0aaff69c5967fa04dcdce5553fbcc11ec3"
BATCH = 25
COLS = ["stt", "dia_chi", "ket_luan (PHISH / KHONG_PHISH / KHONG_RO)", "muc_tin_cay (cao / vua / thap)", "bang_chung", "ghi_chu", "ngay_soat"]

ap = argparse.ArgumentParser()
ap.add_argument("--dot", type=int, default=1)
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
A = ap.parse_args()
if A.dot != 1:
    sys.exit("Đợt 2 (50 ví điểm cao nhất) cần mô hình tốt nhất trên val ở P2b; chưa có.")


def order(addrs, tag):
    return sorted(set(addrs), key=lambda a: hashlib.sha256(f"{a}|{SALT}|{tag}".encode()).hexdigest())


def main():
    c = duckdb.connect()
    c.execute("SET threads=8; SET memory_limit='8GB'")
    D = pathlib.Path(A.daas).resolve()
    rd = lambda f: (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
                    f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")
    daas_all = {r[0] for r in c.execute(f"{rd('operator_accounts')} UNION {rd('affiliate_accounts')} UNION {rd('profit_sharing_contracts')}").fetchall()}
    c.execute(f"ATTACH '{ROOT}/graph/v1/g0/ends.duckdb' AS x (READ_ONLY)")
    sp = f"'{ROOT}/graph/v1/main/split/seeds.parquet'"
    gangs = dict(c.execute(f"SELECT address, band FROM '{ROOT}/graph/v1/xsource/gangs.parquet'").fetchall())

    # ss_test
    ss = [r[0] for r in c.execute(f"SELECT address FROM {sp} WHERE split='test' AND label=1 AND source_group='scamsniffer'").fetchall()]
    picked, per = [], {}
    for a in order(ss, "ss_test"):
        b = gangs.get(a, f"le:{a}")
        if per.get(b, 0) < 5:
            per[b] = per.get(b, 0) + 1
            picked.append(a)
        if len(picked) == 70:
            break
    groups = {"ss_test": picked}
    # daas: affiliate DaaS khoảng test của 21, có cạnh sạch trước t*(test)
    da = [r[0] for r in c.execute(f"""SELECT s.address FROM '{ROOT}/graph/v1/xsource/scores.parquet' s
        JOIN read_csv('{ROOT}/graph/v1/xsource/daas_in_graph.csv') r USING(address) JOIN x.main.n n USING(address)
        WHERE s.win='test' AND s.grp='DA' AND r.role='affiliate'
          AND (EXISTS (SELECT 1 FROM x.main.e WHERE s = n.i AND ts <= {T_TEST}) OR EXISTS (SELECT 1 FROM x.main.e WHERE d = n.i AND ts <= {T_TEST}))""").fetchall()]
    if len(da) != 374:
        sys.exit(f"DỪNG: DaaS dùng ở P1 phải là 374 ví, đang có {len(da)}")
    groups["daas"] = order(da, "daas")[:30]
    # hub_ngoai_nhan
    hb = dict(c.execute("SELECT address, i FROM x.main.n WHERE address IN (?, ?)", [HUB_B613, HUB_7DBF]).fetchall())
    nb = lambda i: f"SELECT CASE WHEN s = {i} THEN d ELSE s END y FROM x.main.e WHERE (s = {i} OR d = {i}) AND ts <= {T_TEST}"
    hub = [r[0] for r in c.execute(f"""SELECT n.address FROM ({nb(hb[HUB_B613])} INTERSECT {nb(hb[HUB_7DBF])}) h JOIN x.main.n n ON n.i = h.y
        WHERE n.address NOT IN (SELECT address FROM '{ROOT}/graph/v1/main/labels/*.parquet' WHERE label = 1)""").fetchall()]
    if len(hub) != 11:
        sys.exit(f"DỪNG: nhóm hub phải có 11 ví ngoài nhãn, đang có {len(hub)}")
    # khong_nhan
    used = set(groups["ss_test"]) | set(groups["daas"]) | set(hub)
    un = [r[0] for r in c.execute(f"SELECT address FROM {sp} WHERE split='test' AND label IS NULL").fetchall()]
    groups["khong_nhan"] = [a for a in order(un, "khong_nhan") if a not in daas_all and a not in used][:100]
    groups["hub_ngoai_nhan"] = order(hub, "hub")
    # gộp, bỏ trùng theo thứ tự nhóm
    seen, rows = set(), []
    for g in ("ss_test", "daas", "khong_nhan", "hub_ngoai_nhan"):
        for a in groups[g]:
            if a not in seen:
                seen.add(a)
                rows.append((a, g))
    mixed = sorted(rows, key=lambda r: hashlib.sha256(f"{r[0]}|{SALT}|tron".encode()).hexdigest())
    out = ROOT / "audit"
    out.mkdir(exist_ok=True)
    PRIV.mkdir(parents=True, exist_ok=True)
    key_rows, batch_sha = [], {}
    nb_ = (len(mixed) + BATCH - 1) // BATCH
    for b in range(nb_):
        part = mixed[b * BATCH:(b + 1) * BATCH]
        f = out / f"batch_{b + 1:02d}.csv"
        if f.exists():
            sys.exit(f"DỪNG: {f} đã có; không ghi đè lô có thể đã được soát")
        with f.open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(COLS)
            for k, (a, _) in enumerate(part, 1):
                w.writerow([k, a] + [""] * (len(COLS) - 2))
        batch_sha[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
        key_rows += [(f.name, k, a, g) for k, (a, g) in enumerate(part, 1)]
    kf = PRIV / f"audit_key_dot{A.dot}.csv"
    with kf.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["lo", "stt", "dia_chi", "nhom"])
        w.writerows(key_rows)
    res = {"dot": A.dot, "salt": SALT, "so_vi": len(mixed),
           "theo_nhom": {g: sum(1 for _, x in rows if x == g) for g in ("ss_test", "daas", "khong_nhan", "hub_ngoai_nhan")},
           "nguon": {"ss_test": f"{len(ss)} phish ScamSniffer tập test chính thức, {len(per)} băng có ví được chọn, tối đa 5 ví mỗi băng",
                     "daas": "374 DaaS affiliate dùng ở P1", "khong_nhan": f"{len(un)} seed không nhãn tập test chính thức",
                     "hub_ngoai_nhan": "11 ví ngoài nhãn của nhóm hub (qc/22_prereg.json)"},
           "chua_lam": "50 ví không nhãn điểm cao nhất (cần mô hình tốt nhất trên val ở P2b): đợt 2",
           "so_lo": nb_, "co_lo": BATCH, "cot": COLS,
           "sha256_dap_an": hashlib.sha256(kf.read_bytes()).hexdigest(), "sha256_lo": batch_sha,
           "ghi_chu": "File lô nằm trong audit/ (gitignore), đáp án nằm ngoài repo. Không xem đáp án trước khi soát xong."}
    txt = json.dumps(res, ensure_ascii=False, indent=1) + "\n"
    assert not re.search(r"0x[0-9a-f]{40}", txt)
    (ROOT / f"qc/26_audit_sample_dot{A.dot}.json").write_text(txt)
    print(json.dumps({k: res[k] for k in ("so_vi", "theo_nhom", "so_lo")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
