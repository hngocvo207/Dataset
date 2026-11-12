-- Đối chiếu số giao dịch theo tháng với thống kê của blocks, và kiểm tra block liên tục.
WITH b AS (
  SELECT DATE_TRUNC(DATE(timestamp), MONTH) AS month,
         COUNT(*) AS blocks, MIN(number) AS first_block, MAX(number) AS last_block,
         SUM(transaction_count) AS tx_blocks
  FROM `{SRC}.blocks`
  WHERE timestamp >= TIMESTAMP('2021-01-01') AND timestamp < TIMESTAMP('2025-01-01')
  GROUP BY month
),
t AS (
  SELECT DATE_TRUNC(DATE(block_timestamp), MONTH) AS month, COUNT(*) AS tx_rows
  FROM `{SRC}.transactions`
  WHERE block_timestamp >= TIMESTAMP('2021-01-01') AND block_timestamp < TIMESTAMP('2025-01-01')
  GROUP BY month
)
SELECT b.month, b.blocks, b.last_block - b.first_block + 1 AS blocks_expected, b.tx_blocks, t.tx_rows
FROM b LEFT JOIN t USING (month)
ORDER BY b.month;
