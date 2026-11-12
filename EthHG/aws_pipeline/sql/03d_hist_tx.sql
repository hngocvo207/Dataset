-- @per_day prewindow
-- @output raw/hist_tx
COPY (
  SELECT address, min(ts) AS first_ts
  FROM (
    SELECT from_address AS address, epoch(block_timestamp)::BIGINT AS ts
    FROM read_parquet('{S3}/transactions/date={DAY}/*.parquet', hive_partitioning = false)
    UNION ALL
    SELECT to_address, epoch(block_timestamp)::BIGINT
    FROM read_parquet('{S3}/transactions/date={DAY}/*.parquet', hive_partitioning = false)
    WHERE to_address <> 'None'
  )
  GROUP BY address
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
