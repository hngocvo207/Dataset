-- 04c_refresh_token.sql (12/11/2026): cập nhật first_seen_pre khi CHỈ fake_tokens đổi. Tính lại nhánh token cho mọi địa chỉ
-- của ev_window, giữ fs_tx và fs_trace của lần chạy 04c_first_seen_pre.sql gần nhất. Kết quả giống chạy lại 04c đầy đủ
-- (khi ev_window không đổi tập địa chỉ). Chỉ quét token_transfers trước T0.
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen_pre` AS
WITH act AS (
  SELECT DISTINCT address FROM (
    SELECT a AS address FROM `{P}.{DS}.ev_window` UNION ALL SELECT b FROM `{P}.{DS}.ev_window`)
  WHERE address IS NOT NULL
),
tok AS (
  SELECT tt.to_address AS address, MIN(tt.block_timestamp) AS fs_token
  FROM `{SRC}.token_transfers` tt
  JOIN act ON act.address = tt.to_address
  LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
  WHERE tt.block_timestamp < TIMESTAMP('{T0}') AND tt.value != '0' AND f.address IS NULL
  GROUP BY 1
),
old AS (SELECT address, fs_tx, fs_trace FROM `{P}.{DS}.first_seen_pre`)
SELECT COALESCE(o.address, t.address) AS address,
       LEAST(COALESCE(o.fs_tx, TIMESTAMP('9999-01-01')), COALESCE(o.fs_trace, TIMESTAMP('9999-01-01')),
             COALESCE(t.fs_token, TIMESTAMP('9999-01-01'))) AS first_seen_pre,
       o.fs_tx, o.fs_trace, t.fs_token
FROM old o
FULL JOIN tok t ON o.address = t.address
WHERE o.fs_tx IS NOT NULL OR o.fs_trace IS NOT NULL OR t.fs_token IS NOT NULL;
