-- token và internal chỉ tính phía nhận, vì phía gửi phải nhận trước (trừ mint).
COPY (
  SELECT n.address, min(h.first_ts) AS first_seen_global
  FROM node_set n
  JOIN (
    SELECT address, first_ts FROM read_parquet('{WORK}/raw/hist_tx/*.parquet')
    UNION ALL SELECT address, first_ts FROM read_parquet('{WORK}/raw/hist_internal/*.parquet')
    UNION ALL SELECT address, first_ts FROM read_parquet('{WORK}/raw/hist_token/*.parquet')
    UNION ALL SELECT address, first_seen_window FROM addr_activity
  ) h USING (address)
  GROUP BY n.address
) TO '{WORK}/work/first_seen.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
