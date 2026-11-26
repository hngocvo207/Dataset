-- 04d_first_active.sql (SOP v0.5, 27/11/2026; quyết định D1, Claude vai mentor, PROCESS_LOG #53).
-- Tuổi tài khoản theo MỘT định nghĩa cho toàn lịch sử tới T1, thay cho first_seen_pre của 04c.
-- Lý do: 04c tính trước T0 cả những thứ mà trong cửa sổ bị coi là rác (nhận ETH dust, nhận token airdrop ngoài
-- whitelist, giao dịch thất bại, lời gọi value 0 có calldata tới EOA), trong khi first_seen_window chỉ tính cạnh sạch.
-- Với 6,7 triệu địa chỉ, lần xuất hiện sớm nhất trước 2023 là một lần nhận token (Bước 4c, 12/11), nên spam có thể
-- làm tài khoản "già" hơn thực tế và làm lệch cohort lẫn phép chia theo first_seen_global.
--
-- Sự kiện được tính (không spam được, hoặc có giá trị kinh tế):
--   tx_out   : địa chỉ GỬI giao dịch (kể cả giao dịch thất bại: vẫn trả gas, tức tài khoản đã được dùng)
--   tx_in    : nhận ETH >= DUST_ETH trong giao dịch thành công
--   create   : contract được tạo (giao dịch tạo contract thành công, hoặc trace create thành công)
--   trace_in : nhận ETH >= DUST_ETH qua internal call/suicide thành công
--   token_wl : nhận token thuộc token_whitelist, số lượng khác 0
-- Trước Byzantium (10/2017) receipt_status là NULL: coi là thành công.
-- Không dùng nhãn. Tính cho mọi địa chỉ của ev_window (cả đầu mút cạnh rác), như 04c.
-- Bước 5 và 8b dùng: first_seen_global = LEAST(COALESCE(first_active, 9999-12-31), first_seen_window).
-- Phần trong cửa sổ vẫn có first_seen_window (cạnh sạch), nên cohort chỉ phụ thuộc phần trước T0 (COHORT_START < T0).
CREATE OR REPLACE TABLE `{P}.{DS}.first_active` AS
WITH act AS (
  SELECT DISTINCT address FROM (
    SELECT a AS address FROM `{P}.{DS}.ev_window` UNION ALL SELECT b FROM `{P}.{DS}.ev_window`)
  WHERE address IS NOT NULL
),
h AS (
  SELECT from_address AS a, block_timestamp AS ts, 'tx_out' AS k
  FROM `{SRC}.transactions`
  WHERE block_timestamp < TIMESTAMP('{T1}')
  UNION ALL
  SELECT to_address, block_timestamp, 'tx_in'
  FROM `{SRC}.transactions`
  WHERE block_timestamp < TIMESTAMP('{T1}') AND to_address IS NOT NULL
    AND (receipt_status = 1 OR receipt_status IS NULL)
    AND CAST(value AS FLOAT64) >= {DUST_ETH} * 1e18
  UNION ALL
  SELECT receipt_contract_address, block_timestamp, 'create'
  FROM `{SRC}.transactions`
  WHERE block_timestamp < TIMESTAMP('{T1}') AND to_address IS NULL AND receipt_contract_address IS NOT NULL
    AND (receipt_status = 1 OR receipt_status IS NULL)
  UNION ALL
  SELECT to_address, block_timestamp, IF(trace_type = 'create', 'create', 'trace_in')
  FROM `{SRC}.traces`
  WHERE block_timestamp < TIMESTAMP('{T1}') AND trace_address IS NOT NULL AND status = 1
    AND (trace_type = 'create'
         OR (trace_type IN ('call', 'suicide') AND (call_type IS NULL OR call_type = 'call')
             AND CAST(value AS FLOAT64) >= {DUST_ETH} * 1e18))
  UNION ALL
  SELECT tt.to_address, tt.block_timestamp, 'token_wl'
  FROM `{SRC}.token_transfers` tt
  JOIN `{P}.{SH}.token_whitelist` w ON tt.token_address = w.address
  WHERE tt.block_timestamp < TIMESTAMP('{T1}') AND tt.value != '0'
)
SELECT act.address,
       MIN(h.ts) AS first_active,
       MIN(IF(h.k = 'tx_out', h.ts, NULL)) AS fa_tx_out,
       MIN(IF(h.k = 'tx_in', h.ts, NULL)) AS fa_tx_in,
       MIN(IF(h.k = 'trace_in', h.ts, NULL)) AS fa_trace_in,
       MIN(IF(h.k = 'create', h.ts, NULL)) AS fa_create,
       MIN(IF(h.k = 'token_wl', h.ts, NULL)) AS fa_token_wl
FROM act
JOIN h ON h.a = act.address
GROUP BY act.address;
