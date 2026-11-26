-- v0.5 (27/11/2026, D1): tuổi tài khoản lấy từ 04d first_active thay cho 04c first_seen_pre.
-- Seed dương và seed không nhãn cùng qua bộ lọc eoa, kể cả điều kiện cohort (sửa 11/11),
-- nên hai lớp được lọc giống hệt nhau. Seed không nhãn loại thêm địa chỉ có nhãn thực thể.
CREATE OR REPLACE TABLE `{P}.{DS}.seeds` AS
WITH eoa AS (
  SELECT a.address, a.deg
  FROM `{P}.{DS}.addr_activity` a
  LEFT JOIN `{P}.{DS}.first_active` fa USING (address)
  LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
  LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
  WHERE c.address IS NULL AND x.address IS NULL
    AND a.deg >= {MIN_DEG}
    AND a.address != '0x0000000000000000000000000000000000000000'
    AND LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) >= TIMESTAMP('{COHORT_START}')
),
pos AS (
  SELECT e.address, 1 AS label FROM eoa e
  JOIN `{P}.{SH}.labels` l USING (address)
  WHERE l.label_type = 'phish'
),
neg AS (
  SELECT e.address, CAST(NULL AS INT64) AS label FROM eoa e
  LEFT JOIN `{P}.{SH}.labels` l USING (address)
  LEFT JOIN `{P}.{SH}.entity_labels` x USING (address)
  WHERE l.address IS NULL AND x.address IS NULL
  ORDER BY FARM_FINGERPRINT(CONCAT(e.address, '{SALT}'))
  LIMIT {N_NEG}
)
SELECT * FROM pos UNION ALL SELECT * FROM neg;
