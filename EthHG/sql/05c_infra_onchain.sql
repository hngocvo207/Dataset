-- 05c_infra_onchain.sql (12/11/2026, mentor: thêm loại node infra, phủ cả 2024 trước khi đóng băng maps/).
-- Quy tắc on-chain, không dùng nhãn phishing. Chạy MỘT lần cho cả 2023 và 2024 (ngày cố định, không theo T0/T1),
-- vì danh sách maps/entity_labels_onchain.csv phải đóng băng trước OOT.
--   block_fee_recipient: địa chỉ nhận phí (cột miner) của ≥ 0,1% số block trong một năm dương lịch, sau The Merge.
--       Sau The Merge, miner là fee recipient do builder (MEV-Boost) hoặc validator đặt; địa chỉ nhận phí nhiều
--       block là builder hoặc vault phần thưởng của pool staking, nhận tiền theo cơ chế giao thức.
--   blob_sender: ví gửi ≥ 100 giao dịch blob (type 3, EIP-4844, sau Dencun 13/03/2024) trong ≥ 30 ngày khác nhau.
--       Rollup gửi blob đều đặn, nên đây là batcher; điều kiện số ngày loại các ví "blobscription" chỉ gửi dồn
--       trong vài ngày cuối 03/2024. Batcher dùng calldata của 2023 lấy từ nhãn công khai (05_entity_labels.py).
WITH blk AS (
  SELECT EXTRACT(YEAR FROM timestamp) AS yr, miner AS address
  FROM `{SRC}.blocks`
  WHERE timestamp >= TIMESTAMP('2022-09-15 06:42:42') AND timestamp < TIMESTAMP('2025-01-01')
),
fee AS (
  SELECT yr, address, COUNT(*) AS n, COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY yr) AS share
  FROM blk GROUP BY yr, address
),
fee_keep AS (
  SELECT address, 'block_fee_recipient' AS rule,
         STRING_AGG(FORMAT('%d:%d blocks (%.2f%%)', yr, n, 100 * share), '; ' ORDER BY yr) AS evidence
  FROM fee WHERE share >= 0.001 AND yr >= 2023 GROUP BY address
),
blob AS (
  SELECT from_address AS address, COUNT(*) AS n, COUNT(DISTINCT DATE(block_timestamp)) AS days,
         MIN(block_timestamp) AS first_ts, MAX(block_timestamp) AS last_ts
  FROM `{SRC}.transactions`
  WHERE block_timestamp >= TIMESTAMP('2024-03-13') AND block_timestamp < TIMESTAMP('2025-01-01')
    AND transaction_type = 3
  GROUP BY 1 HAVING COUNT(*) >= 100 AND COUNT(DISTINCT DATE(block_timestamp)) >= 30
)
SELECT address, rule, evidence FROM fee_keep
UNION ALL
SELECT address, 'blob_sender', FORMAT('2024: %d blob tx, %d ngày (%s → %s)', n, days, CAST(DATE(first_ts) AS STRING), CAST(DATE(last_ts) AS STRING))
FROM blob
ORDER BY rule, address;
