-- 09q_manual_sample.sql (v0.5, QC #8): 20 seed (10 dương, 10 không nhãn, chọn tất định theo hash) kèm số cạnh theo
-- etype trong đồ thị, để đối chiếu tay với Etherscan web. Đạt khi thiếu <= 20% ở mỗi loại cạnh. Lưu ý: đồ thị chỉ giữ
-- cạnh có cả hai đầu trong node_set, nên con số so sánh là số cạnh tới các đối tác nằm trong node_set.
WITH pick AS (
  SELECT address, label FROM `{P}.{DS}.seeds`
  WHERE TRUE  -- BigQuery: QUALIFY cần WHERE/GROUP BY/HAVING
  QUALIFY ROW_NUMBER() OVER (PARTITION BY label IS NULL ORDER BY FARM_FINGERPRINT(CONCAT(address, '{SALT}', 'qc8'))) <= 10
),
e AS (
  SELECT src AS address, etype, is_clean FROM `{P}.{DS}.edges_final`
  WHERE src IN (SELECT address FROM pick)
  UNION ALL
  SELECT dst, etype, is_clean FROM `{P}.{DS}.edges_final`
  WHERE dst IN (SELECT address FROM pick)
)
SELECT p.address, p.label, e.etype, COUNT(*) AS edges, COUNTIF(e.is_clean) AS clean_edges,
       CONCAT('https://etherscan.io/address/', p.address) AS etherscan
FROM pick p LEFT JOIN e USING (address)
GROUP BY p.address, p.label, e.etype
ORDER BY p.label IS NULL, p.address, e.etype;
