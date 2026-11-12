-- @per_day window
-- @output raw/tx
-- AWS lưu giá trị rỗng thành 'None' hoặc '', nên phải chuẩn hoá trước khi so NULL.
-- value là double (mất độ chính xác ở wei); không có bản chính xác trên nguồn này.
COPY (
  SELECT hash AS tx_hash,
         from_address AS src,
         COALESCE(NULLIF(NULLIF(to_address, 'None'), ''),
                  NULLIF(NULLIF(receipt_contract_address, 'None'), '')) AS dst,
         epoch(block_timestamp)::BIGINT AS ts,
         block_number,
         value AS value_wei,
         gas,
         receipt_gas_used AS gas_used,
         COALESCE(receipt_effective_gas_price, gas_price) AS gas_price,
         receipt_status = 0 AS is_error,
         NULLIF(NULLIF(to_address, 'None'), '') IS NULL AS is_create,
         CASE WHEN length(input) >= 10 THEN substr(input, 1, 10) END AS method_id
  FROM read_parquet('{S3}/transactions/date={DAY}/*.parquet', hive_partitioning = false)
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
