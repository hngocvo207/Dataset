-- Mọi seed đều vào đồ thị, nhưng seed là hub không được mở rộng.
CREATE OR REPLACE TABLE `{P}.{DS}.nodes_hop1` AS
WITH s AS (
  SELECT s.address FROM `{P}.{DS}.seeds` s
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  WHERE a.deg <= {HUB_DEG}
),
nb AS (
  SELECT e.b AS address FROM `{P}.{DS}.ev_clean` e JOIN s ON e.a = s.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.{DS}.ev_clean` e JOIN s ON e.b = s.address
)
SELECT address FROM `{P}.{DS}.seeds`
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
