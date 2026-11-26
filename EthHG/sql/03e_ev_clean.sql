CREATE OR REPLACE VIEW `{P}.{DS}.ev_clean` AS
SELECT e.a, e.b, e.ts, e.src
FROM `{P}.{DS}.ev_window` e
LEFT JOIN `{P}.{DS}.junk_tx` j ON e.src = 'token' AND e.tx_hash = j.tx_hash AND e.token_address = j.token_address
WHERE e.junk_hint IS NULL AND j.tx_hash IS NULL;
