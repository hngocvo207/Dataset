EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/first_seen/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.first_seen`;
