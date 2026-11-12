# Nhật ký thực hiện EthHG: SOP và xử lý dữ liệu BigQuery

| Mục | Nội dung |
|---|---|
| Cập nhật | 04/11/2026 |
| SOP hiện hành | `SOP_crawl_EthHG_v0.4-bq.md` |
| Project | `project-f616f6ea-ee60-4853-ab8` (gói dùng thử, location US) |
| Trạng thái | Xong Bước 0–2 và phần chuẩn bị của Bước 3a, 5. **Chưa chạy cả năm từ Bước 3b trở đi** |

## 1. Tóm tắt

**Việc tiếp theo:** đưa `token_whitelist_extra_additions.csv` lên server, tạo lại whitelist và chạy lại Bước 3a theo quy tắc mới, rồi chạy tiếp Bước 3–5 cho năm 2023. `ethhg_main`, `ethhg_oot2024` và bucket hiện vẫn trống, nên chưa có đồ thị EthHG.

| Đã có | Chưa có |
|---|---|
| Nhãn: 10.262 `phish`, 6.492.214 `poisoning` | Nhãn SPN (chờ tác giả cấp quyền) |
| Cửa sổ chính đã chốt: 01–12/2023 | Bảng cạnh, seed, `node_set` của cả năm |
| Whitelist 6.149 token; `fake_tokens` trên BigQuery vẫn là danh sách cũ 97.896 token | `fake_tokens` theo quy tắc mới |
| `entity_labels.csv`: 10.371 địa chỉ | `method_groups.csv`, `contract_clusters.csv`, script Bước 9 |
| 49 file SQL, chạy thử một ngày đạt từ Bước 3 đến 8a | `08b` và xuất dữ liệu mới dry-run |
| | `manifest.json`, `qc_report.md` |

Đã quét **326,9 GB qua 81 job** trong tháng 11/2026, dưới mức miễn phí 1 TB/tháng. Chưa đối chiếu trên trang billing.

**Quyết định đã chốt (04/11/2026):** cửa sổ 01–12/2023; OOT 2024 tạm hoãn; điền `entity_labels.csv` trước Bước 5.

---

## 2. Diễn biến

### 03/11/2026

| # | Việc | Kết quả |
|---|---|---|
| 1 | Đọc SOP v0.2 và rà dữ liệu trên server | Dữ liệu chưa đủ: không có internal tx, logs, contracts, SPN; không có công cụ Google Cloud |
| 2 | Gom dữ liệu Ethereum về `Dataset/` | 24 file, khoảng 12,7 GB, dùng liên kết cứng để script cũ vẫn chạy; ghi trong `Dataset/MANIFEST.csv` |
| 3 | Tìm lộ trình miễn phí | Kiểm định bộ công khai của AWS và chạy thử DuckDB 2 ngày; pipeline này nay ở `aws_pipeline/` |
| 4 | Chuyển sang BigQuery khi có gói dùng thử | BigQuery có sẵn cột contract và `value` chính xác tới wei, nên thành nguồn chính |
| 5 | Kiểm tra SOP v0.3-bq (hai cửa sổ, ScamSniffer, poisoning, lọc cạnh rác) | Kết luận chưa thực thi được; phát hiện 8 lỗi và vấn đề nhãn OOT |
| 6 | Xác nhận BigQuery truy cập được, kiểm tra schema | Đủ mọi cột cần dùng; dry-run sát với ước tính chi phí |
| 7 | Tách pipeline AWS, viết 46 file SQL, config và script | Bộ chạy BigQuery riêng trong `sql/`, `scripts/` |
| 8 | Tạo dataset, bucket; kiểm tra độ đầy đủ của dữ liệu | Đạt, xem Mục 4 |
| 9 | Dựng whitelist và token giả | Thu hẹp định nghĩa token giả sau khi đo trên 2 ngày |
| 10 | Tải và trích nhãn poisoning, dựng `labels.csv`, tải lên BigQuery | 6.502.476 dòng |
| 11 | Chạy `02a`, `02b`, tính các cửa sổ ứng viên | Mật độ nhãn đo trên toàn chuỗi; đề xuất 01–12/2023 |
| 12 | Chạy thử một ngày 15/06/2023 | Đạt, xem Mục 5; dataset thử đã xoá |
| 13 | Viết SOP v0.4-bq | Giữ nguyên bản v0.3-bq |

### 04/11/2026

| # | Việc | Kết quả |
|---|---|---|
| 14 | Ghi quyết định vào config và SOP | `T0`, `T1` đã điền; block 16.308.190–18.908.894 (`02d`) |
| 15 | Dựng và tải `entity_labels.csv` | 10.371 địa chỉ; đo độ phủ |
| 16 | Chạy `03a_qc_fake_top` | Top 200 token giả theo số lượt chuyển năm 2023 |
| 17 | Đưa GALA v1 vào whitelist, tạo lại `fake_tokens` | GALA v1 là token thật, đứng đầu danh sách với 605.028 lượt chuyển |
| 18 | Tạo file soát tay `qc/fake_top_review.csv` | 79 token ưu tiên cao, 120 ưu tiên thấp |
| 19 | Thêm nội dung đề xuất vào SOP | Mục 11: phần 6.1, 6.6, C2 |
| 20 | Người dùng soát top 199 và viết lại `03a_fake_candidates`, `03a_fake_tokens`, `03a_qc_fake_top` | Token giả xác định theo hành vi trong cửa sổ; số liệu soát do người dùng báo, bản soát chưa có trên server |
| 21 | Thêm `FAKE_MAX_INITIATORS`, `FAKE_MAX_SELF_SHARE` vào hai config, cập nhật SOP | Các bước sau chỉ JOIN qua `address`, không cần đổi. Dry-run `03a_fake_candidates`: 128,7 GB. **Chưa chạy thật**, vì thiếu file bổ sung whitelist |

### 11/11/2026

| # | Việc | Kết quả |
|---|---|---|
| 22 | Phân rã 2.620 phisher EOA của 2023 theo nguồn nhãn, tháng hoạt động đầu tiên (02a, từ 2021) và cạnh sạch trên giao dịch thường (`sql/02e_phish2023_breakdown.sql`, 55,2 GB) | ScamSniffer 2.498, MulDiGraph/B4E 122, cả hai 0. Đầu tiên trước 2022: 87; từ 2022: 2.533. Còn cạnh sạch (bỏ nhận value 0/dust): **2.612/2.620**; 8 địa chỉ không còn. Kết quả: `qc/02e_phish2023_breakdown_ethhg_main.{json,csv}`. Trước khi chạy, tháng 11 đã tính phí 584,1 GB theo `INFORMATION_SCHEMA` |

### 12/11/2026 (theo `EthHG_Kế hoạch thống nhất.md` và SOP v0.4 bản sửa 11/11)

| # | Việc | Kết quả |
|---|---|---|
| 23 | Thêm `COHORT_START` vào hai config (`main` 2022-01-01, `oot2024` 2023-01-01) | `run_sql.py` điền được tham số cho `02e`, `05a`, `05b` |
| 24 | Viết `02e` thành hai file: `02e_label_breakdown_addr.sql` (quét, lưu theo địa chỉ vào `ethhg_main.label_breakdown_addr`) và `02e_label_breakdown.sql` (gộp). Chuỗi nguồn khớp `labels.sources` (`muldi`, `b4e`, `scamsniffer`) | Logic giống SOP; thêm cột chỉ tính EOA vì contract không làm seed |
| 25 | Chạy `02e` (245,3 GB + 0,01 GB) | `fresh` có giá trị: **2.647** (EOA 2.499) ≥ 1.500, nên theo quy tắc áp cohort `2022-01-01`. **Chờ mentor duyệt.** Kết quả: `qc/label_breakdown.csv` |
| 26 | Viết `04c_first_seen_pre.sql`; sửa `05a` (thêm `source_group`, `eoa_usable_cohort`, `eoa_legacy_dropped`), `05b` (điều kiện cohort trong CTE `eoa`), `08b` (đọc `04c`) | Cả bốn qua dry-run trên dataset tạm có bảng rỗng (đã xoá). `04c` quét 978 GB; ba file còn lại gần như không tốn phí. Bản cũ được lưu ngoài repo |
| 27 | Bổ sung 12 sàn vào `05_entity_labels.py`, sửa mẫu `pay\b` thành `\bpay\b`, tạo lại và tải `entity_labels` | 10.371 → **10.501** địa chỉ (+130 `exchange`), không địa chỉ nào bị bớt hay đổi loại; 11/100 hub được gắn nhãn. 89 hub còn lại ở `qc/05q_unlabeled_hubs_review.csv` |
| 28 | Mục 1f: soát nhóm Phish/Hack trong hai repo nhãn | Không dùng được: `take-action` là nạn nhân (Multichain, Sorbet), `*-exploit` là hack, chỉ 30 thẻ `Fake_Phishing`. Không cần suy ngày từ commit |
| 29 | Soát top 200 token giả | **Chưa làm lại.** Người dùng đã soát top 199 ngày 04/11, nhưng `token_whitelist_extra_additions.csv` và `fake_top_review_reviewed.csv` vẫn chưa có trên server |

**Lệch giữa SOP và mã (đã xử lý, xem #30):** Bước 3a của SOP bản sửa 11/11 quay về định nghĩa token giả chỉ theo ký hiệu, trong khi `sql/` và hai config theo quy tắc hành vi ngày 04/11. Người dùng xác nhận bản `sql/` là đúng: bản sửa 11/11 được dựng từ một file v0.4 cũ hơn bản trên server.

| # | Việc | Kết quả |
|---|---|---|
| 30 | Khôi phục các đoạn bị quay về bản cũ trong SOP. Bản trên server trước 11/11 không còn trên đĩa (lịch sử VS Code chỉ có hai bản 11/11), nên được dựng lại từ các lần đọc file trong transcript các phiên 03–06/11. Mọi đề mục khớp số dòng của bản gốc. Diff với bản 11/11 (`T5I4.md` trong lịch sử VS Code) | Khôi phục 13 chỗ. Dòng #13 cũ của bảng thay đổi được đánh số **12a** để không trùng #13–#18 của 11/11. Các chỗ còn lại: ngoại lệ `03a_fake_candidates` ở Mục 1, câu "Chưa kiểm tra", dòng `shared`, hai tham số `FAKE_MAX_*`, **toàn bộ 3a** (kể cả bảng điểm chờ quyết định), 7f bước 3 và 5, mục token giả của Bước 10, QC #18, Mục 10 mục 3 (và thêm mục 11–12 về AUPRC theo tháng, C2), **toàn bộ Mục 11** (6.1, 6.6, C2), dòng 3a ở Phụ lục. Trong 3a, tham chiếu `08b` đổi thành `04c` theo thay đổi #17. Mọi thay đổi 11/11 khác giữ nguyên. Bản SOP trước khi khôi phục được lưu ngoài repo |
| 31 | Chạy lại 3a theo quy tắc hành vi: `03a_fake_candidates` (128,9 GB), `03a_fake_tokens`, `03a_qc_fake_top`. Danh sách cũ lưu ở `ethhg_shared.fake_tokens_symbol_rule_0411` | **4.556 token giả** (5,44 triệu lượt chuyển), 13.710 ứng viên hoạt động. Top 200: 199 trùng bản soát 04/11, 117 `is_fake`, khớp số token đầu độc của bản soát. **Chưa có 68 địa chỉ whitelist** vì file vẫn chưa có trên server |
| 32 | Soát phần token mới | 1 token mới trong top 200 (MC "Memecoin", hạng 200, có người dùng thật, nhóm mạo danh). Phần đuôi: 9 token có thể lọt lưới (ZRO "LayerZero", WETH giả...) và 31 token sao chép ký hiệu. Danh sách: `qc/03a_fake_review_1112.csv`, cột `verdict` chờ soát tay |
| 33 | Thêm 17 hub vào `entity_labels` qua `maps/entity_labels_extra.csv` (script gộp) và tải lên | 10.518 địa chỉ; loại mới `infra` (10) và `service` (5); Bước 9b quy tắc 1 đã thêm hai loại này |
| 34 | Chạy 3b–3e và `03q_*` (1.776 GB) | 436 triệu event token, 1 `unparsed`. Cạnh token rác **10,03%**, vừa vượt ngưỡng cảnh báo (airdrop 4,8%, zero 4,0%, fake 1,25%); tx rác 0,46% |
| 35 | Chạy 4a, 4b (172 GB) và 4c (980,8 GB) | 55,5 triệu địa chỉ (45,7 triệu EOA); 16,5 triệu có hoạt động trước 2023. Chạy thử `05a` (7 GB, chỉ đếm): **2.530 phisher EOA trong cohort** (ScamSniffer 2.496, MulDiGraph/B4E 34). `N_NEG` chưa điền |

**Chi phí tháng 11 sau #35:** 4.035 GB tính phí, tức khoảng $23 nếu tính cả phần miễn phí; khoảng $17 vượt mức 1 TB miễn phí. Riêng 12/11 tốn khoảng 3,15 TB.

**Lưu ý về điểm chờ quyết định của 3a:** `03c` và `04c` đã chạy trước khi mentor quyết định điểm 1 (14 token mạo danh, có thêm MC) và điểm 2 (`04c` dùng danh sách token giả theo cửa sổ). Nếu mentor muốn danh sách chặn, hoặc thêm 68 địa chỉ whitelist, phải chạy lại từ `03a_fake_candidates` hoặc `03c` đến hết `04c`, tốn khoảng 2,6 TB (~$15).

**Chi phí tháng 11** sau các lần chạy trên: khoảng 885 GB tính phí, còn khoảng 115 GB trong 1 TB miễn phí. Bước 3a (128,7 GB) và `04c` (978 GB) sẽ vượt mức miễn phí.

---

## 3. Dữ liệu đã đưa lên BigQuery

### Nhãn

| Nguồn | Loại | Địa chỉ hợp lệ | Phiên bản | Giấy phép |
|---|---|---:|---|---|
| MulDiGraph | `phish` | 1.165 | Có sẵn | Chưa xác minh |
| B4E | `phish` | 5.651 (từ 7.067 dòng) | Có sẵn | Chưa xác minh |
| ScamSniffer | `phish` | 4.599 | Commit `9b076e5` | GPL-3.0 |
| Tsuchiya et al. | `poisoning` | 6.492.214 | KiltHub 29212703, MD5 khớp | CC BY-NC-ND 4.0 |

- Sau khi hợp: **10.262 `phish`, 6.492.214 `poisoning`**, không địa chỉ nào thuộc cả hai loại.
- Địa chỉ `0x0` đã bị loại khỏi nhãn poisoning. 561 địa chỉ vừa là lookalike vừa là nạn nhân vẫn giữ nhãn `poisoning`.
- Danh sách ScamSniffer không thêm địa chỉ nào sau commit đầu tiên 02/12/2023, chỉ bớt 6.

### Các bảng trong `ethhg_shared`

| Bảng | Nội dung |
|---|---|
| `labels` | Nhãn đã hợp, 6.502.476 dòng |
| `label_month_activity` | Địa chỉ có nhãn hoạt động theo tháng, 2021–2024 |
| `label_contracts` | Địa chỉ có nhãn là contract |
| `token_whitelist` | 6.149 token |
| `fake_tokens` | 97.896 token theo quy tắc cũ, sẽ được thay khi chạy lại Bước 3a |
| `entity_labels` | 10.371 địa chỉ: 9.287 `dex`, 694 `exchange`, 336 `bridge`, 54 `mixer` |
| `exclude_empty` | Bảng rỗng, dùng cho cửa sổ chính |

### Mật độ nhãn và cửa sổ

| Cửa sổ | Tổng trượt | Phisher EOA | Phisher OOT sau loại trừ |
|---|---:|---:|---:|
| **01–12/2023 (đã chốt)** | **8.339** | **2.620** | 113 |
| 12/2022–11/2023 | 8.509 | 2.729 | 109 |
| 01–12/2022 | 4.105 | 1.446 | 646 |
| 01–12/2021 | 1.566 | 687 | 807 |

Trong 2023, 94–98% phisher hoạt động mỗi tháng đến từ ScamSniffer. Số này chỉ đếm giao dịch thường. Chi tiết nằm ở `qc/label_density.csv` và `qc/window_candidates.csv`.

---

## 4. Kiểm chứng dữ liệu BigQuery

| Kiểm tra | Kết quả | File |
|---|---|---|
| Schema | Đủ mọi cột SOP cần | Chạy trực tiếp, không lưu file |
| Số giao dịch theo tháng so với `blocks.transaction_count` | Khớp 48/48 tháng 2021–2024, tổng 1.683.197.266; block liên tục | `qc/00b_completeness_ethhg_main.json` |
| Trace gốc so với số giao dịch | Khớp tuyệt đối ở 15/06/2021 (1.224.101) và 15/06/2024 (1.137.118) | `qc/00c_root_trace_ethhg_main.json` |
| Topic hash của 3 event | Khớp keccak256 | Kiểm tra khi làm pipeline AWS |
| Token thật không bị xếp giả | USDT, USDC, DAI, WETH không có trong bảng giả ở lần kiểm tra trước khi thu hẹp định nghĩa; script dừng nếu thiếu chúng trong whitelist | `scripts/03_token_whitelist.py` |

---

## 5. Kết quả chạy thử một ngày (15/06/2023)

Chạy từ Bước 3 đến 8a trên dataset tạm, 81 GB, sau đó đã xoá dataset. Log nằm ở `qc/pilot_2023-06-15/`.

| Chỉ số | Kết quả |
|---|---|
| Seed → hop 1 → tổng node | 16.160 → 33.499 → 67.023 |
| `e_tx`, `e_internal`, `e_token` | 279.185, 254.490, 388.067 dòng; không trùng khoá |
| Địa chỉ trong `e_token` | Đúng định dạng 100% |
| Event `unparsed` | 0 |
| Cạnh rác trong `ev_window` phần token | 11,6% (fake 5,8%, zero 3,6%, airdrop 2,2%) |
| Seed là hub | 1, bậc 5.225 |
| Nhãn poisoning hoạt động trong ngày / nằm trong `node_set` | 1.977 / 86 |
| Cạnh `poison_lookalike` | 88 |

- Không suy ra được quy mô cả năm từ một ngày, vì bậc của node tăng theo độ dài cửa sổ.
- Tỉ lệ cạnh rác 11,6% đã vượt ngưỡng cảnh báo 10% của SOP, nên phải xem lại khi có số cả năm. Pilot chạy trước khi đưa GALA v1 vào whitelist.

---

## 6. Vấn đề đã phát hiện và cách xử lý

| Vấn đề | Bằng chứng | Xử lý |
|---|---|---|
| Token list viết hoa thường lẫn lộn | Uniswap có 483/484 địa chỉ mixed-case | Đưa về chữ thường trong `03_token_whitelist.py` |
| Định nghĩa token giả quá rộng | Gắn cờ 4,5–5,5% lượt chuyển trên 2 ngày; có `SLP`, `BPT` là symbol LP | Chỉ lấy symbol của list Uniswap làm mục tiêu; còn 0,4–0,7% |
| GALA v1 thật bị xếp giả | 104.682 người gửi; Kraken, Gemini xác nhận là token cũ, nâng cấp 15/05/2023 | Thêm vào `token_whitelist_extra.csv` |
| Hop 1 không chặn hub | Pilot có seed bậc 5.225 | Seed là hub vào đồ thị nhưng không mở rộng |
| ERC-1155 bị bỏ sót khi mở rộng | 23.816 event/ngày | Bảng `token_events` từ `logs` dùng chung |
| Kẻ poisoning nằm ngoài đồ thị | 86/1.977 nhãn trong `node_set` | `deg_junk` đo trên toàn cửa sổ; thêm `07h`. Việc đưa lookalike vào đồ thị để mentor quyết định |
| Quy trình chỉnh ngưỡng 7f sai | Bước 4–7c phụ thuộc `ev_clean` | Chạy lại từ Bước 3 đến hết 7h |
| `first_listed` không dùng được | Mọi địa chỉ ScamSniffer đều có từ commit đầu tiên | Để trống, bỏ Bước 1b |
| OOT 2024 không có phisher mới | Xem Mục 3 | Tạm hoãn |
| `08b` quét cột `input` rất nặng | Dry-run 1.965 GB chỉ riêng nhánh tx tới hết 2024 | Thay bằng `receipt_gas_used > 21000` |
| Nhãn thực thể lẫn rác | Nhóm `bilaxy` có thẻ "Binance Dep:" | Với sàn, tên thẻ phải chứa tên sàn; có 9 địa chỉ đối chứng |
| Nhãn poisoning có `0x0` | Trích từ dump | Loại trong `01_build_labels.py` |

### Sự cố khi thực hiện

| Sự cố | Ảnh hưởng | Xử lý |
|---|---|---|
| Lệnh đọc ngân sách bị treo | Chưa xác nhận được budget alert | Dừng lệnh, không bật thêm API |
| `pkill` khớp cả chuỗi trong lệnh của chính nó | Lần ghi SQL đầu không chạy | Chạy lại, không dùng `pkill` |
| Truy vấn kiểm tra seed cô lập lỗi cú pháp, dataset thử đã xoá | **Phép kiểm tra này chưa làm được** | QC #10 kiểm tra lại trên dữ liệu thật |
| `08a` vượt chốt `--max-gb 60` của pilot | Chốt hoạt động đúng | Xem dry-run rồi chạy với mức 110 GB |

---

## 7. Chi phí

| Hạng mục | Job | GB tính phí |
|---|---:|---:|
| Kiểm tra độ đầy đủ (`00b`, `00c`) | 2 | 14,1 |
| Mật độ nhãn (`02a`, `02b`, `02d`) | 3 | 168,0 |
| Token giả và danh sách soát (`03a`, `03a_qc_fake_top`) | 4 | 46,0 |
| Độ phủ nhãn thực thể (`05q_*`) | 2 | 12,9 |
| Bảng rỗng (`01_exclude_empty`, `01b`) | 2 | 0 |
| Chạy thử một ngày | 21 | 81,0 |
| **Có trong log `runs_*.jsonl`** | **34** | **322,1** |
| Truy vấn kiểm tra chạy ngoài `run_sql.py` | 47 | 4,8 |
| **Tổng theo `INFORMATION_SCHEMA`** | **81** | **326,9** |

**Ước tính cho cả năm 2023:** khoảng 6 TB, tức $30–40, chưa gồm lưu trữ và phí tải về. Mỗi lần chạy lại Bước 3–7 tốn thêm khoảng $20–25. Đơn giá $6,25/TiB lấy từ nguồn bên thứ ba. `run_sql.py` dry-run trước mỗi lệnh và chặn mức quét vượt `--max-gb`.

---

## 8. Việc còn lại

| # | Việc | Người làm | Điều kiện |
|---|---|---|---|
| 1 | Đưa `token_whitelist_extra_additions.csv` và `fake_top_review_reviewed.csv` lên server; chạy lại Bước 3a (128,7 GB) | Người dùng đưa file, Claude chạy | Mentor quyết định 14 token mạo danh trước `03c` |
| 2 | Xác nhận ngày hết hạn gói dùng thử và budget alert | Người dùng | — |
| 3 | Gửi yêu cầu xin SPN | Người dùng | — |
| 4 | Chạy Bước 3b–5 cho năm 2023 | Claude | Sau việc 1 |
| 5 | Chạy Bước 6 rồi dừng ở cổng quy mô | Claude, mentor duyệt | Sau việc 4 |
| 6 | Chạy Bước 7; hiệu chỉnh ngưỡng cạnh rác 7f | Claude và người dùng, mentor duyệt | Sau việc 5 |
| 7 | Chạy Bước 8, tải dữ liệu về máy | Claude | Sau việc 6; trước hạn gói dùng thử ít nhất 2 tuần |
| 8 | Viết script Bước 9, gán tay `method_groups`, `contract_clusters` | Claude và người dùng | Sau việc 7 |
| 9 | QC, `manifest.json`, `qc_report.md` | Claude, mentor duyệt | Sau việc 8 |
| 10 | Phân tích AUPRC theo tháng và so sánh heterophily | Bước sau | Sau việc 9 |
| 11 | Xem lại OOT khi có nguồn nhãn mới của 2024 | Mentor | — |

### Rủi ro còn mở

- **Nhãn thực thể chưa đủ:** top 5.000 EOA chỉ có 137 địa chỉ có nhãn, phủ 32% hoạt động. Hub lớn chưa có nhãn nằm ở `qc/05q_unlabeled_hubs_ethhg_main.json`.
- **Giấy phép:** nhãn thực thể lấy gốc từ Etherscan, chưa xác minh điều khoản; ScamSniffer là GPL-3.0; bộ poisoning cấm bản phái sinh. Chỉ nên công bố script tái tạo.
- **Phụ thuộc một nguồn nhãn:** nhãn 2023 chủ yếu từ ScamSniffer và kết thúc ở 02/12/2023, nên cuối năm có thể thiếu nhãn.
- **Sao lưu:** server chỉ có một ổ đĩa, bản sao thứ hai phải đặt ngoài server.
- **Token giả theo cửa sổ:** `08b` quét lịch sử trước 2023 nhưng danh sách chỉ xét hành vi trong 2023, nên `first_seen_global` có thể sai; bảng nằm ở `ethhg_shared` nên chạy 3a với config khác sẽ ghi đè. Xem điểm chờ quyết định ở Bước 3a của SOP.
- **Tái lập:** bảng `tokens` công khai có thể thay đổi. Số token giả tăng từ 97.861 lên 97.896 giữa hai lần chạy, dù GALA v1 đã được bỏ ra; nguyên nhân có khả năng là bảng được cập nhật, nhưng chưa kiểm tra. Cần lưu bản xuất của `fake_tokens` vào manifest.

---

## 9. File liên quan

| Đường dẫn | Nội dung |
|---|---|
| `SOP_crawl_EthHG_v0.4-bq.md` | SOP hiện hành |
| `SOP_crawl_EthHG_v0.3-bq.md`, `SOP_crawl_EthHG_v0.2_bigquery.md` | Các bản trước |
| `config_main.yaml`, `config_oot2024.yaml` | Tham số |
| `sql/`, `scripts/` | Pipeline BigQuery |
| `labels/labels.csv`, `labels/raw/` | Nhãn đã hợp và file gốc |
| `maps/` | `token_whitelist.csv`, `token_whitelist_extra.csv`, `entity_labels.csv` |
| `qc/` | Kết quả kiểm tra, gồm `fake_top_review.csv` |
| `runs_ethhg_main.jsonl` | Log các lần chạy SQL |
| `aws_pipeline/` | Pipeline AWS + DuckDB dự phòng |
