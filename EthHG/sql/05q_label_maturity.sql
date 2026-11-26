-- v0.5 (27/11/2026, D1): tuổi tài khoản lấy từ 04d first_active thay cho 04c first_seen_pre.
-- Độ chín của nhãn theo tháng xuất hiện đầu tiên (mentor 11–12/11). Cùng bộ lọc EOA với 05b (cohort, MIN_DEG,
-- không contract, không exclude). Nếu nhãn chưa chín, tài khoản xuất hiện muộn có tỉ lệ dương thấp hơn.
-- Lưu ý: ScamSniffer không thêm địa chỉ nào sau commit đầu tiên (02/12/2023), nên tài khoản xuất hiện sau ngày
-- này không thể có nhãn ScamSniffer. Không quét bảng công khai.
WITH eoa AS (
  SELECT a.address,
         DATE_TRUNC(DATE(LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window)), MONTH) AS first_month,
         DATE_TRUNC(DATE(a.last_seen_window), MONTH) AS last_month
  FROM `{P}.{DS}.addr_activity` a
  LEFT JOIN `{P}.{DS}.first_active` fa USING (address)
  LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
  LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
  WHERE c.address IS NULL AND x.address IS NULL
    AND a.deg >= {MIN_DEG}
    AND a.address != '0x0000000000000000000000000000000000000000'
    AND LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) >= TIMESTAMP('{COHORT_START}')
),
lab AS (SELECT address, sources FROM `{P}.{SH}.labels` WHERE label_type = 'phish')
SELECT e.first_month,
       COUNT(*) AS eoa,
       COUNTIF(l.address IS NOT NULL) AS pos,
       COUNTIF(STRPOS(l.sources, 'scamsniffer') > 0) AS pos_scamsniffer,
       COUNTIF(l.address IS NOT NULL AND STRPOS(l.sources, 'scamsniffer') = 0) AS pos_muldi_b4e,
       ROUND(100000 * COUNTIF(l.address IS NOT NULL) / COUNT(*), 2) AS pos_per_100k,
       COUNTIF(l.address IS NOT NULL AND e.last_month >= DATE '2023-12-01') AS pos_still_active_dec
FROM eoa e LEFT JOIN lab l USING (address)
GROUP BY 1 ORDER BY 1;
