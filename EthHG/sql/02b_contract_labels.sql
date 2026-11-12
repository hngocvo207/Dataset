-- Địa chỉ có nhãn là contract, kèm thời điểm tạo. Bước 5 sẽ loại các địa chỉ này khỏi seed.
CREATE OR REPLACE TABLE `{P}.{SH}.label_contracts` AS
SELECT c.address, MIN(c.block_timestamp) AS created_at
FROM `{SRC}.contracts` c JOIN `{P}.{SH}.labels` l USING (address)
GROUP BY c.address;
