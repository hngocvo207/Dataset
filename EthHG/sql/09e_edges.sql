-- Bước 9e (v0.5, 27/11/2026): bảng cạnh cuối edges_final, gán etype theo 9c của SOP và lý do rác từ e_junk.
-- Cột (khác SOP v0.4, D9): amount_raw chỉ có ở cạnh tx/internal (wei, số nguyên thập phân); cạnh token giữ nguyên
-- amount_hex (không mất chính xác, uint256 vượt giới hạn BIGNUMERIC); value_eth của token = amount / 10^decimals
-- (ERC-20, decimals từ token_meta; NULL nếu không rõ decimals), số lượng với ERC-1155 TransferSingle, NULL với ERC-721
-- và TransferBatch. edge_id = FARM_FINGERPRINT(src_table:tx_hash:sub_id), kiểm tra trùng ở 09q_qc.
-- is_clean: junk_reason IS NULL, hoặc lý do nằm trong CLEAN_KEEP_REASONS (mặc định ''; quy tắc dự phòng đăng ký trước
-- của 7f vòng 3: lý do không đạt được giữ lại trong edges_clean thay vì chạy lại Bước 3–7).
CREATE OR REPLACE TABLE `{P}.{DS}.edges_final` AS
WITH jr AS (
  SELECT tx_hash, sub_id, src_table,
         ARRAY_AGG(junk_reason ORDER BY CASE junk_reason WHEN 'poison_lookalike' THEN 1 WHEN 'fake_token' THEN 2
           WHEN 'impersonation_token' THEN 2 WHEN 'mass_airdrop' THEN 3 WHEN 'zero_value_token' THEN 4
           WHEN 'zero_eth' THEN 5 ELSE 6 END, junk_reason LIMIT 1)[OFFSET(0)] AS junk_reason,
         STRING_AGG(DISTINCT junk_reason, '|' ORDER BY junk_reason) AS junk_reasons
  FROM `{P}.{DS}.e_junk`
  GROUP BY 1, 2, 3
),
tx AS (
  SELECT 'e_tx' AS src_table, t.tx_hash, t.sub_id, t.src, t.dst,
         CASE WHEN t.is_create THEN 'create'
              WHEN t.method_id IS NULL THEN 'eth_transfer'
              ELSE CONCAT('call_', COALESCE(mg.method_group, 'other')) END AS etype,
         t.ts, t.block_number, t.value_eth, t.value_raw AS amount_raw, CAST(NULL AS STRING) AS amount_hex,
         CAST(NULL AS STRING) AS token_address, t.gas, t.gas_used, t.gas_price, t.is_error, t.method_id
  FROM `{P}.{DS}.e_tx` t
  LEFT JOIN `{P}.{SH}.method_groups` mg ON mg.method_id = t.method_id
),
itx AS (
  SELECT 'e_internal' AS src_table, i.tx_hash, i.sub_id, i.src, i.dst,
         IF(i.trace_type = 'create', 'create', 'internal') AS etype,
         i.ts, i.block_number, i.value_eth, i.value_raw AS amount_raw, CAST(NULL AS STRING) AS amount_hex,
         CAST(NULL AS STRING) AS token_address, i.gas, i.gas_used, CAST(NULL AS INT64) AS gas_price,
         CAST(NULL AS BOOL) AS is_error, i.method_id
  FROM `{P}.{DS}.e_internal` i
),
tok0 AS (
  SELECT t.*, ci.is_erc721 AS tok_is_erc721, tm.decimals,
         CASE
           WHEN t.std IN ('erc20', 'transfer_unindexed') THEN LPAD(SUBSTR(t.amount_hex, 3, 64), 64, '0')
           WHEN t.std = 'erc1155' AND LENGTH(t.amount_hex) = 130 THEN SUBSTR(t.amount_hex, 67, 64)
         END AS w
  FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{DS}.contract_info` ci ON ci.address = t.token_address
  LEFT JOIN `{P}.{DS}.token_meta` tm ON tm.token_address = t.token_address
),
tok1 AS (
  SELECT tok0.*,
         CASE std
           WHEN 'erc20' THEN 'erc20_transfer'
           WHEN 'erc721' THEN 'nft_transfer'
           WHEN 'erc1155' THEN 'nft_transfer'
           WHEN 'transfer_unindexed' THEN IF(COALESCE(tok_is_erc721, FALSE), 'nft_transfer', 'erc20_transfer')
         END AS etype,
         (COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 1, 8)) AS INT64), 0) * POW(2, 224)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 9, 8)) AS INT64), 0) * POW(2, 192)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 17, 8)) AS INT64), 0) * POW(2, 160)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 25, 8)) AS INT64), 0) * POW(2, 128)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 33, 8)) AS INT64), 0) * POW(2, 96)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 41, 8)) AS INT64), 0) * POW(2, 64)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 49, 8)) AS INT64), 0) * POW(2, 32)
           + COALESCE(SAFE_CAST(CONCAT('0x', SUBSTR(w, 57, 8)) AS INT64), 0) * POW(2, 0)) AS amt
  FROM tok0
),
tk AS (
  SELECT 'e_token' AS src_table, tx_hash, sub_id, src, dst, etype, ts, block_number,
         CASE
           WHEN etype = 'erc20_transfer' AND decimals IS NOT NULL THEN amt / POW(10, decimals)
           WHEN std = 'erc1155' AND w IS NOT NULL THEN amt
         END AS value_eth,
         CAST(NULL AS STRING) AS amount_raw, amount_hex, token_address,
         CAST(NULL AS INT64) AS gas, CAST(NULL AS INT64) AS gas_used, CAST(NULL AS INT64) AS gas_price,
         CAST(NULL AS BOOL) AS is_error, CAST(NULL AS STRING) AS method_id
  FROM tok1
),
allx AS (
  SELECT * FROM tx
  UNION ALL SELECT * FROM itx
  UNION ALL SELECT * FROM tk
)
SELECT FARM_FINGERPRINT(CONCAT(x.src_table, ':', x.tx_hash, ':', x.sub_id)) AS edge_id,
       x.src_table, x.src, x.dst, x.etype, UNIX_SECONDS(x.ts) AS ts, x.block_number, x.tx_hash, x.sub_id,
       x.value_eth, x.amount_raw, x.amount_hex, x.token_address, x.gas, x.gas_used, x.gas_price, x.is_error,
       x.method_id, jr.junk_reason, jr.junk_reasons,
       (jr.junk_reason IS NULL OR jr.junk_reason IN ({CLEAN_KEEP_REASONS})) AS is_clean
FROM allx x
LEFT JOIN jr ON jr.tx_hash = x.tx_hash AND jr.sub_id = x.sub_id AND jr.src_table = x.src_table;
