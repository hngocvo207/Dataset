-- Mọi seed đều vào đồ thị, nhưng seed là hub không được mở rộng (đúng định nghĩa HUB_DEG).
CREATE OR REPLACE TABLE nodes_hop1 AS
WITH expand AS (
  SELECT s.address
  FROM seeds s JOIN addr_activity a USING (address)
  WHERE a.deg <= {HUB_DEG}
),
nb AS (
  SELECT e.b AS address FROM ev_window e SEMI JOIN expand x ON e.a = x.address
  UNION
  SELECT e.a FROM ev_window e SEMI JOIN expand x ON e.b = x.address
)
SELECT address FROM seeds
UNION
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address <> '0x0000000000000000000000000000000000000000';
