-- Bằng chứng on-chain để soát tay 82 token không bị xếp giả trong top 199 của 03a_qc_fake_top
-- (danh sách trong {DS}.fake_review_top82, kết quả soát ở qc/03a_top82_review_1112.csv).
-- Giống 03a_qc_review_evidence.sql, thêm số cạnh đã bị 03d gắn rác để chỉ quét token_events một lần.
-- Chỉ phục vụ soát tay (QC #18); không đưa vào quy tắc 3a. Dùng nhãn poisoning làm bằng chứng soát,
-- không dùng nhãn phish.
WITH t AS (SELECT address FROM `{P}.{DS}.fake_review_top82`),
ev AS (
  SELECT e.token_address, e.tx_hash, e.src, e.dst, e.ts, e.std, e.amount_hex
  FROM `{P}.{DS}.token_events` e JOIN t ON e.token_address = t.address
  WHERE e.std != 'unparsed'
),
tx AS (
  SELECT `hash` AS tx_hash, from_address AS initiator, to_address AS tx_to
  FROM `{SRC}.transactions`
  WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
),
j AS (
  SELECT ev.*, tx.initiator, tx.tx_to,
         dx.address IS NOT NULL AS via_dex,
         pd.address IS NOT NULL AS dst_pois, ps.address IS NOT NULL AS src_pois,
         (cs.address IS NOT NULL OR cd.address IS NOT NULL) AS touches_contract,
         jt.tx_hash IS NOT NULL AS is_airdrop
  FROM ev JOIN tx USING (tx_hash)
  LEFT JOIN `{P}.{DS}.junk_tx` jt ON ev.tx_hash = jt.tx_hash
  LEFT JOIN (SELECT address FROM `{P}.{SH}.entity_labels` WHERE entity_type = 'dex') dx ON tx.tx_to = dx.address
  LEFT JOIN (SELECT address FROM `{P}.{SH}.labels` WHERE label_type = 'poisoning') pd ON ev.dst = pd.address
  LEFT JOIN (SELECT address FROM `{P}.{SH}.labels` WHERE label_type = 'poisoning') ps ON ev.src = ps.address
  LEFT JOIN `{P}.{DS}.contract_addrs` cs ON ev.src = cs.address
  LEFT JOIN `{P}.{DS}.contract_addrs` cd ON ev.dst = cd.address
)
SELECT token_address,
       COUNT(*) AS transfers,
       COUNT(DISTINCT tx_hash) AS n_tx,
       COUNT(DISTINCT initiator) AS initiators,
       COUNT(DISTINCT dst) AS recipients,
       ROUND(COUNTIF(src = initiator) / COUNT(*), 4) AS self_share,
       ROUND(COUNTIF(via_dex) / COUNT(*), 4) AS share_via_dex_router,
       COUNT(DISTINCT IF(via_dex, initiator, NULL)) AS dex_initiators,
       ROUND(COUNTIF(touches_contract) / COUNT(*), 4) AS share_touch_contract,
       ROUND(COUNTIF(tx_to = token_address) / COUNT(*), 4) AS share_tx_to_token,
       ROUND(COUNTIF(dst_pois) / COUNT(*), 4) AS share_dst_poisoning,
       ROUND(COUNTIF(src_pois) / COUNT(*), 4) AS share_src_poisoning,
       ROUND(COUNTIF(src = '0x0000000000000000000000000000000000000000') / COUNT(*), 4) AS mint_share,
       ROUND(APPROX_TOP_COUNT(tx_to, 1)[OFFSET(0)].count / COUNT(*), 3) AS top1_tx_to_share,
       APPROX_TOP_COUNT(tx_to, 1)[OFFSET(0)].value AS top1_tx_to,
       COUNTIF(is_airdrop) AS edges_mass_airdrop,
       COUNTIF(NOT is_airdrop AND std = 'erc20' AND REGEXP_CONTAINS(amount_hex, r'^0x0*$')) AS edges_zero_token,
       COUNTIF(NOT is_airdrop AND NOT (std = 'erc20' AND REGEXP_CONTAINS(amount_hex, r'^0x0*$'))
               AND src != '0x0000000000000000000000000000000000000000'
               AND dst != '0x0000000000000000000000000000000000000000') AS edges_clean_now,
       MIN(ts) AS first_ts, MAX(ts) AS last_ts, COUNT(DISTINCT DATE(ts)) AS active_days
FROM j
GROUP BY token_address
ORDER BY transfers DESC;
