SELECT (SELECT count(*) FROM addr_activity) AS active_addresses,
       (SELECT count(*) FROM addr_activity a ANTI JOIN contract_addrs c USING (address)) AS active_eoa,
       (SELECT count(*) FROM addr_activity a SEMI JOIN labels_phish l USING (address)) AS active_labeled;
