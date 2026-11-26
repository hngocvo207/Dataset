-- 03a_qc_fake_top.sql  (SOP v0.5) — danh sách để soát tay, đọc từ bảng ứng viên nên rất rẻ.
-- Lấy 200 ứng viên có nhiều lượt chuyển nhất trong cửa sổ, kèm kết luận của quy tắc,
-- để người soát kiểm tra cả hai chiều: token thật bị xếp giả, và token giả lọt lưới.
-- 12/11: is_fake = TRUE cho cả hai lý do; fake_reason là spoofed_events hoặc impersonation (NULL = không gắn).

SELECT
  c.address,
  c.symbol,
  c.name,
  c.decimals,
  c.is_erc721,
  c.transfers,
  c.ev_senders,
  c.n_tx,
  c.tx_initiators,
  ROUND(c.self_share, 4) AS self_share,
  ROUND(c.top1_initiator_share, 3) AS top1_initiator_share,
  f.address IS NOT NULL AS is_fake,
  f.fake_reason,
  c.match_symbol, c.match_name, c.match_symbol_uniswap,
  CONCAT('https://etherscan.io/token/', c.address) AS etherscan
FROM `{P}.{SH}.fake_token_candidates` c
LEFT JOIN `{P}.{SH}.fake_tokens` f USING (address)
WHERE c.transfers IS NOT NULL
ORDER BY c.transfers DESC
LIMIT 200;
