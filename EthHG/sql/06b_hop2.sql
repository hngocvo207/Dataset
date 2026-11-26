-- Bước 6b (v0.5): frontier chỉ gồm node hop 1 có expandable = TRUE (láng giềng của seed thường), không phải seed,
-- không phải hub, rút mẫu HOP2_PERMILLE. Láng giềng lấy mẫu của seed hub (D2) không mở rộng tiếp.
-- Với cùng seeds, node_set phần seed thường giống hệt bản trước v0.5.
CREATE OR REPLACE TABLE `{P}.{DS}.node_set` AS
WITH frontier AS (
  SELECT h.address
  FROM `{P}.{DS}.nodes_hop1` h
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  WHERE h.expandable AND NOT h.is_seed
    AND a.deg <= {HUB_DEG}
    AND MOD(ABS(FARM_FINGERPRINT(CONCAT(h.address, '{SALT}'))), 1000) < {HOP2_PERMILLE}
),
nb AS (
  SELECT e.b AS address FROM `{P}.{DS}.ev_clean` e JOIN frontier f ON e.a = f.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.{DS}.ev_clean` e JOIN frontier f ON e.b = f.address
)
SELECT address FROM `{P}.{DS}.nodes_hop1`
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
