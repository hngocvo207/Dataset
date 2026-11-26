CREATE OR REPLACE TABLE `{P}.{DS}.e_internal` AS
SELECT tr.transaction_hash AS tx_hash, tr.trace_id AS sub_id,
       tr.from_address AS src, tr.to_address AS dst,
       tr.block_timestamp AS ts, tr.block_number,
       CAST(tr.value AS STRING) AS value_raw,
       CAST(tr.value AS FLOAT64) / 1e18 AS value_eth,
       tr.gas, tr.gas_used, tr.trace_type, tr.call_type,
       -- 12/11/2026: không đọc tr.input (1.769 GB → 471 GB). method_id của cạnh internal không dùng cho etype (9c),
       -- 7d hay 7e; giữ cột để schema edges.parquet không đổi.
       CAST(NULL AS STRING) AS method_id
FROM `{SRC}.traces` tr
JOIN `{P}.{DS}.node_set` n1 ON tr.from_address = n1.address
JOIN `{P}.{DS}.node_set` n2 ON tr.to_address = n2.address
WHERE tr.block_timestamp >= TIMESTAMP('{T0}') AND tr.block_timestamp < TIMESTAMP('{T1}')
  AND tr.trace_address IS NOT NULL AND tr.status = 1
  AND tr.trace_type IN ('call', 'create', 'suicide')
  AND (tr.call_type IS NULL OR tr.call_type = 'call')
  AND ({INTERNAL_ZERO_VALUE} OR tr.value > 0 OR tr.trace_type = 'create');
