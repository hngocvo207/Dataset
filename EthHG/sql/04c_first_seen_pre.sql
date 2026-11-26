-- Bước 4c (SOP v0.4, sửa 11/11; tách nguồn 12/11/2026): lần xuất hiện đầu tiên trước T0 cho mọi địa chỉ trong addr_activity.
-- Cùng các nhánh và điều kiện với 08b cũ (bản trước 11/11): bỏ nhận ETH value 0 không calldata,
-- token số lượng 0 hoặc token trong fake_tokens (cả spoofed_events lẫn impersonation), internal value 0;
-- receipt_gas_used > 21000 thay cho input != '0x'.
-- Bước 5 dùng để lọc cohort; 08b dùng lại. first_seen_global = COALESCE(first_seen_pre, first_seen_window).
-- 12/11: lưu thêm mốc sớm nhất theo từng nguồn (fs_tx, fs_trace, fs_token). Nếu chỉ fake_tokens đổi, chạy
-- 04c_refresh_token.sql (chỉ quét token_transfers) thay vì chạy lại cả bảng.
-- Phụ thuộc {SH}.fake_tokens: chạy sau khi đã chốt 3a (xem điểm chờ quyết định 2 ở Bước 3a).
-- 12/11/2026 (7f vòng 2): tính cho MỌI địa chỉ xuất hiện trong ev_window (cả cạnh rác), không chỉ addr_activity, để khi
-- quy tắc cạnh rác (03d, 3a) đổi thì không phải chạy lại bảng này; chỉ cần 04c_refresh_token.sql nếu fake_tokens đổi.
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen_pre` AS
WITH act AS (
  SELECT DISTINCT address FROM (
    SELECT a AS address FROM `{P}.{DS}.ev_window` UNION ALL SELECT b FROM `{P}.{DS}.ev_window`)
  WHERE address IS NOT NULL
),
h AS (
  SELECT from_address AS a, block_timestamp AS ts, 'tx' AS k FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}')
  UNION ALL
  SELECT to_address, block_timestamp, 'tx' FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND (value > 0 OR receipt_gas_used > 21000)
  UNION ALL
  SELECT tt.to_address, tt.block_timestamp, 'token' FROM `{SRC}.token_transfers` tt
    LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
    WHERE tt.block_timestamp < TIMESTAMP('{T0}') AND tt.value != '0' AND f.address IS NULL
  UNION ALL
  SELECT to_address, block_timestamp, 'trace' FROM `{SRC}.traces`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND trace_address IS NOT NULL
      AND status = 1 AND (value > 0 OR trace_type = 'create')
)
SELECT act.address,
       MIN(h.ts) AS first_seen_pre,
       MIN(IF(h.k = 'tx', h.ts, NULL)) AS fs_tx,
       MIN(IF(h.k = 'trace', h.ts, NULL)) AS fs_trace,
       MIN(IF(h.k = 'token', h.ts, NULL)) AS fs_token
FROM act
JOIN h ON h.a = act.address
GROUP BY act.address;
