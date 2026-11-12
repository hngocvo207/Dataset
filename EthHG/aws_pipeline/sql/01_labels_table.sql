CREATE OR REPLACE TABLE labels_phish AS
SELECT address, sources
FROM read_csv('{WORK}/labels/labels_phish.csv', header = true,
              columns = {'address': 'VARCHAR', 'sources': 'VARCHAR'});
