CREATE OR REPLACE TABLE `{P}.{DS}.node_set` AS
WITH frontier AS (
  SELECT h.address
  FROM `{P}.{DS}.nodes_hop1` h
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  LEFT JOIN `{P}.{DS}.seeds` s USING (address)
  WHERE s.address IS NULL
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
