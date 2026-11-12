EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/addr_activity/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT a.* FROM `{P}.{DS}.addr_activity` a JOIN `{P}.{DS}.node_set` n USING (address);
