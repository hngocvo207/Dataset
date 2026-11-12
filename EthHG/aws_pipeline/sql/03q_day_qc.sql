-- @per_day window
-- @output qc/day
-- Chạy sau 03a. Ba số phải bằng nhau: giao dịch đã lưu, tổng theo blocks, số trace gốc.
COPY (
  SELECT '{DAY}' AS day,
         (SELECT count(*) FROM read_parquet('{WORK}/raw/tx/date={DAY}.parquet')) AS tx_saved,
         (SELECT sum(transaction_count)
          FROM read_parquet('{S3}/blocks/date={DAY}/*.parquet', hive_partitioning = false)) AS tx_blocks,
         (SELECT count(*)
          FROM read_parquet('{S3}/traces/date={DAY}/*.parquet', hive_partitioning = false)
          WHERE trace_address = 'None' AND trace_type <> 'reward') AS root_traces
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
