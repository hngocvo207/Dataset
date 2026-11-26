-- Bước 8b (v0.5, 27/11/2026, D1): tuổi tài khoản từ 04d first_active (định nghĩa thống nhất tới T1), cạnh sạch trong
-- cửa sổ bù cho địa chỉ không có sự kiện nào của 04d. Mọi node trong node_set đều có trong addr_activity.
-- first_seen_global <= first_seen_window theo định nghĩa (QC #19).
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen` AS
SELECT n.address,
       LEAST(COALESCE(fa.first_active, TIMESTAMP '9999-12-31'), a.first_seen_window) AS first_seen_global,
       fa.first_active, fa.fa_tx_out, fa.fa_tx_in, fa.fa_trace_in, fa.fa_create, fa.fa_token_wl,
       a.first_seen_window
FROM `{P}.{DS}.node_set` n
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.first_active` fa USING (address);
