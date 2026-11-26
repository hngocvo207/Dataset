CREATE OR REPLACE TABLE `{P}.{DS}.ev_window`
PARTITION BY DATE(ts) CLUSTER BY a, b AS
SELECT t.from_address AS a, COALESCE(t.to_address, t.receipt_contract_address) AS b,
       t.block_timestamp AS ts, 'tx' AS src, t.`hash` AS tx_hash,
       CAST(NULL AS STRING) AS token_address,
       CASE
         WHEN t.to_address IS NOT NULL AND (t.input IS NULL OR t.input = '0x')
              AND CAST(t.value AS FLOAT64) < {DUST_ETH} * 1e18
         THEN IF(t.value = 0, 'zero_eth', 'dust_eth')
       END AS junk_hint
FROM `{SRC}.transactions` t
WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}')
UNION ALL
SELECT from_address, to_address, block_timestamp, 'internal', transaction_hash,
       CAST(NULL AS STRING), CAST(NULL AS STRING)
FROM `{SRC}.traces`
WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
  AND trace_address IS NOT NULL
  AND status = 1
  AND trace_type IN ('call', 'create', 'suicide')
  AND (call_type IS NULL OR call_type = 'call')
  AND ({INTERNAL_ZERO_VALUE} OR value > 0 OR trace_type = 'create')
UNION ALL
SELECT e.src, e.dst, e.ts, 'token', e.tx_hash, e.token_address,
       CASE
         -- fake_tokens.fake_reason (3a, 12/11): spoofed_events -> fake_token, impersonation -> impersonation_token;
         -- hai lý do cùng mức ưu tiên (một token chỉ có một lý do), đều đứng trước zero_token.
         WHEN f.fake_reason = 'impersonation' THEN 'impersonation_token'
         WHEN f.address IS NOT NULL THEN 'fake_token'
         WHEN e.std = 'erc20' AND REGEXP_CONTAINS(e.amount_hex, r'^0x0*$') THEN 'zero_token'
       END
FROM `{P}.{DS}.token_events` e
LEFT JOIN `{P}.{SH}.fake_tokens` f ON e.token_address = f.address
WHERE e.std != 'unparsed';
