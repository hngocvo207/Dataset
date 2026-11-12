-- Seed dương và seed không nhãn cùng qua bộ lọc eoa, để khác biệt không đến từ cách chọn mẫu.
-- Seed không nhãn loại thêm địa chỉ có nhãn thực thể (ví nóng của sàn thường là EOA).
CREATE OR REPLACE TABLE seeds AS
WITH eoa AS (
  SELECT a.address, a.deg
  FROM addr_activity a
  ANTI JOIN contract_addrs c USING (address)
  WHERE a.address <> '0x0000000000000000000000000000000000000000'
    AND a.deg >= {MIN_DEG}
),
pos AS (
  SELECT e.address, 1 AS label FROM eoa e SEMI JOIN labels_phish l USING (address)
),
candidates AS (
  SELECT e.address
  FROM eoa e
  ANTI JOIN labels_phish l USING (address)
  ANTI JOIN read_csv('{WORK}/maps/entity_labels.csv', header = true,
                     columns = {'address': 'VARCHAR', 'entity_type': 'VARCHAR', 'name': 'VARCHAR',
                                'source': 'VARCHAR', 'license': 'VARCHAR'}) x USING (address)
),
neg AS (
  SELECT address, CAST(NULL AS INTEGER) AS label
  FROM candidates
  QUALIFY row_number() OVER (ORDER BY md5(address || '{SALT}'))
          <= {SEED_NEG_RATIO} * (SELECT count(*) FROM pos)
)
SELECT * FROM pos UNION ALL SELECT * FROM neg;
