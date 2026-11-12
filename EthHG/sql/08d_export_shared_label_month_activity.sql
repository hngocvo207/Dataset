EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{SH}/label_month_activity/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{SH}.label_month_activity`;
