-- Bước 9b (v0.5): cụm contract theo hash của function_sighashes đã sắp xếp (quy tắc 8 của gán loại node).
-- Chỉ xét contract trong node_set không phải ERC-20/721 theo bảng contracts, không phải proxy EIP-1167 và không có nhãn
-- thực thể (các nhóm này đã được quy tắc 1–7 xếp loại). Kết quả qc/09b_contract_clusters_<ds>.json là đầu vào của
-- scripts/09b_name_clusters.py. Chỉ cụm có ít nhất 20 contract, tối đa 400 cụm.
SELECT ci.sighash_cluster, COUNT(*) AS n_contracts, ANY_VALUE(ci.sighashes_sorted) AS sighashes_sorted,
       ARRAY_LENGTH(SPLIT(ANY_VALUE(ci.sighashes_sorted), ',')) AS n_sighashes,
       ARRAY_TO_STRING(ARRAY_AGG(ci.address ORDER BY ci.address LIMIT 3), ',') AS sample_addresses
FROM `{P}.{DS}.contract_info` ci
LEFT JOIN `{P}.{SH}.entity_labels` el ON el.address = ci.address
WHERE ci.in_node_set AND ci.sighash_cluster IS NOT NULL AND ci.eip1167_impl IS NULL
  AND NOT COALESCE(ci.is_erc20, FALSE) AND NOT COALESCE(ci.is_erc721, FALSE) AND el.address IS NULL
GROUP BY ci.sighash_cluster
HAVING COUNT(*) >= 20
ORDER BY n_contracts DESC
LIMIT 400;
