-- Bước 9g (v0.5): edges_junk = cạnh có is_clean = FALSE, kèm junk_reason. edges (mọi cạnh) = edges_clean ∪ edges_junk;
-- không xuất bản đầy đủ thứ hai để giảm dung lượng tải về (edges_clean chiếm khoảng 98% số cạnh). 09h_verify_parquet.py
-- kiểm tổng hai phần bằng n_edges của 09q_qc.
EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/graph/{DS}/edges_junk/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * EXCEPT (is_clean) FROM `{P}.{DS}.edges_final` WHERE NOT is_clean;
