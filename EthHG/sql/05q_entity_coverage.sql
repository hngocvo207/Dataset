-- Độ phủ của entity_labels trên các địa chỉ hoạt động mạnh nhất, đo trên 06/2023.
WITH act AS (
  SELECT address, COUNT(*) AS n FROM (
    SELECT from_address AS address FROM `{SRC}.transactions`
      WHERE block_timestamp >= TIMESTAMP('2023-06-01') AND block_timestamp < TIMESTAMP('2023-07-01')
    UNION ALL
    SELECT to_address FROM `{SRC}.transactions`
      WHERE block_timestamp >= TIMESTAMP('2023-06-01') AND block_timestamp < TIMESTAMP('2023-07-01')
  )
  WHERE address IS NOT NULL
  GROUP BY address
),
ranked AS (
  SELECT a.address, a.n, c.address IS NULL AS is_eoa, x.entity_type,
         ROW_NUMBER() OVER (PARTITION BY c.address IS NULL ORDER BY a.n DESC) AS rk
  FROM (SELECT * FROM act ORDER BY n DESC LIMIT 20000) a
  LEFT JOIN (SELECT DISTINCT address FROM `{SRC}.contracts` WHERE block_timestamp < TIMESTAMP('{T1}')) c USING (address)
  LEFT JOIN `{P}.{SH}.entity_labels` x USING (address)
)
SELECT is_eoa, top_k, COUNT(*) AS addresses, COUNTIF(entity_type IS NOT NULL) AS labeled,
       COUNTIF(entity_type = 'exchange') AS exchange, SUM(n) AS activity,
       SUM(IF(entity_type IS NOT NULL, n, 0)) AS labeled_activity
FROM ranked, UNNEST([100, 1000, 5000]) AS top_k
WHERE rk <= top_k
GROUP BY is_eoa, top_k
ORDER BY is_eoa DESC, top_k;
