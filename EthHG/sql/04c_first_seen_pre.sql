-- Bước 4c (SOP v0.4, sửa 11/11): lần xuất hiện đầu tiên trước T0 cho mọi địa chỉ trong addr_activity.
-- Cùng các nhánh và điều kiện với 08b cũ (bản trước 11/11): bỏ nhận ETH value 0 không calldata,
-- token số lượng 0 hoặc token giả, internal value 0; receipt_gas_used > 21000 thay cho input != '0x'.
-- Bước 5 dùng để lọc cohort; 08b dùng lại. first_seen_global = COALESCE(first_seen_pre, first_seen_window).
-- Phụ thuộc {SH}.fake_tokens: chạy sau khi đã chốt 3a (xem điểm chờ quyết định 2 ở Bước 3a).
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen_pre` AS
WITH h AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND (value > 0 OR receipt_gas_used > 21000)
  UNION ALL
  SELECT tt.to_address, tt.block_timestamp FROM `{SRC}.token_transfers` tt
    LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
    WHERE tt.block_timestamp < TIMESTAMP('{T0}') AND tt.value != '0' AND f.address IS NULL
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.traces`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND trace_address IS NOT NULL
      AND status = 1 AND (value > 0 OR trace_type = 'create')
)
SELECT act.address, MIN(h.ts) AS first_seen_pre
FROM `{P}.{DS}.addr_activity` act
JOIN h ON h.a = act.address
GROUP BY act.address;
