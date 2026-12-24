#!/usr/bin/env python3
"""P1 (RUNBOOK_paper Mục 5): tách hạ tầng L0–L2, nhóm hub, băng, cổng G1. Làm đúng theo qc/22_prereg.json (bản CHỐT).

Chỉ dùng điểm có sẵn trong graph/v1/xsource/scores.parquet (script 21), không train lại.
Cạnh: graph/v1/g0/ends.duckdb (bản số hóa của 513.324.872 cạnh sạch), giao dịch chia tiền DaaS lấy từ edges_clean.

Định nghĩa (xem qc/22_prereg.json):
  - Khoảng chấm: khoảng 'test' của 21 (first_seen trong (t*train, t*test]). Phish train = SS khoảng train (1.769).
  - Quần thể: ví có >= 1 cạnh sạch ts <= t*(test); áp cho phish và nền.
  - L1 (chính): bỏ ví kề (ts <= t*test) một node contract/operator DaaS mà phish train kề (ts <= t*train).
  - L2 (chính, cộng dồn): bỏ thêm ví kề trực tiếp phish train, hoặc chung với phish train một láng giềng loại eoa
    hay contract_other có <= 5.000 láng giềng khác nhau (ts <= t*test).
  - Đối chiếu: L1 theo giao dịch chia tiền; L1 cả năm; L1 cả năm chỉ operator; L2 thêm nft; giữ phish không cạnh.
  - Băng: nối hai phish chung >= 2 láng giềng thỏa điều kiện L2 (ts <= t*test), dựng trên toàn bộ phish; phish lẻ là
    một băng. Bootstrap 1.000 lần theo băng; DaaS thêm bootstrap theo operator chính.
  - G1: sage_SS, DaaS affiliate mức L2, nền U2 mức L2, recall ở FPR 1% (ước lượng điểm).
RA: qc/22_disjoint.json, qc/22_disjoint.md, graph/v1/xsource/gangs.parquet (có địa chỉ, không lên git).
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/22_disjoint.py
"""
import argparse
import json
import pathlib
import re
import sys
import time

import duckdb
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from eval_lib import auroc, group_bootstrap, measure, recall_at_fpr  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
XS = ROOT / "graph/v1/xsource"
HUB_B613 = "0xb613db4e13ed468dfcf88d269a0af3d7a4df1ef5"
HUB_7DBF = "0x7dbffd0aaff69c5967fa04dcdce5553fbcc11ec3"
L2_TYPES = ("eoa", "contract_other")
HUB_K = 5000
NBOOT = 1000

ap = argparse.ArgumentParser()
ap.add_argument("--daas", default=str(ROOT.parent / "DaaS_dataset"))
ap.add_argument("--threads", type=int, default=16)
ap.add_argument("--mem", default="40GB")
A = ap.parse_args()
D = pathlib.Path(A.daas).resolve()
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)


def rd(f):
    return (f"SELECT DISTINCT lower(trim(a)) a FROM read_csv('{D}/{f}.log', header=false, delim='|', "
            f"columns={{'a':'VARCHAR'}}) WHERE length(trim(a)) > 0")


def build(c, ttr, tte):
    c.execute(f"ATTACH '{ROOT}/graph/v1/g0/ends.duckdb' AS x (READ_ONLY)")
    c.execute(f"CREATE TABLE nt AS SELECT o.i, p.ntype FROM x.main.n o JOIN '{ROOT}/graph/v1/main/nodes/*.parquet' p USING(address)")
    c.execute(f"CREATE TABLE sc AS SELECT s.*, o.i FROM '{XS}/scores.parquet' s JOIN x.main.n o USING(address)")
    c.execute(f"CREATE TABLE role AS SELECT address, role FROM read_csv('{XS}/daas_in_graph.csv')")
    c.execute("CREATE TABLE trp AS SELECT i FROM sc WHERE grp='SS' AND win='train'")
    n_trp = c.execute("SELECT count(*) FROM trp").fetchone()[0]
    if n_trp != 1769:
        sys.exit(f"DỪNG: phish train = {n_trp}, prereg ghi 1.769")
    c.execute("""CREATE TABLE tg AS SELECT i, address,
        CASE WHEN grp='DA' AND address NOT IN (SELECT address FROM role WHERE role='affiliate') THEN 'DA_operator' ELSE grp END grp,
        deg_mask, bac_SS, tuoi_SS, lgbm_SS, sage_SS, lgbm_DA, sage_DA
        FROM sc WHERE win='test' AND grp IN ('SS','DA','U1','U2')""")
    # quần thể: >= 1 cạnh sạch ts <= t*test
    c.execute(f"""CREATE TABLE has_e AS SELECT DISTINCT i FROM (
        SELECT s i FROM x.main.e WHERE ts <= {tte} AND s IN (SELECT i FROM tg)
        UNION ALL SELECT d FROM x.main.e WHERE ts <= {tte} AND d IN (SELECT i FROM tg))""")
    log("quần thể xong")
    c.execute(f"CREATE TABLE dnode AS SELECT o.i, CASE WHEN address IN ({rd('operator_accounts')}) THEN 'operator' ELSE 'contract' END r "
              f"FROM x.main.n o WHERE address IN ({rd('operator_accounts')} UNION {rd('profit_sharing_contracts')})")
    c.execute(f"""CREATE TABLE zt AS SELECT DISTINCT z FROM (
        SELECT d z FROM x.main.e WHERE s IN (SELECT i FROM trp) AND ts <= {ttr}
        UNION ALL SELECT s FROM x.main.e WHERE d IN (SELECT i FROM trp) AND ts <= {ttr})""")
    c.execute(f"""CREATE TABLE tz AS SELECT DISTINCT i, z FROM (
        SELECT tg.i, e.d z FROM x.main.e e JOIN tg ON e.s = tg.i WHERE e.ts <= {tte}
        UNION ALL SELECT tg.i, e.s FROM x.main.e e JOIN tg ON e.d = tg.i WHERE e.ts <= {tte}) WHERE z <> i""")
    log("láng giềng phish train và ví chấm xong")
    # L1 chính: kề cùng node DaaS
    c.execute("CREATE TABLE S AS SELECT i, r FROM dnode WHERE i IN (SELECT z FROM zt)")
    c.execute("CREATE TABLE l1 AS SELECT DISTINCT i FROM tz WHERE z IN (SELECT i FROM S)")
    # đối chiếu: cả năm (mọi cạnh 2023 trong đồ thị), cả năm chỉ operator
    c.execute("""CREATE TABLE zt_all AS SELECT DISTINCT z FROM (
        SELECT d z FROM x.main.e WHERE s IN (SELECT i FROM trp) AND d IN (SELECT i FROM dnode)
        UNION ALL SELECT s FROM x.main.e WHERE d IN (SELECT i FROM trp) AND s IN (SELECT i FROM dnode))""")
    c.execute("""CREATE TABLE tz_d AS SELECT DISTINCT i, z FROM (
        SELECT tg.i, e.d z FROM x.main.e e JOIN tg ON e.s = tg.i WHERE e.d IN (SELECT i FROM dnode)
        UNION ALL SELECT tg.i, e.s FROM x.main.e e JOIN tg ON e.d = tg.i WHERE e.s IN (SELECT i FROM dnode))""")
    c.execute("CREATE TABLE l1_canam AS SELECT DISTINCT i FROM tz_d WHERE z IN (SELECT z FROM zt_all)")
    c.execute("CREATE TABLE l1_canam_op AS SELECT DISTINCT i FROM tz_d WHERE z IN (SELECT z FROM zt_all) AND z IN (SELECT i FROM dnode WHERE r='operator')")
    # đối chiếu: theo giao dịch chia tiền (bảng 22a)
    c.execute(f"""CREATE TABLE l1_tx AS WITH r AS (SELECT * FROM '{XS}/daas_relations.parquet'),
        trpa AS (SELECT address FROM x.main.n WHERE i IN (SELECT i FROM trp)),
        it AS (SELECT doi_tac x FROM r WHERE affiliate IN (SELECT address FROM trpa) AND t_first <= {ttr}
               UNION SELECT a FROM ({rd('operator_accounts')}) WHERE a IN (SELECT address FROM trpa))
        SELECT DISTINCT n.i FROM r JOIN x.main.n n ON n.address = r.affiliate WHERE r.doi_tac IN (SELECT x FROM it) AND r.t_first <= {tte}""")
    log("L1 xong")
    # phish cho băng: toàn bộ phish trong scores.parquet
    c.execute("CREATE TABLE ph AS SELECT DISTINCT i FROM sc WHERE grp IN ('SS','DA')")
    c.execute(f"""CREATE TABLE pz AS SELECT DISTINCT p, z FROM (
        SELECT e.s p, e.d z FROM x.main.e e WHERE e.s IN (SELECT i FROM ph) AND e.ts <= {tte}
        UNION ALL SELECT e.d, e.s FROM x.main.e e WHERE e.d IN (SELECT i FROM ph) AND e.ts <= {tte}) WHERE p <> z""")
    c.execute(f"""CREATE TABLE zneed AS SELECT z FROM tz WHERE z IN (SELECT z FROM zt)
        UNION SELECT z FROM (SELECT z FROM pz GROUP BY z HAVING count(*) >= 2) q
              WHERE z IN (SELECT i FROM nt WHERE ntype IN {L2_TYPES})""")
    c.execute(f"""CREATE TABLE zdeg AS SELECT z, count(DISTINCT nb) k FROM (
        SELECT e.s z, e.d nb FROM x.main.e e WHERE e.s IN (SELECT z FROM zneed) AND e.ts <= {tte}
        UNION ALL SELECT e.d, e.s FROM x.main.e e WHERE e.d IN (SELECT z FROM zneed) AND e.ts <= {tte}) GROUP BY 1""")
    log("bậc láng giềng chung xong")
    c.execute("CREATE TABLE adj AS SELECT DISTINCT i FROM tz WHERE z IN (SELECT i FROM trp)")
    c.execute(f"""CREATE TABLE hit AS SELECT DISTINCT tz.i, nt.ntype FROM tz JOIN zdeg USING(z) JOIN nt ON nt.i = tz.z
        WHERE zdeg.k <= {HUB_K} AND tz.z IN (SELECT z FROM zt) AND tz.z NOT IN (SELECT i FROM trp)""")
    c.execute(f"CREATE TABLE l2 AS SELECT i FROM l1 UNION SELECT i FROM adj UNION SELECT i FROM hit WHERE ntype IN {L2_TYPES}")
    c.execute("CREATE TABLE l2_nft AS SELECT i FROM l2 UNION SELECT i FROM hit WHERE ntype = 'nft'")
    # cặp phish cho băng
    c.execute(f"""CREATE TABLE pairs AS SELECT a.p p, b.p q FROM pz a JOIN pz b ON a.z = b.z AND a.p < b.p
        WHERE a.z IN (SELECT z FROM zdeg WHERE k <= {HUB_K}) AND a.z IN (SELECT i FROM nt WHERE ntype IN {L2_TYPES})
        GROUP BY 1, 2 HAVING count(*) >= 2""")
    log("L2 và cặp phish xong")


def bands(c):
    ph = [r[0] for r in c.execute("SELECT i FROM ph ORDER BY i").fetchall()]
    parent = {p: p for p in ph}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p, q in c.execute("SELECT p, q FROM pairs").fetchall():
        ra, rb = find(p), find(q)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    band = {p: find(p) for p in ph}
    import pyarrow as pa
    c.register("bd", pa.table({"i": list(band), "band": list(band.values())}))
    c.execute("CREATE TABLE band AS SELECT bd.i, bd.band, count(*) OVER (PARTITION BY bd.band) size FROM bd")
    c.execute(f"""COPY (SELECT n.address, b.band, b.size FROM band b JOIN x.main.n n USING(i) ORDER BY b.band, n.address)
                  TO '{XS}/gangs.parquet' (FORMAT parquet)""")
    sizes = c.execute("SELECT size, count(*) FROM (SELECT band, any_value(size) size FROM band GROUP BY band) GROUP BY 1 ORDER BY 1").fetchall()
    return {"so_phish": len(ph), "so_bang": sum(n for _, n in sizes), "so_bang_le": dict(sizes).get(1, 0),
            "bang_lon_nhat": max(s for s, _ in sizes), "so_cap_noi": c.execute("SELECT count(*) FROM pairs").fetchone()[0]}


def primary_operator(c):
    c.execute(f"""CREATE TABLE op AS SELECT n.i, arg_max(r.doi_tac, (r.n_tx, -r.t_first, r.doi_tac)) op
        FROM '{XS}/daas_relations.parquet' r JOIN x.main.n n ON n.address = r.affiliate
        WHERE r.vai_tro_doi_tac = 'operator' GROUP BY n.i""")


def stats_block(P, Q, dP, dQ, gP, opP=None):
    r = measure(P, Q, dP, dQ)
    rec = lambda a, b: recall_at_fpr(a, b, 0.01)
    r["ci_bang_auroc"], r["so_bang"] = group_bootstrap(P, Q, gP, auroc, NBOOT, 0)
    r["ci_bang_recall_fpr1"], _ = group_bootstrap(P, Q, gP, rec, NBOOT, 0)
    thr = np.quantile(Q, 0.99)
    hit = P > thr
    ub = np.unique(gP)
    r["recall_fpr1_tb_theo_bang"] = float(np.mean([hit[gP == b].mean() for b in ub]))
    if opP is not None:
        r["ci_operator_recall_fpr1"], r["so_nhom_operator"] = group_bootstrap(P, Q, opP, rec, NBOOT, 0)
    return r


def main():
    T = json.loads((ROOT / "qc/12_split_summary.json").read_text())["t_star"]
    ttr, tte = T["train"]["unix"], T["test"]["unix"]
    assert (ttr, tte) == (1685456651, 1693526399), (ttr, tte)
    pre = json.loads((ROOT / "qc/22_prereg.json").read_text())
    assert pre["trang_thai"].startswith("CHOT"), "prereg chưa chốt"
    c = duckdb.connect()
    tmp = XS / "_tmp22"
    tmp.mkdir(exist_ok=True)
    c.execute(f"SET threads={A.threads}; SET memory_limit='{A.mem}'; SET TimeZone='UTC'; SET temp_directory='{tmp}'; SET preserve_insertion_order=false")
    build(c, ttr, tte)
    R = {"prereg": "qc/22_prereg.json", "t_star": {"train": ttr, "test": tte}, "so_node_DaaS_S": c.execute("SELECT r, count(*) FROM S GROUP BY 1").fetchall()}
    R["bang"] = bands(c)
    primary_operator(c)
    log("băng xong", R["bang"])

    df = c.execute("""SELECT tg.*, (h.i IS NOT NULL) has_e, (l1.i IS NOT NULL) l1, (l2.i IS NOT NULL) l2, (l2n.i IS NOT NULL) l2n,
        (lt.i IS NOT NULL) l1tx, (la.i IS NOT NULL) l1ca, (lo.i IS NOT NULL) l1cao,
        coalesce(b.band, -tg.i) band, coalesce(op.op, 'le_' || tg.i::VARCHAR) op
        FROM tg LEFT JOIN has_e h USING(i) LEFT JOIN l1 USING(i) LEFT JOIN l2 USING(i) LEFT JOIN l2_nft l2n USING(i)
        LEFT JOIN l1_tx lt USING(i) LEFT JOIN l1_canam la USING(i) LEFT JOIN l1_canam_op lo USING(i)
        LEFT JOIN band b USING(i) LEFT JOIN op USING(i)""").fetchnumpy()
    df = {k: np.asarray(v) for k, v in df.items()}
    # prereg (USER 22/12c, A): ví không có điểm GraphSAGE (bậc 0 sau che) nhận điểm thấp hơn mọi điểm thật, phish và nền hòa nhau
    R["vi_khong_diem_GraphSAGE"] = {}
    for s in ("sage_SS", "sage_DA"):
        v = df[s].astype(float)
        bad = np.isnan(v)
        R["vi_khong_diem_GraphSAGE"][s] = int((bad & df["has_e"].astype(bool)).sum())
        v[bad] = np.nanmin(v) - 1.0
        df[s] = v
    for s in ("bac_SS", "tuoi_SS", "lgbm_SS", "lgbm_DA"):
        assert not np.isnan(df[s].astype(float)).any(), s
    grp = df["grp"].astype(str)
    # nhãn nhóm bootstrap: băng (phish ngoài bảng ph thì là băng lẻ theo i), operator chính (không có -> nhóm riêng)
    band = df["band"].astype(np.int64)
    opg = df["op"].astype(str)

    pop = df["has_e"].astype(bool)
    R["quan_the"] = {g: {"tong": int((grp == g).sum()), "bi_bo_khong_canh": int(((grp == g) & ~pop).sum()),
                         "bac_0_sau_che_van_giu": int(((grp == g) & pop & (df["deg_mask"] == 0)).sum())}
                     for g in ("SS", "DA", "DA_operator", "U1", "U2")}
    levels = {"L0": pop, "L1": pop & ~df["l1"], "L2": pop & ~df["l2"],
              "doi_chieu_L1_giao_dich": pop & ~df["l1tx"], "doi_chieu_L1_ca_nam": pop & ~df["l1ca"],
              "doi_chieu_L1_ca_nam_chi_operator": pop & ~df["l1cao"], "doi_chieu_L2_them_nft": pop & ~df["l2n"]}
    R["so_vi_con_lai"] = {lv: {g: int(((grp == g) & m).sum()) for g in ("SS", "DA", "DA_operator", "U1", "U2")} for lv, m in levels.items()}
    for lv in ("L0", "L1", "L2"):
        R["so_vi_con_lai"][lv]["bac_trung_vi"] = {g: float(np.median(df["deg_mask"][(grp == g) & levels[lv]]))
                                                 for g in ("SS", "DA", "U1", "U2") if ((grp == g) & levels[lv]).any()}
    log("số ví còn lại", json.dumps(R["so_vi_con_lai"]))

    pairs = [("SS", "U1", ["bac_SS", "tuoi_SS", "lgbm_SS", "sage_SS"]),
             ("DA", "U2", ["bac_SS", "tuoi_SS", "lgbm_SS", "sage_SS", "lgbm_DA", "sage_DA"])]
    R["ket_qua"] = {}
    for lv, m in levels.items():
        R["ket_qua"][lv] = {}
        for g, bg, models in pairs:
            ip, iq = np.flatnonzero((grp == g) & m), np.flatnonzero((grp == bg) & m)
            for s in models:
                key = f"{s}:{g}|{bg}"
                R["ket_qua"][lv][key] = stats_block(df[s][ip], df[s][iq], df["deg_mask"][ip], df["deg_mask"][iq], band[ip],
                                                    opg[ip] if g == "DA" else None)
        log("đo xong", lv)

    # G1
    l2 = levels["L2"]
    ip, iq = np.flatnonzero((grp == "DA") & l2), np.flatnonzero((grp == "U2") & l2)
    g1 = R["ket_qua"]["L2"]["sage_SS:DA|U2"]
    rv = g1["recall_fpr1"]
    if g1["n_pos"] < 50:
        nhanh = "chua_ket_luan"
    else:
        nhanh = "di_tiep" if rv >= 0.30 else ("thu_hep" if rv >= 0.10 else "dung")
    thr = float(np.quantile(df["sage_SS"][iq], 0.99))
    # nhóm operator ở L2
    ops = {}
    for o in opg[ip]:
        ops[o] = ops.get(o, 0) + 1
    named = sorted(((n, o) for o, n in ops.items() if not o.startswith("le_")), reverse=True)
    biggest = named[0] if named else (0, None)
    g1_op = {"so_affiliate_moi_nhom": [n for n, _ in named], "so_affiliate_khong_co_operator": sum(o.startswith("le_") for o in opg[ip]),
             "nhom_lon_nhat_ti_le": biggest[0] / len(ip) if len(ip) else None}
    if biggest[1] is not None and biggest[0] / len(ip) > 0.5:
        keep = opg[ip] != biggest[1]
        g1_op["recall_fpr1_khi_bo_nhom_lon_nhat"] = recall_at_fpr(df["sage_SS"][ip][keep], df["sage_SS"][iq], 0.01)
        g1_op["n_khi_bo_nhom_lon_nhat"] = int(keep.sum())
    # đối chiếu: giữ phish không có cạnh nào (điểm thấp hơn mọi ví nền)
    nz = np.flatnonzero((grp == "DA") & ~pop)
    Pz = np.r_[df["sage_SS"][ip], np.full(len(nz), -np.inf)]
    R["G1"] = {"phep_do": "sage_SS, DaaS affiliate mức L2, nền U2 mức L2, recall ở FPR 1%", "n_phish": g1["n_pos"], "n_nen": g1["n_nen"],
               "recall_fpr1": rv, "ci_bang": g1["ci_bang_recall_fpr1"], "ci_operator": g1["ci_operator_recall_fpr1"],
               "recall_tb_theo_bang": g1["recall_fpr1_tb_theo_bang"], "nguong_diem": thr, "nhanh": nhanh,
               "nguong_prereg": "đi tiếp >= 0,30; thu hẹp 0,10–0,30; dừng < 0,10; < 50 phish: chưa kết luận",
               "nhom_operator_L2": g1_op,
               "doi_chieu_giu_phish_khong_canh": {"them": int(len(nz)), "recall_fpr1": recall_at_fpr(Pz, df["sage_SS"][iq], 0.01)},
               "tham_chieu_sage_DA": R["ket_qua"]["L2"]["sage_DA:DA|U2"]["recall_fpr1"]}
    # PHÂN TÍCH SAU (không thuộc prereg, không đổi nhánh G1): phish trúng có dồn vào một băng không
    bP = band[ip]
    ub, cnt = np.unique(bP, return_counts=True)
    top = ub[cnt.argmax()]
    inb = bP == top
    hitP = df["sage_SS"][ip] > thr
    trp_in = c.execute(f"SELECT count(*) FROM band WHERE band = {int(top)} AND i IN (SELECT i FROM trp)").fetchone()[0]
    R["G1"]["phan_tich_sau_theo_bang"] = {
        "ghi_chu": "Mô tả sau khi thấy kết quả; không thuộc prereg, không dùng để đổi nhánh G1.",
        "so_bang_trong_101": int(len(ub)),
        "bang_lon_nhat": {"so_DaaS_L2": int(inb.sum()), "trung": int(hitP[inb].sum()), "recall": float(hitP[inb].mean()),
                          "tong_phish_trong_bang": int(c.execute(f"SELECT count(*) FROM band WHERE band = {int(top)}").fetchone()[0]),
                          "phish_train_trong_bang": int(trp_in)},
        "ngoai_bang_lon_nhat": {"so_DaaS_L2": int((~inb).sum()), "trung": int(hitP[~inb].sum()),
                                "recall": float(hitP[~inb].mean()) if (~inb).any() else None, "chua_ket_luan": int((~inb).sum()) < 50}}
    # operator DaaS báo riêng
    io = np.flatnonzero((grp == "DA_operator") & pop)
    R["DA_operator"] = {"n": int(len(io)), "vuot_nguong_G1": int((df["sage_SS"][io] > thr).sum())}
    # nạn nhân DaaS
    c.execute(f"CREATE TABLE dtx AS {rd('profit_sharing_transactions')}")
    c.execute(f"""CREATE TABLE vic AS SELECT n.i FROM '{ROOT}/graph/v1/main/edges_clean/*.parquet' e
        JOIN x.main.n n ON n.address = e.src JOIN nt ON nt.i = n.i
        WHERE lower(e.tx_hash) IN (SELECT a FROM dtx) AND e.ts <= {tte} AND nt.ntype = 'eoa'
          AND e.src NOT IN ({rd('operator_accounts')} UNION {rd('affiliate_accounts')} UNION {rd('profit_sharing_contracts')})
        GROUP BY n.i""")
    vic = set(r[0] for r in c.execute("SELECT i FROM vic").fetchall())
    iv = np.array([k for k in range(len(grp)) if grp[k] in ("U1", "U2") and pop[k] and df["i"][k] in vic])
    R["nan_nhan_DaaS"] = {"n": int(len(iv)), "theo_nhom": {g: int((grp[iv] == g).sum()) for g in ("U1", "U2")},
                          "con_lai_L1": int(levels["L1"][iv].sum()), "con_lai_L2": int(levels["L2"][iv].sum()),
                          "fpr_o_nguong_G1": float((df["sage_SS"][iv] > thr).mean()) if len(iv) else None,
                          "so_vuot_nguong": int((df["sage_SS"][iv] > thr).sum()),
                          "chua_ket_luan": len(iv) < 50}
    log("G1", json.dumps(R["G1"], default=float))

    # nhóm hub (RUNBOOK 5.2), t*(test) cho mọi ví
    hb = {a: c.execute("SELECT i FROM x.main.n WHERE address = ?", [a]).fetchone()[0] for a in (HUB_B613, HUB_7DBF)}
    c.execute(f"""CREATE TABLE hubg AS SELECT y i FROM (
        SELECT CASE WHEN s = {hb[HUB_B613]} THEN d ELSE s END y FROM x.main.e WHERE (s = {hb[HUB_B613]} OR d = {hb[HUB_B613]}) AND ts <= {tte}
        INTERSECT
        SELECT CASE WHEN s = {hb[HUB_7DBF]} THEN d ELSE s END y FROM x.main.e WHERE (s = {hb[HUB_7DBF]} OR d = {hb[HUB_7DBF]}) AND ts <= {tte})""")
    hg = set(r[0] for r in c.execute("SELECT i FROM hubg").fetchall())
    comp = c.execute("""SELECT coalesce(s.win || '_' || s.grp, 'ngoai_scores') k, count(*) FROM hubg h LEFT JOIN sc s USING(i) GROUP BY 1 ORDER BY 1""").fetchall()
    seeds = c.execute(f"""SELECT count(*) FROM hubg h JOIN x.main.n y USING(i)
        WHERE y.address IN (SELECT address FROM '{ROOT}/graph/v1/main/labels/*.parquet' WHERE label = 1)""").fetchone()[0]
    inh = np.array([i in hg for i in df["i"]])
    hub = {"so_vi": len(hg), "thanh_phan": dict(comp), "so_vi_co_nhan_phish": seeds}
    for lv in ("L0", "L2"):
        m = levels[lv]
        a = np.flatnonzero((grp == "SS") & m); q = np.flatnonzero((grp == "U1") & m)
        a2 = np.flatnonzero((grp == "SS") & m & ~inh); q2 = np.flatnonzero((grp == "U1") & m & ~inh)
        s = df["sage_SS"]
        hub[f"SS_{lv}"] = {"co_nhom": {"n": int(len(a)), "auroc": auroc(s[a], s[q]), "recall_fpr1": recall_at_fpr(s[a], s[q], 0.01)},
                           "bo_nhom": {"n": int(len(a2)), "auroc": auroc(s[a2], s[q2]), "recall_fpr1": recall_at_fpr(s[a2], s[q2], 0.01)}}
        ih = np.flatnonzero((grp == "SS") & m & inh)
        if len(ih):
            hub[f"SS_{lv}"]["trong_nhom"] = {"n": int(len(ih)), "recall_fpr1": float((s[ih] > np.quantile(s[q], 0.99)).mean()),
                                             "diem_trung_vi": float(np.median(s[ih])), "bac_sau_che_trung_vi": float(np.median(df["deg_mask"][ih]))}
    # mẫu giao dịch (câu 1) và bằng chứng về hai hub (câu 4)
    hub["mau_giao_dich"] = {
        "tu_7dbf_toi_nhom": c.execute(f"""SELECT count(*), count(DISTINCT d), min(amt), median(amt), max(amt), min(ts), max(ts)
            FROM x.main.e WHERE s = {hb[HUB_7DBF]} AND d IN (SELECT i FROM hubg) AND ts <= {tte}""").fetchone(),
        "tu_nhom_toi_b613": c.execute(f"""SELECT count(*), count(DISTINCT s), min(amt), median(amt), max(amt), min(ts), max(ts)
            FROM x.main.e WHERE d = {hb[HUB_B613]} AND s IN (SELECT i FROM hubg) AND ts <= {tte}""").fetchone(),
        "cot": ["so_canh", "so_vi", "amt_min", "amt_trung_vi", "amt_max", "ts_min", "ts_max"]}
    ev = {}
    for name, a in (("b613", HUB_B613), ("7dbf", HUB_7DBF)):
        i = hb[a]
        ev[name] = {"ntype": c.execute(f"SELECT ntype FROM nt WHERE i = {i}").fetchone()[0],
                    "trong_scores": c.execute(f"SELECT list(win || '_' || grp) FROM sc WHERE i = {i}").fetchone()[0],
                    "canh_ra_vao_den_t_test": c.execute(f"SELECT count(*) FILTER (s = {i}), count(*) FILTER (d = {i}) FROM x.main.e WHERE (s = {i} OR d = {i}) AND ts <= {tte}").fetchone(),
                    "doi_tac_khac_nhau": c.execute(f"SELECT count(DISTINCT CASE WHEN s = {i} THEN d ELSE s END) FROM x.main.e WHERE (s = {i} OR d = {i}) AND ts <= {tte}").fetchone()[0],
                    "hoat_dong_dau_cuoi": c.execute(f"SELECT min(ts), max(ts) FROM x.main.e WHERE s = {i} OR d = {i}").fetchone()}
    hub["hai_hub"] = ev
    R["nhom_hub"] = hub
    log("nhóm hub xong")

    txt = json.dumps(R, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"
    for a in re.findall(r"0x[0-9a-f]{40}", txt):
        sys.exit(f"DỪNG: còn địa chỉ đầy đủ trong qc ({a[:10]}…)")
    (ROOT / "qc/22_disjoint.json").write_text(txt)
    (ROOT / "qc/22_disjoint.md").write_text(report(R))
    log("Xong. Đọc qc/22_disjoint.md")


def report(R):
    f = lambda v: "–" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
    ci = lambda v: f"[{v[0]:.3f}; {v[1]:.3f}]"
    g = R["G1"]
    L = ["# P1: tách hạ tầng và cổng G1", "",
         "Tạo bởi `scripts/22_disjoint.py` theo `qc/22_prereg.json` (bản CHỐT). Số liệu đầy đủ trong `qc/22_disjoint.json`.", "",
         "## Cổng G1", "",
         f"- Phép đo: {g['phep_do']}.",
         f"- {g['n_phish']} phish, {g['n_nen']} ví nền. **Recall ở FPR 1% = {g['recall_fpr1']:.3f}**; CI 95% theo băng {ci(g['ci_bang'])}, theo operator {ci(g['ci_operator'])}; recall trung bình theo băng {g['recall_tb_theo_bang']:.3f}.",
         f"- Nhánh theo ngưỡng chốt trước: **{g['nhanh']}** ({g['nguong_prereg']}).",
         f"- Đối chiếu giữ phish không có cạnh: thêm {g['doi_chieu_giu_phish_khong_canh']['them']} ví, recall {g['doi_chieu_giu_phish_khong_canh']['recall_fpr1']:.3f}.",
         f"- Tham chiếu GraphSAGE học trên nhãn DaaS (sage_DA): recall {g['tham_chieu_sage_DA']:.3f}.",
         f"- Nhóm operator ở L2: {g['nhom_operator_L2']}.",
         f"- Phân tích sau, không thuộc prereg: {g['phan_tich_sau_theo_bang']}.", "",
         "## Số ví còn lại", "", "| Mức | SS | DaaS affiliate | DaaS operator | U1 | U2 |", "|---|---:|---:|---:|---:|---:|"]
    for lv, d in R["so_vi_con_lai"].items():
        L.append(f"| {lv} | {d['SS']} | {d['DA']} | {d['DA_operator']} | {d['U1']} | {d['U2']} |")
    L += ["", "## Kết quả theo mức", "",
          "| Mức | Điểm: phish \\| nền | n phish | AUROC | CI băng | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% | CI băng | Recall TB theo băng |",
          "|---|---|---:|---:|---|---:|---:|---:|---|---:|"]
    for lv, d in R["ket_qua"].items():
        for k, r in d.items():
            L.append(f"| {lv} | {k} | {r['n_pos']}{' (chưa kết luận)' if r['chua_ket_luan'] else ''} | {f(r['auroc'])} | {ci(r['ci_bang_auroc'])} | "
                     f"{f(r.get('auroc_khop_bac'))} | {f(r['auprc_1_100'])} | {f(r['recall_fpr1'])} | {ci(r['ci_bang_recall_fpr1'])} | {f(r['recall_fpr1_tb_theo_bang'])} |")
    v = R["nan_nhan_DaaS"]
    L += ["", "## Nạn nhân DaaS trong nền", "",
          f"{v['n']} ví (U1 {v['theo_nhom']['U1']}, U2 {v['theo_nhom']['U2']}); còn {v['con_lai_L1']} ở L1, {v['con_lai_L2']} ở L2. "
          f"Ở ngưỡng G1: {v['so_vuot_nguong']} ví vượt ngưỡng, FPR {f(v['fpr_o_nguong_G1'])}{' (dưới 50 ví: chưa kết luận)' if v['chua_ket_luan'] else ''}.",
          "", f"DaaS operator (báo riêng): {R['DA_operator']}.", "", "## Nhóm hub", "", "```", json.dumps(R["nhom_hub"], ensure_ascii=False, indent=1, default=str), "```",
          "", f"Băng: {R['bang']}.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
