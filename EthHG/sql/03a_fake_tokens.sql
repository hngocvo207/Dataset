-- 03a_fake_tokens.sql  (SOP v0.4, Bước 3a — áp quy tắc, gần như không tốn phí; sửa 12/11/2026, vòng 2 của 7f)
--
-- Đọc fake_token_candidates (token ngoài danh mục, symbol hoặc name trùng danh mục sau chuẩn hoá) và gán
-- MỘT lý do cho mỗi token có thể chia nhỏ (có decimals, không phải ERC-721), có giao dịch trong cửa sổ:
--
--   spoofed_events  (cạnh: fake_token) — event Transfer bị giả mạo:
--       tx_initiators < {FAKE_MAX_INITIATORS} và self_share < {FAKE_MAX_SELF_SHARE}. Áp cho MỌI ứng viên.
--   impersonation   (cạnh: impersonation_token) — có người dùng thật nhưng mạo danh một token lớn, khi:
--       (a) disguised: symbol hoặc name chỉ trùng danh mục SAU khi đổi ký tự đồng dạng/full-width/vô hình
--           (vd. 'UЅDТ', 'ЕТН' bằng chữ Cyrillic) — với mọi phần của danh mục; hoặc
--       (b) IMPERSONATION_MATCH = 'symbol_and_name' (mặc định, từ 7f vòng 1): symbol trùng một token T trong
--           danh mục mạo danh, VÀ name trùng name của T hoặc chứa nguyên name của T như một cụm từ
--           (vd. "Pepe on ETH" chứa "Pepe"), VÀ T đã có contract trước T1;
--           'symbol_or_name' = quy tắc vòng 1 (chỉ cần trùng symbol hoặc name).
--       Danh mục mạo danh = {IMPERSONATION_CATALOG}: 'uniswap' (mặc định) hoặc 'all'; luôn gồm ETH gốc
--       (symbol ETH; name ETH, ETHER, ETHEREUM).
--
-- Căn cứ (qc/07f_sample_1112.csv, PROCESS_LOG #49–#50): quy tắc vòng 1 chỉ đúng 21/50 cạnh; phần sai là dự án
-- tên riêng chỉ trùng ký hiệu tình cờ (token bot Telegram, Espresso, Kernel...). Đổi tham số chỉ cần chạy lại
-- từ file này, không quét lại 03a_fake_candidates. Không dùng nhãn phish/poisoning; đóng băng trước OOT.
-- Bảng vẫn tên fake_tokens (mỗi địa chỉ một dòng, cột fake_reason) để 03c, 04c, 07d, 07e JOIN qua address.

CREATE TEMP FUNCTION norm(x STRING) AS (
  UPPER(REGEXP_REPLACE(TRANSLATE(TRIM(NORMALIZE(COALESCE(x, ''), NFKC)), 'АВСЕНІЈКМОРЅТХУҮԀԚԜасеһіјорѕхуԁԛԝѵΑΒΕΖΗΙΚΜΝΟΡΤΥΧοναικρτυ', 'ABCEHIJKMOPSTXYYDQWacehijopsxydqwvABEZHIKMNOPTYXovaikptu'), r'^\$|[\s\x{200b}-\x{200f}\x{2060}\x{feff}]', ''))
);
-- như norm nhưng giữ ranh giới từ: mọi ký tự không phải chữ/số thành một khoảng trắng
CREATE TEMP FUNCTION words(x STRING) AS (
  TRIM(REGEXP_REPLACE(UPPER(TRANSLATE(NORMALIZE(TRIM(COALESCE(x, '')), NFKC), 'АВСЕНІЈКМОРЅТХУҮԀԚԜасеһіјорѕхуԁԛԝѵΑΒΕΖΗΙΚΜΝΟΡΤΥΧοναικρτυ', 'ABCEHIJKMOPSTXYYDQWacehijopsxydqwvABEZHIKMNOPTYXovaikptu')), r'[^\pL\pN]+', ' '))
);

CREATE OR REPLACE TABLE `{P}.{SH}.fake_tokens` AS
WITH cat_imp AS (               -- danh mục mạo danh, kèm thời điểm có contract
  SELECT LOWER(w.address) AS address, norm(w.symbol) AS nsym, words(w.name) AS wname
  FROM `{P}.{SH}.token_whitelist` w
  WHERE '{IMPERSONATION_CATALOG}' = 'all' OR LOWER(w.source) LIKE '%uniswap%'
),
created AS (
  SELECT LOWER(address) AS address, MIN(block_timestamp) AS created_at
  FROM `{SRC}.contracts` WHERE LOWER(address) IN (SELECT address FROM cat_imp) GROUP BY 1
),
cat_imp_t AS (
  SELECT c.nsym, c.wname, cr.created_at
  FROM cat_imp c LEFT JOIN created cr USING (address)
  WHERE c.nsym != '' AND c.nsym NOT IN ('SLP', 'BPT', 'UNI-V2', 'LP', 'CAKE-LP')
  UNION ALL
  SELECT 'ETH', n, TIMESTAMP('2015-07-30') FROM UNNEST(['ETH', 'ETHER', 'ETHEREUM']) n      -- tài sản gốc
),
-- toàn bộ danh mục (cho điều kiện ngụy trang)
cat_all AS (
  SELECT norm(symbol) AS nsym, norm(name) AS nname FROM `{P}.{SH}.token_whitelist`
  UNION ALL SELECT 'ETH', 'ETHER' UNION ALL SELECT 'ETH', 'ETHEREUM'
),
cat_sym_all AS (SELECT DISTINCT nsym FROM cat_all WHERE nsym != '' AND nsym NOT IN ('SLP', 'BPT', 'UNI-V2', 'LP', 'CAKE-LP')),
cat_name_all AS (SELECT DISTINCT nname FROM cat_all WHERE nname != ''),
c AS (
  SELECT c.*,
         ((sa.nsym IS NOT NULL AND norm(c.symbol) != UPPER(REGEXP_REPLACE(TRIM(COALESCE(c.symbol, '')), r'^\$|\s', '')))
          OR (na.nname IS NOT NULL AND norm(c.name) != UPPER(REGEXP_REPLACE(TRIM(COALESCE(c.name, '')), r'^\$|\s', ''))))
           AS disguised,
         c.tx_initiators < {FAKE_MAX_INITIATORS} AND c.self_share < {FAKE_MAX_SELF_SHARE} AS spoofed
  FROM `{P}.{SH}.fake_token_candidates` c
  LEFT JOIN cat_sym_all sa ON norm(c.symbol) = sa.nsym
  LEFT JOIN cat_name_all na ON norm(c.name) = na.nname
  WHERE c.decimals IS NOT NULL
    AND COALESCE(c.is_erc721, FALSE) = FALSE
    AND c.transfers IS NOT NULL
),
m AS (                          -- khớp với danh mục mạo danh theo symbol / name
  SELECT c.address,
         LOGICAL_OR(TRUE) AS sym_match,
         LOGICAL_OR(t.created_at < TIMESTAMP('{T1}')
                    AND (words(c.name) = t.wname
                         OR STRPOS(CONCAT(' ', words(c.name), ' '), CONCAT(' ', t.wname, ' ')) > 0)) AS sym_and_name
  FROM c JOIN cat_imp_t t ON norm(c.symbol) = t.nsym
  GROUP BY 1
),
n AS (SELECT DISTINCT c.address FROM c JOIN cat_imp_t t ON norm(c.name) = norm(t.wname))
SELECT
  c.address, c.symbol, c.name, c.decimals, c.transfers, c.tx_initiators, c.self_share,
  IF(c.spoofed, 'spoofed_events', 'impersonation') AS fake_reason,
  c.match_symbol, c.match_name, c.disguised, COALESCE(m.sym_and_name, FALSE) AS imp_symbol_and_name,
  c.match_uni_sym_exact, c.target_address
FROM c
LEFT JOIN m USING (address)
LEFT JOIN n USING (address)
WHERE c.spoofed
   OR c.disguised
   OR ('{IMPERSONATION_MATCH}' = 'symbol_and_name' AND COALESCE(m.sym_and_name, FALSE))
   OR ('{IMPERSONATION_MATCH}' = 'symbol_or_name' AND (m.address IS NOT NULL OR n.address IS NOT NULL));
