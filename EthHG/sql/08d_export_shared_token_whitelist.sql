EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{SH}/token_whitelist/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{SH}.token_whitelist`;
