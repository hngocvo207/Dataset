SELECT std, COUNT(*) AS events FROM `{P}.{DS}.token_events` GROUP BY std ORDER BY events DESC;
