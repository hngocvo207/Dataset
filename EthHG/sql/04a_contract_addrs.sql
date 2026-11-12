CREATE OR REPLACE TABLE `{P}.{DS}.contract_addrs` AS
SELECT DISTINCT address
FROM `{SRC}.contracts`
WHERE block_timestamp < TIMESTAMP('{T1}');
