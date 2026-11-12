EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{SH}/fake_tokens/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{SH}.fake_tokens`;
