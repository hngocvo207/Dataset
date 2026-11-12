-- @per_day history
-- @output raw/contracts
-- Bảng này trên AWS không có function_sighashes, is_erc20, is_erc721.
-- scripts/08_contract_info.py suy ra các cột đó từ bytecode.
COPY (
  SELECT address, bytecode, block_number, epoch(block_timestamp)::BIGINT AS created_at
  FROM read_parquet('{S3}/contracts/date={DAY}/*.parquet', hive_partitioning = false)
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
