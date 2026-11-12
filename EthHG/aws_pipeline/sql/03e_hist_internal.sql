-- @per_day prewindow
-- @output raw/hist_internal
COPY (
  SELECT to_address AS address, min(epoch(block_timestamp))::BIGINT AS first_ts
  FROM read_parquet('{S3}/traces/date={DAY}/*.parquet', hive_partitioning = false)
  WHERE trace_address <> 'None'
    AND status = 1
    AND to_address <> 'None'
    AND (value > 0 OR trace_type = 'create')
  GROUP BY to_address
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
