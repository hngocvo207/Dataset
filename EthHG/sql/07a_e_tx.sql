CREATE OR REPLACE TABLE `{P}.{DS}.e_tx` AS
SELECT t.`hash` AS tx_hash, '' AS sub_id,
       t.from_address AS src,
       COALESCE(t.to_address, t.receipt_contract_address) AS dst,
       t.block_timestamp AS ts, t.block_number,
       CAST(t.value AS STRING) AS value_raw,
       CAST(t.value AS FLOAT64) / 1e18 AS value_eth,
       t.gas, t.receipt_gas_used AS gas_used,
       COALESCE(t.receipt_effective_gas_price, t.gas_price) AS gas_price,
       (t.receipt_status = 0) AS is_error,
       (t.to_address IS NULL) AS is_create,
       IF(t.input IS NULL OR t.input = '0x', NULL, SUBSTR(t.input, 1, 10)) AS method_id
FROM `{SRC}.transactions` t
JOIN `{P}.{DS}.node_set` n1 ON t.from_address = n1.address
JOIN `{P}.{DS}.node_set` n2 ON COALESCE(t.to_address, t.receipt_contract_address) = n2.address
WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}');
