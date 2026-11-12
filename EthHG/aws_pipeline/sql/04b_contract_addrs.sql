-- Với cửa sổ sau Pectra (7/5/2025): loại bytecode 0xef0100 vì đó là EOA ủy quyền EIP-7702.
CREATE OR REPLACE TABLE contract_addrs AS
SELECT DISTINCT address
FROM read_parquet('{WORK}/raw/contracts/*.parquet')
WHERE created_at < epoch(TIMESTAMP '{T1}')
  AND NOT starts_with(bytecode, '0xef0100');
