-- 05q_first_listed_seeds.sql (v0.5, D3). Seed dương đã bị ScamSniffer gắn cờ TRƯỚC T0 (blacklist/archive, tới 2023-01-09):
-- giống vấn đề #13 của MulDiGraph/B4E, nhãn chỉ còn nghĩa "đã bị gắn cờ và còn hoạt động". Báo cáo như một tập con
-- riêng (cột listed_before_t0 của labels.parquet). Cần labels đã tải lại với first_listed (Bước 1, v0.5).
-- Chạy sau 05b. Không quét bảng công khai.
SELECT CASE WHEN l.first_listed IS NULL THEN 'unknown'
            WHEN l.first_listed < DATE(TIMESTAMP('{T0}')) THEN 'before_T0'
            ELSE 'in_window' END AS listed,
       COUNT(*) AS pos_seeds,
       MIN(l.first_listed) AS min_listed, MAX(l.first_listed) AS max_listed,
       COUNTIF(DATE(LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window)) > l.first_listed)
         AS first_seen_after_listed,
       APPROX_QUANTILES(DATE_DIFF(DATE(a.first_seen_window), l.first_listed, DAY), 4) AS days_listed_to_first_window_edge
FROM `{P}.{DS}.seeds` s
JOIN `{P}.{SH}.labels` l USING (address)
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.first_active` fa USING (address)
WHERE s.label = 1
GROUP BY listed
ORDER BY listed;
