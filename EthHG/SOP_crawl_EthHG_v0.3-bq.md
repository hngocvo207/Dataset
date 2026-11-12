# SOP — Thu thập dữ liệu và dựng đồ thị EthHG (BigQuery)

| Mục | Nội dung |
|---|---|
| Mã SOP | ETHHG-DATA-01 |
| Phiên bản | v0.3-bq (dựa trên v0.2; chạy trên BigQuery, gói dùng thử) |
| Ngày | 03/11/2026 |
| Dự án | H²-EthFormer — đóng góp C1 (dữ liệu và giao thức) |
| Đầu ra | `graph/v1/main/`, `graph/v1/oot2024/` (mỗi thư mục gồm `nodes.parquet`, `edges.parquet`, `edges_clean.parquet`, `labels.parquet`), `manifest.json`, `qc_report.md` |

### Thay đổi so với v0.2

| # | Thay đổi | Mục |
|---|---|---|
| 1 | Hai cửa sổ: **cửa sổ chính** chọn trong khoảng 2021–2023 theo mật độ nhãn; **cửa sổ OOT 2024** chỉ dùng để kiểm tra ngoài thời gian | 3, Bước 2, Bước 10 |
| 2 | Thêm nguồn nhãn mới: ScamSniffer và bộ address poisoning của Tsuchiya et al.; nhãn có thêm cột `label_type` | Bước 1 |
| 3 | Thêm bước đánh dấu cạnh rác (zero-value, dust, token giả, airdrop spam, address poisoning); việc mở rộng đồ thị chỉ đi qua cạnh sạch | Bước 3, Bước 7d–7f |
| 4 | Sửa lỗi bỏ sót event Transfer không có tham số indexed (CryptoKitties và các token tương tự) | Bước 7c |
| 5 | Tách dataset: `ethhg_shared` (nhãn, danh mục token) và một dataset cho mỗi cửa sổ; `run_sql.py` nhận `--config` | 3, 4, Phụ lục A |
| 6 | Thêm nhóm methodId `approve_permit`; các bảng ánh xạ được đóng băng từ cửa sổ chính trước khi chạy OOT | Bước 9, Bước 10 |
| 7 | Lưu ý gói dùng thử: phải xuất toàn bộ dữ liệu về máy trước khi gói hết hạn | Bước 0 |

---

## 1. Mục đích và phạm vi

SOP này mô tả từng bước thu thập giao dịch Ethereum và dựng đồ thị dị loại, có hướng, đa cạnh, có thuộc tính và thời gian (EthHG) cho **hai cửa sổ**:

| Cửa sổ | Khoảng thời gian | Vai trò |
|---|---|---|
| `main` | 12 tháng, chọn trong 01/2021–12/2023 theo mật độ nhãn (Bước 2) | Train / val / test trong cùng thời kỳ |
| `oot2024` | 01/01/2024 – 01/01/2025 | **Chỉ dùng để test**: đo độ suy giảm của mô hình khi hành vi phishing thay đổi (drainer, address poisoning) |

Cửa sổ chính bắt đầu từ năm 2021 vì trước đó hệ sinh thái chưa đủ dị loại: DeFi, NFT, mixer và bridge còn thưa. Năm 2018 không được dùng làm cửa sổ chính. Việc so sánh với các công trình trước vẫn có MulDiGraph và B4E đảm nhận.

**Trong phạm vi:**
- Gom và chuẩn hoá nhãn.
- Chọn seed và mở rộng đồ thị.
- Trích cạnh, đánh dấu cạnh rác, gán loại node và loại cạnh.
- Kiểm tra chất lượng, đóng gói dữ liệu.

**Ngoài phạm vi** (bàn giao, xem Mục 10):
- Tính 26 đặc trưng node theo t*.
- Chia train/val/test.
- Đo heterophily.

**Nguyên tắc nguồn dữ liệu:**
- Giao dịch lấy từ BigQuery `bigquery-public-data.crypto_ethereum` (schema ethereum-etl).
- **Không** dùng Etherscan API để thu giao dịch. Etherscan chỉ dùng **giao diện web** để kiểm tra tay khi QC.
- Mọi truy vấn chỉ đọc dữ liệu trong cửa sổ `[T0, T1)`, trừ ba truy vấn được ghi rõ: 02a, 03a và 08b.
- Mọi quy tắc đánh dấu cạnh rác **không dùng nhãn**, nên không gây rò rỉ nhãn.

---

## 2. Vai trò

| Vai trò | Trách nhiệm |
|---|---|
| Người chạy (data owner) | Thực hiện các bước, ghi manifest, viết `qc_report.md` |
| Người duyệt (mentor) | Duyệt các cổng: cửa sổ chính (Bước 2), quy mô node (Bước 6, cho cả hai cửa sổ), ngưỡng cạnh rác (Bước 7f), báo cáo QC (Mục 7) |

---

## 3. Tham số

Mỗi cửa sổ có một file cấu hình: `config_main.yaml` và `config_oot2024.yaml`. **Tất cả tham số phải giống nhau giữa hai file, trừ các tham số được ghi rõ là riêng.** Có như vậy thì khác biệt giữa hai cửa sổ mới đến từ thời gian, không đến từ pipeline.

| Tham số | Mặc định | Riêng theo cửa sổ? | Ý nghĩa |
|---|---|---|---|
| `project` | — | | ID project Google Cloud |
| `dataset` | `ethhg_main` / `ethhg_oot2024` | ✔ | Dataset chứa bảng của cửa sổ |
| `shared` | `ethhg_shared` | | Dataset chứa nhãn, danh mục token, bảng token giả |
| `version` | `v1` | | Phiên bản dữ liệu |
| `SRC` | `bigquery-public-data.crypto_ethereum` | | Nguồn dữ liệu |
| `T0`, `T1` | `main`: chọn ở Bước 2; `oot2024`: `2024-01-01` / `2025-01-01` | ✔ | Cửa sổ, `T0` tính vào, `T1` không tính vào |
| `EXCLUDE_TABLE` | `main`: bảng rỗng; `oot2024`: bảng seed của `main` | ✔ | Địa chỉ không được làm seed |
| `SEED_NEG_RATIO` | 100 | | Số seed không nhãn trên mỗi seed phishing |
| `MIN_DEG` | 1 | | Bậc tối thiểu (tính trên cạnh sạch) để một EOA được làm seed không nhãn |
| `K_HOP` | 2, có rút mẫu hop 2 | | Số bước mở rộng |
| `HUB_DEG` | 5000 | | Node có bậc lớn hơn ngưỡng này vẫn vào đồ thị nhưng không được mở rộng tiếp |
| `HOP2_PERMILLE` | 100 | Được chỉnh riêng nếu vượt `NODE_MAX`, phải ghi lại | Phần nghìn số node hop 1 được mở rộng sang hop 2 |
| `NODE_MAX` | 3 000 000 | | Trần số node |
| `INTERNAL_ZERO_VALUE` | `FALSE` | | Có giữ internal call có value = 0 không |
| `METHOD_COVERAGE` | 0.90 | | Nhóm methodId phải phủ ít nhất tỉ lệ này (tính trên cửa sổ chính) |
| `DUST_ETH` | 0.00001 | | Chuyển ETH thuần nhỏ hơn mức này được coi là dust |
| `AIRDROP_FANOUT` | 50 | | Một giao dịch chuyển một token ngoài danh mục cho ít nhất từng này người nhận khác nhau được coi là airdrop spam |
| `POISON_LOOKBACK_H` | 24 | | Khoảng thời gian (giờ) nhìn ngược để dò address poisoning |
| `SPAM_TOKEN_SHARE` | 0.9 | | Token có tỉ lệ cạnh rác vượt ngưỡng này được gán loại `spam_token` |
| `SALT` | `ethhg-v1` | | Chuỗi muối cho lấy mẫu tất định; giống nhau ở cả hai cửa sổ |
| `bucket` | — | | Bucket GCS dùng để xuất Parquet |

Ví dụ `config_main.yaml`:

```yaml
project: my-gcp-project
bucket: my-ethhg-bucket
dataset: ethhg_main
shared: ethhg_shared
version: v1
params:
  SRC: bigquery-public-data.crypto_ethereum
  T0: "2021-01-01 00:00:00"      # chốt ở Bước 2
  T1: "2022-01-01 00:00:00"
  EXCLUDE_TABLE: my-gcp-project.ethhg_shared.exclude_empty
  SEED_NEG_RATIO: 100
  N_NEG: 0                       # điền ở Bước 5
  MIN_DEG: 1
  K_HOP: 2
  HUB_DEG: 5000
  HOP2_PERMILLE: 100
  NODE_MAX: 3000000
  INTERNAL_ZERO_VALUE: "FALSE"
  DUST_ETH: 0.00001
  AIRDROP_FANOUT: 50
  POISON_LOOKBACK_H: 24
  SALT: ethhg-v1
```

`config_oot2024.yaml` giống hệt, chỉ khác các dòng sau:

```yaml
dataset: ethhg_oot2024
params:
  T0: "2024-01-01 00:00:00"
  T1: "2025-01-01 00:00:00"
  EXCLUDE_TABLE: my-gcp-project.ethhg_main.seeds
```

Trong SQL, `{P}` là project, `{DS}` là dataset của cửa sổ, `{SH}` là dataset dùng chung.

---

## 4. Cấu trúc thư mục

```
ethhg/
├── config_main.yaml
├── config_oot2024.yaml
├── run_sql.py                  # chạy SQL có dry-run (Phụ lục A)
├── sql/                        # mỗi file = 1 câu lệnh, đánh số theo bước
├── labels/
│   ├── raw/{muldi,b4e,spn,scamsniffer,poisoning}/   # file gốc, không sửa
│   └── labels.csv              # đã chuẩn hoá, có label_type
├── raw/{main,oot2024}/         # Parquet tải về từ GCS
├── maps/                       # đóng băng sau khi xong cửa sổ main
│   ├── method_groups.csv
│   ├── entity_labels.csv
│   ├── contract_clusters.csv
│   └── token_whitelist.csv
├── graph/v1/{main,oot2024}/    # đầu ra cuối
├── runs_<dataset>.jsonl        # log mọi lần chạy SQL
├── manifest.json
└── qc_report.md
```

---

## 5. Quy trình

### Bước 0 — Chuẩn bị môi trường

1. Dùng project Google Cloud đang ở gói dùng thử.
   - Đặt **budget alert** thấp hơn số tín dụng còn lại.
   - Ghi **ngày hết hạn gói dùng thử** vào manifest.
   - Kiểm tra trong điều khoản gói dùng thử rằng tín dụng trả được cả phí truy vấn BigQuery, phí lưu trữ và phí tải dữ liệu từ GCS về máy.
2. Tạo ba dataset ở location **US**: `ethhg_shared`, `ethhg_main`, `ethhg_oot2024`. Tạo bucket GCS cũng ở US.
3. Cấp quyền cho tài khoản chạy:
   - BigQuery Job User;
   - BigQuery Data Editor trên ba dataset;
   - Storage Object Admin trên bucket.
4. Cài môi trường:
   ```bash
   pip install google-cloud-bigquery pyyaml duckdb pyarrow polars eth-utils
   gcloud auth application-default login
   ```
5. **Mọi** câu SQL đều chạy qua `run_sql.py --config <file>` (Phụ lục A): dry-run, xác nhận, rồi mới chạy với `maximum_bytes_billed`.
6. **Lịch an toàn cho gói dùng thử:**
   - Hoàn thành Bước 8c (xuất Parquet) cho **cả hai cửa sổ** chậm nhất 2 tuần trước ngày hết hạn.
   - Sau khi tải về, giữ ít nhất hai bản sao cục bộ.
   - Các bước sau Bước 8 chạy hoàn toàn trên máy, không cần BigQuery.

**Kiểm tra schema** trước lần chạy đầu:

```sql
-- sql/00_schema.sql
SELECT table_name, column_name, data_type
FROM `{SRC}.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name IN ('transactions','traces','logs','contracts','token_transfers','tokens','blocks')
ORDER BY table_name, ordinal_position;
```

Các cột phải tồn tại:
- `transactions`: `receipt_status`, `receipt_contract_address`, `input`.
- `traces`: `trace_address`, `trace_type`, `call_type`, `status`, `trace_id`.
- `logs`: `topics`, `data`.
- `contracts`: `function_sighashes`, `is_erc20`, `is_erc721`.
- `token_transfers`: `token_address`, `value`.
- `tokens`: `address`, `symbol`.

Nếu thiếu `receipt_effective_gas_price`, dùng `gas_price` trong Bước 7a.

---

### Bước 1 — Thu và chuẩn hoá nhãn

**1a. Nguồn nhãn.** Tải file gốc vào `labels/raw/<nguồn>/`. Với mỗi nguồn, ghi URL, ngày tải, checksum và commit hash (nếu có) vào manifest.

| Nguồn | Trạng thái | `label_type` | Giai đoạn chủ yếu | Ghi chú |
|---|---|---|---|---|
| MulDiGraph | Đã có | `phish` | Cũ | Đọc từ thuộc tính node của đồ thị networkx |
| B4E | Đã có | `phish` | Cũ | Danh sách phishing của BERT4ETH |
| SPN | Chờ quyền truy cập | `phish` | — | Xử lý như v0.2 (xem 1d) |
| ScamSniffer `scam-database` | Mới | `phish` | 2022 trở về sau | Mảng `address` trong file `blacklist/all.json` của repo GitHub. Danh sách công khai chậm 7 ngày. Giấy phép **GPL-3.0** (xem 1e) |
| Address poisoning (Tsuchiya et al., USENIX Security 2025) | Mới | `poisoning` | 07/2022 – 06/2024 | Địa chỉ kẻ tấn công, chỉ lấy phần Ethereum. Lấy từ artifact của bài báo; xác nhận link và giấy phép khi tải |

**Lưu ý:**
- ScamSniffer gộp cả EOA nhận tiền lừa đảo lẫn contract drainer. Ở Bước 1 chưa phân biệt; Bước 5 sẽ tách theo dữ kiện on-chain. Contract bị loại khỏi tập seed và được ghi lại thành `drainer_contract`.
- Bộ poisoning chỉ phủ **nửa đầu 2024**. Trong `qc_report.md` phải ghi số nhãn poisoning của cửa sổ OOT theo từng nửa năm.

**1b. Thời điểm lên danh sách của ScamSniffer (khuyến nghị).** Danh sách không có ngày gắn cờ. Có thể suy ra ngày đầu tiên một địa chỉ xuất hiện trong danh sách bằng cách duyệt lịch sử git của `blacklist/all.json`:

```bash
git clone https://github.com/scamsniffer/scam-database labels/raw/scamsniffer/repo
cd labels/raw/scamsniffer/repo
git log --reverse --format='%H %cI' -- blacklist/all.json > ../commits.txt
# Với mỗi commit: git show <hash>:blacklist/all.json → lấy mảng address
# → ghi first_listed = ngày của commit đầu tiên có chứa địa chỉ đó
```

Cột `first_listed` dùng để báo cáo độ trễ gắn nhãn. **Không** dùng cột này làm đặc trưng.

**1c. Chuẩn hoá và hợp nhãn.**
1. Đưa địa chỉ về chữ thường, bỏ khoảng trắng, kiểm tra bằng regex `^0x[0-9a-f]{40}$`, rồi khử trùng.
2. Mỗi địa chỉ chỉ có **một dòng**. Nếu một địa chỉ có nhiều loại nhãn, `label_type` lấy theo ưu tiên `phish` > `poisoning`. Cột `sources` ghi đủ tất cả nguồn, ví dụ `muldi|scamsniffer|poisoning`.
3. Xuất `labels/labels.csv` gồm các cột `address, label_type, sources, first_listed`, rồi tải lên BigQuery:
   ```bash
   bq load --source_format=CSV --skip_leading_rows=1 \
     ethhg_shared.labels labels/labels.csv \
     address:STRING,label_type:STRING,sources:STRING,first_listed:DATE
   ```
4. Ghi vào QC:
   - số nhãn của từng nguồn;
   - số nhãn sau khi hợp, theo từng `label_type`;
   - ma trận chồng lấn giữa các nguồn;
   - số dòng sai định dạng đã loại.

**1d. SPN** (giữ nguyên quy tắc của v0.2):
- Chạy với các nguồn đang có và gắn nhãn phiên bản `v1-nospn`.
- Khi có SPN: hợp thêm vào `labels`, chạy lại `02a`. Nếu cửa sổ chính không đổi, chạy lại từ Bước 5, giữ nguyên `SALT`. Nếu cửa sổ chính đổi, chạy lại từ Bước 2 và mentor duyệt lại.

**1e. Giấy phép.**
- Danh sách ScamSniffer theo GPL-3.0. Bản phát hành EthHG **không** kèm nguyên danh sách địa chỉ của ScamSniffer. Thay vào đó, công bố script tải về kèm commit hash đã dùng.
- Nhãn trong `labels.parquet` được gắn cờ nguồn để người dùng tự tái tạo.
- Kiểm tra tương tự với bộ poisoning trước khi công bố.

**1f. Bảng loại trừ rỗng** (dùng cho cửa sổ chính):

```sql
-- sql/01_exclude_empty.sql
CREATE OR REPLACE TABLE `{P}.{SH}.exclude_empty` (address STRING);
```

> Nhãn chỉ cho biết địa chỉ từng bị gắn cờ. Nhãn cũ (MulDiGraph, B4E) không có ngày gắn cờ; nhãn ScamSniffer chỉ có ngày lên danh sách nếu chạy 1b. Ghi hạn chế này trong `qc_report.md`.

---

### Bước 2 — Chọn cửa sổ chính theo mật độ nhãn (cổng duyệt)

Chỉ áp dụng cho `main`. Cửa sổ `oot2024` cố định, không chọn.

```sql
-- sql/02a_label_density.sql  (quét 2021–2024, chỉ các cột from/to/timestamp)
WITH act AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('2021-01-01') AND block_timestamp < TIMESTAMP('2025-01-01')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('2021-01-01') AND block_timestamp < TIMESTAMP('2025-01-01')
)
SELECT DATE_TRUNC(DATE(act.ts), MONTH) AS month, l.label_type,
       COUNT(DISTINCT act.a) AS active_labeled
FROM act JOIN `{P}.{SH}.labels` l ON act.a = l.address
GROUP BY month, l.label_type ORDER BY month, l.label_type;
```

1. Chỉ xét `label_type = 'phish'`. Tính tổng trượt 12 tháng cho các cửa sổ bắt đầu từ 01/2021 và **kết thúc chậm nhất 01/2024**, để không chồng lên cửa sổ OOT.
2. Chọn cửa sổ có tổng lớn nhất. Nếu hai cửa sổ xấp xỉ nhau, ưu tiên cửa sổ muộn hơn.
3. Từ cùng kết quả, báo cáo số nhãn `phish` và `poisoning` của năm 2024, theo từng tháng.
4. Quy đổi cửa sổ ra khoảng block cho **cả hai cửa sổ**:
   ```sql
   -- sql/02b_block_range.sql
   SELECT MIN(number) AS block_start, MAX(number) AS block_end
   FROM `{SRC}.blocks`
   WHERE timestamp >= TIMESTAMP('{T0}') AND timestamp < TIMESTAMP('{T1}');
   ```
5. Ghi `T0`, `T1`, `block_start`, `block_end` vào file config và manifest. **Mentor duyệt** trước khi sang Bước 3.

---

### Bước 3 — Bảng cạnh rút gọn và đánh dấu sơ bộ cạnh rác

Từ năm 2022, address poisoning và airdrop spam tạo ra rất nhiều cạnh rác. Nếu để các cạnh này tham gia mở rộng đồ thị, hop 1 của một nạn nhân sẽ kéo vào hàng loạt địa chỉ spam, và hop 2 bùng nổ. Vì vậy cạnh rác được **đánh dấu ngay ở bảng rút gọn**, và các Bước 4–6 chỉ dùng cạnh sạch. Cạnh rác **không bị xoá**: chúng vẫn được trích ở Bước 7 kèm nhãn lý do.

**3a. Danh mục token và token giả** (chạy một lần, dùng chung cho cả hai cửa sổ).

`maps/token_whitelist.csv` gồm các cột `address, symbol, source`. Danh mục lấy từ các token list công khai, ví dụ token list mặc định của Uniswap hoặc danh sách của CoinGecko. Danh mục phải chứa **mọi** địa chỉ hợp lệ của các symbol phổ biến như USDT, USDC, DAI, WETH, kể cả các phiên bản cũ.

```bash
bq load --source_format=CSV --skip_leading_rows=1 \
  ethhg_shared.token_whitelist maps/token_whitelist.csv address:STRING,symbol:STRING,source:STRING
```

Token giả là token **trùng symbol** với một token trong danh mục nhưng **khác địa chỉ**:

```sql
-- sql/03a_fake_tokens.sql
CREATE OR REPLACE TABLE `{P}.{SH}.fake_tokens` AS
SELECT DISTINCT k.address, k.symbol
FROM `{SRC}.tokens` k
JOIN `{P}.{SH}.token_whitelist` w ON UPPER(TRIM(k.symbol)) = UPPER(w.symbol)
LEFT JOIN `{P}.{SH}.token_whitelist` w2 ON k.address = w2.address
WHERE w2.address IS NULL;
```

**3b. Bảng cạnh rút gọn trong cửa sổ** (có `tx_hash`, `token_address` và cột `junk_hint`):

```sql
-- sql/03b_ev_window.sql
CREATE OR REPLACE TABLE `{P}.{DS}.ev_window`
PARTITION BY DATE(ts) CLUSTER BY a, b AS
SELECT t.from_address AS a, COALESCE(t.to_address, t.receipt_contract_address) AS b,
       t.block_timestamp AS ts, 'tx' AS src, t.`hash` AS tx_hash,
       CAST(NULL AS STRING) AS token_address,
       CASE
         WHEN t.to_address IS NOT NULL AND (t.input IS NULL OR t.input = '0x')
              AND CAST(t.value AS FLOAT64) < {DUST_ETH} * 1e18
         THEN IF(t.value = 0, 'zero_eth', 'dust_eth')
       END AS junk_hint
FROM `{SRC}.transactions` t
WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}')
UNION ALL
SELECT from_address, to_address, block_timestamp, 'internal', transaction_hash,
       CAST(NULL AS STRING), CAST(NULL AS STRING)
FROM `{SRC}.traces`
WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
  AND trace_address IS NOT NULL                       -- bỏ trace gốc (trùng transactions)
  AND status = 1
  AND trace_type IN ('call', 'create', 'suicide')
  AND (call_type IS NULL OR call_type = 'call')       -- bỏ delegatecall/staticcall/callcode
  AND ({INTERNAL_ZERO_VALUE} OR value > 0 OR trace_type = 'create')
UNION ALL
SELECT tt.from_address, tt.to_address, tt.block_timestamp, 'token', tt.transaction_hash,
       tt.token_address,
       CASE
         WHEN f.address IS NOT NULL THEN 'fake_token'
         WHEN tt.value = '0' THEN 'zero_token'
       END
FROM `{SRC}.token_transfers` tt
LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
WHERE tt.block_timestamp >= TIMESTAMP('{T0}') AND tt.block_timestamp < TIMESTAMP('{T1}');
```

**3c. Giao dịch airdrop spam.** Đây là các giao dịch chuyển một token ngoài danh mục cho ít nhất `AIRDROP_FANOUT` người nhận khác nhau:

```sql
-- sql/03c_junk_tx.sql
CREATE OR REPLACE TABLE `{P}.{DS}.junk_tx` AS
SELECT DISTINCT tx_hash FROM (
  SELECT e.tx_hash, e.token_address
  FROM `{P}.{DS}.ev_window` e
  LEFT JOIN `{P}.{SH}.token_whitelist` w ON e.token_address = w.address
  WHERE e.src = 'token' AND w.address IS NULL
  GROUP BY e.tx_hash, e.token_address
  HAVING COUNT(DISTINCT e.b) >= {AIRDROP_FANOUT}
);
```

**3d. View cạnh sạch.** View này được dùng cho Bước 4–6:

```sql
-- sql/03d_ev_clean.sql
CREATE OR REPLACE VIEW `{P}.{DS}.ev_clean` AS
SELECT e.a, e.b, e.ts, e.src
FROM `{P}.{DS}.ev_window` e
LEFT JOIN `{P}.{DS}.junk_tx` j ON e.src = 'token' AND e.tx_hash = j.tx_hash
WHERE e.junk_hint IS NULL AND j.tx_hash IS NULL;
```

**Kiểm tra ngay sau Bước 3:**
- Chọn một ngày bất kỳ. Số trace có `trace_address IS NULL` phải xấp xỉ số giao dịch trong ngày đó; nếu lệch, dừng lại và sửa điều kiện lọc.
- Báo cáo tỉ lệ cạnh theo `src × junk_hint` và tỉ lệ cạnh token thuộc `junk_tx`.
- **Dấu hiệu bất thường:**
  - cửa sổ chính có trên 10% cạnh token bị đánh dấu → rà lại danh mục token;
  - cửa sổ OOT có tỉ lệ cạnh rác **thấp hơn** cửa sổ chính → rà lại quy tắc.

---

### Bước 4 — Hoạt động địa chỉ và danh sách contract

```sql
-- sql/04a_contract_addrs.sql  (contract đã tồn tại trước T1)
CREATE OR REPLACE TABLE `{P}.{DS}.contract_addrs` AS
SELECT DISTINCT address
FROM `{SRC}.contracts`
WHERE block_timestamp < TIMESTAMP('{T1}');
```

Bậc của địa chỉ được tính **trên cạnh sạch**. Nhờ vậy, một địa chỉ chỉ nhận spam không được tính là đang hoạt động:

```sql
-- sql/04b_addr_activity.sql
CREATE OR REPLACE TABLE `{P}.{DS}.addr_activity` AS
WITH e AS (
  SELECT a AS address, ts FROM `{P}.{DS}.ev_clean`
  UNION ALL
  SELECT b, ts FROM `{P}.{DS}.ev_clean`
)
SELECT address, COUNT(*) AS deg,
       MIN(ts) AS first_seen_window, MAX(ts) AS last_seen_window
FROM e
WHERE address IS NOT NULL
GROUP BY address;
```

Ghi vào QC:
- số địa chỉ hoạt động trong cửa sổ;
- số EOA hoạt động;
- số nhãn hoạt động, theo từng `label_type`;
- tỉ lệ tự nhiên = số `phish` hoạt động / số EOA hoạt động.

---

### Bước 5 — Chọn seed

**5a. Đếm nhãn theo loại và theo bản chất on-chain:**

```sql
-- sql/05a_count_pos.sql
SELECT l.label_type,
       COUNTIF(c.address IS NULL AND x.address IS NULL)  AS eoa_usable,
       COUNTIF(c.address IS NOT NULL)                    AS contract_dropped,
       COUNTIF(x.address IS NOT NULL)                    AS excluded
FROM `{P}.{SH}.labels` l
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
GROUP BY l.label_type;
```

Ý nghĩa các cột:
- `contract_dropped` của loại `phish`: các contract drainer, ghi vào QC dưới tên `drainer_contract`.
- `excluded`: chỉ khác 0 ở cửa sổ OOT; đó là các địa chỉ đã làm seed ở cửa sổ chính.

Đặt `N_NEG = SEED_NEG_RATIO × eoa_usable` của loại `phish`.

**5b. Tạo bảng seed:**

```sql
-- sql/05b_seeds.sql
CREATE OR REPLACE TABLE `{P}.{DS}.seeds` AS
WITH eoa AS (
  SELECT a.address, a.deg
  FROM `{P}.{DS}.addr_activity` a
  LEFT JOIN `{P}.{DS}.contract_addrs` c USING (address)
  LEFT JOIN `{EXCLUDE_TABLE}` x USING (address)
  WHERE c.address IS NULL AND x.address IS NULL
    AND a.address != '0x0000000000000000000000000000000000000000'
),
pos AS (
  SELECT e.address, 1 AS label FROM eoa e
  JOIN `{P}.{SH}.labels` l USING (address)
  WHERE l.label_type = 'phish'
),
neg AS (
  SELECT e.address, CAST(NULL AS INT64) AS label FROM eoa e
  LEFT JOIN `{P}.{SH}.labels` l USING (address)
  WHERE l.address IS NULL AND e.deg >= {MIN_DEG}
  ORDER BY FARM_FINGERPRINT(CONCAT(e.address, '{SALT}'))
  LIMIT {N_NEG}
)
SELECT * FROM pos UNION ALL SELECT * FROM neg;
```

**Quy ước:**
- `label = 1` là phishing; `label = NULL` là **không nhãn** (PU), không phải "bình thường".
- Địa chỉ có nhãn `poisoning` **không** là seed dương và cũng **không** được làm seed không nhãn. Chúng vẫn có thể vào đồ thị qua bước mở rộng, và được ghi trong `labels.parquet` để phân tích riêng. (Việc có đưa poisoning vào lớp dương hay không là quyết định của mentor; mặc định là không.)
- Seed không nhãn được lọc giống hệt seed dương: cùng là EOA, cùng hoạt động trên cạnh sạch, cùng qua bảng loại trừ.

---

### Bước 6 — Mở rộng k-hop (cổng duyệt quy mô)

Giống v0.2, nhưng chỉ đi qua cạnh sạch (`ev_clean`).

```sql
-- sql/06a_hop1.sql
CREATE OR REPLACE TABLE `{P}.{DS}.nodes_hop1` AS
WITH s AS (SELECT address FROM `{P}.{DS}.seeds`),
nb AS (
  SELECT e.b AS address FROM `{P}.{DS}.ev_clean` e JOIN s ON e.a = s.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.{DS}.ev_clean` e JOIN s ON e.b = s.address
)
SELECT address FROM s
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
```

```sql
-- sql/06b_hop2.sql
CREATE OR REPLACE TABLE `{P}.{DS}.node_set` AS
WITH frontier AS (
  SELECT h.address
  FROM `{P}.{DS}.nodes_hop1` h
  JOIN `{P}.{DS}.addr_activity` a USING (address)
  LEFT JOIN `{P}.{DS}.seeds` s USING (address)
  WHERE s.address IS NULL
    AND a.deg <= {HUB_DEG}
    AND MOD(ABS(FARM_FINGERPRINT(CONCAT(h.address, '{SALT}'))), 1000) < {HOP2_PERMILLE}
),
nb AS (
  SELECT e.b AS address FROM `{P}.{DS}.ev_clean` e JOIN frontier f ON e.a = f.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.{DS}.ev_clean` e JOIN frontier f ON e.b = f.address
)
SELECT address FROM `{P}.{DS}.nodes_hop1`
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
```

Nếu `K_HOP = 1`, tạo `node_set` bằng cách sao chép nguyên `nodes_hop1`.

**Cổng quy mô:** đếm số node trong `node_set`.
- Nếu vượt `NODE_MAX`: giảm `HOP2_PERMILLE` trước, rồi mới giảm `HUB_DEG`.
- Nếu ít hơn 1 triệu node: tăng `HOP2_PERMILLE`.
- Cửa sổ OOT nên dùng **cùng** tham số với cửa sổ chính. Nếu buộc phải chỉnh, ghi rõ vào manifest và báo cáo đó là một khác biệt về pipeline giữa hai cửa sổ.
- Mentor duyệt quy mô của từng cửa sổ.

---

### Bước 7 — Trích cạnh đầy đủ thuộc tính và đánh dấu cạnh rác

Mỗi bảng chỉ giữ những cạnh có **cả hai đầu mút** trong `node_set` và có thời gian trong cửa sổ. Ở bước này **mọi cạnh đều được trích, kể cả cạnh rác**. Cạnh rác được đánh dấu riêng ở 7d–7e.

**7a. Giao dịch ngoài.** `sub_id` là chuỗi rỗng (không để NULL), để các phép JOIN theo `(tx_hash, sub_id)` hoạt động đúng:

```sql
-- sql/07a_e_tx.sql
CREATE OR REPLACE TABLE `{P}.{DS}.e_tx` AS
SELECT t.`hash` AS tx_hash, '' AS sub_id,
       t.from_address AS src,
       COALESCE(t.to_address, t.receipt_contract_address) AS dst,
       t.block_timestamp AS ts, t.block_number,
       CAST(t.value AS STRING) AS value_raw,
       CAST(t.value AS FLOAT64) / 1e18 AS value_eth,
       t.gas, t.receipt_gas_used AS gas_used,
       COALESCE(t.receipt_effective_gas_price, t.gas_price) AS gas_price,
       (t.receipt_status = 0) AS is_error,
       (t.to_address IS NULL) AS is_create,
       IF(t.input IS NULL OR t.input = '0x', NULL, SUBSTR(t.input, 1, 10)) AS method_id
FROM `{SRC}.transactions` t
JOIN `{P}.{DS}.node_set` n1 ON t.from_address = n1.address
JOIN `{P}.{DS}.node_set` n2 ON COALESCE(t.to_address, t.receipt_contract_address) = n2.address
WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}');
```

**7b. Internal tx** (giống v0.2):

```sql
-- sql/07b_e_internal.sql
CREATE OR REPLACE TABLE `{P}.{DS}.e_internal` AS
SELECT tr.transaction_hash AS tx_hash, tr.trace_id AS sub_id,
       tr.from_address AS src, tr.to_address AS dst,
       tr.block_timestamp AS ts, tr.block_number,
       CAST(tr.value AS STRING) AS value_raw,
       CAST(tr.value AS FLOAT64) / 1e18 AS value_eth,
       tr.gas, tr.gas_used, tr.trace_type, tr.call_type,
       IF(tr.trace_type = 'call' AND LENGTH(tr.input) >= 10, SUBSTR(tr.input, 1, 10), NULL) AS method_id
FROM `{SRC}.traces` tr
JOIN `{P}.{DS}.node_set` n1 ON tr.from_address = n1.address
JOIN `{P}.{DS}.node_set` n2 ON tr.to_address = n2.address
WHERE tr.block_timestamp >= TIMESTAMP('{T0}') AND tr.block_timestamp < TIMESTAMP('{T1}')
  AND tr.trace_address IS NOT NULL AND tr.status = 1
  AND tr.trace_type IN ('call', 'create', 'suicide')
  AND (tr.call_type IS NULL OR tr.call_type = 'call')
  AND ({INTERNAL_ZERO_VALUE} OR tr.value > 0 OR tr.trace_type = 'create');
```

**7c. Chuyển token.** So với v0.2, bước này thêm nhánh `transfer_unindexed` cho event Transfer không có tham số indexed. Với các event này, `from`, `to` và số lượng đều nằm trong `data` (ví dụ CryptoKitties). Bản v0.2 bỏ sót chúng.

```sql
-- sql/07c_e_token.sql
CREATE OR REPLACE TABLE `{P}.{DS}.e_token` AS
WITH lg AS (
  SELECT transaction_hash, log_index, address AS token_address, topics, data,
         block_timestamp, block_number,
         CASE
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 3 THEN 'erc20'
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc721'
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 1 AND LENGTH(data) = 194 THEN 'transfer_unindexed'
           WHEN topics[SAFE_OFFSET(0)] IN (
                '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',  -- TransferSingle
                '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')  -- TransferBatch
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc1155'
           ELSE 'unparsed'
         END AS std
  FROM `{SRC}.logs`
  WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
    AND topics[SAFE_OFFSET(0)] IN (
      '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
      '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',
      '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')
),
parsed AS (
  SELECT transaction_hash AS tx_hash, CAST(log_index AS STRING) AS sub_id,
         token_address, std, block_timestamp AS ts, block_number,
         CASE std
           WHEN 'erc1155'            THEN CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(2)], 27))
           WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 27, 40))
           ELSE                           CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(1)], 27))
         END AS src,
         CASE std
           WHEN 'erc1155'            THEN CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(3)], 27))
           WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 91, 40))
           ELSE                           CONCAT('0x', SUBSTR(topics[SAFE_OFFSET(2)], 27))
         END AS dst,
         CASE std
           WHEN 'erc721'             THEN topics[SAFE_OFFSET(3)]
           WHEN 'transfer_unindexed' THEN CONCAT('0x', SUBSTR(data, 131, 64))
           ELSE data
         END AS amount_hex                                -- giải mã hex ở Bước 9
  FROM lg
)
SELECT p.* FROM parsed p
JOIN `{P}.{DS}.node_set` n1 ON p.src = n1.address
JOIN `{P}.{DS}.node_set` n2 ON p.dst = n2.address
WHERE p.std != 'unparsed';
```

Các điểm cần làm trước và sau khi chạy:
- **Trước khi chạy**, kiểm chứng ba topic hash bằng keccak256:
  ```python
  from eth_utils import keccak
  for s in ["Transfer(address,address,uint256)",
            "TransferSingle(address,address,address,uint256,uint256)",
            "TransferBatch(address,address,address,uint256[],uint256[])"]:
      print(s, "0x" + keccak(text=s).hex())
  ```
- **Tỉ lệ `unparsed`:** đếm riêng trên toàn cửa sổ, bằng cách chạy lại `lg` mà không JOIN `node_set`. Tỉ lệ này phải dưới 1% số event Transfer (QC #16).
- **Event `transfer_unindexed`** được phân loại ERC-20 hay NFT ở Bước 9c, dựa theo loại của token contract.
- **Mint/burn:** một đầu là địa chỉ 0x0, không nằm trong `node_set`, nên tự bị loại khỏi danh sách cạnh.

**7d. Dò address poisoning.**

Quy tắc chỉ dùng dữ kiện on-chain, không dùng nhãn. Một cạnh giá trị thấp giữa `p` và `q` bị coi là poisoning nếu thoả hai điều kiện:
1. Một trong hai đầu, gọi là `look`, có **4 ký tự hex đầu và 4 ký tự hex cuối** trùng với một đối tác thật `w` của đầu còn lại (nạn nhân).
2. Nạn nhân đã giao dịch thật với `w` trong vòng `POISON_LOOKBACK_H` giờ trước đó.

Cạnh giá trị thấp gồm hai loại: chuyển ERC-20 có số lượng bằng 0, và chuyển ETH thuần dưới `DUST_ETH`. Xét cả hai chiều, vì chuyển token giả mạo có thể ghi `from` là nạn nhân.

```sql
-- sql/07d_e_poison.sql
CREATE OR REPLACE TABLE `{P}.{DS}.e_poison` AS
WITH cand AS (
  SELECT tx_hash, sub_id, 'e_token' AS src_table, src, dst, ts
  FROM `{P}.{DS}.e_token`
  WHERE std = 'erc20' AND REGEXP_CONTAINS(amount_hex, r'^0x0*$')
  UNION ALL
  SELECT tx_hash, sub_id, 'e_tx', src, dst, ts
  FROM `{P}.{DS}.e_tx`
  WHERE method_id IS NULL AND NOT is_create AND value_eth < {DUST_ETH}
),
real_edges AS (
  SELECT src, dst, ts FROM `{P}.{DS}.e_tx` WHERE value_eth >= {DUST_ETH}
  UNION ALL
  SELECT t.src, t.dst, t.ts FROM `{P}.{DS}.e_token` t
  LEFT JOIN `{P}.{SH}.fake_tokens` f ON t.token_address = f.address
  WHERE t.std = 'erc20' AND f.address IS NULL
    AND NOT REGEXP_CONTAINS(t.amount_hex, r'^0x0*$')
),
legit AS (                                   -- (nạn nhân v, đối tác thật w)
  SELECT src AS v, dst AS w, ts FROM real_edges
  UNION ALL
  SELECT dst, src, ts FROM real_edges
),
pairs AS (                                   -- xét cả hai chiều của cạnh ứng viên
  SELECT tx_hash, sub_id, src_table, ts, dst AS victim, src AS look FROM cand
  UNION ALL
  SELECT tx_hash, sub_id, src_table, ts, src, dst FROM cand
)
SELECT DISTINCT p.tx_hash, p.sub_id, p.src_table, 'poison_lookalike' AS junk_reason
FROM pairs p
JOIN legit l
  ON l.v = p.victim
 AND l.w != p.look
 AND SUBSTR(l.w, 3, 4) = SUBSTR(p.look, 3, 4)
 AND SUBSTR(l.w, -4)   = SUBSTR(p.look, -4)
 AND l.ts BETWEEN TIMESTAMP_SUB(p.ts, INTERVAL {POISON_LOOKBACK_H} HOUR) AND p.ts;
```

Hạn chế: quy tắc chỉ thấy đối tác `w` nằm trong `node_set`. Ghi hạn chế này vào QC.

**7e. Bảng tổng hợp cạnh rác.** Một cạnh có thể mang nhiều lý do. Bước 9 sẽ chọn lý do chính theo thứ tự ưu tiên.

```sql
-- sql/07e_e_junk.sql
CREATE OR REPLACE TABLE `{P}.{DS}.e_junk` AS
SELECT tx_hash, sub_id, 'e_tx' AS src_table,
       IF(value_eth = 0, 'zero_eth', 'dust_eth') AS junk_reason
FROM `{P}.{DS}.e_tx`
WHERE method_id IS NULL AND NOT is_create AND value_eth < {DUST_ETH}
UNION ALL
SELECT t.tx_hash, t.sub_id, 'e_token', 'fake_token'
FROM `{P}.{DS}.e_token` t JOIN `{P}.{SH}.fake_tokens` f ON t.token_address = f.address
UNION ALL
SELECT tx_hash, sub_id, 'e_token', 'zero_value_token'
FROM `{P}.{DS}.e_token`
WHERE std = 'erc20' AND REGEXP_CONTAINS(amount_hex, r'^0x0*$')
UNION ALL
SELECT t.tx_hash, t.sub_id, 'e_token', 'mass_airdrop'
FROM `{P}.{DS}.e_token` t JOIN `{P}.{DS}.junk_tx` j USING (tx_hash)
UNION ALL
SELECT tx_hash, sub_id, src_table, junk_reason FROM `{P}.{DS}.e_poison`;
```

Thứ tự ưu tiên của lý do chính: `poison_lookalike` > `fake_token` > `mass_airdrop` > `zero_value_token` > `zero_eth` > `dust_eth`.

**7f. Hiệu chỉnh và duyệt ngưỡng cạnh rác (cổng duyệt).** Thực hiện **trên cửa sổ chính, trước khi chạy OOT**.

1. **Độ chính xác:** lấy ngẫu nhiên 50 cạnh bị đánh dấu ở mỗi lý do, kiểm tra tay trên Etherscan web. Ngưỡng đạt: ≥ 90% đúng là rác.
2. **Độ phủ (chỉ báo cáo):** trong mỗi cửa sổ, tính tỉ lệ cạnh chạm tới địa chỉ có nhãn `poisoning` bị gắn `poison_lookalike`, `zero_value_token` hoặc `dust_eth`.
3. Nếu độ chính xác không đạt, chỉnh `DUST_ETH`, `AIRDROP_FANOUT`, `POISON_LOOKBACK_H` hoặc danh mục token, rồi chạy lại 3a–3d và 7d–7e cho cửa sổ chính.
4. **Sau khi mentor duyệt, đóng băng ngưỡng.** Cửa sổ OOT chạy với đúng ngưỡng đã duyệt, **không** được chỉnh theo kết quả của OOT.
5. Nếu cửa sổ chính có quá ít poisoning để đánh giá (poisoning chủ yếu xuất hiện từ giữa 2022), có thể chạy Bước 3 và 7d–7e trên một cửa sổ hiệu chỉnh nhỏ 10/2023–12/2023 (`config_cal.yaml`, dataset `ethhg_cal`). Cửa sổ này nằm trong giai đoạn mà bộ poisoning phủ, nhưng trước OOT. Ghi chi phí của lượt này vào manifest.

---

### Bước 8 — Thuộc tính node và xuất dữ liệu

**8a. Thông tin contract** (giống v0.2):

```sql
-- sql/08a_contract_info.sql
CREATE OR REPLACE TABLE `{P}.{DS}.contract_info` AS
SELECT c.address, c.bytecode, c.function_sighashes, c.is_erc20, c.is_erc721,
       c.block_timestamp AS created_at,
       STARTS_WITH(c.bytecode, '0xef0100') AS is_7702_delegation
FROM `{SRC}.contracts` c
JOIN `{P}.{DS}.node_set` n USING (address)
WHERE c.block_timestamp < TIMESTAMP('{T1}')
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1;
```

Cả hai cửa sổ đều kết thúc trước Pectra (5/2025), nên số node có `is_7702_delegation = true` phải bằng 0 (QC #11).

**8b. Thời điểm xuất hiện đầu tiên trên toàn lịch sử.** Cột này cần cho phép chia inductive theo thời gian. So với v0.2, truy vấn bỏ qua những lần **nhận** token có số lượng bằng 0 hoặc nhận token giả, để việc bị spam không bị tính là "xuất hiện".

Đây là truy vấn đắt nhất SOP, và với cửa sổ OOT thì còn đắt hơn (lịch sử đến hết 2024). Xem kết quả dry-run trước khi chạy. Nếu quá đắt, bỏ nhánh `traces` và ghi rõ hạn chế vào manifest.

```sql
-- sql/08b_first_seen.sql
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen` AS
WITH h AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T1}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T1}') AND (value > 0 OR input != '0x')
  UNION ALL
  SELECT tt.to_address, tt.block_timestamp FROM `{SRC}.token_transfers` tt
    LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
    WHERE tt.block_timestamp < TIMESTAMP('{T1}') AND tt.value != '0' AND f.address IS NULL
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.traces`
    WHERE block_timestamp < TIMESTAMP('{T1}') AND trace_address IS NOT NULL
      AND status = 1 AND (value > 0 OR trace_type = 'create')
)
SELECT n.address, MIN(h.ts) AS first_seen_global
FROM `{P}.{DS}.node_set` n JOIN h ON h.a = n.address
GROUP BY n.address;
```

**8c. Xuất ra GCS dạng Parquet và tải về máy.** Lặp lệnh sau cho các bảng `e_tx`, `e_internal`, `e_token`, `e_junk`, `contract_info`, `first_seen`, `seeds`, `node_set`, `junk_tx`, và `addr_activity` (chỉ phần thuộc `node_set`). Xuất thêm một lần các bảng của `ethhg_shared`: `labels`, `fake_tokens`, `token_whitelist`.

```sql
-- sql/08c_export_<bảng>.sql
EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/{VER}/{DS}/<bảng>/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.{DS}.<bảng>`;
```

```bash
gcloud storage cp -r gs://<bucket>/ethhg/v1/ethhg_main     ./raw/main/
gcloud storage cp -r gs://<bucket>/ethhg/v1/ethhg_oot2024  ./raw/oot2024/
```

**Kiểm tra:**
- Số dòng đọc được bằng DuckDB phải bằng số dòng của bảng trên BigQuery; ghi cả hai con số vào manifest.
- Sau bước này, xác nhận đã có **hai bản sao cục bộ** (xem Bước 0, mục 6).

---

### Bước 9 — Dựng đồ thị cục bộ (DuckDB / Python)

Chạy cho cửa sổ chính trước. **Cửa sổ OOT dùng nguyên các file trong `maps/` đã đóng băng** (Bước 10).

**9a. Nhóm methodId** (chỉ xây dựng trên cửa sổ chính)
1. Xếp hạng methodId trong `e_tx` theo tần suất.
2. Lấy top-K methodId sao cho phủ ít nhất `METHOD_COVERAGE` tổng số lời gọi.
3. Tra chữ ký hàm qua cơ sở dữ liệu chữ ký công khai (4byte.directory, openchain/Sourcify). Chú ý một methodId có thể ứng với nhiều chữ ký trùng nhau.
4. Gán nhóm thủ công vào `maps/method_groups.csv` (cột `method_id, signature, group`). Các nhóm:
   - `transfer`
   - `approve_permit`: approve, increaseAllowance, setApprovalForAll, permit và các biến thể. Các hàm này là cửa ngõ của drainer, nên phải tách thành nhóm riêng ngay từ cửa sổ chính.
   - `swap`
   - `deposit_withdraw`
   - `nft_ops`
   - `other`
   
   Ví dụ: `0xa9059cbb` = transfer(address,uint256), `0x095ea7b3` = approve(address,uint256). Mọi dòng đều phải kiểm chứng lại.
5. Chủ động tra và thêm vào `approve_permit` cả các selector thuộc nhóm permit, kể cả khi chúng không lọt vào top-K của cửa sổ chính. Ghi rõ dòng nào được thêm theo cách này.
6. MethodId không có trong bảng ánh xạ được gán nhóm `other`.

**9b. Gán loại node.** Áp dụng quy tắc theo thứ tự ưu tiên; quy tắc đầu tiên khớp sẽ thắng.

| # | Điều kiện | Loại node |
|---|---|---|
| 1 | Có trong `maps/entity_labels.csv` (nhãn công khai: sàn, DEX, bridge, mixer) | `exchange` / `dex` / `bridge` / `mixer` |
| 2 | Không có trong `contract_info`, **hoặc** `is_7702_delegation = true` | `eoa` |
| 3 | Có trong `fake_tokens`, **hoặc** là token contract có tỉ lệ cạnh rác ≥ `SPAM_TOKEN_SHARE` | `spam_token` |
| 4 | Phát ra event ERC-1155 trong cửa sổ | `nft` |
| 5 | `is_erc721 = true` hoặc phát ra Transfer 4 topic | `nft` |
| 6 | `is_erc20 = true` hoặc phát ra Transfer 3 topic | `erc20` |
| 7 | Bytecode là minimal proxy EIP-1167 (bắt đầu bằng `0x363d3d373d3d3d363d73`) | Lấy loại của implementation (địa chỉ nằm ngay sau tiền tố trên) |
| 8 | Thuộc một cụm lớn khi gom theo hash của tập `function_sighashes` đã sắp xếp; cụm đã được đặt tên trong `maps/contract_clusters.csv` | Tên cụm |
| 9 | Còn lại | `contract_other` |

Ghi chú:
- Nhãn `phish` hoặc `poisoning` **không bao giờ** được dùng để gán loại node, kể cả với contract drainer. Làm vậy sẽ rò rỉ nhãn sang láng giềng.
- Ví nóng của sàn được gán loại `exchange` và không thuộc tập node cần phân loại.
- Ghi cột `ntype_rule` để biết node được gán bởi quy tắc số mấy.
- **Ngưỡng bắt buộc:** `contract_other` phải dưới 50% tổng số contract.

**9c. Gán loại cạnh.**

| Bảng nguồn | Điều kiện | `etype` |
|---|---|---|
| `e_tx` | `is_create` | `create` |
| `e_tx` | `method_id IS NULL` | `eth_transfer` |
| `e_tx` | còn lại | `call_<group>` |
| `e_internal` | `trace_type = 'create'` | `create` |
| `e_internal` | còn lại | `internal` |
| `e_token` | `std = 'erc20'`, hoặc `std = 'transfer_unindexed'` mà token có loại `erc20` | `erc20_transfer` |
| `e_token` | `std IN ('erc721','erc1155')`, hoặc `std = 'transfer_unindexed'` mà token có loại `nft` | `nft_transfer` |

Sau đó JOIN với `e_junk` theo `(tx_hash, sub_id, src_table)` để ghi hai cột:
- `junk_reason`: lý do chính, theo thứ tự ưu tiên ở 7e;
- `junk_reasons`: tất cả lý do, nối bằng dấu `|`.

**9d. Ghi đầu ra.** Cấu trúc thư mục `graph/v1/<cửa sổ>/`:

| File | Nội dung | Dùng cho |
|---|---|---|
| `edges.parquet` | **Mọi** cạnh, kèm `junk_reason` | Lưu trữ, ablation |
| `edges_clean.parquet` | Chỉ các cạnh có `junk_reason IS NULL` | **Đầu vào mặc định của mô hình và của phép đo heterophily** |
| `nodes.parquet` | Mọi node | |
| `labels.parquet` | Nhãn | |

Ablation khuyến nghị: dùng `edges.parquet`, trong đó cạnh rác mang loại riêng `suspicious_transfer`. Phép thử này trả lời câu hỏi: hành vi spam có chứa tín hiệu phishing hay không.

`edges.parquet` gồm các cột của v0.2, thêm `junk_reason` và `junk_reasons`:

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `edge_id` | int64 | |
| `src`, `dst` | string | Địa chỉ chữ thường |
| `etype` | string | Theo bảng 9c |
| `ts` | int64 | Unix giây |
| `block_number` | int64 | |
| `tx_hash`, `sub_id` | string | Bộ `(tx_hash, sub_id, etype)` là duy nhất |
| `value_eth` | float64 | ETH; với token, giá trị đã chia decimals nếu có |
| `amount_raw` | string | Số nguyên đã giải mã từ hex hoặc wei |
| `token_address` | string | Chỉ có ở cạnh token |
| `gas`, `gas_used`, `gas_price` | int64 | Null với cạnh token |
| `is_error` | bool | |
| `method_id` | string | |
| `junk_reason`, `junk_reasons` | string | Null nếu là cạnh sạch |

`nodes.parquet`:

| Cột | Ghi chú |
|---|---|
| `node_id`, `address` | |
| `ntype`, `ntype_rule` | Theo bảng 9b |
| `is_contract`, `created_at` | |
| `first_seen_global`, `first_seen_window`, `last_seen_window` | |
| `deg_window` | Tính trên cạnh sạch |
| `deg_junk` | Số cạnh rác chạm vào node |
| `is_seed`, `is_hub` | |

`labels.parquet`:

| Cột | Ghi chú |
|---|---|
| `address` | |
| `label` | 1 = `phish`; null = không nhãn |
| `label_type` | `phish` / `poisoning` / null |
| `is_drainer_contract` | |
| `sources` | |
| `first_listed` | |
| `in_seed` | |

---

### Bước 10 — Cửa sổ kiểm tra ngoài thời gian (OOT 2024)

Chỉ bắt đầu sau khi cửa sổ chính đã qua QC **và** các ngưỡng ở 7f đã được đóng băng.

1. **Đóng băng:**
   - Ghi hash của mọi file trong `maps/` và của file `config_main.yaml` vào manifest.
   - Từ đây trở đi, không sửa các file này.
2. **Cấu hình:** tạo `config_oot2024.yaml` theo Mục 3. Các tham số chỉ được khác ở `dataset`, `T0`, `T1`, `EXCLUDE_TABLE`. Riêng `HOP2_PERMILLE` được phép chỉnh nếu vượt trần số node, và phải ghi lại.
3. **Chạy** các bước 3b–3d, 4, 5, 6, 7, 8 với `--config config_oot2024.yaml`. Các bước 1, 2a, 3a dùng chung với cửa sổ chính, không chạy lại.
4. **Bước 9** dùng nguyên `maps/` đã đóng băng. Báo cáo thêm:
   - **Độ phủ của bảng ánh xạ methodId** trên lời gọi hàm của 2024. Nếu thấp hơn đáng kể so với cửa sổ chính, đó là một **phát hiện về drift**, ghi vào QC; **không** sửa bảng ánh xạ.
   - Tỉ lệ `contract_other` của 2024, so với cửa sổ chính.
5. **Chống rò rỉ giữa hai cửa sổ:**
   - Seed của OOT đã loại mọi seed của cửa sổ chính, nhờ `EXCLUDE_TABLE`.
   - Báo cáo số seed OOT có `first_seen_global < 2024-01-01`. Đây là các tài khoản cũ, đã tồn tại trong giai đoạn của cửa sổ chính, nên được đánh giá như một tập con riêng.
   - Báo cáo độ chồng lấn `node_set` giữa hai cửa sổ.
6. **Đầu ra:** `graph/v1/oot2024/`, cùng schema với cửa sổ chính.

---

## 6. Ghi manifest

`run_sql.py` tự ghi mỗi lần chạy vào `runs_<dataset>.jsonl`. Cuối quy trình, gộp các thông tin sau vào `manifest.json`:
- nguồn dữ liệu, ngày chạy, ngày hết hạn gói dùng thử;
- `T0`, `T1`, khoảng block của **hai** cửa sổ;
- toàn bộ tham số của cả hai file config, và mọi lần chỉnh tham số;
- nguồn nhãn: URL, ngày tải, checksum, commit hash của ScamSniffer;
- số dòng của từng bảng ở cả BigQuery và Parquet;
- tổng GB đã quét và chi phí ước tính theo từng cửa sổ;
- hash của các file trong `maps/` tại thời điểm đóng băng.

---

## 7. Kiểm tra chất lượng (QC) — điền vào `qc_report.md`, mỗi cửa sổ một cột

| # | Kiểm tra | Ngưỡng đạt | Nếu không đạt |
|---|---|---|---|
| 1 | Mọi địa chỉ khớp regex `^0x[0-9a-f]{40}$` | 100% | Tìm bước làm sai định dạng |
| 2 | Mọi `ts` nằm trong `[T0, T1)` | 100% | Kiểm tra điều kiện lọc thời gian |
| 3 | `(tx_hash, sub_id, etype)` không trùng | 0 dòng trùng | Kiểm tra lại các JOIN |
| 4 | Số trace gốc trong một ngày ≈ số giao dịch trong ngày đó | Lệch < 1% | Sửa cách nhận diện trace gốc |
| 5 | Số node | 1–3 triệu | Quay lại Bước 6 |
| 6 | `contract_other` / tổng contract | < 50% (cửa sổ chính) | Thêm cụm ở 9b; với OOT, chỉ báo cáo |
| 7 | Số seed `phish`; tỉ lệ lớp trong seed và tỉ lệ tự nhiên | Báo cáo | — |
| 8 | Đối chiếu tay với Etherscan web: 20 địa chỉ (10 phisher, 10 không nhãn) | Thiếu ≤ 20% ở mỗi loại cạnh | Rà điều kiện lọc |
| 9 | Phân bố `etype` và `ntype` trên `edges_clean` | Không loại nào chiếm hơn 90% | Xem lại cách nhóm |
| 10 | Mọi node xuất hiện ở ít nhất 1 cạnh sạch | 100% | Loại node cô lập, ghi lý do |
| 11 | Số node có `is_7702_delegation = true` | 0 (cả hai cửa sổ đều trước Pectra) | Kiểm tra lại 8a |
| 12 | Tỉ lệ cạnh rác theo từng `junk_reason` | Báo cáo; dự kiến OOT cao hơn cửa sổ chính | Nếu ngược lại, rà quy tắc |
| 13 | Độ chính xác của đánh dấu cạnh rác (7f) | ≥ 90% mỗi lý do | Chỉnh ngưỡng (chỉ trên cửa sổ chính) |
| 14 | Số nhãn theo `label_type` và nguồn; với OOT, tách theo từng nửa năm 2024 | Báo cáo | — |
| 15 | Độ phủ của `method_groups.csv` trên lời gọi hàm | ≥ `METHOD_COVERAGE` ở cửa sổ chính; OOT chỉ báo cáo | — |
| 16 | Tỉ lệ event Transfer `unparsed` | < 1% | Bổ sung cách đọc event mới ở 7c |
| 17 | Chồng lấn giữa hai cửa sổ: seed (phải bằng 0), `node_set`, số seed OOT là tài khoản cũ | Seed chồng lấn = 0 | Kiểm tra `EXCLUDE_TABLE` |

Mentor duyệt `qc_report.md` trước khi bàn giao.

---

## 8. Xử lý sự cố

| Tình huống | Cách xử lý |
|---|---|
| Dry-run báo quét quá lớn | Thu hẹp cửa sổ, hoặc kiểm tra xem điều kiện `block_timestamp` có thật sự là hằng số (để BigQuery lọc được phân vùng) |
| Lỗi location khi JOIN | Ba dataset và bucket phải cùng ở US |
| Tín dụng dùng thử sắp hết hoặc gói sắp hết hạn | Dừng phân tích phụ; ưu tiên chạy xong 8c cho cửa sổ còn thiếu và tải về máy |
| Số nhãn `phish` trong cửa sổ chính quá ít (dưới vài trăm) | Mở rộng cửa sổ lên 18–24 tháng trong khoảng 2021–2023 (cần mentor duyệt) |
| OOT bùng nổ số node dù đã lọc rác | Kiểm tra QC #12; thường là thiếu token trong danh mục, hoặc `AIRDROP_FANOUT` quá cao. **Không** được chỉnh ngưỡng đã đóng băng: ghi nhận vấn đề, rồi chỉ giảm `HOP2_PERMILLE` |
| Token thật bị gắn nhầm là `fake_token` | Bổ sung địa chỉ token đó vào `token_whitelist.csv`. Nếu phát hiện khi đã đóng băng, ghi vào QC và để sửa ở phiên bản sau |
| Event Transfer có số topic khác 1, 3 hoặc 4 | Được tính vào `unparsed`; xem QC #16 |
| Cột không tồn tại | Chạy lại `00_schema.sql`, sửa SQL và ghi thay đổi vào manifest |
| Proxy contract bị xếp sai loại | Xử lý ở quy tắc 7 (bảng 9b) và báo cáo số proxy còn lại |

---

## 9. Phạm vi sử dụng cửa sổ OOT

- Cửa sổ OOT **chỉ dùng để test**. Không dùng nó để chọn mô hình, chọn ngưỡng phân loại hay chỉnh tham số.
- Mọi lựa chọn đều phải được chốt trên tập validation của cửa sổ chính.
- Báo cáo chênh lệch hiệu năng giữa **test trong cửa sổ chính** và **OOT**. Đây là bằng chứng định lượng về việc hành vi phishing thay đổi theo thời gian.
- Không được kết luận nguyên nhân của thay đổi (ví dụ do AI) khi chưa có bằng chứng.

---

## 10. Bàn giao cho bước sau

1. **26 đặc trưng EOA** (theo KGBERT4Eth) và đặc trưng contract: tính lại tại từng mốc t*, chỉ dùng cạnh trong `edges_clean` có `ts ≤ t*`. Riêng `deg_junk` có thể dùng làm đặc trưng trong ablation.
2. **Chia tập 70/10/20** của cửa sổ chính theo `first_seen_global`; mỗi tài khoản chỉ thuộc một tập. Tập phát triển cắt từ đoạn đầu của train. Thêm một lượt chia theo thành phần liên thông.
3. **Cửa sổ OOT là một tập test thứ hai** (Mục 9).
4. Thực hiện đầy đủ danh sách kiểm tra rò rỉ trong Mục 6.2 của bản đề xuất.
5. Chuyển dữ liệu sang `HeteroData` để dùng với thư viện H2GB.
6. Đo heterophily trên `edges_clean`, và báo cáo thêm phép đo trên `edges.parquet` để thấy ảnh hưởng của cạnh rác.

---

## Phụ lục A — `run_sql.py`

```python
import argparse, json, hashlib, pathlib, datetime, yaml
from google.cloud import bigquery

ap = argparse.ArgumentParser()
ap.add_argument("--config", default="config_main.yaml")
ap.add_argument("--yes", action="store_true", help="bỏ qua bước xác nhận")
ap.add_argument("files", nargs="+")
args = ap.parse_args()

cfg = yaml.safe_load(open(args.config))
client = bigquery.Client(project=cfg["project"], location="US")
params = {**cfg["params"], "P": cfg["project"], "BUCKET": cfg["bucket"],
          "DS": cfg["dataset"], "SH": cfg["shared"], "VER": cfg["version"]}
log_path = f"runs_{cfg['dataset']}.jsonl"

def run(path: str):
    sql = pathlib.Path(path).read_text().format(**params)
    dry = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    gb = dry.total_bytes_processed / 1e9
    print(f"[{cfg['dataset']}] {path}: sẽ quét {gb:,.1f} GB")
    if not args.yes and input("Chạy? [y/N] ").strip().lower() != "y":
        return
    cap = int(dry.total_bytes_processed * 1.2) + 10**9
    job = client.query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
    job.result()
    rec = {
        "config": args.config,
        "file": path,
        "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
        "gb_processed": gb,
        "gb_billed": (job.total_bytes_billed or 0) / 1e9,
        "job_id": job.job_id,
        "finished_at": datetime.datetime.utcnow().isoformat() + "Z",
    }
    with open(log_path, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("xong:", rec)

for p in args.files:
    run(p)
```

Mỗi file SQL chỉ chứa **một** câu lệnh, để dry-run trả về đúng dung lượng sẽ quét. Trong SQL không được dùng dấu ngoặc nhọn ngoài các placeholder, vì script dùng `str.format`.

## Phụ lục B — Thứ tự chạy

| Bước | File | Config | Cổng duyệt |
|---|---|---|---|
| 0 | `00_schema.sql` | main | |
| 1 | (Python) nhãn, `bq load`; `01_exclude_empty.sql` | main | |
| 2 | `02a_label_density.sql`, `02b_block_range.sql` | main (02b chạy cho cả hai) | **Mentor: cửa sổ chính** |
| 3 | `03a_fake_tokens.sql` (chạy một lần), `03b_ev_window.sql`, `03c_junk_tx.sql`, `03d_ev_clean.sql` | main | |
| 4 | `04a_contract_addrs.sql`, `04b_addr_activity.sql` | main | |
| 5 | `05a_count_pos.sql`, `05b_seeds.sql` | main | |
| 6 | `06a_hop1.sql`, `06b_hop2.sql` | main | **Mentor: quy mô** |
| 7 | `07a`–`07e` | main | |
| 7f | Hiệu chỉnh cạnh rác (tuỳ chọn: `config_cal.yaml`) | main / cal | **Mentor: ngưỡng cạnh rác → đóng băng** |
| 8 | `08a`, `08b`, `08c_export_*` | main | |
| 9 | (DuckDB/Python) dựng đồ thị; tạo và **đóng băng** `maps/` | main | **Mentor: QC cửa sổ chính** |
| 10 | Bước 3b → 8 | oot2024 | **Mentor: quy mô OOT** |
| 10 | Bước 9 với `maps/` đã đóng băng | oot2024 | **Mentor: QC OOT** |
