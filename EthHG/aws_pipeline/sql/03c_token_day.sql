-- @per_day window
-- @output raw/token
-- Một nguồn duy nhất cho cả mở rộng đồ thị và trích cạnh: bảng logs.
-- transfer_unindexed: Transfer một topic, địa chỉ nằm trong data (ví dụ CryptoKitties).
-- Bước 9 xếp nhóm này thành ERC-20 hay ERC-721 dựa trên contract_info.
COPY (
  WITH lg AS (
    SELECT transaction_hash, log_index, address, topics, data, block_timestamp, block_number,
           CASE
             WHEN topics[1] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef' THEN
               CASE len(topics)
                 WHEN 3 THEN 'erc20'
                 WHEN 4 THEN 'erc721'
                 WHEN 1 THEN CASE WHEN length(data) = 194 THEN 'transfer_unindexed' END
               END
             WHEN len(topics) = 4 THEN 'erc1155'
           END AS std
    FROM read_parquet('{S3}/logs/date={DAY}/*.parquet', hive_partitioning = false)
    WHERE topics[1] IN (
      '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
      '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',
      '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')
  )
  SELECT transaction_hash AS tx_hash,
         log_index::VARCHAR AS sub_id,
         address AS token_address,
         std,
         '0x' || CASE std
           WHEN 'erc1155' THEN substr(topics[3], 27)
           WHEN 'transfer_unindexed' THEN substr(data, 27, 40)
           ELSE substr(topics[2], 27) END AS src,
         '0x' || CASE std
           WHEN 'erc1155' THEN substr(topics[4], 27)
           WHEN 'transfer_unindexed' THEN substr(data, 91, 40)
           ELSE substr(topics[3], 27) END AS dst,
         epoch(block_timestamp)::BIGINT AS ts,
         block_number,
         CASE std
           WHEN 'erc721' THEN topics[4]
           WHEN 'transfer_unindexed' THEN '0x' || substr(data, 131, 64)
           ELSE data END AS amount_hex
  FROM lg
  WHERE std IS NOT NULL
) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD);
