-- Bước 8a (v0.5, 27/11/2026). Gồm cả token contract nằm ngoài node_set, để Bước 9 xếp được loại của
-- transfer_unindexed. Thay đổi v0.5 (D9): không lưu bytecode (chỉ lưu độ dài và hash), thêm
--   eip1167_impl    : implementation của minimal proxy EIP-1167 (bytecode 45 byte: 363d3d373d3d3d363d73 <impl> 5af43d...)
--   sighashes_sorted: function_sighashes đã sắp xếp, nối bằng ','; sighash_cluster: SHA-256 của chuỗi đó (rỗng → NULL)
-- dùng cho quy tắc 7 và 8 của Bước 9 (09d_nodes.sql).
CREATE OR REPLACE TABLE `{P}.{DS}.contract_info` AS
WITH wanted AS (
  SELECT address, TRUE AS in_node_set FROM `{P}.{DS}.node_set`
  UNION ALL
  SELECT DISTINCT t.token_address, FALSE FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{DS}.node_set` n ON t.token_address = n.address
  WHERE n.address IS NULL
),
c AS (
  SELECT c.address, w.in_node_set, c.bytecode, c.function_sighashes, c.is_erc20, c.is_erc721,
         c.block_timestamp AS created_at
  FROM `{SRC}.contracts` c
  JOIN wanted w USING (address)
  WHERE c.block_timestamp < TIMESTAMP('{T1}')
  QUALIFY ROW_NUMBER() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1
)
SELECT address, in_node_set, function_sighashes, is_erc20, is_erc721, created_at,
       STARTS_WITH(bytecode, '0xef0100') AS is_7702_delegation,
       IF(STARTS_WITH(bytecode, '0x363d3d373d3d3d363d73') AND LENGTH(bytecode) = 92,
          CONCAT('0x', SUBSTR(bytecode, 23, 40)), NULL) AS eip1167_impl,
       DIV(LENGTH(bytecode) - 2, 2) AS bytecode_len,
       TO_HEX(SHA256(bytecode)) AS bytecode_sha256,
       ARRAY_TO_STRING(ARRAY(SELECT x FROM UNNEST(function_sighashes) AS x ORDER BY x), ',') AS sighashes_sorted,
       IF(ARRAY_LENGTH(function_sighashes) > 0,
          TO_HEX(SHA256(ARRAY_TO_STRING(ARRAY(SELECT x FROM UNNEST(function_sighashes) AS x ORDER BY x), ','))),
          NULL) AS sighash_cluster
FROM c;
