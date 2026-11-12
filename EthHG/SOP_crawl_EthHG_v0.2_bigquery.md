# SOP — Thu thập dữ liệu và dựng đồ thị EthHG

| Mục | Nội dung |
|---|---|
| Mã SOP | ETHHG-DATA-01 |
| Phiên bản | v0.2 (đã chốt cửa sổ, tỉ lệ seed, k-hop; SPN đang chờ quyền truy cập) |
| Ngày | 03/11/2026 |
| Dự án | H²-EthFormer — đóng góp C1 (dữ liệu và giao thức) |
| Đầu ra | `graph/v1/nodes.parquet`, `graph/v1/edges.parquet`, `graph/v1/labels.parquet`, `manifest.json`, `qc_report.md` |

---

## 1. Mục đích và phạm vi

SOP này mô tả từng bước thu thập giao dịch Ethereum trong một cửa sổ 12 tháng và dựng đồ thị dị loại, có hướng, đa cạnh, có thuộc tính và thời gian (EthHG). Mục tiêu là để người khác chạy lại được và ra cùng kết quả.

**Trong phạm vi:**
- Gom và chuẩn hoá nhãn phishing.
- Chọn seed và mở rộng đồ thị.
- Trích cạnh và gán loại node, loại cạnh.
- Kiểm tra chất lượng, đóng gói dữ liệu.

**Ngoài phạm vi** (bàn giao cho bước sau, xem Mục 9):
- Tính 26 đặc trưng node theo t*.
- Chia train/val/test.
- Đo heterophily (Bước 0 của nghiên cứu).

**Nguyên tắc nguồn dữ liệu:**
- Giao dịch lấy từ BigQuery `bigquery-public-data.crypto_ethereum` (schema ethereum-etl).
- **Không** dùng Etherscan API để thu giao dịch. Etherscan chỉ dùng **giao diện web** để kiểm tra tay ở bước QC (Mục 7).
- Mọi truy vấn chỉ đọc dữ liệu trong cửa sổ `[T0, T1)`, trừ hai truy vấn lịch sử được ghi rõ (Bước 8).

---

## 2. Vai trò

| Vai trò | Trách nhiệm |
|---|---|
| Người chạy (data owner) | Thực hiện các bước, ghi manifest, viết `qc_report.md` |
| Người duyệt (mentor) | Duyệt các cổng: cửa sổ thời gian (Bước 2), quy mô node (Bước 6), báo cáo QC (Mục 7) |

---

## 3. Tham số

Mọi tham số nằm trong `config.yaml`. Không viết cứng tham số trong SQL.

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `project` | — | ID project Google Cloud |
| `SRC` | `bigquery-public-data.crypto_ethereum` | Nguồn dữ liệu |
| `T0`, `T1` | Xác định ở Bước 2 (đã chốt: chọn theo mật độ nhãn) | Cửa sổ 12 tháng, `T0` tính vào, `T1` không tính vào |
| `SEED_NEG_RATIO` | 100 (đã chốt) | Số seed không nhãn trên mỗi seed phishing |
| `MIN_DEG` | 1 | Bậc tối thiểu trong cửa sổ để một EOA được chọn làm seed không nhãn |
| `K_HOP` | 2, có rút mẫu hop 2 (đã chốt) | Số bước mở rộng từ seed |
| `HUB_DEG` | 5000 | Node có bậc trong cửa sổ lớn hơn ngưỡng này vẫn vào đồ thị, nhưng không được mở rộng tiếp |
| `HOP2_RATE` | 0.10 | Tỉ lệ node ở hop 1 được chọn để mở rộng sang hop 2 |
| `NODE_MAX` | 3 000 000 | Trần số node |
| `INTERNAL_ZERO_VALUE` | `false` | Có giữ internal call có value = 0 không |
| `METHOD_COVERAGE` | 0.90 | Các nhóm methodId phải phủ ít nhất tỉ lệ này trên tổng số lời gọi hàm |
| `SALT` | `ethhg-v1` | Chuỗi muối cho lấy mẫu tất định |
| `BUCKET` | — | Bucket GCS dùng để xuất file Parquet |

Ví dụ `config.yaml`:

```yaml
project: my-gcp-project
bucket: my-ethhg-bucket
params:
  SRC: bigquery-public-data.crypto_ethereum
  T0: "2021-01-01 00:00:00"
  T1: "2022-01-01 00:00:00"
  SEED_NEG_RATIO: 100
  N_NEG: 0            # điền ở Bước 5
  MIN_DEG: 1
  K_HOP: 2
  HUB_DEG: 5000
  HOP2_PERMILLE: 100  # = HOP2_RATE × 1000
  NODE_MAX: 3000000
  INTERNAL_ZERO_VALUE: "FALSE"
  SALT: ethhg-v1
```

---

## 4. Cấu trúc thư mục

```
ethhg/
├── config.yaml
├── run_sql.py              # chạy SQL có dry-run (Phụ lục A)
├── sql/                    # mỗi file = 1 câu lệnh, đánh số theo bước
├── labels/
│   ├── raw/                # file nhãn gốc, không sửa
│   └── labels_phish.csv    # đã chuẩn hoá
├── raw/                    # Parquet tải về từ GCS
├── maps/
│   ├── method_groups.csv   # methodId → nhóm
│   ├── entity_labels.csv   # địa chỉ → DEX/bridge/mixer/sàn
│   └── contract_clusters.csv
├── graph/v1/               # đầu ra cuối
├── runs.jsonl              # log mọi lần chạy SQL
├── manifest.json
└── qc_report.md
```

---

## 5. Quy trình

### Bước 0 — Chuẩn bị môi trường

1. Tạo (hoặc dùng) project Google Cloud và bật billing. Đặt **budget alert** ở mức chi tối đa đã thống nhất với mentor.
2. Tạo dataset `ethhg` ở location **US**, cùng location với dataset công khai. Tạo bucket GCS ở US.
3. Cấp quyền cho tài khoản chạy:
   - BigQuery Job User;
   - BigQuery Data Editor trên dataset `ethhg`;
   - Storage Object Admin trên bucket.
4. Cài môi trường:
   ```bash
   pip install google-cloud-bigquery pyyaml duckdb pyarrow polars
   gcloud auth application-default login
   ```
5. Đặt `run_sql.py` (Phụ lục A). **Mọi** câu SQL đều chạy qua script này: dry-run, xem số GB sẽ quét, xác nhận, rồi mới chạy với `maximum_bytes_billed`.

**Kiểm tra schema** trước lần chạy đầu. Schema của bộ dữ liệu công khai có thể thay đổi.

```sql
-- sql/00_schema.sql
SELECT table_name, column_name, data_type
FROM `{SRC}.INFORMATION_SCHEMA.COLUMNS`
WHERE table_name IN ('transactions','traces','logs','contracts','token_transfers','blocks')
ORDER BY table_name, ordinal_position;
```

Các cột phải tồn tại:
- `transactions`: `receipt_status`, `receipt_contract_address`, `input`.
- `traces`: `trace_address`, `trace_type`, `call_type`, `status`, `trace_id`.
- `logs`: `topics`.
- `contracts`: `function_sighashes`, `is_erc20`, `is_erc721`.

Nếu thiếu `receipt_effective_gas_price`, dùng `gas_price` trong Bước 7.

---

### Bước 1 — Thu và chuẩn hoá nhãn

1. Tải file nhãn gốc vào `labels/raw/` và ghi URL, ngày tải, checksum vào manifest.

   | Nguồn | Trạng thái | Nơi lấy | Cách đọc nhãn |
   |---|---|---|---|
   | MulDiGraph | Đã có | XBlock | Đồ thị networkx; thuộc tính node đánh dấu phishing (kiểm tra tên thuộc tính khi mở file) |
   | B4E | Đã có | Repo / link dữ liệu của BERT4ETH | Danh sách tài khoản phishing |
   | SPN | **Chờ quyền truy cập** | Google Drive của tác giả (cần tác giả đồng ý) | Xác định khi nhận được file |

   **Xử lý SPN khi chưa có quyền truy cập:**
   - Gửi yêu cầu truy cập cho tác giả ngay khi bắt đầu. Ghi ngày gửi và ngày được duyệt vào manifest.
   - Không chờ SPN. Chạy toàn bộ SOP với **MulDiGraph + B4E** và gắn nhãn phiên bản `v1-nospn`.
   - Khi có SPN, hợp thêm vào `labels_phish` rồi chạy lại `02a_label_density.sql`:
     - Nếu cửa sổ tốt nhất **không đổi**: chỉ cập nhật nhãn của node đã có trong `node_set`, rồi chạy lại từ Bước 5. Seed dương mới sẽ kéo theo seed không nhãn mới (vì tỉ lệ cố định 1:100), nên phải chạy lại Bước 5–9. Giữ nguyên `SALT` để các seed cũ không đổi.
     - Nếu cửa sổ tốt nhất **đổi**: chạy lại từ Bước 2 và mentor duyệt lại cửa sổ.
   - Ghi trong `qc_report.md` số phisher chỉ có trong SPN, để đánh giá tác động khi thiếu nguồn này.
   - Nếu không được cấp quyền: bản đề xuất vẫn đứng được với MulDiGraph + B4E. Tuy nhiên, khi so sánh với KGBERT4Eth trên SPN, chỉ dùng được số liệu gốc trong paper và phải ghi rõ hạn chế này.

2. Chuẩn hoá:
   - Đưa địa chỉ về chữ thường, bỏ khoảng trắng.
   - Kiểm tra định dạng bằng regex `^0x[0-9a-f]{40}$`.
   - Khử trùng.
   - Giữ cột `sources` (ví dụ `muldi|b4e`) để báo cáo độ chồng lấn giữa các tập.
3. Xuất `labels/labels_phish.csv` gồm các cột `address, sources`. Tải lên BigQuery thành bảng `ethhg.labels_phish`:
   ```bash
   bq load --source_format=CSV --skip_leading_rows=1 \
     ethhg.labels_phish labels/labels_phish.csv address:STRING,sources:STRING
   ```
4. Ghi vào QC:
   - số nhãn của từng nguồn;
   - số nhãn sau khi hợp;
   - số dòng sai định dạng đã loại.

> Nhãn chỉ cho biết địa chỉ từng bị gắn cờ, không cho biết thời điểm bị gắn cờ. Ghi rõ hạn chế này trong `qc_report.md`.

---

### Bước 2 — Chọn cửa sổ thời gian theo mật độ nhãn (cổng duyệt)

Các bộ nhãn công khai chủ yếu thuộc giai đoạn cũ. Vì vậy cửa sổ 12 tháng phải chọn ở **nơi có nhiều phisher hoạt động**, không chọn theo cảm tính.

```sql
-- sql/02a_label_density.sql  (quét lịch sử, chỉ các cột from/to/timestamp)
WITH act AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
)
SELECT DATE_TRUNC(DATE(ts), MONTH) AS month,
       COUNT(DISTINCT a) AS active_labeled
FROM act JOIN `{P}.ethhg.labels_phish` l ON act.a = l.address
GROUP BY month ORDER BY month;
```

1. Tính tổng trượt 12 tháng của `active_labeled`. Chọn cửa sổ có tổng lớn nhất. Nếu hai cửa sổ xấp xỉ nhau, ưu tiên cửa sổ muộn hơn.
2. Quy đổi cửa sổ ra khoảng block:
   ```sql
   -- sql/02b_block_range.sql
   SELECT MIN(number) AS block_start, MAX(number) AS block_end
   FROM `{SRC}.blocks`
   WHERE timestamp >= TIMESTAMP('{T0}') AND timestamp < TIMESTAMP('{T1}');
   ```
3. Ghi `T0`, `T1`, `block_start`, `block_end` vào `config.yaml` và manifest. **Mentor duyệt** trước khi sang Bước 3.

> Lưu ý: nếu cửa sổ nằm sau ngày Pectra lên mainnet (7/5/2025), một số EOA có thể mang mã ủy quyền EIP-7702 (bytecode bắt đầu bằng `0xef0100`). Những địa chỉ này phải được coi là EOA, không phải contract (Bước 4, Bước 9).

---

### Bước 3 — Bảng cạnh rút gọn trong cửa sổ

Bảng này chỉ gồm hai đầu mút, thời gian và nguồn của cạnh. Ta quét bảng công khai một lần để tạo nó, rồi dùng lại cho Bước 4–6 nhằm tránh quét lại.

```sql
-- sql/03_ev_window.sql
CREATE OR REPLACE TABLE `{P}.ethhg.ev_window`
PARTITION BY DATE(ts) CLUSTER BY a, b AS
SELECT from_address AS a, COALESCE(to_address, receipt_contract_address) AS b,
       block_timestamp AS ts, 'tx' AS src
FROM `{SRC}.transactions`
WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
UNION ALL
SELECT from_address, to_address, block_timestamp, 'internal'
FROM `{SRC}.traces`
WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
  AND trace_address IS NOT NULL                       -- bỏ trace gốc (trùng transactions)
  AND status = 1
  AND trace_type IN ('call', 'create', 'suicide')
  AND (call_type IS NULL OR call_type = 'call')       -- bỏ delegatecall/staticcall/callcode
  AND ({INTERNAL_ZERO_VALUE} OR value > 0 OR trace_type = 'create')
UNION ALL
SELECT from_address, to_address, block_timestamp, 'token'
FROM `{SRC}.token_transfers`
WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}');
```

**Kiểm tra ngay sau khi chạy:**
- Chọn một ngày bất kỳ. Số trace có `trace_address IS NULL` phải xấp xỉ số giao dịch trong ngày đó. Nếu lệch, nghĩa là cách nhận diện trace gốc sai; dừng lại và sửa điều kiện lọc.
- Số dòng theo từng `src` phải khớp kỳ vọng. Ghi các con số này vào QC.

---

### Bước 4 — Hoạt động địa chỉ và danh sách contract

```sql
-- sql/04a_contract_addrs.sql  (contract đã tồn tại trước T1)
CREATE OR REPLACE TABLE `{P}.ethhg.contract_addrs` AS
SELECT DISTINCT address
FROM `{SRC}.contracts`
WHERE block_timestamp < TIMESTAMP('{T1}');
```

```sql
-- sql/04b_addr_activity.sql
CREATE OR REPLACE TABLE `{P}.ethhg.addr_activity` AS
WITH e AS (
  SELECT a AS address, ts FROM `{P}.ethhg.ev_window`
  UNION ALL
  SELECT b, ts FROM `{P}.ethhg.ev_window`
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
- số nhãn phishing hoạt động trong cửa sổ;
- tỉ lệ tự nhiên = phisher hoạt động / EOA hoạt động.

---

### Bước 5 — Chọn seed

1. Đếm số seed dương:
   ```sql
   -- sql/05a_count_pos.sql
   SELECT COUNTIF(c.address IS NULL) AS pos_eoa,
          COUNTIF(c.address IS NOT NULL) AS pos_contract_dropped
   FROM `{P}.ethhg.labels_phish` l
   JOIN `{P}.ethhg.addr_activity` a USING (address)
   LEFT JOIN `{P}.ethhg.contract_addrs` c USING (address);
   ```
2. Đặt `N_NEG = SEED_NEG_RATIO × pos_eoa` trong `config.yaml`.
3. Tạo bảng seed. Seed không nhãn được lấy mẫu **tất định** bằng `FARM_FINGERPRINT`, nên chạy lại vẫn ra đúng tập cũ:
   ```sql
   -- sql/05b_seeds.sql
   CREATE OR REPLACE TABLE `{P}.ethhg.seeds` AS
   WITH eoa AS (
     SELECT a.address, a.deg
     FROM `{P}.ethhg.addr_activity` a
     LEFT JOIN `{P}.ethhg.contract_addrs` c USING (address)
     WHERE c.address IS NULL
       AND a.address != '0x0000000000000000000000000000000000000000'
   ),
   pos AS (
     SELECT e.address, 1 AS label FROM eoa e
     JOIN `{P}.ethhg.labels_phish` l USING (address)
   ),
   neg AS (
     SELECT e.address, CAST(NULL AS INT64) AS label FROM eoa e
     LEFT JOIN `{P}.ethhg.labels_phish` l USING (address)
     WHERE l.address IS NULL AND e.deg >= {MIN_DEG}
     ORDER BY FARM_FINGERPRINT(CONCAT(e.address, '{SALT}'))
     LIMIT {N_NEG}
   )
   SELECT * FROM pos UNION ALL SELECT * FROM neg;
   ```

**Quy ước:**
- `label = NULL` nghĩa là **không nhãn**, không phải "bình thường" (PU).
- Seed không nhãn phải được lọc giống hệt seed dương (cùng là EOA, cùng có hoạt động trong cửa sổ). Như vậy sự khác biệt giữa hai nhóm không đến từ cách chọn mẫu.

---

### Bước 6 — Mở rộng k-hop (cổng duyệt quy mô)

**Hop 1:** lấy toàn bộ láng giềng của seed, bỏ địa chỉ 0x0.

```sql
-- sql/06a_hop1.sql
CREATE OR REPLACE TABLE `{P}.ethhg.nodes_hop1` AS
WITH s AS (SELECT address FROM `{P}.ethhg.seeds`),
nb AS (
  SELECT e.b AS address FROM `{P}.ethhg.ev_window` e JOIN s ON e.a = s.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.ethhg.ev_window` e JOIN s ON e.b = s.address
)
SELECT address FROM s
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
```

**Hop 2** (chỉ chạy khi `K_HOP = 2`): mở rộng từ một phần node hop 1. Chỉ chọn những node không phải seed, không phải hub, và được rút mẫu tất định theo `HOP2_PERMILLE`.

```sql
-- sql/06b_hop2.sql
CREATE OR REPLACE TABLE `{P}.ethhg.node_set` AS
WITH frontier AS (
  SELECT h.address
  FROM `{P}.ethhg.nodes_hop1` h
  JOIN `{P}.ethhg.addr_activity` a USING (address)
  LEFT JOIN `{P}.ethhg.seeds` s USING (address)
  WHERE s.address IS NULL
    AND a.deg <= {HUB_DEG}
    AND MOD(ABS(FARM_FINGERPRINT(CONCAT(h.address, '{SALT}'))), 1000) < {HOP2_PERMILLE}
),
nb AS (
  SELECT e.b AS address FROM `{P}.ethhg.ev_window` e JOIN frontier f ON e.a = f.address
  UNION DISTINCT
  SELECT e.a FROM `{P}.ethhg.ev_window` e JOIN frontier f ON e.b = f.address
)
SELECT address FROM `{P}.ethhg.nodes_hop1`
UNION DISTINCT
SELECT address FROM nb
WHERE address IS NOT NULL
  AND address != '0x0000000000000000000000000000000000000000';
```

Nếu `K_HOP = 1`, tạo `node_set` bằng cách sao chép nguyên `nodes_hop1`.

**Cổng quy mô:** đếm số node trong `node_set`.
- Nếu vượt `NODE_MAX`: giảm `HOP2_PERMILLE` trước, rồi mới giảm `HUB_DEG`. Chạy lại từ 06b.
- Nếu ít hơn 1 triệu node: tăng `HOP2_PERMILLE`.
- Ghi mọi lần chỉnh tham số vào manifest. **Mentor duyệt** quy mô cuối cùng.

---

### Bước 7 — Trích cạnh đầy đủ thuộc tính

Mỗi bảng chỉ giữ những cạnh có **cả hai đầu mút** nằm trong `node_set` (đồ thị con cảm sinh) và thời gian nằm trong cửa sổ.

**7a. Giao dịch ngoài** (chuyển ETH, gọi hàm, tạo contract):

```sql
-- sql/07a_e_tx.sql
CREATE OR REPLACE TABLE `{P}.ethhg.e_tx` AS
SELECT t.`hash` AS tx_hash, CAST(NULL AS STRING) AS sub_id,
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
JOIN `{P}.ethhg.node_set` n1 ON t.from_address = n1.address
JOIN `{P}.ethhg.node_set` n2 ON COALESCE(t.to_address, t.receipt_contract_address) = n2.address
WHERE t.block_timestamp >= TIMESTAMP('{T0}') AND t.block_timestamp < TIMESTAMP('{T1}');
```

**7b. Internal tx** (cùng điều kiện lọc như Bước 3):

```sql
-- sql/07b_e_internal.sql
CREATE OR REPLACE TABLE `{P}.ethhg.e_internal` AS
SELECT tr.transaction_hash AS tx_hash, tr.trace_id AS sub_id,
       tr.from_address AS src, tr.to_address AS dst,
       tr.block_timestamp AS ts, tr.block_number,
       CAST(tr.value AS STRING) AS value_raw,
       CAST(tr.value AS FLOAT64) / 1e18 AS value_eth,
       tr.gas, tr.gas_used, tr.trace_type, tr.call_type,
       IF(tr.trace_type = 'call' AND LENGTH(tr.input) >= 10, SUBSTR(tr.input, 1, 10), NULL) AS method_id
FROM `{SRC}.traces` tr
JOIN `{P}.ethhg.node_set` n1 ON tr.from_address = n1.address
JOIN `{P}.ethhg.node_set` n2 ON tr.to_address = n2.address
WHERE tr.block_timestamp >= TIMESTAMP('{T0}') AND tr.block_timestamp < TIMESTAMP('{T1}')
  AND tr.trace_address IS NOT NULL AND tr.status = 1
  AND tr.trace_type IN ('call', 'create', 'suicide')
  AND (tr.call_type IS NULL OR tr.call_type = 'call')
  AND ({INTERNAL_ZERO_VALUE} OR tr.value > 0 OR tr.trace_type = 'create');
```

**7c. Chuyển token** (ERC-20, ERC-721, ERC-1155).

Bước này đọc trực tiếp từ `logs` thay vì `token_transfers`, vì hai lý do:
1. Có thể phân biệt ERC-20 với ERC-721 theo số topic: ERC-20 có 3 topic, ERC-721 có 4.
2. Lấy được ERC-1155 (event TransferSingle và TransferBatch).

```sql
-- sql/07c_e_token.sql
CREATE OR REPLACE TABLE `{P}.ethhg.e_token` AS
WITH lg AS (
  SELECT transaction_hash, log_index, address AS token_address, topics, data,
         block_timestamp, block_number,
         CASE
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 3 THEN 'erc20'
           WHEN topics[SAFE_OFFSET(0)] = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc721'
           WHEN topics[SAFE_OFFSET(0)] IN (
                '0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62',  -- TransferSingle
                '0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb')  -- TransferBatch
                AND ARRAY_LENGTH(topics) = 4 THEN 'erc1155'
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
         CONCAT('0x', SUBSTR(IF(std = 'erc1155', topics[SAFE_OFFSET(2)], topics[SAFE_OFFSET(1)]), 27)) AS src,
         CONCAT('0x', SUBSTR(IF(std = 'erc1155', topics[SAFE_OFFSET(3)], topics[SAFE_OFFSET(2)]), 27)) AS dst,
         IF(std = 'erc721', topics[SAFE_OFFSET(3)], data) AS amount_hex  -- giải mã hex ở Bước 9
  FROM lg WHERE std IS NOT NULL
)
SELECT p.* FROM parsed p
JOIN `{P}.ethhg.node_set` n1 ON p.src = n1.address
JOIN `{P}.ethhg.node_set` n2 ON p.dst = n2.address;
```

> Trước khi chạy, kiểm chứng lại 3 topic hash bằng keccak256 của chữ ký event:
> ```python
> from eth_utils import keccak
> for s in ["Transfer(address,address,uint256)",
>           "TransferSingle(address,address,address,uint256,uint256)",
>           "TransferBatch(address,address,address,uint256[],uint256[])"]:
>     print(s, "0x" + keccak(text=s).hex())
> ```

**Lưu ý về mint và burn:** các event mint/burn có một đầu là địa chỉ 0x0. Vì 0x0 không nằm trong `node_set`, các event này tự bị loại khỏi danh sách cạnh. Nếu cần, đếm riêng số lần mint/burn làm thuộc tính node ở bước tính đặc trưng.

---

### Bước 8 — Thuộc tính node từ on-chain

**8a. Thông tin contract** (quét toàn bảng `contracts`; dry-run trước):

```sql
-- sql/08a_contract_info.sql
CREATE OR REPLACE TABLE `{P}.ethhg.contract_info` AS
SELECT c.address, c.bytecode, c.function_sighashes, c.is_erc20, c.is_erc721,
       c.block_timestamp AS created_at,
       STARTS_WITH(c.bytecode, '0xef0100') AS is_7702_delegation
FROM `{SRC}.contracts` c
JOIN `{P}.ethhg.node_set` n USING (address)
WHERE c.block_timestamp < TIMESTAMP('{T1}')
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1;
```

**8b. Thời điểm xuất hiện đầu tiên trên toàn lịch sử.** Cột này cần cho phép chia inductive theo thời gian. Đây là truy vấn lịch sử, có chi phí cao nhất SOP; xem kết quả dry-run trước khi chạy. Nếu quá đắt, bỏ nhánh `traces` và ghi rõ hạn chế vào manifest.

```sql
-- sql/08b_first_seen.sql
CREATE OR REPLACE TABLE `{P}.ethhg.first_seen` AS
WITH h AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T1}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T1}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.token_transfers`
    WHERE block_timestamp < TIMESTAMP('{T1}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.traces`
    WHERE block_timestamp < TIMESTAMP('{T1}') AND trace_address IS NOT NULL
      AND status = 1 AND (value > 0 OR trace_type = 'create')
)
SELECT n.address, MIN(h.ts) AS first_seen_global
FROM `{P}.ethhg.node_set` n JOIN h ON h.a = n.address
GROUP BY n.address;
```

**8c. Xuất toàn bộ ra GCS dạng Parquet và tải về máy.** Lặp lệnh sau cho các bảng `e_tx`, `e_internal`, `e_token`, `contract_info`, `first_seen`, `seeds`, `addr_activity` (chỉ phần thuộc `node_set`):

```sql
-- sql/08c_export_<bảng>.sql
EXPORT DATA OPTIONS (
  uri = 'gs://{BUCKET}/ethhg/v1/<bảng>/*.parquet',
  format = 'PARQUET', overwrite = true
) AS SELECT * FROM `{P}.ethhg.<bảng>`;
```

```bash
gcloud storage cp -r gs://<bucket>/ethhg/v1 ./raw/
```

**Kiểm tra:** số dòng đọc được bằng DuckDB phải bằng số dòng của bảng trên BigQuery. Ghi cả hai con số vào manifest.

---

### Bước 9 — Dựng đồ thị cục bộ (DuckDB / Python)

**9a. Nhóm methodId**
1. Xếp hạng methodId trong `e_tx` theo tần suất.
2. Lấy top-K methodId sao cho phủ ít nhất `METHOD_COVERAGE` tổng số lời gọi.
3. Tra chữ ký hàm qua cơ sở dữ liệu chữ ký công khai (4byte.directory, openchain/Sourcify). Chú ý một methodId có thể ứng với nhiều chữ ký trùng nhau.
4. Gán nhóm thủ công vào `maps/method_groups.csv` (cột `method_id, signature, group`). Các nhóm: `transfer`, `approve`, `swap`, `deposit_withdraw`, `nft_ops`, `other`. Ví dụ: `0xa9059cbb` = transfer(address,uint256), `0x095ea7b3` = approve(address,uint256). Mọi dòng đều phải kiểm chứng lại.
5. MethodId ngoài top-K được gán nhóm `other`.

**9b. Gán loại node.** Áp dụng quy tắc theo thứ tự ưu tiên; quy tắc đầu tiên khớp sẽ thắng.

| # | Điều kiện | Loại node |
|---|---|---|
| 1 | Có trong `maps/entity_labels.csv` (nhãn công khai: sàn, DEX, bridge, mixer) | `exchange` / `dex` / `bridge` / `mixer` |
| 2 | Không có trong `contract_info`, **hoặc** `is_7702_delegation = true` | `eoa` |
| 3 | Phát ra event ERC-1155 trong cửa sổ | `nft` |
| 4 | `is_erc721 = true` hoặc phát ra Transfer 4 topic | `nft` |
| 5 | `is_erc20 = true` hoặc phát ra Transfer 3 topic | `erc20` |
| 6 | Bytecode là minimal proxy EIP-1167 (bắt đầu bằng `0x363d3d373d3d3d363d73`) | Lấy loại của implementation (địa chỉ nằm ngay sau tiền tố trên) |
| 7 | Thuộc một cụm lớn khi gom theo hash của tập `function_sighashes` đã sắp xếp; cụm đã được đặt tên trong `maps/contract_clusters.csv` | Tên cụm (ví dụ `wallet_multisig`) |
| 8 | Còn lại | `contract_other` |

Ghi chú:
- `entity_labels.csv` lấy từ các bộ nhãn cộng đồng (ví dụ danh sách địa chỉ Tornado Cash công bố chính thức, các repo nhãn mở). Ghi nguồn và giấy phép của từng dòng.
- Ví nóng của sàn thường là EOA. Theo quy tắc 1, chúng được gán loại `exchange` và **không** thuộc tập node cần phân loại.
- Ghi cột `ntype_rule` để biết node được gán bởi quy tắc số mấy.
- **Ngưỡng bắt buộc:** `contract_other` phải dưới 50% tổng số contract. Nếu vượt, đặt tên thêm cụm ở quy tắc 7 rồi chạy lại.

**9c. Gán loại cạnh.**

| Bảng nguồn | Điều kiện | `etype` |
|---|---|---|
| `e_tx` | `is_create` | `create` |
| `e_tx` | `method_id IS NULL` | `eth_transfer` |
| `e_tx` | còn lại | `call_<group>` (theo `method_groups.csv`) |
| `e_internal` | `trace_type = 'create'` | `create` |
| `e_internal` | còn lại | `internal` |
| `e_token` | `std = 'erc20'` | `erc20_transfer` |
| `e_token` | `std IN ('erc721','erc1155')` | `nft_transfer` |

Một giao dịch chuyển token tạo ra **hai** cạnh khác nhau. Ví dụ:
- cạnh `call_transfer`: EOA gọi hàm của token contract;
- cạnh `erc20_transfer`: dòng token đi từ người gửi sang người nhận.

Đây là hai quan hệ khác nhau, cả hai đều được giữ.

**9d. Ghi đầu ra theo schema thống nhất.**

`edges.parquet`

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `edge_id` | int64 | |
| `src`, `dst` | string | Địa chỉ chữ thường |
| `etype` | string | Theo bảng 9c |
| `ts` | int64 | Unix giây |
| `block_number` | int64 | |
| `tx_hash`, `sub_id` | string | Cặp `(tx_hash, sub_id, etype)` là duy nhất |
| `value_eth` | float64 | ETH; với token, ghi giá trị đã chia decimals nếu có, ngược lại để null |
| `amount_raw` | string | Số nguyên đã giải mã từ hex (token) hoặc wei |
| `token_address` | string | Chỉ có ở cạnh token |
| `gas`, `gas_used`, `gas_price` | int64 | Null với cạnh token |
| `is_error` | bool | |
| `method_id` | string | |

`nodes.parquet`

| Cột | Ghi chú |
|---|---|
| `node_id`, `address` | |
| `ntype`, `ntype_rule` | Theo bảng 9b |
| `is_contract`, `created_at` | |
| `first_seen_global`, `first_seen_window`, `last_seen_window` | |
| `deg_window` | |
| `is_seed`, `is_hub` | |

`labels.parquet`: `address`, `label` (1 / null), `sources`, `in_seed`.

---

## 6. Ghi manifest

`run_sql.py` tự ghi mỗi lần chạy vào `runs.jsonl` (file, hash SQL, GB đã quét, job id, thời gian). Cuối quy trình, gộp các thông tin sau vào `manifest.json`:
- nguồn dữ liệu và ngày chạy;
- `T0`, `T1`, khoảng block;
- toàn bộ tham số (kể cả các lần chỉnh ở Bước 6);
- nguồn nhãn (URL, ngày tải, checksum);
- số dòng của từng bảng ở cả BigQuery và Parquet;
- tổng GB đã quét;
- hash của các file trong `maps/`.

---

## 7. Kiểm tra chất lượng (QC) — điền vào `qc_report.md`

| # | Kiểm tra | Ngưỡng đạt | Nếu không đạt |
|---|---|---|---|
| 1 | Mọi địa chỉ khớp regex `^0x[0-9a-f]{40}$` | 100% | Tìm bước làm sai định dạng |
| 2 | Mọi `ts` nằm trong `[T0, T1)` | 100% | Kiểm tra điều kiện lọc thời gian |
| 3 | `(tx_hash, sub_id, etype)` không trùng | 0 dòng trùng | Kiểm tra lại các JOIN |
| 4 | Số trace gốc trong một ngày ≈ số giao dịch trong ngày đó (Bước 3) | Lệch < 1% | Sửa cách nhận diện trace gốc |
| 5 | Số node | 1–3 triệu | Quay lại Bước 6 |
| 6 | `contract_other` / tổng contract | < 50% | Thêm cụm ở 9b |
| 7 | Số seed phishing; tỉ lệ lớp trong seed và tỉ lệ tự nhiên (Bước 4) | Báo cáo cả hai | — |
| 8 | **Đối chiếu tay với Etherscan web:** 20 địa chỉ ngẫu nhiên (10 phisher, 10 không nhãn); so số giao dịch thường, internal và token trong cửa sổ | Thiếu ≤ 20% ở mỗi loại | Rà điều kiện lọc; nếu không sửa được, thu hẹp cửa sổ (theo bảng rủi ro của doc) |
| 9 | Phân bố `etype` và `ntype` | Không loại nào chiếm hơn 90% | Xem lại cách nhóm |
| 10 | Mọi node xuất hiện ở ít nhất 1 cạnh | 100% | Loại node cô lập, ghi lý do |
| 11 | Số node có `is_7702_delegation = true` | Báo cáo | — |

Mentor duyệt `qc_report.md` trước khi bàn giao.

---

## 8. Xử lý sự cố

| Tình huống | Cách xử lý |
|---|---|
| Dry-run báo quét quá lớn | Thu hẹp cửa sổ, hoặc kiểm tra xem điều kiện `block_timestamp` có thật sự là hằng số (để BigQuery lọc được phân vùng) |
| Lỗi location khi JOIN | Dataset `ethhg` và bucket phải ở US |
| Số nhãn rơi vào cửa sổ quá ít (dưới vài trăm) | Chọn lại cửa sổ ở Bước 2; cân nhắc mở rộng lên 18–24 tháng (cần mentor duyệt) |
| Hop 2 bùng nổ số node | Giảm `HOP2_PERMILLE`, rồi đến `HUB_DEG` |
| Cột không tồn tại | Chạy lại `00_schema.sql`, sửa SQL và ghi thay đổi vào manifest |
| Export ra nhiều file nhỏ | Bình thường (wildcard `*` bắt buộc khi dữ liệu > 1 GB); DuckDB đọc được bằng glob |
| Proxy contract bị xếp sai loại | `function_sighashes` của proxy không phản ánh implementation; xử lý ở quy tắc 6 và báo cáo số proxy còn lại |

---

## 9. Bàn giao cho bước sau

Phần sau không thuộc SOP này, nhưng phải tuân thủ các ràng buộc dưới đây:
1. **26 đặc trưng EOA** (theo KGBERT4Eth) và đặc trưng contract: tính lại tại từng mốc t*, chỉ dùng cạnh có `ts ≤ t*`.
2. **Chia tập 70/10/20** theo `first_seen_global`; mỗi tài khoản chỉ thuộc một tập. Tập phát triển cắt từ đoạn đầu của train. Thêm một lượt chia theo thành phần liên thông.
3. Thực hiện đầy đủ danh sách kiểm tra rò rỉ trong Mục 6.2 của bản đề xuất.
4. Chuyển dữ liệu sang `HeteroData` để dùng với thư viện H2GB.
5. Đo heterophily (Bước 0, cổng G0).

---

## Phụ lục A — `run_sql.py`

```python
import json, sys, hashlib, pathlib, datetime, yaml
from google.cloud import bigquery

cfg = yaml.safe_load(open("config.yaml"))
client = bigquery.Client(project=cfg["project"], location="US")
params = {**cfg["params"], "P": cfg["project"], "BUCKET": cfg["bucket"]}

def run(path: str, ask: bool = True):
    sql = pathlib.Path(path).read_text().format(**params)
    dry = client.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    gb = dry.total_bytes_processed / 1e9
    print(f"{path}: sẽ quét {gb:,.1f} GB")
    if ask and input("Chạy? [y/N] ").strip().lower() != "y":
        return
    cap = int(dry.total_bytes_processed * 1.2) + 10**9
    job = client.query(sql, job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap))
    job.result()
    rec = {
        "file": path,
        "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
        "gb_processed": gb,
        "gb_billed": (job.total_bytes_billed or 0) / 1e9,
        "job_id": job.job_id,
        "finished_at": datetime.datetime.utcnow().isoformat() + "Z",
    }
    with open("runs.jsonl", "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("xong:", rec)

if __name__ == "__main__":
    for p in sys.argv[1:]:
        run(p)
```

Mỗi file SQL chỉ chứa **một** câu lệnh, để dry-run trả về đúng dung lượng sẽ quét.

## Phụ lục B — Thứ tự chạy

| Bước | File | Cổng duyệt |
|---|---|---|
| 0 | `00_schema.sql` | |
| 1 | (Python) chuẩn hoá nhãn, `bq load` | |
| 2 | `02a_label_density.sql`, `02b_block_range.sql` | **Mentor: cửa sổ** |
| 3 | `03_ev_window.sql` | |
| 4 | `04a_contract_addrs.sql`, `04b_addr_activity.sql` | |
| 5 | `05a_count_pos.sql`, `05b_seeds.sql` | |
| 6 | `06a_hop1.sql`, `06b_hop2.sql` | **Mentor: quy mô** |
| 7 | `07a_e_tx.sql`, `07b_e_internal.sql`, `07c_e_token.sql` | |
| 8 | `08a_contract_info.sql`, `08b_first_seen.sql`, `08c_export_*.sql` | |
| 9 | (DuckDB/Python) dựng đồ thị | |
| QC | `qc_report.md` | **Mentor: QC** |
