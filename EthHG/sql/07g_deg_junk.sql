-- Đo trên toàn cửa sổ, kể cả cạnh rác có đầu mút ngoài node_set (kẻ poisoning thường nằm ngoài đồ thị).
CREATE OR REPLACE TABLE `{P}.{DS}.deg_junk` AS
WITH junk AS (
  SELECT e.a, e.b
  FROM `{P}.{DS}.ev_window` e
  LEFT JOIN `{P}.{DS}.junk_tx` j ON e.src = 'token' AND e.tx_hash = j.tx_hash AND e.token_address = j.token_address
  WHERE e.junk_hint IS NOT NULL OR j.tx_hash IS NOT NULL
),
ends AS (
  SELECT a AS address FROM junk UNION ALL SELECT b FROM junk
)
SELECT n.address, COUNT(*) AS deg_junk
FROM `{P}.{DS}.node_set` n JOIN ends USING (address)
GROUP BY n.address;
