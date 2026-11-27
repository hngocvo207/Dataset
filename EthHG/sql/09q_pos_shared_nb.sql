-- 09q_pos_shared_nb.sql (v0.5, D7): láng giềng KHÔNG phải hub mà nhiều seed dương cùng chạm tới (contract drainer,
-- ví gom tiền, ví cấp vốn...). Đầu vào của scripts/10_infra_groups.py (gom nhóm hạ tầng). Chỉ dùng để BÁO CÁO
-- (Bước 10: AUPRC riêng cho dương ở test có/không chung hạ tầng với dương ở train), không dùng làm đặc trưng.
-- 27/11: CTE đổi tên pos → pos_seeds để không trùng cột pos (cùng loại lỗi với 05q_age_def_compare, #54).
-- Bỏ token, sàn, DEX, bridge, mixer, service, infra (ai cũng chạm tới). Dùng cạnh sạch trên toàn cửa sổ.
WITH pos_seeds AS (SELECT address FROM `{P}.{DS}.seeds` WHERE label = 1),
e AS (
  SELECT src AS a, dst AS b FROM `{P}.{DS}.edges_final` WHERE is_clean AND src IN (SELECT address FROM pos_seeds)
  UNION ALL
  SELECT dst, src FROM `{P}.{DS}.edges_final` WHERE is_clean AND dst IN (SELECT address FROM pos_seeds)
),
pn AS (SELECT DISTINCT a AS pos, b AS nb FROM e WHERE a != b),
ok AS (
  SELECT address FROM `{P}.{DS}.nodes_final`
  WHERE NOT is_hub
    AND ntype NOT IN ('erc20', 'nft', 'spam_token', 'exchange', 'dex', 'bridge', 'mixer', 'service', 'infra')
),
shared AS (SELECT nb FROM pn GROUP BY nb HAVING COUNT(*) >= 2)
SELECT pn.pos, pn.nb
FROM pn
JOIN ok ON ok.address = pn.nb
JOIN shared USING (nb)
ORDER BY pn.nb, pn.pos;
