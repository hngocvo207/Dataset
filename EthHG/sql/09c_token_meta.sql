-- Bước 9c (v0.5): thông tin theo token cho quy tắc 3–6 của gán loại node và cho value_eth của cạnh token.
--   n1155, n721, n20, nunidx: số event theo chuẩn trong cửa sổ (token_events)
--   junk_share: tỉ lệ cạnh token bị đánh dấu rác trên TOÀN cửa sổ (ev_window + junk_tx), cho quy tắc spam_token
--   decimals: từ bảng tokens công khai (chỉ nhận 0..36), dùng chia amount ở cạnh ERC-20
CREATE OR REPLACE TABLE `{P}.{DS}.token_meta` AS
WITH ev AS (
  SELECT token_address,
         COUNTIF(std = 'erc1155') AS n1155, COUNTIF(std = 'erc721') AS n721,
         COUNTIF(std = 'erc20') AS n20, COUNTIF(std = 'transfer_unindexed') AS nunidx, COUNT(*) AS n_events
  FROM `{P}.{DS}.token_events`
  WHERE std != 'unparsed'
  GROUP BY 1
),
jk AS (
  SELECT e.token_address, COUNT(*) AS n_edges,
         COUNTIF(e.junk_hint IS NOT NULL OR j.tx_hash IS NOT NULL) AS n_junk
  FROM `{P}.{DS}.ev_window` e
  LEFT JOIN `{P}.{DS}.junk_tx` j ON e.tx_hash = j.tx_hash AND e.token_address = j.token_address
  WHERE e.src = 'token'
  GROUP BY 1
),
tdec AS (
  SELECT address, ARRAY_AGG(SAFE_CAST(decimals AS INT64) IGNORE NULLS LIMIT 1)[SAFE_OFFSET(0)] AS decimals,
         ANY_VALUE(symbol) AS symbol
  FROM `{SRC}.tokens`
  GROUP BY 1
)
SELECT ev.token_address, ev.n1155, ev.n721, ev.n20, ev.nunidx, ev.n_events,
       jk.n_edges, jk.n_junk, SAFE_DIVIDE(jk.n_junk, jk.n_edges) AS junk_share,
       IF(d.decimals BETWEEN 0 AND 36, d.decimals, NULL) AS decimals, d.symbol
FROM ev
LEFT JOIN jk USING (token_address)
LEFT JOIN tdec d ON d.address = ev.token_address;
