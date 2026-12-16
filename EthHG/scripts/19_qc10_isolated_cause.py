"""QC #10/#25: xác nhận nguyên nhân 909 seed cô lập (split = excluded trong split/seeds.parquet) bằng BigQuery.

Giả thuyết (PROCESS_LOG #57): 06a/06b bỏ láng giềng 0x0, nên seed chỉ có mint/burn với 0x0 mất hết cạnh.
Truy vấn đếm sự kiện của từng seed trong ev_window theo loại đối tác (0x0 / chính nó / địa chỉ khác) và theo sạch/rác.
Giả thuyết đúng khi không seed nào có sự kiện sạch với địa chỉ khác ngoài 0x0 và chính nó.

Chạy: .venv/bin/python scripts/19_qc10_isolated_cause.py [--run]   (mặc định chỉ dry-run)
"""
import json, os, sys

import pyarrow.dataset as ds
import yaml
from google.cloud import bigquery

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = yaml.safe_load(open(os.path.join(ROOT, "config_main.yaml")))
P, DS = cfg["project"], cfg["dataset"]
OUT = os.path.join(ROOT, "qc/19_qc10_isolated_cause.json")
MAX_GB = 200

t = ds.dataset(os.path.join(ROOT, "graph/v1/main/split"), format="parquet").to_table(columns=["address", "label", "split"])
rows = [r for r in t.to_pylist() if r["split"] == "excluded"]
assert len(rows) == 909, len(rows)
addr_list = ",".join(f"'{r['address']}'" for r in rows)

SQL = f"""
WITH s AS (SELECT a AS address FROM UNNEST([{addr_list}]) a),
ev AS (
  SELECT e.a AS address, e.b AS other, e.src, e.junk_hint, e.tx_hash, e.token_address FROM `{P}.{DS}.ev_window` e
  WHERE e.a IN (SELECT address FROM s)
  UNION ALL
  SELECT e.b, e.a, e.src, e.junk_hint, e.tx_hash, e.token_address FROM `{P}.{DS}.ev_window` e
  WHERE e.b IN (SELECT address FROM s)
),
c AS (
  SELECT ev.address,
         CASE WHEN ev.other = '0x0000000000000000000000000000000000000000' THEN 'zero'
              WHEN ev.other IS NULL THEN 'null'
              WHEN ev.other = ev.address THEN 'self' ELSE 'other' END AS kind,
         (ev.junk_hint IS NULL AND j.tx_hash IS NULL) AS is_clean, ev.src
  FROM ev
  LEFT JOIN `{P}.{DS}.junk_tx` j
    ON ev.src = 'token' AND ev.tx_hash = j.tx_hash AND ev.token_address = j.token_address
),
per AS (
  SELECT address,
         COUNTIF(is_clean AND kind = 'zero') AS clean_zero,
         COUNTIF(is_clean AND kind = 'other') AS clean_other,
         COUNTIF(is_clean AND kind = 'self') AS clean_self,
         COUNTIF(NOT is_clean) AS junk,
         COUNTIF(is_clean AND kind = 'zero' AND src = 'token') AS clean_zero_token
  FROM c GROUP BY address
)
SELECT COUNT(*) AS seeds_with_events,
       COUNTIF(clean_other > 0) AS seeds_with_clean_other,
       COUNTIF(clean_zero > 0 AND clean_other = 0) AS seeds_only_zero_or_self,
       COUNTIF(clean_zero = 0 AND clean_other = 0) AS seeds_no_clean_partner,
       SUM(clean_zero) AS ev_clean_zero, SUM(clean_zero_token) AS ev_clean_zero_token,
       SUM(clean_self) AS ev_clean_self, SUM(clean_other) AS ev_clean_other, SUM(junk) AS ev_junk,
       ARRAY_AGG(IF(clean_other > 0, address, NULL) IGNORE NULLS LIMIT 20) AS examples_clean_other
FROM per
"""

client = bigquery.Client(project=P, location="US")
dry = client.query(SQL, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
gb = dry.total_bytes_processed / 1e9
print(f"dry-run: {gb:.1f} GB (~${gb / 1099.5 * 6.25:.2f})")
if "--run" not in sys.argv:
    sys.exit(0)
if gb > MAX_GB:
    sys.exit(f"vượt --max {MAX_GB} GB")
job = client.query(SQL)
res = [dict(r) for r in job.result()][0]
res.update(n_seeds=len(rows), n_pos=sum(1 for r in rows if r["label"] == 1), job_id=job.job_id,
           gb_billed=round((job.total_bytes_billed or 0) / 1e9, 2))
json.dump(res, open(OUT, "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
