CREATE OR REPLACE TABLE node_set AS
WITH frontier AS (
  SELECT h.address
  FROM nodes_hop1 h
  JOIN addr_activity a USING (address)
  ANTI JOIN seeds s USING (address)
  WHERE a.deg <= {HUB_DEG}
    AND md5_number_upper(h.address || '{SALT}') % 1000 < {HOP2_PERMILLE}
),
nb AS (
  SELECT e.b AS address FROM ev_window e SEMI JOIN frontier f ON e.a = f.address
  UNION
  SELECT e.a FROM ev_window e SEMI JOIN frontier f ON e.b = f.address
)
SELECT address FROM nodes_hop1
UNION
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address <> '0x0000000000000000000000000000000000000000';
