-- Kiểm tra sau 03c_patch_fake_reason: cạnh mang lý do token giả/mạo danh nhưng token không còn trong fake_tokens.
-- Phải ra 0; nếu khác 0 thì phải chạy lại toàn bộ 03c.
SELECT e.junk_hint, COUNT(*) AS orphan_edges
FROM `{P}.{DS}.ev_window` e
LEFT JOIN `{P}.{SH}.fake_tokens` f ON e.token_address = f.address
WHERE e.src = 'token' AND e.junk_hint IN ('fake_token', 'impersonation_token') AND f.address IS NULL
GROUP BY 1;
