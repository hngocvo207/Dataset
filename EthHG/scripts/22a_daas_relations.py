#!/usr/bin/env python3
"""Bảng quan hệ DaaS (đầu vào cho mức L1, việc 3.1). Chỉ MÔ TẢ, chưa áp quy tắc lọc nào.

Định nghĩa (DaaS paper, He et al., IMC 2025, §6.3): một affiliate và một operator "liên kết" khi cùng nhận tiền trong
một giao dịch chia tiền. Repo DaaS_dataset chỉ có 4 danh sách phẳng, nên quan hệ được dựng bằng cách:
  1. Lấy các cạnh trong edges_clean có tx_hash thuộc profit_sharing_transactions.log.
  2. Mọi địa chỉ xuất hiện (src hoặc dst) trong cùng một giao dịch và có trong danh sách DaaS là "cùng tham gia".
     Vai trò lấy thẳng từ danh sách DaaS, KHÔNG suy từ tỉ lệ chia tiền. Gom theo giao dịch chứ không theo chiều
     cạnh, vì với ERC-20 tiền đi thẳng từ nạn nhân tới operator và affiliate (paper §4.2), không qua contract.
  3. Mỗi cặp (affiliate, operator|contract) ghi thời điểm giao dịch chung đầu tiên (t_first) và số giao dịch chung.
     Quy tắc thời gian (cả năm hay theo t*) áp ở bước sau, nên bảng này dùng được cho cả hai phương án.

Giới hạn: đồ thị chỉ giữ cạnh có hai đầu trong node_set, nên chỉ một phần giao dịch chia tiền có mặt (xem JSON).
RA: graph/v1/xsource/daas_relations.parquet và graph/v1/xsource/daas_relations_detail.json (có địa chỉ, KHÔNG lên git:
    RUNBOOK_paper Mục 2 cấm đưa danh sách DaaS lên repo công khai); qc/22a_daas_relations.json chỉ có số đếm và
    tiền tố 8 ký tự của địa chỉ.
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/22a_daas_relations.py --daas ../DaaS_dataset
"""
import argparse
import json
import pathlib
import re

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"
OUT = ROOT / "graph/v1/xsource"

ap = argparse.ArgumentParser()
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
ap.add_argument("--threads", type=int, default=16)
ap.add_argument("--mem", default="30GB")
A = ap.parse_args()
D = pathlib.Path(A.daas).resolve()


def rd(f):
    return (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
            f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")


def main():
    c = duckdb.connect()
    c.execute(f"SET threads={A.threads}; SET memory_limit='{A.mem}'; SET TimeZone='UTC'")
    c.execute(f"""CREATE TABLE lst AS SELECT a address, 'operator' role FROM ({rd('operator_accounts')})
        UNION ALL SELECT a, 'affiliate' FROM ({rd('affiliate_accounts')})
        UNION ALL SELECT a, 'contract' FROM ({rd('profit_sharing_contracts')})""")
    multi = c.execute("SELECT address, list(role ORDER BY role) FROM lst GROUP BY 1 HAVING count(*) > 1 ORDER BY 1").fetchall()
    c.execute(f"CREATE TABLE dtx AS {rd('profit_sharing_transactions')}")
    c.execute(f"""CREATE TABLE ptx AS SELECT lower(tx_hash) tx, src, dst, ts FROM '{G}/edges_clean/*.parquet'
                  WHERE lower(tx_hash) IN (SELECT a FROM dtx)""")
    # một địa chỉ có thể mang hai vai trò (xem 'nhieu_vai_tro'); giữ mọi vai trò
    c.execute("""CREATE TABLE part AS SELECT tx, l.address, l.role, min(ts) ts FROM (
        SELECT tx, src a, ts FROM ptx UNION ALL SELECT tx, dst, ts FROM ptx) x JOIN lst l ON l.address = x.a GROUP BY ALL""")
    c.execute("""CREATE TABLE rel AS SELECT a.address affiliate, b.address doi_tac, b.role vai_tro_doi_tac,
        min(least(a.ts, b.ts))::BIGINT t_first, count(DISTINCT tx)::INT n_tx
        FROM part a JOIN part b USING(tx) WHERE a.role = 'affiliate' AND b.role IN ('operator', 'contract')
        GROUP BY ALL""")
    c.execute(f"COPY (SELECT * FROM rel ORDER BY affiliate, vai_tro_doi_tac, doi_tac) TO '{OUT}/daas_relations.parquet' (FORMAT parquet)")
    q = lambda s: c.execute(s).fetchall()
    res = {
        "giao_dich_chia_tien": {"trong_danh_sach": q("SELECT count(*) FROM dtx")[0][0],
                                "co_canh_trong_do_thi": q("SELECT count(DISTINCT tx) FROM ptx")[0][0],
                                "so_canh": q("SELECT count(*) FROM ptx")[0][0],
                                "co_ca_operator_va_affiliate": q("""SELECT count(*) FROM (SELECT tx FROM part GROUP BY tx
                                    HAVING bool_or(role='operator') AND bool_or(role='affiliate'))""")[0][0]},
        "nhieu_vai_tro": [{"address": a, "vai_tro": r} for a, r in multi],
        "quan_he": {r[0]: {"so_affiliate": r[1], "so_doi_tac": r[2]} for r in
                    q("SELECT vai_tro_doi_tac, count(DISTINCT affiliate), count(DISTINCT doi_tac) FROM rel GROUP BY 1")},
        "so_operator_moi_affiliate": {str(k): n for k, n in q("""SELECT k, count(*) FROM (SELECT affiliate, count(*) k FROM rel
                                    WHERE vai_tro_doi_tac='operator' GROUP BY 1) GROUP BY 1 ORDER BY 1""")},
        "operator_nhieu_affiliate_nhat": [{"operator": a, "so_affiliate": n} for a, n in
                    q("""SELECT doi_tac, count(*) n FROM rel WHERE vai_tro_doi_tac='operator' GROUP BY 1 ORDER BY n DESC, 1 LIMIT 10""")],
    }
    one = res["so_operator_moi_affiliate"].get("1", 0)
    tot = sum(res["so_operator_moi_affiliate"].values())
    res["doi_chieu_paper"] = {"ti_le_affiliate_chi_1_operator": round(one / tot, 4) if tot else None,
                              "paper_6_3": 0.604,
                              "ghi_chu": "Paper tính trên toàn bộ dữ liệu DaaS; ở đây chỉ trên phần giao dịch có trong đồ thị."}
    (OUT / "daas_relations_detail.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    short = lambda a: a[:8] + "…"
    pub = json.loads(json.dumps(res))
    pub["nhieu_vai_tro"] = [{"address": short(x["address"]), "vai_tro": x["vai_tro"]} for x in pub["nhieu_vai_tro"]]
    pub["operator_nhieu_affiliate_nhat"] = [{"operator": short(x["operator"]), "so_affiliate": x["so_affiliate"]}
                                           for x in pub["operator_nhieu_affiliate_nhat"]]
    txt = json.dumps(pub, ensure_ascii=False, indent=1) + "\n"
    assert not re.search(r"0x[0-9a-f]{40}", txt), "còn địa chỉ đầy đủ trong file công khai"
    (ROOT / "qc/22a_daas_relations.json").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
