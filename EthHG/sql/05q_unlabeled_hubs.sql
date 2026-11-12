-- EOA hoạt động mạnh nhất chưa có nhãn thực thể, để soát tay.
WITH act AS (
  SELECT address, COUNT(*) AS n, COUNT(DISTINCT cp) AS counterparties FROM (
    SELECT from_address AS address, to_address AS cp FROM `{SRC}.transactions`
      WHERE block_timestamp >= TIMESTAMP('2023-06-01') AND block_timestamp < TIMESTAMP('2023-07-01')
    UNION ALL
    SELECT to_address, from_address FROM `{SRC}.transactions`
      WHERE block_timestamp >= TIMESTAMP('2023-06-01') AND block_timestamp < TIMESTAMP('2023-07-01')
  )
  WHERE address IS NOT NULL
  GROUP BY address
  ORDER BY n DESC
  LIMIT 5000
)
SELECT a.address, a.n, a.counterparties
FROM act a
LEFT JOIN (SELECT DISTINCT address FROM `{SRC}.contracts` WHERE block_timestamp < TIMESTAMP('{T1}')) c USING (address)
LEFT JOIN `{P}.{SH}.entity_labels` x USING (address)
WHERE c.address IS NULL AND x.address IS NULL
ORDER BY a.n DESC
LIMIT 100;
