-- Phân rã 2.620 phisher EOA hoạt động trong cửa sổ chính (cùng định nghĩa với 02_choose_window.py):
-- label_type = 'phish', có trong label_month_activity ở tháng thuộc [T0, T1), không phải contract tạo trước T1.
-- Ba chiều: (1) nguồn nhãn, (2) tháng hoạt động đầu tiên trong 02a (từ 2021) trước 2022 hay từ 2022,
-- (3) có còn cạnh sạch trong [T0, T1) trên giao dịch thường, bỏ qua các lần nhận value = 0 hoặc < DUST_ETH.
-- Chỉ quét transactions trong cửa sổ, các cột from/to/value/receipt_gas_used/receipt_status.
WITH pop AS (
  SELECT a.address, ANY_VALUE(a.sources) AS sources
  FROM `{P}.{SH}.label_month_activity` a
  LEFT JOIN `{P}.{SH}.label_contracts` c USING (address)
  WHERE a.label_type = 'phish'
    AND a.month >= DATE(TIMESTAMP('{T0}')) AND a.month < DATE(TIMESTAMP('{T1}'))
    AND NOT (c.created_at IS NOT NULL AND c.created_at < TIMESTAMP('{T1}'))
  GROUP BY a.address
),
first_act AS (
  SELECT address, MIN(month) AS first_month
  FROM `{P}.{SH}.label_month_activity`
  WHERE label_type = 'phish'
  GROUP BY address
),
tx AS (
  SELECT from_address, to_address, value, receipt_gas_used, receipt_status
  FROM `{SRC}.transactions`
  WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
),
edges AS (
  -- Cạnh đi: phisher là người gửi. Rác theo đúng quy tắc 03c: chuyển ETH thuần (không calldata) < DUST_ETH.
  -- receipt_gas_used > 21000 thay cho input != '0x' (như 08b) để khỏi quét cột input.
  SELECT p.address, 'out' AS dir,
         NOT (t.to_address IS NOT NULL AND t.receipt_gas_used <= 21000
              AND CAST(t.value AS FLOAT64) < {DUST_ETH} * 1e18) AS clean_03c,
         CAST(t.value AS FLOAT64) >= {DUST_ETH} * 1e18 AS val_ok,
         t.receipt_status = 1 AS ok
  FROM tx t JOIN pop p ON t.from_address = p.address
  UNION ALL
  -- Cạnh đến: phisher là người nhận. Theo yêu cầu: bỏ mọi lần nhận value < DUST_ETH (gồm value = 0), kể cả có calldata.
  SELECT p.address, 'in',
         NOT (t.receipt_gas_used <= 21000 AND CAST(t.value AS FLOAT64) < {DUST_ETH} * 1e18),
         CAST(t.value AS FLOAT64) >= {DUST_ETH} * 1e18,
         t.receipt_status = 1
  FROM tx t JOIN pop p ON t.to_address = p.address
  WHERE t.from_address IS DISTINCT FROM t.to_address
),
per_addr AS (
  SELECT address,
         COUNT(*) AS n_tx,
         COUNTIF(dir = 'out') AS n_out,
         COUNTIF(dir = 'in') AS n_in,
         COUNTIF(dir = 'in' AND NOT val_ok) AS n_in_zero_dust,
         -- Định nghĩa chính: mọi cạnh đi không phải rác theo 03c, hoặc nhận value >= DUST_ETH.
         COUNTIF((dir = 'out' AND clean_03c) OR (dir = 'in' AND val_ok)) AS n_clean,
         -- Độ nhạy 1: thêm điều kiện giao dịch thành công.
         COUNTIF(ok AND ((dir = 'out' AND clean_03c) OR (dir = 'in' AND val_ok))) AS n_clean_ok,
         -- Độ nhạy 2: đúng quy tắc 03c cho cả chiều đến (nhận value 0 có calldata vẫn sạch).
         COUNTIF(clean_03c) AS n_clean_03c
  FROM edges GROUP BY address
)
SELECT p.address,
       CASE
         WHEN STRPOS(p.sources, 'scamsniffer') > 0 AND (STRPOS(p.sources, 'muldi') > 0 OR STRPOS(p.sources, 'b4e') > 0) THEN 'both'
         WHEN STRPOS(p.sources, 'scamsniffer') > 0 THEN 'scamsniffer'
         ELSE 'muldi_b4e'
       END AS source_group,
       p.sources,
       f.first_month,
       IF(f.first_month < DATE '2022-01-01', 'before_2022', 'from_2022') AS first_group,
       IFNULL(e.n_tx, 0) AS n_tx, IFNULL(e.n_out, 0) AS n_out, IFNULL(e.n_in, 0) AS n_in,
       IFNULL(e.n_in_zero_dust, 0) AS n_in_zero_dust,
       IFNULL(e.n_clean, 0) AS n_clean, IFNULL(e.n_clean_ok, 0) AS n_clean_ok, IFNULL(e.n_clean_03c, 0) AS n_clean_03c
FROM pop p
JOIN first_act f USING (address)
LEFT JOIN per_addr e USING (address)
ORDER BY p.address;
