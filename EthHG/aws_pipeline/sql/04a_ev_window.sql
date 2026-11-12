CREATE OR REPLACE VIEW ev_window AS
SELECT src AS a, dst AS b, ts, 'tx' AS kind FROM read_parquet('{WORK}/raw/tx/*.parquet')
UNION ALL
SELECT src, dst, ts, 'internal' FROM read_parquet('{WORK}/raw/internal/*.parquet')
UNION ALL
SELECT src, dst, ts, 'token' FROM read_parquet('{WORK}/raw/token/*.parquet');
