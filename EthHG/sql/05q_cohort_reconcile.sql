-- Đối soát 02e (label_breakdown_addr) với 05a (addr_activity + first_seen_pre) cho phisher, theo từng địa chỉ.
-- Mentor 12/11: 02e cho 2.620 EOA (115 cũ), 05a cho 2.530 seed + 123 EOA cũ = 2.653. Bảng này chỉ ra địa chỉ
-- có ở bên này mà không có ở bên kia, và lý do. Không quét bảng công khai; chỉ đọc bảng đã có.
--   02e: "hoạt động" = có giao dịch thường (from hoặc to, kể cả value 0) trong cửa sổ; contract theo label_contracts;
--        "cũ" = có giao dịch thường trước COHORT_START (from bất kỳ, hoặc to có value > 0).
--   05a: "hoạt động" = có trong addr_activity (≥ 1 cạnh sạch tx/internal/token); contract theo contract_addrs;
--        loại exclude_empty; "cũ" = COALESCE(first_seen_pre, first_seen_window) < COHORT_START, với first_seen_pre
--        gồm cả nhận token, internal và giao dịch gọi tới với receipt_gas_used > 21000.
WITH ph AS (
  SELECT address, sources FROM `{P}.{SH}.labels` WHERE label_type = 'phish'
),
e02 AS (
  SELECT address, cohort AS cohort_02e, has_value_tx, is_contract AS contract_02e, first_tx_pre
  FROM `{P}.{DS}.label_breakdown_addr`
),
a05 AS (
  SELECT ph.address, a.deg, a.first_seen_window, fs.first_seen_pre,
         c.address IS NOT NULL AS contract_05a, x.address IS NOT NULL AS excluded_05a,
         IF(COALESCE(fs.first_seen_pre, a.first_seen_window) >= TIMESTAMP('{COHORT_START}'), 'fresh', 'legacy') AS cohort_05a
  FROM ph
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  LEFT JOIN `{P}.{DS}.first_seen_pre` fs USING (address)
  LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
  LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
),
j AS (
  SELECT ph.address, ph.sources,
         e02.address IS NOT NULL AS in_02e_active, e02.contract_02e, e02.cohort_02e, e02.has_value_tx, e02.first_tx_pre,
         a05.address IS NOT NULL AS in_addr_activity, a05.contract_05a, a05.excluded_05a, a05.cohort_05a,
         a05.deg, a05.first_seen_window, a05.first_seen_pre,
         (e02.address IS NOT NULL AND NOT e02.contract_02e) AS eoa_02e,
         (a05.address IS NOT NULL AND NOT a05.contract_05a AND NOT a05.excluded_05a) AS eoa_05a
  FROM ph LEFT JOIN e02 USING (address) LEFT JOIN a05 USING (address)
)
SELECT *,
  CASE
    WHEN eoa_05a AND NOT eoa_02e AND NOT in_02e_active THEN 'R1_chi_05a: không có giao dịch thường trong 2023, chỉ có cạnh internal/token sạch'
    WHEN eoa_05a AND NOT eoa_02e AND contract_02e THEN 'R2_chi_05a: 02e coi là contract (label_contracts), contract_addrs thì không'
    WHEN eoa_02e AND NOT eoa_05a AND NOT in_addr_activity THEN 'R3_chi_02e: có giao dịch thường 2023 nhưng mọi cạnh đều là rác (không vào addr_activity)'
    WHEN eoa_02e AND NOT eoa_05a AND contract_05a THEN 'R4_chi_02e: contract theo contract_addrs, 02e coi là EOA'
    WHEN eoa_02e AND NOT eoa_05a AND excluded_05a THEN 'R5_chi_02e: nằm trong exclude_empty'
    WHEN eoa_02e AND eoa_05a AND cohort_02e = 'fresh' AND cohort_05a = 'legacy' THEN 'R6_ca_hai: 02e mới, 05a cũ (hoạt động trước 2022 không phải giao dịch thường)'
    WHEN eoa_02e AND eoa_05a AND cohort_02e = 'legacy' AND cohort_05a = 'fresh' THEN 'R7_ca_hai: 02e cũ, 05a mới'
    WHEN eoa_02e AND eoa_05a THEN 'khop'
    ELSE 'ngoai_ca_hai'
  END AS reconcile
FROM j
WHERE eoa_02e OR eoa_05a
ORDER BY reconcile, address;
