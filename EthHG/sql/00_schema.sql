SELECT table_name, column_name, data_type
FROM `{SRC}.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name IN ('transactions','traces','logs','contracts','token_transfers','tokens','blocks')
ORDER BY table_name, ordinal_position;
