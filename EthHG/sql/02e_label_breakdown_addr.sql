-- Bước 2e, phần quét (SOP v0.4, sửa 11/11): logic giống hệt khối SQL 2e trong SOP, nhưng lưu theo từng địa chỉ
-- để 02e_label_breakdown.sql gộp lại mà không quét lại, và để tách EOA/contract (contract không làm seed).
-- Bảng ở {DS} vì phụ thuộc T0, T1, COHORT_START. Chỉ giao dịch thường; đọc lịch sử trước COHORT_START.
-- Chuỗi nguồn khớp cột labels.sources: 'muldi', 'b4e', 'scamsniffer', nối bằng '|' (qc/labels.json).
CREATE OR REPLACE TABLE `{P}.{DS}.label_breakdown_addr` AS
WITH lab AS (
  SELECT address, sources FROM `{P}.{SH}.labels` WHERE label_type = 'phish'
),
win AS (                                   -- hoạt động trong cửa sổ
  SELECT x.a AS address, LOGICAL_OR(x.has_value) AS has_value_tx
  FROM (
    SELECT from_address AS a, (value > 0 OR receipt_gas_used > 21000) AS has_value
    FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
    UNION ALL
    SELECT to_address, value > 0
    FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
  ) x
  JOIN lab ON x.a = lab.address
  GROUP BY x.a
),
pre AS (                                   -- có giao dịch thường trước COHORT_START
  SELECT x.a AS address, MIN(x.ts) AS first_tx_pre
  FROM (
    SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{COHORT_START}')
    UNION ALL
    SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{COHORT_START}') AND value > 0
  ) x
  JOIN lab ON x.a = lab.address
  GROUP BY x.a
)
SELECT
  l.address, l.sources,
  CASE
    WHEN STRPOS(l.sources, 'scamsniffer') > 0
         AND (STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0) THEN 'both'
    WHEN STRPOS(l.sources, 'scamsniffer') > 0 THEN 'scamsniffer'
    ELSE 'muldi_b4e'
  END AS source_group,
  IF(p.address IS NULL, 'fresh', 'legacy') AS cohort,
  p.first_tx_pre,
  w.has_value_tx,
  (c.address IS NOT NULL AND c.created_at < TIMESTAMP('{T1}')) AS is_contract
FROM lab l
JOIN win w USING (address)
LEFT JOIN pre p USING (address)
LEFT JOIN `{P}.{SH}.label_contracts` c USING (address);
