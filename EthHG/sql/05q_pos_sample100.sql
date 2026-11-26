-- Mẫu 100 seed dương để kiểm tra tay trên Etherscan web (mentor 11–12/11). Ngẫu nhiên có tái lập theo hash + SALT,
-- phân tầng theo source_group (lấy toàn bộ muldi_b4e nếu ít hơn phần tỷ lệ tối thiểu 10). Chỉ đọc bảng đã có.
WITH p AS (
  SELECT s.address, l.sources,
         IF(STRPOS(l.sources, 'scamsniffer') > 0, 'scamsniffer', 'muldi_b4e') AS source_group,
         a.deg, a.first_seen_window, a.last_seen_window, fs.first_seen_pre,
         COALESCE(fs.first_seen_pre, a.first_seen_window) AS first_seen_global,
         FARM_FINGERPRINT(CONCAT(s.address, '{SALT}', 'pos100')) AS h
  FROM `{P}.{DS}.seeds` s
  JOIN `{P}.{SH}.labels` l ON l.address = s.address AND l.label_type = 'phish'
  JOIN `{P}.{DS}.addr_activity` a ON a.address = s.address
  LEFT JOIN `{P}.{DS}.first_seen_pre` fs ON fs.address = s.address
  WHERE s.label = 1
),
r AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY source_group ORDER BY h) AS rn FROM p)
SELECT address, sources, source_group, deg, first_seen_global, first_seen_pre, first_seen_window, last_seen_window,
       DATE(first_seen_global) <= DATE '2023-08-31' AS before_maturity_horizon
FROM r
WHERE (source_group = 'muldi_b4e' AND rn <= 10) OR (source_group = 'scamsniffer' AND rn <= 90)
ORDER BY source_group, rn;
