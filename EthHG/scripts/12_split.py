#!/usr/bin/env python3
"""Chia tập 70/10/20 theo thời gian và test_late (SOP Mục 10.2; t* chốt 14/12/2026).

- Seed không có cạnh sạch nào trong đồ thị bị loại (split = 'excluded', QC #10/#25). Các seed này chỉ có cạnh với 0x0.
- Seed có first_seen_global <= L (hết 08/2023) xếp theo (first_seen_global, address), cắt 70/10/20.
- Seed sau L: 'test_late', nhãn chưa chín, không dùng nhãn khi huấn luyện, báo cáo riêng.
- t* là MỘT mốc chung cho mỗi tập: first_seen_global của seed cuối cùng trong train và val; hết ngày L cho test;
  hết cửa sổ cho test_late. Vì vậy không tài khoản val nào có cạnh sạch với ts <= t*(train), tương tự cho test.
- infra_shared_with_train chỉ để báo cáo (D7), không phải đặc trưng.

Ghi graph/v1/main/split/seeds.parquet (không đưa vào git) và qc/12_split_summary.json.
  python scripts/12_split.py
"""
import datetime
import json
import pathlib

import duckdb

HERE = pathlib.Path(__file__).resolve().parents[1]
R = HERE / "graph" / "v1" / "main"
L_END = "2023-09-01 00:00:00"       # L = hết 08/2023
T1 = "2024-01-01 00:00:00"
RATIO = (0.7, 0.8)


def main():
    c = duckdb.connect()
    c.execute("SET memory_limit='24GB'; SET threads=12; SET TimeZone='UTC'")
    c.execute(f"CREATE VIEW e AS SELECT src, dst, ts FROM read_parquet('{R}/edges_clean/*.parquet')")
    c.execute(f"CREATE TABLE ends AS SELECT DISTINCT a FROM (SELECT src a FROM e UNION ALL SELECT dst FROM e)")
    c.execute(f"""CREATE TABLE s AS
      SELECT l.node_id, l.address, l.label, l.source_group, l.listed_before_t0,
             epoch(l.first_seen_global)::BIGINT AS first_seen, g.infra_group,
             l.address IN (SELECT a FROM ends) AS has_edge
      FROM read_parquet('{R}/labels/*.parquet') l
      LEFT JOIN read_csv('{HERE}/qc/10_infra_groups.csv', header=true) g ON g.address = l.address
      WHERE l.in_seed""")
    c.execute(f"""CREATE TABLE r AS
      SELECT node_id, row_number() OVER (ORDER BY first_seen, address) / count(*) OVER () AS p
      FROM s WHERE has_edge AND first_seen < epoch(TIMESTAMP '{L_END}')""")
    c.execute(f"""CREATE TABLE sp AS
      SELECT s.*, CASE WHEN NOT has_edge THEN 'excluded' WHEN p IS NULL THEN 'test_late'
                       WHEN p <= {RATIO[0]} THEN 'train' WHEN p <= {RATIO[1]} THEN 'val' ELSE 'test' END AS split
      FROM s LEFT JOIN r USING (node_id)""")
    ts = dict(c.execute("SELECT split, max(first_seen) FROM sp WHERE split IN ('train','val') GROUP BY 1").fetchall())
    ts["test"] = c.execute(f"SELECT epoch(TIMESTAMP '{L_END}')::BIGINT - 1").fetchone()[0]
    ts["test_late"] = c.execute(f"SELECT epoch(TIMESTAMP '{T1}')::BIGINT - 1").fetchone()[0]
    case = " ".join(f"WHEN '{k}' THEN {v}" for k, v in ts.items())
    # Ranh giới trùng giây: seed val có first_seen = t*(train) sẽ lọt cạnh vào đồ thị train.
    tie = {a: c.execute("SELECT count(*) FROM sp WHERE split=? AND first_seen<=?", [b, ts[a]]).fetchone()[0]
           for a, b in (("train", "val"), ("val", "test"), ("test", "test_late"))}
    c.execute(f"""CREATE TABLE out AS
      SELECT node_id, address, label, source_group, listed_before_t0, first_seen, split,
             CASE split {case} END AS t_star, infra_group,
             CASE WHEN split IN ('val','test','test_late') AND label = 1
                  THEN coalesce(infra_group IN (SELECT infra_group FROM sp WHERE split='train' AND infra_group IS NOT NULL),
                                false) END AS infra_shared_with_train
      FROM sp""")
    (R / "split").mkdir(exist_ok=True)
    c.execute(f"COPY (SELECT * FROM out ORDER BY node_id) TO '{R}/split/seeds.parquet' (FORMAT parquet)")
    # Bậc tại t* và kiểm tra rò rỉ: số seed của tập sau có cạnh sạch trước t* của tập trước
    c.execute("""CREATE TABLE d AS SELECT o.node_id, count(*) FILTER (e.ts <= o.t_star) AS deg_t, min(e.ts) AS first_edge
                 FROM (SELECT src a, ts FROM e UNION ALL SELECT dst, ts FROM e) e
                 JOIN out o ON o.address = e.a WHERE o.t_star IS NOT NULL GROUP BY 1""")
    leak = {f"{b}_before_tstar_{a}": c.execute(
        "SELECT count(*) FROM d JOIN out USING(node_id) WHERE split=? AND first_edge<=?", [b, ts[a]]).fetchone()[0]
        for a, b in (("train", "val"), ("train", "test"), ("val", "test"), ("test", "test_late"))}
    rows = c.execute("""SELECT split, coalesce(label,0) AS pos, count(*) n, min(first_seen) f0, max(first_seen) f1,
        count(*) FILTER (coalesce(deg_t,0)=0) no_edge, median(coalesce(deg_t,0)) med_deg,
        count(*) FILTER (source_group='muldi_b4e') muldi, count(*) FILTER (listed_before_t0) listed,
        count(*) FILTER (infra_shared_with_train) shared, median((t_star-first_seen)/86400.0) med_age
        FROM out LEFT JOIN d USING(node_id) GROUP BY ALL""").fetchall()
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    res = {"L_end_exclusive": L_END, "ratio": "70/10/20", "t_star": {k: {"unix": v, "utc": iso(v)} for k, v in ts.items()},
           "boundary_ties": tie, "leakage_check": leak, "splits": {}}
    for sp in ("train", "val", "test", "test_late", "excluded"):
        p = {r[1]: r for r in rows if r[0] == sp}
        a, b = p[1], p[0]
        res["splits"][sp] = {
            "pos": a[2], "unlabeled": b[2], "pos_rate": round(a[2] / (a[2] + b[2]), 5),
            "first_seen_from": iso(min(a[3], b[3])), "first_seen_to": iso(max(a[4], b[4])),
            "pos_muldi_b4e": a[7], "pos_listed_before_t0": a[8]}
        if sp != "excluded":
            res["splits"][sp].update({
                "pos_no_edge_at_tstar": a[5], "unlabeled_no_edge_at_tstar": b[5],
                "median_clean_deg_at_tstar": {"pos": a[6], "unlabeled": b[6]},
                "median_age_days_at_tstar": {"pos": round(a[10], 1), "unlabeled": round(b[10], 1)}})
        if sp in ("val", "test", "test_late"):
            res["splits"][sp]["pos_infra_shared_with_train"] = a[9]
    (HERE / "qc" / "12_split_summary.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
