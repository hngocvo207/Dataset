EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/contract_info/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.contract_info`;
