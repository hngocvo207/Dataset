-- 03a_fake_candidates.sql  (SOP v0.5, Bước 3a — phần tốn chi phí, chạy một lần mỗi cửa sổ)
--
-- Liệt kê mọi token ứng viên (trùng ký hiệu với list Uniswap, không thuộc whitelist)
-- kèm chỉ số hành vi trong cửa sổ [T0, T1). Không dùng nhãn phish/poisoning.
-- 03a_fake_tokens.sql đọc bảng này để áp ngưỡng, nên chỉnh ngưỡng không phải quét lại.
--
-- Chi phí: dry-run 2023 khoảng 120 GB (token_transfers + transactions trong cửa sổ).
-- Ghi chú: token_whitelist phải đã gộp maps/token_whitelist_extra.csv (03_token_whitelist.py).

CREATE OR REPLACE TABLE `{P}.{SH}.fake_token_candidates` AS
WITH target_symbols AS (
  -- Ký hiệu mục tiêu: chỉ lấy từ list Uniswap, bỏ ký hiệu chung của LP
  SELECT DISTINCT UPPER(TRIM(symbol)) AS sym
  FROM `{P}.{SH}.token_whitelist`
  WHERE LOWER(source) LIKE '%uniswap%'
    AND UPPER(TRIM(symbol)) NOT IN ('SLP', 'BPT', 'UNI-V2', 'LP', 'CAKE-LP')
),
tok AS (
  SELECT
    LOWER(t.address) AS address,
    ANY_VALUE(t.symbol) AS symbol,
    ANY_VALUE(t.name) AS name,
    -- decimals là STRING trong bảng công khai; NFT thường để trống
    MAX(SAFE_CAST(t.decimals AS INT64)) AS decimals
  FROM `bigquery-public-data.crypto_ethereum.tokens` t
  JOIN target_symbols s ON UPPER(TRIM(t.symbol)) = s.sym
  WHERE LOWER(t.address) NOT IN (SELECT LOWER(address) FROM `{P}.{SH}.token_whitelist`)
  GROUP BY 1
),
ct AS (
  SELECT
    LOWER(address) AS address,
    LOGICAL_OR(is_erc20) AS is_erc20,
    LOGICAL_OR(is_erc721) AS is_erc721
  FROM `bigquery-public-data.crypto_ethereum.contracts`
  WHERE LOWER(address) IN (SELECT address FROM tok)
  GROUP BY 1
),
tt AS (
  SELECT t.token_address AS address, t.from_address AS ev_from, t.transaction_hash
  FROM `bigquery-public-data.crypto_ethereum.token_transfers` t
  JOIN tok ON t.token_address = tok.address
  WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}')
),
tx AS (
  SELECT `hash` AS transaction_hash, from_address AS tx_from
  FROM `bigquery-public-data.crypto_ethereum.transactions`
  WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
),
m AS (
  SELECT
    tt.address,
    COUNT(*) AS transfers,
    COUNT(DISTINCT tt.ev_from) AS ev_senders,
    COUNT(DISTINCT tt.transaction_hash) AS n_tx,
    COUNT(DISTINCT tx.tx_from) AS tx_initiators,
    -- Tỉ lệ event có địa chỉ gửi trùng người khởi tạo giao dịch.
    -- Token đầu độc phát event với `from` giả mạo nên tỉ lệ này gần 0.
    AVG(IF(tt.ev_from = tx.tx_from, 1, 0)) AS self_share,
    APPROX_TOP_COUNT(tx.tx_from, 1)[OFFSET(0)].count / COUNT(*) AS top1_initiator_share
  FROM tt
  JOIN tx USING (transaction_hash)
  GROUP BY tt.address
)
SELECT
  tok.address,
  tok.symbol,
  tok.name,
  tok.decimals,
  ct.is_erc20,
  ct.is_erc721,
  m.transfers,
  m.ev_senders,
  m.n_tx,
  m.tx_initiators,
  m.self_share,
  m.top1_initiator_share,
  TIMESTAMP('{T0}') AS window_t0,
  TIMESTAMP('{T1}') AS window_t1
FROM tok
LEFT JOIN ct USING (address)
LEFT JOIN m USING (address);
