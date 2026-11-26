-- 7f (mentor 12/11): ảnh hưởng của cạnh rác lên hai lớp seed, gần như không quét thêm.
-- deg_junk (07g) và addr_activity.deg đều đếm theo đầu mút trên TOÀN cửa sổ, nên junk_share = deg_junk / (deg + deg_junk).
-- Nếu seed dương mất cạnh nhiều hơn hẳn seed không nhãn, bộ lọc đang thay đổi cấu trúc phân biệt hai lớp.
-- Số seed dưới MIN_DEG: theo định nghĩa 05b mọi seed có deg >= MIN_DEG, nên báo thêm độ nhạy với ngưỡng 2, 3, 5.
-- Phần bị loại TRƯỚC khi thành seed (mọi cạnh đều là rác) của lớp dương xem qc/05q_cohort_reconcile (R3).
WITH s AS (
  SELECT IF(s.label = 1, 'positive', 'unlabeled') AS cls, a.deg, COALESCE(d.deg_junk, 0) AS deg_junk
  FROM `{P}.{DS}.seeds` s
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  LEFT JOIN `{P}.{DS}.deg_junk` d USING (address)
)
SELECT cls, COUNT(*) AS seeds,
       ROUND(SUM(deg_junk) / SUM(deg + deg_junk), 4) AS junk_share_pooled,
       ROUND(APPROX_QUANTILES(deg_junk / (deg + deg_junk), 100)[OFFSET(50)], 4) AS junk_share_median,
       ROUND(AVG(deg_junk / (deg + deg_junk)), 4) AS junk_share_mean,
       ROUND(COUNTIF(deg_junk > 0) / COUNT(*), 4) AS frac_any_junk,
       ROUND(COUNTIF(deg_junk / (deg + deg_junk) >= 0.5) / COUNT(*), 4) AS frac_junk_ge50pct,
       ROUND(COUNTIF(deg_junk / (deg + deg_junk) >= 0.9) / COUNT(*), 4) AS frac_junk_ge90pct,
       COUNTIF(deg < {MIN_DEG}) AS below_min_deg,
       ROUND(COUNTIF(deg < 2) / COUNT(*), 4) AS frac_clean_deg_lt2,
       ROUND(COUNTIF(deg < 3) / COUNT(*), 4) AS frac_clean_deg_lt3,
       ROUND(COUNTIF(deg < 5) / COUNT(*), 4) AS frac_clean_deg_lt5,
       APPROX_QUANTILES(deg, 100)[OFFSET(50)] AS clean_deg_median
FROM s GROUP BY cls ORDER BY cls;
