-- Bước 9f (v0.5): bảng nhãn cuối labels_final cho mọi node có nhãn hoặc là seed.
-- label = 1 là phish; NULL là KHÔNG NHÃN (PU), không phải "bình thường". Poisoning có label_type nhưng label NULL.
-- cohort theo first_seen_global của nodes_final. listed_before_t0 (D3): ScamSniffer đã gắn cờ trước T0
-- (blacklist/archive), báo cáo như tập con riêng.
CREATE OR REPLACE TABLE `{P}.{DS}.labels_final` AS
SELECT n.address, n.node_id,
       IF(l.label_type = 'phish', 1, NULL) AS label,
       l.label_type,
       (l.label_type = 'phish' AND n.is_contract) AS is_drainer_contract,
       l.sources,
       CASE
         WHEN l.address IS NULL THEN NULL
         WHEN STRPOS(l.sources, 'scamsniffer') > 0
              AND (STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0) THEN 'both'
         WHEN STRPOS(l.sources, 'scamsniffer') > 0 THEN 'scamsniffer'
         WHEN STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0 THEN 'muldi_b4e'
         ELSE l.sources
       END AS source_group,
       IF(n.first_seen_global >= TIMESTAMP('{COHORT_START}'), 'fresh', 'legacy') AS cohort,
       l.first_listed,
       COALESCE(l.first_listed < DATE(TIMESTAMP('{T0}')), FALSE) AS listed_before_t0,
       s.address IS NOT NULL AS in_seed,
       n.first_seen_global
FROM `{P}.{DS}.nodes_final` n
LEFT JOIN `{P}.{SH}.labels` l ON l.address = n.address
LEFT JOIN `{P}.{DS}.seeds` s ON s.address = n.address
WHERE l.address IS NOT NULL OR s.address IS NOT NULL;
