CREATE OR REPLACE TABLE `{P}.{DS}.addr_activity` AS
WITH e AS (
  SELECT a AS address, ts FROM `{P}.{DS}.ev_clean`
  UNION ALL
  SELECT b, ts FROM `{P}.{DS}.ev_clean`
)
SELECT address, COUNT(*) AS deg, MIN(ts) AS first_seen_window, MAX(ts) AS last_seen_window
FROM e
WHERE address IS NOT NULL
GROUP BY address;
