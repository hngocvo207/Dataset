SELECT count(*) FILTER (WHERE c.address IS NULL) AS pos_eoa,
       count(*) FILTER (WHERE c.address IS NOT NULL) AS pos_contract_dropped
FROM labels_phish l
JOIN addr_activity a USING (address)
LEFT JOIN contract_addrs c USING (address);
