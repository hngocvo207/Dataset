CREATE OR REPLACE TABLE `{P}.{DS}.e_token` AS
SELECT e.tx_hash, e.sub_id, e.token_address, e.std, e.ts, e.block_number, e.src, e.dst, e.amount_hex
FROM `{P}.{DS}.token_events` e
JOIN `{P}.{DS}.node_set` n1 ON e.src = n1.address
JOIN `{P}.{DS}.node_set` n2 ON e.dst = n2.address
WHERE e.std != 'unparsed';
