-- Bước 8b (sửa 11/11): không quét lịch sử nữa; phần trước T0 lấy từ 04c (first_seen_pre).
-- Mọi node trong node_set đều có trong addr_activity, nên đều có giá trị, kể cả node chỉ nhận ERC-1155.
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen` AS
SELECT n.address,
       COALESCE(p.first_seen_pre, a.first_seen_window) AS first_seen_global
FROM `{P}.{DS}.node_set` n
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.first_seen_pre` p USING (address);
