-- 03c_resync_tokens.sql (12/11/2026, 7f vòng 2): đồng bộ cạnh token trong ev_window khi fake_tokens đổi theo BẤT KỲ chiều
-- nào (thêm, bớt, đổi lý do), thay cho chạy lại toàn bộ 03c (1,2 TB). Cạnh của token có trạng thái đổi bị xoá rồi nạp lại
-- từ token_events với đúng biểu thức junk_hint của 03c, nên kết quả giống hệt 03c chạy lại.
-- Trước khi chạy: sao bản fake_tokens cũ thành {SH}.fake_tokens_prev. Sau khi chạy: 03c_patch_check.sql phải ra 0 dòng,
-- và tổng số cạnh token của ev_window không đổi.
CREATE TEMP TABLE changed AS
SELECT COALESCE(o.address, n.address) AS address
FROM `{P}.{SH}.fake_tokens_prev` o
FULL JOIN `{P}.{SH}.fake_tokens` n ON o.address = n.address
WHERE o.address IS NULL OR n.address IS NULL OR o.fake_reason != n.fake_reason;

DELETE FROM `{P}.{DS}.ev_window`
WHERE src = 'token' AND token_address IN (SELECT address FROM changed);

INSERT INTO `{P}.{DS}.ev_window` (a, b, ts, src, tx_hash, token_address, junk_hint)
SELECT e.src, e.dst, e.ts, 'token', e.tx_hash, e.token_address,
       CASE
         WHEN f.fake_reason = 'impersonation' THEN 'impersonation_token'
         WHEN f.address IS NOT NULL THEN 'fake_token'
         WHEN e.std = 'erc20' AND REGEXP_CONTAINS(e.amount_hex, r'^0x0*$') THEN 'zero_token'
       END
FROM `{P}.{DS}.token_events` e
JOIN changed c ON e.token_address = c.address
LEFT JOIN `{P}.{SH}.fake_tokens` f ON e.token_address = f.address
WHERE e.std != 'unparsed';
