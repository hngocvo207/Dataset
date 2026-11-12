-- @per_day prewindow
-- @output raw/hist_token
-- token_transfers trên AWS lưu địa chỉ đệm đủ 32 byte (66 ký tự), phải cắt về 20 byte.
COPY (
  SELECT '0x' || substr(to_address, -40) AS address, min(epoch(block_timestamp))::BIGINT AS first_ts
  FROM read_parquet('{S3}/token_transfers/date={DAY}/*.parquet', hive_partitioning = false)
  GROUP BY 1
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
