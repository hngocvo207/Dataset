-- @per_day window
-- @output raw/internal
-- Trace gốc có trace_address = 'None' (trùng với transactions) nên bị loại.
-- create và suicide có call_type = 'None'.
COPY (
  SELECT transaction_hash AS tx_hash,
         trace_address AS sub_id,
         from_address AS src,
         NULLIF(NULLIF(to_address, 'None'), '') AS dst,
         epoch(block_timestamp)::BIGINT AS ts,
         block_number,
         value AS value_wei,
         gas::BIGINT AS gas,
         gas_used::BIGINT AS gas_used,
         trace_type,
         NULLIF(call_type, 'None') AS call_type
  FROM read_parquet('{S3}/traces/date={DAY}/*.parquet', hive_partitioning = false)
  WHERE trace_address <> 'None'
    AND status = 1
    AND trace_type IN ('call', 'create', 'suicide')
    AND call_type IN ('None', 'call')
    AND ({INTERNAL_ZERO_VALUE} OR value > 0 OR trace_type = 'create')
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
