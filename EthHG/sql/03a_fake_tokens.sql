-- 03a_fake_tokens.sql  (SOP v0.5, Bước 3a — áp quy tắc, gần như không tốn phí)
--
-- Token giả = ứng viên trong fake_token_candidates (trùng ký hiệu Uniswap, ngoài whitelist) VÀ
--   (1) là token có thể chia nhỏ: có decimals, không phải ERC-721 (loại các bộ NFT trùng ký hiệu);
--   (2) có dấu hiệu event Transfer bị giả mạo trong cửa sổ:
--         tx_initiators < {FAKE_MAX_INITIATORS}      (mặc định 100)
--         self_share    < {FAKE_MAX_SELF_SHARE}      (mặc định 0.01)
--
-- Căn cứ (soát tay + BigQuery, top 199 năm 2023): 117 token đầu độc có tối đa 79 người
-- khởi tạo và self_share < 0.005; mọi ERC-20 có giao dịch thật có từ 413 người khởi tạo.
--
-- Token mạo danh nhưng có người dùng thật giao dịch (PayPal USD, Compound, ...) KHÔNG bị
-- xếp giả ở đây; danh sách các token này chờ mentor quyết định (fake_top_review_reviewed.csv).
-- Ứng viên không có giao dịch nào trong cửa sổ không sinh cạnh, nên không đưa vào.
-- Quy tắc không dùng nhãn phish/poisoning, nên không gây rò rỉ nhãn.

CREATE OR REPLACE TABLE `{P}.{SH}.fake_tokens` AS
SELECT
  address,
  symbol,
  name,
  decimals,
  transfers,
  tx_initiators,
  self_share,
  'spoofed_events' AS fake_reason
FROM `{P}.{SH}.fake_token_candidates`
WHERE decimals IS NOT NULL
  AND COALESCE(is_erc721, FALSE) = FALSE
  AND transfers IS NOT NULL
  AND tx_initiators < {FAKE_MAX_INITIATORS}
  AND self_share < {FAKE_MAX_SELF_SHARE};
