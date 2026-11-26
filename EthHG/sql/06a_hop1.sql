-- Bước 6a (v0.5, 27/11/2026; quyết định D2, Claude vai mentor, PROCESS_LOG #53).
-- Mọi seed vào đồ thị. Seed thường (deg <= HUB_DEG) mở rộng toàn bộ láng giềng trên cạnh sạch.
-- Seed là hub (deg > HUB_DEG): trước v0.5 KHÔNG mở rộng, nên trong đồ thị chỉ còn các cạnh tới node vào qua đường
-- khác: seed bị cô lập hoặc có bậc rất nhỏ trong khi bậc thật > 5.000 (lối tắt cấu trúc, QC #10 có thể không đạt).
-- Từ v0.5: lấy tất định tối đa HUB_SEED_CAP láng giềng (thứ tự FARM_FINGERPRINT(address || SALT)). Các láng giềng này
-- vào hop 1 nhưng KHÔNG thuộc frontier của hop 2 (expandable = FALSE), để giới hạn số node thêm vào (<= 56 × cap).
-- Quét như bản cũ: hai lần ev_clean.
CREATE OR REPLACE TABLE `{P}.{DS}.nodes_hop1` AS
WITH sd AS (
  SELECT s.address, a.deg > {HUB_DEG} AS is_hub
  FROM `{P}.{DS}.seeds` s
  JOIN `{P}.{DS}.addr_activity` a USING (address)
),
pairs AS (
  SELECT e.a AS seed, e.b AS nb FROM `{P}.{DS}.ev_clean` e JOIN sd ON e.a = sd.address
  UNION ALL
  SELECT e.b, e.a FROM `{P}.{DS}.ev_clean` e JOIN sd ON e.b = sd.address
),
nbr AS (
  SELECT DISTINCT p.seed, p.nb, sd.is_hub
  FROM pairs p JOIN sd ON p.seed = sd.address
  WHERE p.nb IS NOT NULL AND p.nb != p.seed
    AND p.nb != '0x0000000000000000000000000000000000000000'
),
hub_kept AS (
  SELECT nb FROM nbr
  WHERE is_hub
  QUALIFY ROW_NUMBER() OVER (PARTITION BY seed ORDER BY FARM_FINGERPRINT(CONCAT(nb, '{SALT}'))) <= {HUB_SEED_CAP}
),
allx AS (
  SELECT address, TRUE AS is_seed, FALSE AS expandable FROM sd
  UNION ALL
  SELECT nb, FALSE, TRUE FROM nbr WHERE NOT is_hub
  UNION ALL
  SELECT nb, FALSE, FALSE FROM hub_kept
)
SELECT address,
       LOGICAL_OR(is_seed) AS is_seed,
       LOGICAL_OR(expandable) AS expandable,
       LOGICAL_AND(NOT is_seed AND NOT expandable) AS via_hub_sample_only
FROM allx
GROUP BY address;
