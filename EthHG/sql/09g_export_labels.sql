-- Bước 9g (v0.5): xuất graph/v1/<cửa sổ>/labels (Parquet) lên GCS; tải về bằng gcloud storage cp (RUNBOOK_v0.5.md).
EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/graph/{DS}/labels/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.labels_final`;
