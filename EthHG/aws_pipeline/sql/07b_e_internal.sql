COPY (
  SELECT e.*
  FROM read_parquet('{WORK}/raw/internal/*.parquet') e
  WHERE e.src IN (SELECT address FROM node_set)
    AND e.dst IN (SELECT address FROM node_set)
) TO '{WORK}/work/e_internal.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
