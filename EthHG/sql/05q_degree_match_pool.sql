-- 05q_degree_match_pool.sql (v0.5, D6). Lối tắt theo bậc: 7f vòng 2 đo bậc sạch trung vị 34 (dương) và 3 (không nhãn).
-- Đo xem trong 253.000 seed không nhãn có đủ seed "khớp" với từng seed dương theo (bin log2 bậc sạch, tháng của
-- first_seen_global) hay không, để Bước 10 đánh giá thêm trên tập khớp (mỗi dương 5 không nhãn cùng ô).
-- Quy tắc đăng ký trước (Bước 10): dùng ô theo tháng nếu pos_with_5x / pos >= 0,9; nếu không, theo quý; nếu vẫn
-- không, gộp hai bin bậc liền nhau theo quý. Không thêm seed, không đổi đồ thị.
-- Dòng grain = 'hist': phân bố bin bậc theo lớp (để báo cáo lối tắt). Chạy sau 05b. Không quét bảng công khai.
WITH s AS (
  SELECT s.address, s.label,
         CAST(FLOOR(LOG(GREATEST(a.deg, 1), 2)) AS INT64) AS dbin,
         DATE_TRUNC(DATE(LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window)), MONTH) AS m
  FROM `{P}.{DS}.seeds` s
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  LEFT JOIN `{P}.{DS}.first_active` fa USING (address)
),
cm AS (SELECT dbin, m AS t, COUNTIF(label = 1) AS pos, COUNTIF(label IS NULL) AS unl FROM s GROUP BY 1, 2),
cq AS (SELECT dbin, DATE_TRUNC(m, QUARTER) AS t, COUNTIF(label = 1) AS pos, COUNTIF(label IS NULL) AS unl
       FROM s GROUP BY 1, 2),
cq2 AS (SELECT DIV(dbin, 2) AS dbin, DATE_TRUNC(m, QUARTER) AS t, COUNTIF(label = 1) AS pos,
               COUNTIF(label IS NULL) AS unl
        FROM s GROUP BY 1, 2),
summ AS (
  SELECT 'month' AS grain, pos, unl FROM cm
  UNION ALL SELECT 'quarter', pos, unl FROM cq
  UNION ALL SELECT 'quarter_bin2', pos, unl FROM cq2
)
SELECT grain, CAST(NULL AS INT64) AS dbin,
       COUNTIF(pos > 0) AS cells_with_pos, SUM(pos) AS pos, SUM(IF(pos > 0, unl, 0)) AS unl_in_pos_cells,
       SUM(IF(pos > 0 AND unl >= 5 * pos, pos, 0)) AS pos_with_5x,
       SUM(IF(pos > 0 AND unl >= pos, pos, 0)) AS pos_with_1x,
       ROUND(SAFE_DIVIDE(SUM(IF(pos > 0 AND unl >= 5 * pos, pos, 0)), SUM(pos)), 4) AS frac_pos_with_5x
FROM summ GROUP BY grain
UNION ALL
SELECT 'hist', dbin, NULL, COUNTIF(label = 1), COUNTIF(label IS NULL), NULL, NULL,
       ROUND(SAFE_DIVIDE(COUNTIF(label = 1), COUNT(*)), 5)
FROM s GROUP BY dbin
ORDER BY grain, dbin;
