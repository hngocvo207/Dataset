-- v0.5 (27/11/2026, D1): tuổi tài khoản lấy từ 04d first_active thay cho 04c first_seen_pre.
-- Số seed dương dùng được, theo label_type × source_group (sửa 11/11 cho cohort).
-- source_group: cùng biểu thức với 02e cho phish; nhãn khác giữ nguyên chuỗi sources (vd. 'poisoning').
-- N_NEG = SEED_NEG_RATIO × tổng eoa_usable_cohort của phish.
SELECT l.label_type,
       CASE
         WHEN STRPOS(l.sources, 'scamsniffer') > 0
              AND (STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0) THEN 'both'
         WHEN STRPOS(l.sources, 'scamsniffer') > 0 THEN 'scamsniffer'
         WHEN STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0 THEN 'muldi_b4e'
         ELSE l.sources
       END AS source_group,
       COUNTIF(c.address IS NULL AND x.address IS NULL) AS eoa_usable,
       COUNTIF(c.address IS NULL AND x.address IS NULL
               AND LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) >= TIMESTAMP('{COHORT_START}')) AS eoa_usable_cohort,
       COUNTIF(c.address IS NULL AND x.address IS NULL
               AND LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) < TIMESTAMP('{COHORT_START}')) AS eoa_legacy_dropped,
       COUNTIF(c.address IS NOT NULL)                   AS contract_dropped,
       COUNTIF(x.address IS NOT NULL)                   AS excluded
FROM `{P}.{SH}.labels` l
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.first_active` fa USING (address)
LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
GROUP BY l.label_type, source_group
ORDER BY l.label_type, source_group;
