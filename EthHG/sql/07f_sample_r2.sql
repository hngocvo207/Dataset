-- 7f vòng 2 (12/11/2026): mẫu MỚI (hạt giống '7f2') cho hai lý do có quy tắc đổi sau vòng 1: mass_airdrop (khoá theo
-- cặp giao dịch–token) và impersonation_token (v2). Các lý do khác giữ kết quả vòng 1.
-- (Phần dưới giữ cách làm của 07f_sample.sql.)
-- Lý do chính theo thứ tự 7e: poison_lookalike > fake_token = impersonation_token > mass_airdrop > zero_value_token > zero_eth > dust_eth.
--   mass_airdrop: phân tầng theo token — 3 cạnh × 10 token đóng góp nhiều cạnh nhất (30) + 50 cạnh từ các token còn lại.
--   impersonation_token: tối đa 5 cạnh của MC "Memecoin" 0x28a3…6fda + phần còn lại ngẫu nhiên (mẫu cần có token
--   trùng symbol tình cờ, chỗ quy tắc dễ bắt nhầm).
WITH j AS (
  SELECT tx_hash, sub_id, src_table,
         ARRAY_AGG(junk_reason ORDER BY CASE junk_reason WHEN 'poison_lookalike' THEN 1 WHEN 'fake_token' THEN 2
           WHEN 'impersonation_token' THEN 2 WHEN 'mass_airdrop' THEN 3 WHEN 'zero_value_token' THEN 4
           WHEN 'zero_eth' THEN 5 ELSE 6 END LIMIT 1)[OFFSET(0)] AS reason,
         STRING_AGG(DISTINCT junk_reason, '|') AS reasons
  FROM `{P}.{DS}.e_junk` GROUP BY 1, 2, 3
),
e AS (
  SELECT j.*, COALESCE(t.src, x.src) AS src, COALESCE(t.dst, x.dst) AS dst, COALESCE(t.ts, x.ts) AS ts,
         t.token_address, t.std, t.amount_hex, x.value_eth, x.method_id,
         FARM_FINGERPRINT(CONCAT(j.tx_hash, j.sub_id, j.src_table, '{SALT}', '7f2')) AS h
  FROM j
  LEFT JOIN `{P}.{DS}.e_token` t ON j.src_table = 'e_token' AND t.tx_hash = j.tx_hash AND t.sub_id = j.sub_id
  LEFT JOIN `{P}.{DS}.e_tx` x ON j.src_table = 'e_tx' AND x.tx_hash = j.tx_hash AND x.sub_id = j.sub_id
),
air_rank AS (
  SELECT token_address, ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, token_address) AS token_rank
  FROM e WHERE reason = 'mass_airdrop' GROUP BY 1
),
s AS (
  SELECT e.*, ar.token_rank,
         CASE
           WHEN e.reason = 'mass_airdrop' AND ar.token_rank <= 10 THEN CONCAT('top10_token_', CAST(ar.token_rank AS STRING))
           WHEN e.reason = 'mass_airdrop' THEN 'tail_token'
           WHEN e.reason = 'impersonation_token' AND e.token_address = '0x28a34660cd987adc64fbe4ec6eb35e5577336fda' THEN 'mc_memecoin'
           ELSE 'random'
         END AS stratum
  FROM e LEFT JOIN air_rank ar ON e.reason = 'mass_airdrop' AND ar.token_address = e.token_address
),
r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY reason, stratum ORDER BY h) AS rn FROM s),
pick AS (
  SELECT * FROM r WHERE
       (reason = 'mass_airdrop' AND STARTS_WITH(stratum, 'top10_token_') AND rn <= 3)
    OR (reason = 'mass_airdrop' AND stratum = 'tail_token' AND rn <= 50)
    OR (reason = 'impersonation_token' AND stratum = 'mc_memecoin' AND rn <= 5)
    OR (reason NOT IN ('mass_airdrop') AND stratum = 'random' AND rn <= 50)
)
SELECT p.reason, p.stratum, p.reasons, p.src_table, p.tx_hash, p.sub_id, p.src, p.dst, p.ts, p.token_address,
       c.symbol AS token_symbol, c.name AS token_name, f.fake_reason, p.std, p.amount_hex, p.value_eth, p.method_id,
       CONCAT('https://etherscan.io/tx/', p.tx_hash) AS etherscan_tx
FROM pick p
LEFT JOIN `{P}.{SH}.fake_token_candidates` c ON c.address = p.token_address
LEFT JOIN `{P}.{SH}.fake_tokens` f ON f.address = p.token_address
WHERE p.reason IN ('mass_airdrop', 'impersonation_token')
QUALIFY ROW_NUMBER() OVER (PARTITION BY p.reason ORDER BY p.stratum = 'random', p.stratum, p.rn) <= IF(p.reason = 'mass_airdrop', 80, 50)
ORDER BY p.reason, p.stratum, p.rn;
