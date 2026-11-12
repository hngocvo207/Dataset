SELECT MIN(number) AS block_start, MAX(number) AS block_end
FROM `{SRC}.blocks`
WHERE timestamp >= TIMESTAMP('{T0}') AND timestamp < TIMESTAMP('{T1}');
