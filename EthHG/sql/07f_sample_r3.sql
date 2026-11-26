-- 7f vòng 3 (v0.5, 27/11/2026; quyết định D5, Claude vai mentor, PROCESS_LOG #53). Mẫu MỚI (hạt giống '7f3') sau khi
-- chạy lại từ 03d (mass_airdrop v3) tới 07h. Cỡ mẫu lớn hơn vì 50 cạnh không đủ để khẳng định ngưỡng 90%
-- (49/50 có cận dưới Clopper–Pearson 95% là 0,894).
--   mass_airdrop (v3, quy tắc mới, chưa có mẫu độc lập): 4 cạnh × 10 token nhiều cạnh nhất (40) + 80 cạnh phần đuôi.
--   impersonation_token (v2): thêm 50 cạnh ngẫu nhiên mới; gộp với 50 cạnh vòng 2 thành n = 100.
-- Quy tắc đạt (đăng ký trước khi xem mẫu, ghi ở RUNBOOK_v0.5.md và SOP v0.5 mục 7f):
--   mỗi lý do: tỉ lệ đúng (có trọng số theo tầng nếu phân tầng) >= 0,90 VÀ cận dưới Clopper–Pearson 95% >= 0,80
--   trên tầng có n >= 80 (tầng đuôi của mass_airdrop: >= 72/80; impersonation gộp: >= 90/100).
--   Không đạt: KHÔNG chạy lại (đăng ký trước): lý do đó được giữ trong edges_clean qua tham số CLEAN_KEEP_REASONS
--   ở Bước 9 (cạnh vẫn mang junk_reason để ablation), và ghi vào giới hạn.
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
         FARM_FINGERPRINT(CONCAT(j.tx_hash, j.sub_id, j.src_table, '{SALT}', '7f3')) AS h
  FROM j
  LEFT JOIN `{P}.{DS}.e_token` t ON j.src_table = 'e_token' AND t.tx_hash = j.tx_hash AND t.sub_id = j.sub_id
  LEFT JOIN `{P}.{DS}.e_tx` x ON j.src_table = 'e_tx' AND x.tx_hash = j.tx_hash AND x.sub_id = j.sub_id
),
air_rank AS (
  SELECT token_address, COUNT(*) AS token_edges,
         ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC, token_address) AS token_rank
  FROM e WHERE reason = 'mass_airdrop' GROUP BY 1
),
s AS (
  SELECT e.*, ar.token_rank,
         CASE
           WHEN e.reason = 'mass_airdrop' AND ar.token_rank <= 10 THEN CONCAT('top10_token_', CAST(ar.token_rank AS STRING))
           WHEN e.reason = 'mass_airdrop' THEN 'tail_token'
                      ELSE 'random'
         END AS stratum
  FROM e LEFT JOIN air_rank ar ON e.reason = 'mass_airdrop' AND ar.token_address = e.token_address
),
r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY reason, stratum ORDER BY h) AS rn,
                COUNT(*) OVER (PARTITION BY reason, stratum) AS stratum_edges FROM s),
pick AS (
  SELECT * FROM r WHERE
       (reason = 'mass_airdrop' AND STARTS_WITH(stratum, 'top10_token_') AND rn <= 4)
    OR (reason = 'mass_airdrop' AND stratum = 'tail_token' AND rn <= 80)
    OR (reason NOT IN ('mass_airdrop') AND stratum = 'random' AND rn <= 50)
)
SELECT p.reason, p.stratum, p.stratum_edges, p.reasons, p.src_table, p.tx_hash, p.sub_id, p.src, p.dst, p.ts, p.token_address,
       c.symbol AS token_symbol, c.name AS token_name, f.fake_reason, p.std, p.amount_hex, p.value_eth, p.method_id,
       CONCAT('https://etherscan.io/tx/', p.tx_hash) AS etherscan_tx
FROM pick p
LEFT JOIN `{P}.{SH}.fake_token_candidates` c ON c.address = p.token_address
LEFT JOIN `{P}.{SH}.fake_tokens` f ON f.address = p.token_address
WHERE p.reason IN ('mass_airdrop', 'impersonation_token')
QUALIFY ROW_NUMBER() OVER (PARTITION BY p.reason ORDER BY p.stratum = 'random', p.stratum, p.rn) <= IF(p.reason = 'mass_airdrop', 120, 50)
ORDER BY p.reason, p.stratum, p.rn;
