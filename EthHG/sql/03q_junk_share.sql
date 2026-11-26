SELECT e.src, COALESCE(e.junk_hint, IF(j.tx_hash IS NOT NULL, 'mass_airdrop', 'clean')) AS class, COUNT(*) AS edges
FROM `{P}.{DS}.ev_window` e
LEFT JOIN `{P}.{DS}.junk_tx` j ON e.src = 'token' AND e.tx_hash = j.tx_hash AND e.token_address = j.token_address
GROUP BY e.src, class ORDER BY e.src, edges DESC;
