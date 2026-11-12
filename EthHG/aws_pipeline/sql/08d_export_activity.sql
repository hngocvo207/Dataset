COPY (
  SELECT a.* FROM addr_activity a SEMI JOIN node_set n USING (address)
) TO '{WORK}/work/addr_activity.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
