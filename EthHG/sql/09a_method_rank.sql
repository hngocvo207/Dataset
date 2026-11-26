-- Bước 9a (v0.5): xếp hạng methodId của cạnh e_tx (không tính giao dịch tạo contract) theo số lượt gọi.
-- Kết quả qc/09a_method_rank_<ds>.json là đầu vào của scripts/09a_method_groups.py. Trả về top-K phủ
-- METHOD_COVERAGE lượt gọi, và ít nhất 500 methodId đầu (để soát).
WITH m AS (
  SELECT method_id, COUNT(*) AS n
  FROM `{P}.{DS}.e_tx`
  WHERE method_id IS NOT NULL AND NOT is_create
  GROUP BY 1
),
r AS (
  SELECT m.method_id, m.n,
         ROW_NUMBER() OVER (ORDER BY m.n DESC, m.method_id) AS rk,
         SUM(m.n) OVER (ORDER BY m.n DESC, m.method_id ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_n,
         SUM(m.n) OVER () AS tot
  FROM m
)
SELECT method_id, n, rk, ROUND(n / tot, 6) AS share, ROUND(cum_n / tot, 6) AS cum_share, tot AS total_calls
FROM r
WHERE (cum_n - n) / tot < {METHOD_COVERAGE} OR rk <= 500
ORDER BY rk;
