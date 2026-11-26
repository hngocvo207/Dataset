-- Bước 9g (v0.5): edges_clean = cạnh có is_clean (đầu vào mặc định của mô hình và phép đo heterophily).
EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/graph/{DS}/edges_clean/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * EXCEPT (is_clean) FROM `{P}.{DS}.edges_final` WHERE is_clean;
