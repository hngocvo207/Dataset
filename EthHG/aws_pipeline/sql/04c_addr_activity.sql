CREATE OR REPLACE TABLE addr_activity AS
SELECT address, count(*) AS deg, min(ts) AS first_seen_window, max(ts) AS last_seen_window
FROM (
  SELECT a AS address, ts FROM ev_window
  UNION ALL
  SELECT b, ts FROM ev_window
)
WHERE address IS NOT NULL
GROUP BY address;
