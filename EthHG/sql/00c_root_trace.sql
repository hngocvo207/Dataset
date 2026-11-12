-- Kiểm tra cách nhận diện trace gốc: root_traces phải xấp xỉ tx_rows trong cùng ngày.
SELECT 'd2021' AS day,
       (SELECT COUNT(*) FROM `{SRC}.transactions`
        WHERE block_timestamp >= TIMESTAMP('2021-06-15') AND block_timestamp < TIMESTAMP('2021-06-16')) AS tx_rows,
       (SELECT COUNTIF(trace_address IS NULL AND trace_type != 'reward') FROM `{SRC}.traces`
        WHERE block_timestamp >= TIMESTAMP('2021-06-15') AND block_timestamp < TIMESTAMP('2021-06-16')) AS root_traces
UNION ALL
SELECT 'd2024',
       (SELECT COUNT(*) FROM `{SRC}.transactions`
        WHERE block_timestamp >= TIMESTAMP('2024-06-15') AND block_timestamp < TIMESTAMP('2024-06-16')),
       (SELECT COUNTIF(trace_address IS NULL AND trace_type != 'reward') FROM `{SRC}.traces`
        WHERE block_timestamp >= TIMESTAMP('2024-06-15') AND block_timestamp < TIMESTAMP('2024-06-16'));
