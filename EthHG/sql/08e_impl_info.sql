-- Bước 8e (v0.5, D9): thông tin implementation của các minimal proxy EIP-1167 trong contract_info, cho quy tắc 7 của
-- Bước 9 ("lấy loại của implementation"). Implementation thường nằm ngoài node_set. Không đọc bytecode.
CREATE OR REPLACE TABLE `{P}.{DS}.impl_info` AS
WITH imp AS (
  SELECT DISTINCT eip1167_impl AS address FROM `{P}.{DS}.contract_info` WHERE eip1167_impl IS NOT NULL
)
SELECT c.address, c.is_erc20, c.is_erc721, c.block_timestamp AS created_at,
       IF(ARRAY_LENGTH(c.function_sighashes) > 0,
          TO_HEX(SHA256(ARRAY_TO_STRING(ARRAY(SELECT x FROM UNNEST(c.function_sighashes) AS x ORDER BY x), ','))),
          NULL) AS sighash_cluster,
       ARRAY_TO_STRING(ARRAY(SELECT x FROM UNNEST(c.function_sighashes) AS x ORDER BY x), ',') AS sighashes_sorted
FROM `{SRC}.contracts` c
JOIN imp USING (address)
WHERE c.block_timestamp < TIMESTAMP('{T1}')
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1;
