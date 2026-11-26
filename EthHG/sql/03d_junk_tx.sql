-- 03d_junk_tx.sql (sửa 12/11/2026 theo 7f vòng 1–2). Cặp (tx_hash, token_address) là mass_airdrop khi token ngoài
-- whitelist được chuyển tới ≥ {AIRDROP_FANOUT} người nhận khác nhau trong cùng giao dịch, VÀ:
--   - ERC-20: ít nhất {AIRDROP_UNIFORM} số event có cùng một số lượng (rải đồng loạt), VÀ số lượt chuyển token whitelist
--     trong cùng giao dịch < {AIRDROP_TRADE_RATIO} × số người nhận (loại lô mua của bot MEV, nơi mỗi người nhận đi kèm
--     một lượt WETH vào pool);
--   - NFT (erc721, erc1155, transfer_unindexed): chỉ cần fanout (mọi mẫu NFT ở 7f đều là mồi phishing).
-- Căn cứ: vòng 1 đánh dấu cả giao dịch nên gắn nhầm WETH thật; vòng 2 cho thấy phân phối hợp lệ (presale drop, Disperse
-- của deployer, thưởng holder) gửi số lượng khác nhau, còn spam gửi cùng số lượng (qc/07f_sample_r2_1112.csv).
-- Đọc token_events (cần amount_hex), không đọc ev_window. Không dùng nhãn.
CREATE OR REPLACE TABLE `{P}.{DS}.junk_tx` AS
WITH ev AS (
  SELECT e.tx_hash, e.token_address, e.std, e.dst, e.amount_hex, w.address IS NOT NULL AS wl
  FROM `{P}.{DS}.token_events` e
  LEFT JOIN `{P}.{SH}.token_whitelist` w ON e.token_address = w.address
  WHERE e.std != 'unparsed'
),
wl_tx AS (SELECT tx_hash, COUNT(*) AS wl_transfers FROM ev WHERE wl GROUP BY 1),
g AS (
  SELECT tx_hash, token_address, ANY_VALUE(std) AS std, COUNT(*) AS n_events, COUNT(DISTINCT dst) AS recipients,
         APPROX_TOP_COUNT(amount_hex, 1)[OFFSET(0)].count / COUNT(*) AS mode_share
  FROM ev WHERE NOT wl
  GROUP BY 1, 2
  HAVING COUNT(DISTINCT dst) >= {AIRDROP_FANOUT}
)
SELECT g.tx_hash, g.token_address, g.std, g.recipients, g.mode_share, COALESCE(w.wl_transfers, 0) AS wl_transfers
FROM g LEFT JOIN wl_tx w USING (tx_hash)
WHERE g.std != 'erc20'
   OR (g.mode_share >= {AIRDROP_UNIFORM} AND COALESCE(w.wl_transfers, 0) < {AIRDROP_TRADE_RATIO} * g.recipients);
