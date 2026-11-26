-- 03a_fake_candidates.sql  (SOP v0.4, Bước 3a — phần tốn chi phí, chạy một lần mỗi cửa sổ; sửa 12/11/2026)
--
-- Ứng viên = token ngoài danh mục (token_whitelist: Uniswap, CoinGecko, thêm tay) có symbol HOẶC name
-- trùng với một token trong danh mục sau khi chuẩn hoá (mentor 12/11: quy tắc mạo danh), kèm chỉ số hành vi
-- trong cửa sổ [T0, T1). Không dùng nhãn phish/poisoning. 03a_fake_tokens.sql đọc bảng này để áp ngưỡng
-- và chia lý do spoofed_events / impersonation, nên chỉnh ngưỡng không phải quét lại.
--
-- Chuẩn hoá (norm): NFKC (gộp ký tự full-width), đổi chữ Cyrillic/Greek đồng dạng sang Latin, bỏ khoảng trắng,
-- ký tự vô hình và dấu '$' ở đầu, rồi viết hoa. Bỏ ký hiệu chung của LP (SLP, BPT, UNI-V2, LP, CAKE-LP).
-- Cột match_* ghi token khớp theo đường nào; match_uni_sym_exact là quy tắc ứng viên cũ (trước 12/11),
-- giữ để so sánh. target_address: một token trong danh mục bị trùng (để soát tay).
--
-- Chi phí: dry-run 2023 khoảng 130 GB (token_transfers + transactions trong cửa sổ).
-- Ghi chú: token_whitelist phải đã gộp maps/token_whitelist_extra.csv (03_token_whitelist.py), có cột name.

CREATE TEMP FUNCTION norm(x STRING) AS (
  UPPER(REGEXP_REPLACE(TRANSLATE(TRIM(NORMALIZE(COALESCE(x, ''), NFKC)), 'АВСЕНІЈКМОРЅТХУҮԀԚԜасеһіјорѕхуԁԛԝѵΑΒΕΖΗΙΚΜΝΟΡΤΥΧοναικρτυ', 'ABCEHIJKMOPSTXYYDQWacehijopsxydqwvABEZHIKMNOPTYXovaikptu'), r'^\$|[\s\x{200b}-\x{200f}\x{2060}\x{feff}]', ''))
);

CREATE OR REPLACE TABLE `{P}.{SH}.fake_token_candidates` AS
WITH cat AS (
  SELECT LOWER(address) AS address, norm(symbol) AS nsym, norm(name) AS nname,
         UPPER(TRIM(symbol)) AS sym_exact, LOWER(source) LIKE '%uniswap%' AS is_uni
  FROM `{P}.{SH}.token_whitelist`
),
cat_sym AS (
  SELECT nsym, ANY_VALUE(address) AS target_address, LOGICAL_OR(is_uni) AS in_uni
  FROM cat WHERE nsym != '' AND nsym NOT IN ('SLP', 'BPT', 'UNI-V2', 'LP', 'CAKE-LP')
  GROUP BY nsym
),
cat_name AS (
  SELECT nname, ANY_VALUE(address) AS target_address
  FROM cat WHERE nname != '' GROUP BY nname
),
uni_exact AS (
  SELECT DISTINCT sym_exact FROM cat
  WHERE is_uni AND sym_exact NOT IN ('SLP', 'BPT', 'UNI-V2', 'LP', 'CAKE-LP')
),
pub AS (
  SELECT LOWER(t.address) AS address, ANY_VALUE(t.symbol) AS symbol, ANY_VALUE(t.name) AS name,
         -- decimals là STRING trong bảng công khai; NFT thường để trống
         MAX(SAFE_CAST(t.decimals AS INT64)) AS decimals
  FROM `bigquery-public-data.crypto_ethereum.tokens` t
  WHERE LOWER(t.address) NOT IN (SELECT address FROM cat)
  GROUP BY 1
),
tok AS (
  SELECT pub.*,
         cs.nsym IS NOT NULL AS match_symbol,
         cn.nname IS NOT NULL AS match_name,
         COALESCE(cs.in_uni, FALSE) AS match_symbol_uniswap,
         ue.sym_exact IS NOT NULL AS match_uni_sym_exact,
         COALESCE(cs.target_address, cn.target_address) AS target_address
  FROM pub
  LEFT JOIN cat_sym cs ON norm(pub.symbol) = cs.nsym
  LEFT JOIN cat_name cn ON norm(pub.name) = cn.nname
  LEFT JOIN uni_exact ue ON UPPER(TRIM(pub.symbol)) = ue.sym_exact
  WHERE cs.nsym IS NOT NULL OR cn.nname IS NOT NULL
),
ct AS (
  SELECT LOWER(address) AS address, LOGICAL_OR(is_erc20) AS is_erc20, LOGICAL_OR(is_erc721) AS is_erc721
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
  tok.address, tok.symbol, tok.name, tok.decimals, ct.is_erc20, ct.is_erc721,
  tok.match_symbol, tok.match_name, tok.match_symbol_uniswap, tok.match_uni_sym_exact, tok.target_address,
  m.transfers, m.ev_senders, m.n_tx, m.tx_initiators, m.self_share, m.top1_initiator_share,
  TIMESTAMP('{T0}') AS window_t0,
  TIMESTAMP('{T1}') AS window_t1
FROM tok
LEFT JOIN ct USING (address)
LEFT JOIN m USING (address);
