-- 05q_age_def_compare.sql (v0.5, D1): so định nghĩa tuổi cũ (04c first_seen_pre) với định nghĩa mới (04d first_active)
-- trên cùng bộ lọc EOA của 05b (không contract, không exclude, deg >= MIN_DEG), CHƯA lọc cohort.
-- Chạy SAU 04b, 04d và TRƯỚC 05b (05b dùng định nghĩa mới). Không quét bảng công khai.
-- Lớp: phish (nhãn phish), unlabeled (không nhãn, không có nhãn thực thể). Poisoning và thực thể bị bỏ.
-- old_first_is_token: mốc cũ trước T0 đến từ một lần nhận token (spam có thể làm tài khoản "già" hơn).
WITH eoa AS (
  SELECT a.address,
         COALESCE(p.first_seen_pre, a.first_seen_window) AS fs_old,
         LEAST(COALESCE(f.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) AS fs_new,
         p.fs_token IS NOT NULL AND p.fs_token = p.first_seen_pre AS old_first_is_token,
         f.fa_tx_out IS NOT NULL AS has_tx_out
  FROM `{P}.{DS}.addr_activity` a
  LEFT JOIN `{P}.{DS}.first_seen_pre` p USING (address)
  LEFT JOIN `{P}.{DS}.first_active` f USING (address)
  LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
  LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
  WHERE c.address IS NULL AND x.address IS NULL
    AND a.deg >= {MIN_DEG}
    AND a.address != '0x0000000000000000000000000000000000000000'
),
classed AS (
  SELECT e.*,
         CASE WHEN l.label_type = 'phish' THEN 'phish'
              WHEN l.address IS NULL AND el.address IS NULL THEN 'unlabeled'
         END AS cls
  FROM eoa e
  LEFT JOIN `{P}.{SH}.labels` l USING (address)
  LEFT JOIN `{P}.{SH}.entity_labels` el USING (address)
)
SELECT cls,
       COUNT(*) AS eoa,
       COUNTIF(fs_old >= TIMESTAMP('{COHORT_START}')) AS cohort_old,
       COUNTIF(fs_new >= TIMESTAMP('{COHORT_START}')) AS cohort_new,
       COUNTIF(fs_old < TIMESTAMP('{COHORT_START}') AND fs_new >= TIMESTAMP('{COHORT_START}')) AS enter_cohort,
       COUNTIF(fs_old >= TIMESTAMP('{COHORT_START}') AND fs_new < TIMESTAMP('{COHORT_START}')) AS leave_cohort,
       COUNTIF(fs_new > fs_old) AS younger_under_new,
       COUNTIF(fs_new < fs_old) AS older_under_new,
       COUNTIF(old_first_is_token) AS old_first_is_token,
       ROUND(COUNTIF(old_first_is_token) / COUNT(*), 4) AS frac_old_first_is_token,
       ROUND(COUNTIF(has_tx_out) / COUNT(*), 4) AS frac_has_tx_out,
       APPROX_QUANTILES(TIMESTAMP_DIFF(TIMESTAMP('{T1}'), fs_old, DAY), 4) AS age_days_q_old,
       APPROX_QUANTILES(TIMESTAMP_DIFF(TIMESTAMP('{T1}'), fs_new, DAY), 4) AS age_days_q_new,
       APPROX_QUANTILES(IF(fs_new >= TIMESTAMP('{COHORT_START}'), TIMESTAMP_DIFF(TIMESTAMP('{T1}'), fs_new, DAY), NULL), 4)
         AS age_days_q_new_in_cohort
FROM classed
WHERE cls IS NOT NULL
GROUP BY cls
ORDER BY cls;  -- 27/11: CTE đổi tên cls → classed; trước đó "cls" trỏ vào cả dòng CTE (STRUCT), không phải cột
