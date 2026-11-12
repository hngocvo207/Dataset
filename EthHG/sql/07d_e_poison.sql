-- Ứng viên gồm token giá trị 0, token giả và ETH dust. Không dùng nhãn.
CREATE OR REPLACE TABLE `{P}.{DS}.e_poison` AS
WITH cand AS (
  SELECT t.tx_hash, t.sub_id, 'e_token' AS src_table, t.src, t.dst, t.ts
  FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{SH}.fake_tokens` f ON t.token_address = f.address
  WHERE t.std = 'erc20' AND (REGEXP_CONTAINS(t.amount_hex, r'^0x0*$') OR f.address IS NOT NULL)
  UNION ALL
  SELECT tx_hash, sub_id, 'e_tx', src, dst, ts
  FROM `{P}.{DS}.e_tx`
  WHERE method_id IS NULL AND NOT is_create AND value_eth < {DUST_ETH}
),
real_edges AS (
  SELECT src, dst, ts FROM `{P}.{DS}.e_tx` WHERE value_eth >= {DUST_ETH}
  UNION ALL
  SELECT t.src, t.dst, t.ts FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{SH}.fake_tokens` f ON t.token_address = f.address
  WHERE t.std = 'erc20' AND f.address IS NULL
    AND NOT REGEXP_CONTAINS(t.amount_hex, r'^0x0*$')
),
legit AS (
  SELECT src AS v, dst AS w, ts FROM real_edges
  UNION ALL
  SELECT dst, src, ts FROM real_edges
),
pairs AS (
  SELECT tx_hash, sub_id, src_table, ts, dst AS victim, src AS look FROM cand
  UNION ALL
  SELECT tx_hash, sub_id, src_table, ts, src, dst FROM cand
)
SELECT DISTINCT p.tx_hash, p.sub_id, p.src_table, 'poison_lookalike' AS junk_reason
FROM pairs p
JOIN legit l
  ON l.v = p.victim
 AND l.w != p.look
 AND SUBSTR(l.w, 3, 4) = SUBSTR(p.look, 3, 4)
 AND SUBSTR(l.w, -4)   = SUBSTR(p.look, -4)
 AND l.ts BETWEEN TIMESTAMP_SUB(p.ts, INTERVAL {POISON_LOOKBACK_H} HOUR) AND p.ts;
