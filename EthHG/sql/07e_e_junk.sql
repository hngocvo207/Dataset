CREATE OR REPLACE TABLE `{P}.{DS}.e_junk` AS
SELECT tx_hash, sub_id, 'e_tx' AS src_table,
       IF(value_eth = 0, 'zero_eth', 'dust_eth') AS junk_reason
FROM `{P}.{DS}.e_tx`
WHERE method_id IS NULL AND NOT is_create AND value_eth < {DUST_ETH}
UNION ALL
SELECT t.tx_hash, t.sub_id, 'e_token', IF(f.fake_reason = 'impersonation', 'impersonation_token', 'fake_token')
FROM `{P}.{DS}.e_token` t JOIN `{P}.{SH}.fake_tokens` f ON t.token_address = f.address
UNION ALL
SELECT tx_hash, sub_id, 'e_token', 'zero_value_token'
FROM `{P}.{DS}.e_token`
WHERE std = 'erc20' AND REGEXP_CONTAINS(amount_hex, r'^0x0*$')
UNION ALL
SELECT t.tx_hash, t.sub_id, 'e_token', 'mass_airdrop'
FROM `{P}.{DS}.e_token` t JOIN `{P}.{DS}.junk_tx` j USING (tx_hash, token_address)
UNION ALL
SELECT tx_hash, sub_id, src_table, junk_reason FROM `{P}.{DS}.e_poison`;
