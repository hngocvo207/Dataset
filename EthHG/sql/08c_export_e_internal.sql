EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/e_internal/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.e_internal`;
