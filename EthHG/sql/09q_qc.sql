-- 09q_qc.sql (v0.5): số liệu cho qc_report.md (QC #1–#23 của SOP, phần đo được bằng SQL). Một dòng, nhiều cột.
-- Mỗi CTE chỉ được tham chiếu một lần để BigQuery không quét lại edges_final. Ước tính khoảng 160 GB.
WITH es AS (
  SELECT COUNT(*) AS n_edges, COUNTIF(is_clean) AS n_edges_clean,
         COUNTIF(NOT REGEXP_CONTAINS(src, r'^0x[0-9a-f]{40}$') OR NOT REGEXP_CONTAINS(dst, r'^0x[0-9a-f]{40}$'))
           AS q1_bad_edge_addr,
         COUNTIF(ts < UNIX_SECONDS(TIMESTAMP('{T0}')) OR ts >= UNIX_SECONDS(TIMESTAMP('{T1}'))) AS q2_ts_out_of_window,
         COUNT(*) - COUNT(DISTINCT edge_id) AS q3_dup_edge_id
  FROM `{P}.{DS}.edges_final`
),
dup AS (
  SELECT COUNT(*) AS q3_dup_keys
  FROM (SELECT 1 FROM `{P}.{DS}.edges_final` GROUP BY tx_hash, sub_id, etype HAVING COUNT(*) > 1)
),
et AS (
  SELECT ARRAY_AGG(STRUCT(etype, n, ROUND(n / tot, 4) AS share) ORDER BY n DESC) AS q9_etype_clean,
         MAX(n / tot) AS q9_max_etype_share
  FROM (SELECT etype, COUNT(*) AS n, SUM(COUNT(*)) OVER () AS tot
        FROM `{P}.{DS}.edges_final` WHERE is_clean GROUP BY etype)
),
jr AS (
  SELECT ARRAY_AGG(STRUCT(junk_reason, n, ROUND(n / tot, 4) AS share) ORDER BY n DESC) AS q12_junk_reason
  FROM (SELECT COALESCE(junk_reason, 'clean') AS junk_reason, COUNT(*) AS n, SUM(COUNT(*)) OVER () AS tot
        FROM `{P}.{DS}.edges_final` GROUP BY 1)
),
ends AS (
  SELECT src AS address FROM `{P}.{DS}.edges_final` WHERE is_clean
  UNION DISTINCT
  SELECT dst FROM `{P}.{DS}.edges_final` WHERE is_clean
),
ns AS (
  SELECT COUNT(*) AS q5_nodes,
         COUNTIF(NOT REGEXP_CONTAINS(address, r'^0x[0-9a-f]{40}$')) AS q1_bad_node_addr,
         COUNTIF(is_contract) AS n_contracts,
         ROUND(SAFE_DIVIDE(COUNTIF(is_contract AND ntype = 'contract_other'), COUNTIF(is_contract)), 4)
           AS q6_contract_other_share,
         COUNTIF(ntype_rule = 'rule2:eip7702') AS q11_eip7702,
         COUNTIF(first_seen_global IS NULL) AS q19_fsg_null,
         COUNTIF(first_seen_global > first_seen_window) AS q19_fsg_after_window,
         COUNTIF(is_seed AND first_seen_global < TIMESTAMP('{COHORT_START}')) AS q22_seed_out_of_cohort,
         COUNTIF(is_hub_seed) AS q20_hub_seeds,
         COUNTIF(via_hub_sample_only) AS q20_hub_sample_nodes,
         COUNTIF(ENDS_WITH(ntype_rule, ':unresolved')) AS r7_unresolved_proxies
  FROM `{P}.{DS}.nodes_final`
),
nt AS (
  SELECT ARRAY_AGG(STRUCT(ntype, n) ORDER BY n DESC) AS q9_ntype_dist
  FROM (SELECT ntype, COUNT(*) AS n FROM `{P}.{DS}.nodes_final` GROUP BY 1)
),
iso AS (
  SELECT COUNTIF(e.address IS NULL) AS q10_isolated_nodes,
         COUNTIF(e.address IS NULL AND n.is_seed) AS q10_isolated_seeds,
         COUNTIF(e.address IS NULL AND n.is_seed AND l.label = 1) AS q10_isolated_pos_seeds
  FROM `{P}.{DS}.nodes_final` n
  LEFT JOIN ends e ON e.address = n.address
  LEFT JOIN `{P}.{DS}.labels_final` l ON l.address = n.address
),
sd AS (
  SELECT COUNTIF(l.label = 1) AS q7_pos_seeds, COUNTIF(l.label IS NULL) AS q7_unlabeled_seeds,
         APPROX_QUANTILES(IF(l.label = 1, TIMESTAMP_DIFF(TIMESTAMP('{T1}'), n.first_seen_global, DAY), NULL), 4)
           AS q23_age_days_q_pos,
         APPROX_QUANTILES(IF(l.label IS NULL, TIMESTAMP_DIFF(TIMESTAMP('{T1}'), n.first_seen_global, DAY), NULL), 4)
           AS q23_age_days_q_unlabeled,
         APPROX_QUANTILES(IF(l.label = 1, n.deg_window, NULL), 4) AS deg_window_q_pos,
         APPROX_QUANTILES(IF(l.label IS NULL, n.deg_window, NULL), 4) AS deg_window_q_unlabeled,
         COUNTIF(l.label = 1 AND l.listed_before_t0) AS pos_seeds_listed_before_t0,
         COUNTIF(l.label = 1 AND n.is_hub_seed) AS pos_hub_seeds,
         COUNTIF(l.label = 1 AND l.cohort = 'legacy') AS q22_pos_legacy
  FROM `{P}.{DS}.labels_final` l
  JOIN `{P}.{DS}.nodes_final` n ON n.address = l.address
  WHERE l.in_seed
),
mc AS (
  SELECT ROUND(SAFE_DIVIDE(COUNTIF(m.method_id IS NOT NULL), COUNT(*)), 4) AS q15_method_coverage
  FROM `{P}.{DS}.edges_final` e
  LEFT JOIN `{P}.{SH}.method_groups` m ON m.method_id = e.method_id
  WHERE e.src_table = 'e_tx' AND e.method_id IS NOT NULL AND e.etype != 'create'
),
tu AS (
  SELECT COUNT(DISTINCT t.token_address) AS unindexed_tokens_without_contract_info
  FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{DS}.contract_info` ci ON ci.address = t.token_address
  WHERE t.std = 'transfer_unindexed' AND ci.address IS NULL
)
SELECT * FROM es CROSS JOIN dup CROSS JOIN et CROSS JOIN jr CROSS JOIN ns CROSS JOIN nt CROSS JOIN iso
  CROSS JOIN sd CROSS JOIN mc CROSS JOIN tu;
