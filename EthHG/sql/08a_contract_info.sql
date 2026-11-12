-- Gồm cả token contract nằm ngoài node_set, để Bước 9c xếp được loại của transfer_unindexed.
CREATE OR REPLACE TABLE `{P}.{DS}.contract_info` AS
WITH wanted AS (
  SELECT address, TRUE AS in_node_set FROM `{P}.{DS}.node_set`
  UNION ALL
  SELECT DISTINCT t.token_address, FALSE FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{DS}.node_set` n ON t.token_address = n.address
  WHERE n.address IS NULL
)
SELECT c.address, w.in_node_set, c.bytecode, c.function_sighashes, c.is_erc20, c.is_erc721,
       c.block_timestamp AS created_at,
       STARTS_WITH(c.bytecode, '0xef0100') AS is_7702_delegation
FROM `{SRC}.contracts` c
JOIN wanted w USING (address)
WHERE c.block_timestamp < TIMESTAMP('{T1}')
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1;
