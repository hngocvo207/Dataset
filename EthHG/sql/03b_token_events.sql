-- Nguồn token duy nhất cho mở rộng đồ thị (3c) và trích cạnh (7c), gồm cả ERC-1155 và Transfer không indexed.
CREATE OR REPLACE TABLE `{P}.{DS}.token_events`
PARTITION BY DATE(ts) CLUSTER BY tx_hash AS
WITH lg AS (
  SELECT transaction_hash, log_index, address AS token_address, topics, data,
         block_timestamp, block_number,
         CASE
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 3 THEN 'erc20'
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc721'
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 1 AND LENGTH(data) = 194 THEN 'transfer_unindexed'
           WHEN topics[SAFE_OFFSET(0)] IN (
                '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',
                '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc1155'
           ELSE 'unparsed'
         END AS std
  FROM `{SRC}.logs`
  WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
    AND topics[SAFE_OFFSET(0)] IN (
      '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
      '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',
      '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')
)
SELECT transaction_hash AS tx_hash, CAST(log_index AS STRING) AS sub_id,
       token_address, std, block_timestamp AS ts, block_number,
       CASE std
         WHEN 'erc1155'            THEN CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(2)], 27))
         WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 27, 40))
         ELSE                           CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(1)], 27))
       END AS src,
       CASE std
         WHEN 'erc1155'            THEN CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(3)], 27))
         WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 91, 40))
         ELSE                           CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(2)], 27))
       END AS dst,
       CASE std
         WHEN 'erc721'             THEN topics[SAFE_OFFSET(3)]
         WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 131, 64))
         ELSE data
       END AS amount_hex
FROM lg;
