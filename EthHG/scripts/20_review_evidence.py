"""Bằng chứng để soát 75 methodId needs_review (maps/method_groups.csv) và 70 cụm contract (maps/contract_clusters.csv).

A. Với mỗi methodId needs_review: số lượt gọi trong e_tx, số contract đích khác nhau, 5 contract đích nhiều nhất kèm
   ntype/ntype_rule của chúng trong nodes_final và nhãn thực thể (nếu có).
B. Với mỗi cụm: số contract của cụm nằm trong đồ thị theo ntype_rule (chỉ node đến được rule 9 mới đổi loại khi đặt tên
   cụm, vì rule 8 đứng sau rule 1–7 trong 09d).

Chạy: .venv/bin/python scripts/20_review_evidence.py [--run]   (mặc định chỉ dry-run)
"""
import csv, json, os, sys

import yaml
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = yaml.safe_load(open(os.path.join(ROOT, "config_main.yaml")))
P, DS, SH = cfg["project"], cfg["dataset"], cfg["shared"]
MAX_GB = 40

mids = [r["method_id"] for r in csv.DictReader(open(os.path.join(ROOT, "maps/method_groups.csv")))
        if r["needs_review"] == "true"]
assert len(mids) == 75, len(mids)
mlist = ",".join(f"'{m}'" for m in mids)

SQL_A = f"""
WITH c AS (
  SELECT method_id, dst, COUNT(*) AS n, COUNT(DISTINCT src) AS n_src
  FROM `{P}.{DS}.e_tx` WHERE method_id IN ({mlist}) GROUP BY method_id, dst
),
r AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY method_id ORDER BY n DESC) AS k,
         SUM(n) OVER (PARTITION BY method_id) AS tot, COUNT(*) OVER (PARTITION BY method_id) AS n_dst
  FROM c
)
SELECT r.method_id, ANY_VALUE(r.tot) AS calls_in_graph, ANY_VALUE(r.n_dst) AS n_dst,
       ARRAY_AGG(STRUCT(r.dst, r.n, r.n_src, nf.ntype, nf.ntype_rule, el.entity_type, el.name) ORDER BY r.n DESC) AS top
FROM r
LEFT JOIN `{P}.{DS}.nodes_final` nf ON nf.address = r.dst
LEFT JOIN `{P}.{SH}.entity_labels` el ON el.address = r.dst
WHERE r.k <= 5
GROUP BY r.method_id
"""

SQL_B = f"""
SELECT ci.sighash_cluster, SPLIT(nf.ntype_rule, ':')[OFFSET(0)] AS rule, nf.ntype, COUNT(*) AS n
FROM `{P}.{DS}.contract_info` ci
JOIN `{P}.{DS}.nodes_final` nf ON nf.address = ci.address
WHERE ci.sighash_cluster IN (SELECT sighash_cluster FROM `{P}.{SH}.contract_clusters`)
GROUP BY 1, 2, 3
"""

client = bigquery.Client(project=P, location="US")
total = 0
for name, sql in (("A", SQL_A), ("B", SQL_B)):
    gb = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)).total_bytes_processed / 1e9
    total += gb
    print(f"dry-run {name}: {gb:.2f} GB")
if "--run" not in sys.argv:
    sys.exit(0)
if total > MAX_GB:
    sys.exit(f"vượt {MAX_GB} GB")
for name, sql, out in (("A", SQL_A, "qc/20_method_evidence.json"), ("B", SQL_B, "qc/20_cluster_rules_in_graph.json")):
    job = client.query(sql)
    rows = [dict(r) for r in job.result()]
    json.dump(rows, open(os.path.join(ROOT, out), "w"), indent=1, default=str)
    print(name, len(rows), "dòng,", round((job.total_bytes_billed or 0) / 1e9, 2), "GB tính phí, job", job.job_id)
