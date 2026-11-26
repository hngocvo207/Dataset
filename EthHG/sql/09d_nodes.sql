-- Bước 9d (v0.5, 27/11/2026): bảng node cuối nodes_final, gán loại node theo 9b của SOP (quy tắc đầu tiên khớp thắng).
-- Không bao giờ dùng nhãn phish/poisoning để gán loại (rò rỉ nhãn sang láng giềng).
-- Thay đổi so với SOP v0.4 (D9, Claude vai mentor):
--   * Quy tắc 3b MỚI: pool DEX nhận diện theo interface on-chain (Uniswap V2 pair: getReserves, swap, token0, token1;
--     Uniswap V3 pool: slot0, swap, token0, token1) → 'dex'. Phải đứng TRƯỚC quy tắc 6, vì pair V2 cũng là ERC-20
--     (LP token): theo thứ tự cũ chúng thành 'erc20', trái với ghi chú "cặp Uniswap phải nhờ quy tắc 8".
--   * Quy tắc 7: loại của implementation lấy từ impl_info (08e): nhãn thực thể, token giả, ERC-721, ERC-20, cụm có tên.
-- Bảng phụ thuộc: node_set, addr_activity, first_seen (08b), deg_junk (07g), nodes_hop1, seeds, contract_info (08a),
-- impl_info (08e), token_meta (09c), {SH}.fake_tokens, {SH}.entity_labels, {SH}.contract_clusters (09b, tên do soát tay).
CREATE OR REPLACE TABLE `{P}.{DS}.nodes_final` AS
WITH ci AS (SELECT * FROM `{P}.{DS}.contract_info` WHERE in_node_set),
cc AS (
  SELECT sighash_cluster, ANY_VALUE(cluster_name) AS cluster_name
  FROM `{P}.{SH}.contract_clusters`
  WHERE cluster_name IS NOT NULL AND cluster_name != ''
  GROUP BY 1
),
imp AS (
  SELECT ii.address,
         CASE
           WHEN el.address IS NOT NULL THEN el.entity_type
           WHEN ft.address IS NOT NULL THEN 'spam_token'
           WHEN COALESCE(ii.is_erc721, FALSE) THEN 'nft'
           WHEN COALESCE(ii.is_erc20, FALSE) THEN 'erc20'
           WHEN cc.cluster_name IS NOT NULL THEN cc.cluster_name
         END AS impl_type
  FROM `{P}.{DS}.impl_info` ii
  LEFT JOIN `{P}.{SH}.entity_labels` el ON el.address = ii.address
  LEFT JOIN `{P}.{SH}.fake_tokens` ft ON ft.address = ii.address
  LEFT JOIN cc ON cc.sighash_cluster = ii.sighash_cluster
),
b AS (
  SELECT n.address,
         el.address IS NOT NULL AS r1, el.entity_type, el.ntype_rule AS el_rule,
         ci.address IS NULL AS no_contract,
         COALESCE(ci.is_7702_delegation, FALSE) AS is_7702,
         ft.address IS NOT NULL AS is_fake, ft.fake_reason,
         COALESCE(tm.junk_share >= {SPAM_TOKEN_SHARE}, FALSE) AS spam_share,
         COALESCE('0x0902f1ac' IN UNNEST(ci.function_sighashes) AND '0x022c0d9f' IN UNNEST(ci.function_sighashes)
                  AND '0x0dfe1681' IN UNNEST(ci.function_sighashes) AND '0xd21220a7' IN UNNEST(ci.function_sighashes),
                  FALSE) AS iface_v2,
         COALESCE('0x3850c7bd' IN UNNEST(ci.function_sighashes) AND '0x128acb08' IN UNNEST(ci.function_sighashes)
                  AND '0x0dfe1681' IN UNNEST(ci.function_sighashes) AND '0xd21220a7' IN UNNEST(ci.function_sighashes),
                  FALSE) AS iface_v3,
         COALESCE(tm.n1155, 0) > 0 AS ev1155,
         COALESCE(ci.is_erc721, FALSE) AS is721, COALESCE(tm.n721, 0) > 0 AS ev721,
         COALESCE(ci.is_erc20, FALSE) AS is20, COALESCE(tm.n20, 0) > 0 AS ev20, COALESCE(tm.nunidx, 0) > 0 AS evunidx,
         ci.eip1167_impl, imp.impl_type, ci.sighash_cluster, cc.cluster_name,
         ci.address IS NOT NULL AND NOT COALESCE(ci.is_7702_delegation, FALSE) AS is_contract,
         ci.created_at
  FROM `{P}.{DS}.node_set` n
  LEFT JOIN `{P}.{SH}.entity_labels` el ON el.address = n.address
  LEFT JOIN ci ON ci.address = n.address
  LEFT JOIN `{P}.{SH}.fake_tokens` ft ON ft.address = n.address
  LEFT JOIN `{P}.{DS}.token_meta` tm ON tm.token_address = n.address
  LEFT JOIN imp ON imp.address = ci.eip1167_impl
  LEFT JOIN cc ON cc.sighash_cluster = ci.sighash_cluster
),
r AS (
  SELECT b.*,
         CASE
           WHEN r1 THEN 'r1'
           WHEN no_contract OR is_7702 THEN 'r2'
           WHEN is_fake OR spam_share THEN 'r3'
           WHEN iface_v2 OR iface_v3 THEN 'r3b'
           WHEN ev1155 THEN 'r4'
           WHEN is721 OR ev721 THEN 'r5'
           WHEN is20 OR ev20 OR evunidx THEN 'r6'
           WHEN eip1167_impl IS NOT NULL THEN 'r7'
           WHEN cluster_name IS NOT NULL THEN 'r8'
           ELSE 'r9'
         END AS rk
  FROM b
)
SELECT ROW_NUMBER() OVER (ORDER BY r.address) - 1 AS node_id,
       r.address,
       CASE r.rk
         WHEN 'r1' THEN r.entity_type
         WHEN 'r2' THEN 'eoa'
         WHEN 'r3' THEN 'spam_token'
         WHEN 'r3b' THEN 'dex'
         WHEN 'r4' THEN 'nft'
         WHEN 'r5' THEN 'nft'
         WHEN 'r6' THEN 'erc20'
         WHEN 'r7' THEN COALESCE(r.impl_type, 'contract_other')
         WHEN 'r8' THEN r.cluster_name
         ELSE 'contract_other'
       END AS ntype,
       CASE r.rk
         WHEN 'r1' THEN COALESCE(r.el_rule, 'label')
         WHEN 'r2' THEN IF(r.is_7702, 'rule2:eip7702', 'rule2:no_contract')
         WHEN 'r3' THEN IF(r.is_fake, CONCAT('rule3:fake_tokens:', r.fake_reason), 'rule3:junk_share')
         WHEN 'r3b' THEN IF(r.iface_v2, 'rule3b:iface_univ2_pair', 'rule3b:iface_univ3_pool')
         WHEN 'r4' THEN 'rule4:erc1155_events'
         WHEN 'r5' THEN IF(r.is721, 'rule5:is_erc721', 'rule5:transfer_4topic')
         WHEN 'r6' THEN CASE WHEN r.is20 THEN 'rule6:is_erc20' WHEN r.ev20 THEN 'rule6:transfer_3topic'
                             ELSE 'rule6:transfer_unindexed' END
         WHEN 'r7' THEN CONCAT('rule7:eip1167:', r.eip1167_impl, IF(r.impl_type IS NULL, ':unresolved', ''))
         WHEN 'r8' THEN CONCAT('rule8:cluster:', r.sighash_cluster)
         ELSE 'rule9:other'
       END AS ntype_rule,
       r.is_contract, r.created_at,
       fs.first_seen_global, fs.first_active, fs.fa_tx_out,
       a.first_seen_window, a.last_seen_window,
       a.deg AS deg_window, COALESCE(dj.deg_junk, 0) AS deg_junk,
       s.address IS NOT NULL AS is_seed,
       a.deg > {HUB_DEG} AS is_hub,
       s.address IS NOT NULL AND a.deg > {HUB_DEG} AS is_hub_seed,
       COALESCE(h.via_hub_sample_only, FALSE) AS via_hub_sample_only
FROM r
JOIN `{P}.{DS}.addr_activity` a ON a.address = r.address
LEFT JOIN `{P}.{DS}.first_seen` fs ON fs.address = r.address
LEFT JOIN `{P}.{DS}.deg_junk` dj ON dj.address = r.address
LEFT JOIN `{P}.{DS}.seeds` s ON s.address = r.address
LEFT JOIN `{P}.{DS}.nodes_hop1` h ON h.address = r.address;
