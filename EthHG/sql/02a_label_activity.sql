-- Quét 2021-2024, chỉ cột from/to/timestamp. Lưu theo địa chỉ-tháng để mọi thống kê sau không phải quét lại.
CREATE OR REPLACE TABLE `{P}.{SH}.label_month_activity` AS
WITH act AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('2021-01-01') AND block_timestamp < TIMESTAMP('2025-01-01')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('2021-01-01') AND block_timestamp < TIMESTAMP('2025-01-01')
)
SELECT DISTINCT act.a AS address, DATE_TRUNC(DATE(act.ts), MONTH) AS month, l.label_type, l.sources
FROM act JOIN `{P}.{SH}.labels` l ON act.a = l.address;
