CREATE OR REPLACE TABLE `{P}.{DS}.junk_tx` AS
SELECT DISTINCT tx_hash FROM (
  SELECT e.tx_hash, e.token_address
  FROM `{P}.{DS}.ev_window` e
  LEFT JOIN `{P}.{SH}.token_whitelist` w ON e.token_address = w.address
  WHERE e.src = 'token' AND w.address IS NULL
  GROUP BY e.tx_hash, e.token_address
  HAVING COUNT(DISTINCT e.b) >= {AIRDROP_FANOUT}
);
