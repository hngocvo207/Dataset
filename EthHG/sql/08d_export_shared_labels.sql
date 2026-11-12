EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{SH}/labels/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{SH}.labels`;
