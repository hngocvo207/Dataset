-- Bước 2e, phần gộp: đúng các cột của SOP (source_group, cohort, active_in_window, with_value_tx),
-- thêm hai cột chỉ tính EOA (contract drainer không làm seed). Đọc label_breakdown_addr, gần như không tốn phí.
-- Lưu kết quả thành qc/label_breakdown.csv.
SELECT source_group, cohort,
       COUNT(*) AS active_in_window,
       COUNTIF(has_value_tx) AS with_value_tx,
       COUNTIF(NOT is_contract) AS eoa_active_in_window,
       COUNTIF(NOT is_contract AND has_value_tx) AS eoa_with_value_tx
FROM `{P}.{DS}.label_breakdown_addr`
GROUP BY source_group, cohort
ORDER BY source_group, cohort;
