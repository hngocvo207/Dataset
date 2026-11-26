-- 03c_patch_fake_reason.sql (12/11/2026): cập nhật junk_hint của cạnh token trong ev_window sau khi fake_tokens đổi,
-- thay cho chạy lại toàn bộ 03c (1,2 TB). Kết quả giống hệt 03c bản mới, với điều kiện fake_tokens mới chứa mọi
-- token của bản cũ (kiểm tra bằng 03c_patch_check.sql: phải ra 0 dòng fake_token/impersonation_token mồ côi).
-- Thứ tự ưu tiên giống 03c: fake_token / impersonation_token đứng trước zero_token.
UPDATE `{P}.{DS}.ev_window` e
SET junk_hint = IF(f.fake_reason = 'impersonation', 'impersonation_token', 'fake_token')
FROM `{P}.{SH}.fake_tokens` f
WHERE e.src = 'token'
  AND e.token_address = f.address
  AND e.junk_hint IS DISTINCT FROM IF(f.fake_reason = 'impersonation', 'impersonation_token', 'fake_token');
