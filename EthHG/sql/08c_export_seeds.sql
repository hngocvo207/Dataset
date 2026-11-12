EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/seeds/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.seeds`;
