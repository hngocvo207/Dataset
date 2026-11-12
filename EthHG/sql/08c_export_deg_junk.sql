EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/deg_junk/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.deg_junk`;
