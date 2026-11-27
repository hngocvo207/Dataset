# SOP — Thu thập dữ liệu và dựng đồ thị EthHG (BigQuery)

| Mục | Nội dung |
|---|---|
| Mã SOP | ETHHG-DATA-01 |
| Phiên bản | **v0.5-bq** (27/11/2026). Sửa từ v0.4-bq (04/11, chỉnh 11–12/11) theo bản kiểm chứng 27/11; Claude đóng vai mentor theo yêu cầu người dùng (PROCESS_LOG #53, quyết định D1–D10). Thứ tự chạy và ước tính GB: `RUNBOOK_v0.5.md` |
| Ngày | 04/11/2026; chỉnh 11/11, 12/11; **v0.5: 27/11/2026** |
| Dự án | H²-EthFormer — đóng góp C1 (dữ liệu và giao thức) |
| Project | `project-f616f6ea-ee60-4853-ab8`, dataset `ethhg_shared`, `ethhg_main`, `ethhg_oot2024`, bucket `project-f616f6ea-ee60-4853-ab8-ethhg` (location US) |
| Đầu ra | `graph/v1/main/`, `graph/v1/oot2024/` (mỗi thư mục gồm `nodes.parquet`, `edges.parquet`, `edges_clean.parquet`, `labels.parquet`), `manifest.json`, `qc_report.md` |

Toàn bộ SQL nằm trong `sql/`, mỗi file một câu lệnh. SOP chỉ dẫn tên file để hai nơi không lệch nhau.

## Quyết định đã chốt (04/11/2026)

| Nội dung | Quyết định |
|---|---|
| Cửa sổ chính | **01/01/2023 – 01/01/2024**, block 16.308.190–18.908.894 |
| OOT 2024 | **Tạm hoãn**. Không chạy Bước 10 cho tới khi có quyết định mới |
| `entity_labels.csv` | Điền trước khi chạy Bước 5 (đã có bản đầu, xem Bước 5) |
| Vai trò của MulDiGraph, B4E | Giữ hai vai trò tách biệt: (1) **benchmark độc lập**, dùng đồ thị gốc của chính chúng để tái lập baseline (RQ3); (2) **nguồn nhãn** cho EthHG-2023, nhưng chỉ cho địa chỉ thuộc cohort seed (dòng dưới) |
| Cohort seed | Seed dương **và** seed không nhãn đều phải có `first_seen_global ≥ COHORT_START` (mặc định `2022-01-01`). **Chờ xác nhận bằng số liệu `02e`** (Bước 2, mục 2e) |
| Báo cáo theo nguồn nhãn | Mọi kết quả trên EthHG báo cáo thêm theo `source_group` (ScamSniffer / MulDiGraph–B4E / cả hai) |
| SPN | **Bỏ hẳn** (tác giả không đồng ý chia sẻ, 11/2026). Phiên bản nhãn ghi `v1` |
| Gói dùng thử | Hết hạn tháng 02/2027; budget alert 50.000 VND. Bước 8c và tải về xong **chậm nhất 15/01/2027** |

Số liệu làm căn cứ, đo trên BigQuery (`02a`, chỉ giao dịch thường; 2021–2024):

**1. Cửa sổ chính.**

| Cửa sổ | Tổng trượt 12 tháng | Phisher EOA | Seed nếu tỉ lệ 1:100 | Phisher OOT còn dùng được sau loại trừ |
|---|---:|---:|---:|---:|
| **01/2023 – 12/2023** | **8.339** | **2.620** | **264.620** | **113** |
| 12/2022 – 11/2023 (tổng lớn nhất) | 8.509 | 2.729 | 275.629 | 109 |
| 06/2022 – 05/2023 | 6.594 | 2.359 | 238.259 | 354 |
| 01/2022 – 12/2022 | 4.105 | 1.446 | 146.046 | 646 |
| 01/2021 – 12/2021 (ví dụ của v0.3-bq) | 1.566 | 687 | 69.387 | 807 |

Hai cửa sổ đầu chênh nhau 2%, nên theo quy tắc ưu tiên cửa sổ muộn hơn, chọn 01–12/2023. Cửa sổ này cũng kết thúc ngay trước OOT.

**2. Lý do hoãn OOT 2024.** Với cửa sổ đã chốt, OOT chỉ còn khoảng **113 phisher**, và đều không phải kẻ mới xuất hiện trong 2024:
- 870 phisher EOA có hoạt động trong 2024, nhưng phần lớn đã là seed của cửa sổ chính nên bị `EXCLUDE_TABLE` loại.
- Danh sách địa chỉ của ScamSniffer **không thêm địa chỉ nào từ commit đầu tiên (02/12/2023) đến nay**, chỉ bớt 6. Số phisher hoạt động giảm liên tục từ 301 (01/2024) xuống 104 (12/2024).

Do đó OOT hiện tại **không đo được** hành vi phishing mới của 2024.

Các phương án để xem xét khi mở lại OOT:

| Phương án | Ưu điểm | Nhược điểm |
|---|---|---|
| A. Tìm thêm nguồn nhãn có địa chỉ mới của 2024 (khuyến nghị) | Giữ đúng mục tiêu ban đầu | Chưa có nguồn cụ thể; phải kiểm định |
| B. Giữ OOT, đổi mục tiêu thành "tài khoản đã bị gắn cờ còn hoạt động" | Chạy được ngay | Không được kết luận về thay đổi hành vi; chỉ khoảng 113 dương |
| C. Chọn cửa sổ chính sớm hơn, ví dụ năm 2022 | OOT có khoảng 646 dương | Cửa sổ chính mất gần một nửa số dương; dương OOT vẫn là nhãn cũ |
| D. Bỏ OOT, chỉ chia theo thời gian trong cửa sổ chính | Đơn giản, tiết kiệm khoảng một nửa chi phí | Mất kiểm tra ngoài thời gian |

---

## Thay đổi so với v0.4-bq (27/11/2026, Claude vai mentor; PROCESS_LOG #53)

| # | Vấn đề ở v0.4 | Bằng chứng | Cách sửa ở v0.5 | Mục |
|---|---|---|---|---|
| D1 | Tuổi tài khoản tính khác nhau trước và sau T0: `04c` tính cả nhận ETH dust, nhận token airdrop ngoài whitelist, giao dịch thất bại (nhánh tx không lọc `receipt_status`), lời gọi value 0 có calldata tới EOA; trong cửa sổ chỉ tính cạnh sạch | 6,73 triệu địa chỉ có mốc sớm nhất trước 2023 là một lần nhận token (Bước 4c, 12/11) | `04d_first_active.sql`: một định nghĩa cho toàn lịch sử tới T1 (gửi giao dịch; nhận ETH ≥ `DUST_ETH` thành công; tạo contract, kể cả do EOA tạo trực tiếp qua `receipt_contract_address`; nhận internal ETH ≥ dust; nhận token whitelist). `first_seen_global = LEAST(first_active, first_seen_window)`. `05q_age_def_compare` so hai định nghĩa | 4d, 5, 8b |
| D2 | 56 seed là hub không được mở rộng: cạnh của chúng trong đồ thị chỉ còn tới node vào qua đường khác, nên có thể cô lập (QC #10) và có bậc rất nhỏ so với bậc thật > 5.000 | `06a` bản cũ; `06c`: `hub_seeds_not_expanded` = 56 | Mở rộng tất định tối đa `HUB_SEED_CAP` = 1.000 láng giềng; các node này không vào frontier hop 2. Cột `is_hub_seed`, `via_hub_sample_only` | 6 |
| D3 | `first_listed` để trống cho mọi nguồn | `blacklist/archive/` của commit ScamSniffer có địa chỉ theo ngày từ 2022-05-31 tới 2023-01-09: 718/4.599 nhãn có ngày | `01c_scamsniffer_first_listed.py`, `01_build_labels.py` điền `first_listed`; `labels.parquet` có `listed_before_t0`; `05q_first_listed_seeds` | 1b, 9f, 10 |
| D4 | Mục 10 chỉ giới hạn 26 đặc trưng ở `ts ≤ t*`; nhiều cột node tính trên toàn cửa sổ hoặc dùng thông tin sau cửa sổ | `deg_window`, `last_seen_window`, `is_hub`, `deg_junk`; `ntype` từ snapshot 2026 và quy tắc blob 2024 | `maps/feature_policy.csv` (cột nào là đặc trưng, cột nào cấm); message passing cũng chỉ dùng cạnh `ts ≤ t*` | 9, 10 |
| D5 | Mẫu 50 cạnh không đủ để khẳng định ngưỡng 90% | 49/50 có cận dưới Clopper–Pearson 95% là 0,894 | 7f vòng 3 (`07f_sample_r3`): `mass_airdrop` v3 n = 120 (40 top-10 + 80 đuôi), `impersonation_token` thêm 50 (gộp n = 100). Quy tắc đạt và phương án dự phòng (`CLEAN_KEEP_REASONS`) đăng ký trước | 7f |
| D6 | Lối tắt theo bậc: bậc sạch trung vị 34 (dương) và 3 (không nhãn) | `qc/07f_class_compare_ethhg_main.json` | `05q_degree_match_pool`; Mục 10: đánh giá thêm trên tập khớp (bin log2 bậc × tháng), baseline chỉ-bậc | 5, 10 |
| D7 | Dương ở test và train có thể dùng chung contract drainer hay ví gom tiền, làm điểm số cao hơn khả năng phát hiện chiến dịch mới; phép chia theo thành phần liên thông gần như vô dụng vì đồ thị liên thông qua ví sàn | 247 contract drainer bị loại khỏi seed vẫn nằm trong đồ thị | `09q_pos_shared_nb.sql`, `10_infra_groups.py`: nhóm hạ tầng; Mục 10 báo AUPRC riêng cho dương ở test có / không chung nhóm với dương ở train | 9, 10 |
| D8 | SOP lệch với trạng thái chạy: Phụ lục cũ, 3a còn mô tả mạo danh v1, thiếu tham số, tham chiếu vòng `04c` ↔ `08b`, trích "Mục 6 của FDB" không tồn tại ở bản arXiv hiện hành | Bản kiểm chứng 27/11 | Cập nhật các mục tương ứng | 3, 3a, 4c, 10, Phụ lục |
| D9 | Bước 9 chưa có script; theo thứ tự quy tắc cũ, pair Uniswap V2 (là ERC-20) thành `erc20` ở quy tắc 6, trái với ghi chú "phải nhờ quy tắc 8" | Thứ tự quy tắc 9b | Bước 9 làm trên BigQuery (`09a`–`09g`); quy tắc **3b** mới: pool DEX theo interface (selector đã kiểm bằng keccak256) đứng trước quy tắc 4–6; `08a` không lưu bytecode, thêm `eip1167_impl`, `sighash_cluster`; `08e_impl_info` | 8, 9 |
| D10 | Xuất cả `edges` lẫn `edges_clean` gần như gấp đôi dung lượng tải về | — | Xuất `edges_clean` và `edges_junk`; `edges` = hợp hai phần. Bỏ `08c_export_*` thô | 9d |

## Thay đổi so với v0.3-bq

| # | Vấn đề ở v0.3-bq | Bằng chứng | Cách sửa ở v0.4 | Mục |
|---|---|---|---|---|
| 1 | Token list viết hoa thường lẫn lộn, không chuẩn hoá nên USDT thật thành `fake_token` | List Uniswap có 483/484 địa chỉ mixed-case | `03_token_whitelist.py` đưa về chữ thường, dừng nếu thiếu USDT, USDC, DAI, WETH | 3a |
| 2 | "Trùng symbol" gắn cờ quá rộng | Đo 2 ngày: 4,5–5,5% lượt chuyển, đứng đầu là token có giao dịch thật | Chỉ lấy symbol của list Uniswap làm mục tiêu, loại symbol chung của LP; còn 0,4–0,7% | 3a |
| 3 | Hop 1 không chặn hub, và cách giảm `HOP2_PERMILLE` không cứu được | Pilot 1 ngày: có 1 seed bậc 5.225 | Seed là hub vào đồ thị nhưng không mở rộng; thêm cách xử lý khi hop 1 vượt trần | Bước 6 |
| 4 | Chỉnh ngưỡng 7f chỉ chạy lại 3a–3d và 7d–7e | Bước 4–7c phụ thuộc `ev_clean` | Chạy lại từ Bước 3 đến hết 7h | 7f |
| 5 | Bước 3 dùng `token_transfers`, 7c dùng `logs`, nên thiếu ERC-1155 khi mở rộng | Pilot: 23.816 event ERC-1155/ngày | Bảng `token_events` từ `logs` dùng chung cho 3c và 7c | 3b |
| 6 | Kẻ poisoning nằm ngoài đồ thị, vì mở rộng chỉ đi qua cạnh sạch | Pilot: 1.977 nhãn poisoning hoạt động, chỉ 86 trong `node_set`, 88 cạnh `poison_lookalike` | `deg_junk` đo trên toàn cửa sổ; thêm `07h`; việc có đưa lookalike vào đồ thị là quyết định riêng | 7g, 7h |
| 7 | `transfer_unindexed` không có loại khi token nằm ngoài `node_set` | `contract_info` chỉ có node trong đồ thị | `08a` lấy thêm token ngoài `node_set`; thêm quy tắc mặc định | 8a, 9c |
| 8 | QC #9 gần như chắc chắn không đạt | `eoa` chiếm đa số node | Ngưỡng 90% chỉ áp cho `etype`; `ntype` chỉ báo cáo | Mục 7 |
| 9 | `first_listed` được kỳ vọng đo độ trễ gắn nhãn | Lịch sử git bắt đầu 02/12/2023, không thêm địa chỉ nào sau đó | Để trống, bỏ Bước 1b | 1b |
| 10 | Nhãn poisoning có địa chỉ `0x0` | Trích từ dump, 6.492.215 địa chỉ gồm cả `0x0` | Loại ở `01_build_labels.py` | 1c |
| 11 | `08b` quét cả cột `input` trên toàn lịch sử | Dry-run: 1.965 GB chỉ riêng nhánh tx tới hết 2024 | Thay bằng `receipt_gas_used > 21000`; dry-run toàn bộ `08b` tới 06/2023 còn 1.107 GB | 8b |
| 12 | Câu "kết thúc chậm nhất 01/2024" có thể chồng lên OOT | Mục 1 ghi trong 01/2021–12/2023 | Tháng cuối chậm nhất là 12/2023 | Bước 2 |
| 12a | Token giả xác định chỉ theo ký hiệu, nên gồm cả token thật, và là danh sách tĩnh | Soát tay top 199 của 2023 (data owner): 117 token đầu độc, 68 địa chỉ cần thêm vào whitelist, 14 token mạo danh có người dùng thật | Thêm quy tắc hành vi theo cửa sổ `[T0, T1)`, tham số `FAKE_MAX_INITIATORS`, `FAKE_MAX_SELF_SHARE` | 3a |

### Chỉnh sửa ngày 11/11/2026 (vẫn là v0.4)

| # | Vấn đề | Lý do | Cách sửa | Mục |
|---|---|---|---|---|
| 13 | Nhãn MulDiGraph/B4E được gắn ở các giai đoạn trước, nhưng cửa sổ chính là 2023 | Với địa chỉ cũ, nhãn dương chỉ còn nghĩa "từng bị gắn cờ và còn hoạt động", không phải "đang lừa đảo trong 2023" | Thêm cohort seed theo tuổi tài khoản (`COHORT_START`), áp đối xứng cho cả hai lớp | 3, Bước 4–5 |
| 14 | Chia inductive theo `first_seen_global` dồn nhãn cũ vào train, nhãn ScamSniffer vào test | Hai thế hệ nhãn có phương thức khác nhau (chuyển ETH trực tiếp và drainer), nên điểm test lẫn sai lệch giữa hai nguồn | Cohort seed (#13) và báo cáo kết quả theo `source_group` | Bước 5, Mục 10 |
| 15 | Tuổi tài khoản có thể thành lối tắt | Seed dương tập trung ở hai cực tuổi, seed không nhãn trải đều | Lọc cohort đối xứng; QC #23 so phân bố tuổi hai lớp; baseline chỉ dùng tuổi ở Mục 10 | Bước 5, Mục 7, Mục 10 |
| 16 | Chưa biết 2.620 phisher của `02a` gồm những ai | `02a` đếm cả giao dịch value 0, mà địa chỉ cũ thường chỉ còn nhận spam | Thêm `02e` phân rã theo nguồn × cohort × có giao dịch có giá trị, kèm quy tắc quyết định | Bước 2 |
| 17 | Cohort cần `first_seen` trước khi chọn seed, nhưng `08b` chạy sau | — | Thêm `04c_first_seen_pre` (lịch sử trước `T0` cho mọi địa chỉ trong `addr_activity`); `08b` đọc lại `04c`, không quét lịch sử nữa | Bước 4, 8b |
| 18 | Thiếu nguồn nhãn cùng thời với 2023 có ngày gắn cờ | ScamSniffer không có ngày lên danh sách | Thêm ứng viên: nhóm Phish/Hack của Etherscan trong hai repo nhãn đang dùng (ngày suy từ lịch sử commit), nhãn PhishEye | 1f |

### Chỉnh sửa ngày 12/11/2026 theo quyết định của mentor (vẫn là v0.4)

| # | Vấn đề | Lý do | Cách sửa | Mục |
|---|---|---|---|---|
| 19 | Quy tắc hành vi bỏ sót token mạo danh có người dùng thật (PayPal USD, WETH/ZRO giả ở phần đuôi) | Token mạo danh là công cụ chính của address poisoning và airdrop lừa đảo; danh sách chọn tay có nguy cơ rò rỉ nhãn và không áp được cho OOT | Quy tắc **mạo danh**: token ngoài danh mục có symbol hoặc name trùng danh mục (sau chuẩn hoá ký tự) → `fake_reason = impersonation`, cạnh `impersonation_token`, ngang hàng `fake_token`. Danh sách tay chỉ dùng đo độ phủ | 3a, 3c, 7e, 7f |
| 20 | Bản soát top 199 ngày 04/11 bị mất | Thiếu 68 địa chỉ whitelist | Soát lại 82 token không bị xếp giả (`qc/03a_top82_review_1112.csv`): 64 token thật vào `maps/token_whitelist_extra.csv`; whitelist thêm cột `name` | 3a |
| 21 | Mỗi lần đổi `fake_tokens` phải chạy lại `03c` (1,2 TB) và `04c` (981 GB) | Chỉ phần token đổi | `03c_patch_fake_reason.sql` (188 GB) cập nhật `junk_hint` tại chỗ, kèm `03c_patch_check.sql`; `04c` lưu mốc theo nguồn (`fs_tx`, `fs_trace`, `fs_token`), lần sau chỉ chạy `04c_refresh_token.sql` | 3c, 4c |
| 22 | Hub `service`, `infra` lẫn vào `eoa`/`contract_other` làm sai heterophily và nhiễu message passing | 17 hub được thêm tay; danh sách phải phủ cả 2024 trước khi đóng băng `maps/` | Gán `service`/`infra` chỉ từ nhãn công khai hoặc quy tắc on-chain (`05c_infra_onchain.sql`: fee recipient ≥ 0,1% block/năm; ví gửi blob ≥ 100 lần trong ≥ 30 ngày của 2024); cột `ntype_rule`; loại khỏi seed và tập node cần phân loại | Bước 5, 9b |
| 23 | Tỉ lệ cạnh rác chưa nói lên độ chính xác | `mass_airdrop` lớn nhất và dễ bắt nhầm phân phối hợp lệ; mẫu ngẫu nhiên theo cạnh bị vài token lớn chi phối | 7f lấy mẫu `mass_airdrop` phân tầng theo token; so tỉ lệ cạnh bị loại và số seed dưới `MIN_DEG` giữa hai lớp seed | 7f |
| 24 | Nhãn chưa chín ở cuối 2023 | ScamSniffer không thêm địa chỉ sau 02/12/2023; tỉ lệ dương theo tháng xuất hiện giảm từ 14/100k (01/2023) xuống 0,04/100k (12/2023) | `05q_label_maturity.sql`; chờ mentor quyết định cách chia tập (Mục 10) | Bước 5, Mục 10 |

---

## 1. Mục đích và phạm vi

SOP này mô tả từng bước thu thập giao dịch Ethereum và dựng đồ thị dị loại, có hướng, đa cạnh, có thuộc tính và thời gian (EthHG) cho **hai cửa sổ**:

| Cửa sổ | Khoảng thời gian | Vai trò |
|---|---|---|
| `main` | 01/01/2023 – 01/01/2024, đã chốt theo mật độ nhãn (Bước 2) | Train / val / test trong cùng thời kỳ |
| `oot2024` | 01/01/2024 – 01/01/2025 | **Tạm hoãn.** Nếu mở lại, chỉ dùng để test |

**Trong phạm vi:** gom và chuẩn hoá nhãn; chọn seed và mở rộng đồ thị; trích cạnh, đánh dấu cạnh rác, gán loại node và cạnh; kiểm tra chất lượng, đóng gói.

**Ngoài phạm vi** (xem Mục 10): tính 26 đặc trưng node theo t*; chia train/val/test; đo heterophily.

**Nguyên tắc nguồn dữ liệu:**
- Giao dịch lấy từ BigQuery `bigquery-public-data.crypto_ethereum`.
- **Không** dùng Etherscan API để thu giao dịch. Etherscan chỉ dùng **giao diện web** để kiểm tra tay khi QC.
- Mọi truy vấn chỉ đọc trong cửa sổ `[T0, T1)`, trừ (v0.5 thêm `04d` (lịch sử tới `T1`), `05c` (2023–2024, đọc dữ liệu sau cửa sổ chính để phủ OOT), `08e` (`contracts` trước `T1`), `09c` (bảng `tokens`)): `00b`, `02a`, `02b` (2021–2024 hoặc toàn bộ `contracts`), `02e` (lịch sử trước `COHORT_START`), `03a_fake_candidates` (toàn bộ `tokens`, `contracts`; `token_transfers`, `transactions` vẫn trong cửa sổ), `04a`, `08a` (`contracts` trước `T1`), `04c` (lịch sử trước `T0`). Từ 11/11, `08b` không còn quét lịch sử.
- Mọi quy tắc đánh dấu cạnh rác **không dùng nhãn**, nên không gây rò rỉ nhãn.
- **Vai trò của nhãn cũ.** MulDiGraph và B4E vừa là benchmark độc lập (dùng đồ thị gốc của chúng), vừa là nguồn nhãn cho EthHG. Ở vai trò thứ hai, chúng chỉ gắn nhãn cho seed thuộc cohort (Bước 5), vì nhãn của địa chỉ cũ không còn mô tả hành vi trong cửa sổ 2023.

### Bằng chứng về nguồn (03/11/2026)

| Kiểm tra | Kết quả |
|---|---|
| Schema (`00_schema`) | Đủ mọi cột cần dùng; `token_transfers.value` là STRING; `transactions.value`, `traces.value` là NUMERIC |
| Số giao dịch theo tháng = `blocks.transaction_count` (`00b`) | Khớp 48/48 tháng 2021–2024, tổng 1.683.197.266; block liên tục |
| Trace gốc = số giao dịch (`00c`) | Khớp tuyệt đối ở 15/06/2021 và 15/06/2024, xác nhận `trace_address IS NULL` là trace gốc |
| Topic hash | Cả 3 giá trị khớp keccak256 của chữ ký event |
| Pilot đầu-cuối 15/06/2023 (Bước 3 → 8a) | Chạy thông; không trùng khoá ở `e_tx`, `e_internal`, `e_token`; địa chỉ token đúng định dạng; 0 event `unparsed`; 67.023 node |

**Chưa kiểm tra:** seed cô lập (truy vấn kiểm tra bị lỗi trước khi xoá dataset pilot), `08b` chưa chạy thật, chưa có QC trên cả năm, và độ chính xác của token giả mới đo sơ bộ. Token đứng đầu danh sách là GALA v1, một token thật đã nâng cấp vào 15/05/2023, nên đã được thêm vào `token_whitelist_extra.csv`. Quy tắc token giả theo hành vi mới được soát trên top 199 theo số lượt chuyển; phần đuôi và kết quả chạy thật chưa được kiểm tra (Bước 3a).

### Chi phí

**v0.5 (27/11):** tới #52 đã tính phí khoảng 11,8 TB qua `run_sql.py` (theo `runs_ethhg_main.jsonl`). Phần còn lại theo `RUNBOOK_v0.5.md`: khoảng 3,7 TB (giai đoạn B) + 0,9 TB (giai đoạn C), tức khoảng $26. Đơn giá $6,25/TiB, 1 TiB đầu mỗi tháng miễn phí (bảng giá BigQuery chính thức). Ước tính cũ (v0.4): OOT đã hoãn nên chỉ tính cửa sổ 2023: ước tính khoảng **6 TB, tức $30–40**, cộng lưu trữ và phí tải về (chưa xác minh giá). Mỗi lần chạy lại Bước 3–7 tốn thêm khoảng $20–25. Đơn giá $6,25/TiB (đã đối chiếu bảng giá chính thức 27/11). Đã dùng 327 GB trong tháng 11/2026 (đến 04/11). Chỉnh sửa 11/11: `04c` thay phần quét lịch sử của `08b`, nên tổng gần như không đổi (dry-run `08b` tới 06/2023 là 1.107 GB; `04c` tới 01/2023 dự kiến thấp hơn một chút). `02e` cần dry-run trước; nó chỉ đọc các cột `from_address`, `to_address`, `value`, `receipt_gas_used`, `block_timestamp`.

---

## 2. Vai trò

| Vai trò | Trách nhiệm |
|---|---|
| Người chạy (data owner) | Thực hiện các bước, ghi manifest, viết `qc_report.md` |
| Người duyệt (mentor) | Duyệt: cửa sổ chính và vai trò OOT (Bước 2), cohort seed (2e), quy mô node (Bước 6, cả hai cửa sổ), ngưỡng cạnh rác (7f), QC (Mục 7) |

---

## 3. Tham số

Mỗi cửa sổ có một file cấu hình: `config_main.yaml`, `config_oot2024.yaml`. **Mọi tham số phải giống nhau giữa hai file, trừ các tham số được ghi là riêng.** `run_sql.py` từ chối chạy nếu tham số cần dùng còn rỗng.

| Tham số | Mặc định | Riêng theo cửa sổ? | Ý nghĩa |
|---|---|---|---|
| `dataset` | `ethhg_main` / `ethhg_oot2024` | ✔ | Dataset của cửa sổ |
| `shared` | `ethhg_shared` | | Nhãn, danh mục token. `fake_tokens` và `fake_token_candidates` hiện cũng nằm ở đây dù phụ thuộc cửa sổ (Bước 3a, điểm chờ quyết định 3) |
| `T0`, `T1` | `main`: `2023-01-01` / `2024-01-01`; `oot2024`: `2024-01-01` / `2025-01-01` | ✔ | `T0` tính vào, `T1` không tính vào |
| `EXCLUDE_TABLE` | `main`: bảng rỗng; `oot2024`: seed của `main` | ✔ | Địa chỉ không được làm seed |
| `COHORT_START` | `main`: `2022-01-01` (= `T0` − 12 tháng); `oot2024`: `2023-01-01` | ✔ | Seed, cả dương lẫn không nhãn, phải có `first_seen_global` từ mốc này trở đi. Chốt sau `02e` |
| `SEED_NEG_RATIO` | 100 | | Số seed không nhãn trên mỗi seed phishing |
| `N_NEG` | rỗng, điền ở Bước 5 | ✔ | `SEED_NEG_RATIO` × `eoa_usable` của `phish` |
| `MIN_DEG` | 1 | | Bậc tối thiểu trên cạnh sạch để làm seed, áp cho cả hai nhóm |
| `K_HOP` | 2 | | Số bước mở rộng; hop 2 có rút mẫu |
| `HUB_DEG` | 5000 | | Node có bậc lớn hơn vẫn vào đồ thị nhưng không được mở rộng ở hop 2; seed là hub mở rộng có trần (dòng dưới) |
| `HUB_SEED_CAP` | 1000 | | (v0.5, D2) Số láng giềng tối đa lấy tất định cho seed là hub; không vào frontier hop 2 |
| `HOP2_PERMILLE` | 100 | Được chỉnh nếu vượt trần, phải ghi lại | Phần nghìn node hop 1 được mở rộng |
| `NODE_MAX` | 3 000 000 | | Trần số node |
| `INTERNAL_ZERO_VALUE` | `FALSE` | | Có giữ internal call value = 0 không |
| `METHOD_COVERAGE` | 0.90 | | Nhóm methodId phải phủ ít nhất tỉ lệ này (cửa sổ chính) |
| `DUST_ETH` | 0.00001 | | Chuyển ETH thuần nhỏ hơn mức này là dust |
| `AIRDROP_FANOUT` | 50 | | Số người nhận tối thiểu của một token ngoài danh mục trong một giao dịch để coi là airdrop spam |
| `AIRDROP_UNIFORM` | 0.8 | | (7f vòng 2, #52) ERC-20: ít nhất tỉ lệ này số event cùng một số lượng |
| `AIRDROP_TRADE_RATIO` | 0.5 | | (#52) ERC-20: số lượt token whitelist trong giao dịch < tỉ lệ này × số người nhận (loại lô mua của bot) |
| `POISON_LOOKBACK_H` | 24 | | Số giờ nhìn ngược khi dò poisoning |
| `SPAM_TOKEN_SHARE` | 0.9 | | Token có tỉ lệ cạnh rác vượt ngưỡng được gán `spam_token` |
| `FAKE_MAX_INITIATORS` | 100 | | Token giả phải có ít hơn số người khởi tạo giao dịch này trong cửa sổ |
| `FAKE_MAX_SELF_SHARE` | 0.01 | | Token giả phải có tỉ lệ event mà `from` trùng người khởi tạo giao dịch nhỏ hơn mức này |
| `IMPERSONATION_CATALOG` | `uniswap` | | (12/11) Danh mục để xét mạo danh; `all` = cả CoinGecko (ablation) |
| `IMPERSONATION_MATCH` | `symbol_and_name` | | (7f vòng 1, #50) Mạo danh v2: trùng cả symbol và name của cùng token, token gốc có trước `T1`; `symbol_or_name` = v1 |
| `CLEAN_KEEP_REASONS` | `''` | | (v0.5, D5) Lý do rác vẫn giữ trong `edges_clean` nếu 7f vòng 3 không đạt, ví dụ `'mass_airdrop'` |
| `SALT` | `ethhg-v1` | | Muối cho lấy mẫu tất định, giống nhau ở hai cửa sổ |

Trong SQL: `{P}` là project, `{DS}` là dataset của cửa sổ, `{SH}` là dataset dùng chung.

---

## 4. Cấu trúc thư mục

```
EthHG/
├── config_main.yaml, config_oot2024.yaml
├── requirements.txt
├── scripts/
│   ├── run_sql.py              # dry-run, chốt mức quét, ghi log
│   ├── 01a_extract_poisoning.py, 01_build_labels.py
│   ├── 02_choose_window.py
│   ├── 03_token_whitelist.py
│   └── 05_entity_labels.py
├── sql/
├── labels/
│   ├── raw/                    # phisher_account_{muldi,b4e}.txt, scamsniffer/, poisoning/, token_lists/
│   └── labels.csv
├── maps/                       # đóng băng sau khi xong cửa sổ main
│   ├── token_whitelist.csv     # đã có
│   ├── entity_labels.csv       # đã có bản đầu, 10.371 địa chỉ
│   ├── method_groups.csv, contract_clusters.csv   # chưa có
├── qc/                         # kết quả các truy vấn kiểm tra
├── raw/{main,oot2024}/         # Parquet tải về từ GCS
├── graph/v1/{main,oot2024}/    # đầu ra cuối
├── runs_<dataset>.jsonl        # log mọi lần chạy SQL
├── manifest.json, qc_report.md
└── aws_pipeline/               # pipeline AWS + DuckDB dự phòng; KHÔNG dùng chung sql/ với BigQuery
```

---

## 5. Quy trình

Mọi lệnh chạy từ `Dataset/EthHG`. `R` là viết tắt của `.venv/bin/python scripts/run_sql.py`. Cần có `gcloud` trong PATH để dùng `bq`.

### Bước 0 — Môi trường ✅ đã xong

1. Project đang ở gói dùng thử, billing đang bật. Gói dùng thử **hết hạn tháng 02/2027**; budget alert đặt ở **50.000 VND** (khoảng $2). Ghi cả hai vào manifest. Kiểm tra tuỳ chọn *Credits* của budget: nếu budget tính chi phí sau khi trừ tín dụng dùng thử, cảnh báo có thể không bao giờ kêu trong thời gian dùng thử. Budget chỉ gửi cảnh báo, không chặn chi tiêu; chặn thật là `--max-gb` của `run_sql.py`.
2. Đã tạo ba dataset và bucket ở US. Bucket chặn truy cập công khai.
3. `run_sql.py` dry-run trước, từ chối chạy nếu vượt `--max-gb` (mặc định 4.000 GB), và đặt `maximum_bytes_billed` bằng 1,2 lần mức dry-run.
4. **Lịch an toàn:** xong Bước 8c cho mọi cửa sổ cần dùng và tải về máy chậm nhất 2 tuần trước ngày hết hạn, tức **15/01/2027**. Server chỉ có một ổ đĩa, nên bản sao thứ hai phải đặt ngoài server.

```bash
R --yes sql/00_schema.sql sql/00b_completeness.sql sql/00c_root_trace.sql
```

---

### Bước 1 — Nhãn ✅ đã xong (SPN đã bỏ)

```bash
.venv/bin/python scripts/01a_extract_poisoning.py
.venv/bin/python scripts/01_build_labels.py
bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 ethhg_shared.labels labels/labels.csv \
  address:STRING,label_type:STRING,sources:STRING,first_listed:DATE
R --yes sql/01_exclude_empty.sql sql/01b_entity_labels.sql
```

**1a. Nguồn nhãn.**

| Nguồn | `label_type` | Địa chỉ hợp lệ | Phiên bản | Giấy phép |
|---|---|---:|---|---|
| MulDiGraph | `phish` | 1.165 | Đã có | Chưa xác minh |
| B4E | `phish` | 5.651 | Đã có | Chưa xác minh |
| ScamSniffer | `phish` | 4.599 | Commit `9b076e5` | **GPL-3.0** |
| Tsuchiya et al. (poisoning) | `poisoning` | 6.492.214 | [KiltHub 29212703](https://kilthub.cmu.edu/articles/dataset/Blockchain_Address_Poisoning_Companion_Dataset_/29212703/1), MD5 đã khớp | **CC BY-NC-ND 4.0** |
| SPN | `phish` | — | **Đã bỏ**: tác giả không đồng ý chia sẻ (11/2026) | — |
| Etherscan Phish/Hack (trong `brianleect/etherscan-labels`, `dawsbot/eth-labels`) | `phish` | — | **Ứng viên**, xem 1f | Chưa xác minh; nhãn gốc từ Etherscan |
| PhishEye (1.000 địa chỉ đã xác minh, đến 03/2023) | `phish` | — | **Ứng viên**, xem 1f | Chưa xác minh; repo ẩn danh |

Sau khi hợp: **10.262 `phish`** và **6.492.214 `poisoning`**. Không có địa chỉ nào thuộc cả hai loại; ScamSniffer trùng B4E 7 địa chỉ, MulDiGraph trùng B4E 1.146 địa chỉ.

**Lưu ý:**
- `lookalike` được trích theo đúng logic trong `guidance.ipynb` của tác giả, không cần cài PostgreSQL. Bộ này phủ 01/07/2022–30/06/2024; ghi số nhãn OOT theo từng nửa năm vào QC.
- 561 địa chỉ vừa là lookalike vừa là nạn nhân; vẫn giữ nhãn `poisoning`, ghi vào QC.
- ScamSniffer gộp EOA và contract drainer. Bước 5 tách theo on-chain; contract bị loại khỏi seed và ghi là `drainer_contract`.
- **Hai thế hệ nhãn.** MulDiGraph và B4E là nhãn Etherscan của các giai đoạn trước; ScamSniffer là nhãn thời kỳ drainer (chụp 12/2023). Cột `sources` phải giữ đủ để `02e` và Bước 9d suy ra `source_group`.

**1b. Thời điểm lên danh sách (v0.5, D3).** Lịch sử git của ScamSniffer bắt đầu 02/12/2023, nhưng `blacklist/archive/` ở commit `9b076e5` có file theo ngày, với trường `address` có dữ liệu từ 2022-05-31 tới 2023-01-09. `scripts/01c_scamsniffer_first_listed.py` lấy ngày sớm nhất một địa chỉ xuất hiện ở đó, ghi `labels/raw/scamsniffer/archive_first_listed_<commit>.csv` (808 địa chỉ, 718 thuộc 4.599 nhãn); `01_build_labels.py` điền vào `first_listed`. 3.881 nhãn còn lại để trống: nếu archive đủ, chúng lên danh sách trong khoảng 2023-01-10 tới 2023-12-02. **Đây là giả định, chưa kiểm chứng**, phải ghi trong `qc_report.md`. Nhãn có `first_listed` < `T0` giống vấn đề #13: chỉ còn nghĩa "đã bị gắn cờ và còn hoạt động", nên được báo cáo như tập con riêng (`listed_before_t0`).

**1c. Chuẩn hoá.** Chữ thường, bỏ khoảng trắng, regex `^0x[0-9a-f]{40}$`, khử trùng, loại địa chỉ `0x0`. Mỗi địa chỉ một dòng, `label_type` ưu tiên `phish` > `poisoning`, `sources` ghi đủ nguồn. Kết quả QC nằm ở `qc/labels.json`.

**1d. SPN: đã bỏ.** Tác giả không đồng ý chia sẻ dữ liệu (11/2026). Phiên bản nhãn ghi `v1`, không còn hậu tố `-nospn`. So sánh với KGBERT4Eth trên SPN chỉ dùng số trong bài của họ, kèm ghi chú hạn chế.

**1e. Giấy phép.**
- Không phát hành nguyên danh sách ScamSniffer hay bản phái sinh của bộ poisoning (điều khoản ND). Công bố script tái tạo kèm commit hash và MD5.
- Bộ poisoning chỉ dùng cho mục đích phi thương mại (điều khoản NC).
- `labels.parquet` gắn cờ nguồn để người dùng tự tái tạo.
- Xác minh giấy phép của MulDiGraph và B4E trước khi công bố.

**1f. Nguồn nhãn cùng thời với cửa sổ (ứng viên, chưa dùng).** Làm song song, không chặn tiến độ.
1. Kiểm tra hai repo nhãn đang dùng cho `entity_labels` có nhóm Phish/Hack hay không. `05_entity_labels.py` hiện loại nhóm này khỏi `entity_labels`; giữ nguyên việc loại đó.
2. Nếu có: trích địa chỉ nhóm Phish/Hack. Tách phần ghi rõ là hack hoặc exploit nếu tên thẻ cho phép, vì hack không phải phishing.
3. Suy **ngày lên danh sách gần đúng** từ lịch sử commit: ngày của commit đầu tiên chứa địa chỉ. Ghi vào `first_listed`. Đây là thông tin ScamSniffer không có.
4. Nhãn PhishEye: chỉ dùng nếu repo của họ có địa chỉ thật và giấy phép cho phép.
5. Nhãn gốc từ Etherscan: xác minh điều khoản trước khi dùng cho công bố.
6. Nếu thêm nguồn: chạy lại `01_build_labels.py`, `bq load`, `02a`, `02e`. Nếu cửa sổ chính không đổi, chạy lại từ Bước 5 với cùng `SALT`.

**Kết quả mục 1–3 (12/11/2026): hai repo không có nhóm Phish/Hack dùng được.**
- brianleect có 3.086 thẻ `take-action` ("Multichain Hack Alert", "Sorbet Finance Hack Alert"). Đây là ví **nạn nhân** cần thu hồi approve, không phải kẻ tấn công.
- dawsbot có 244 địa chỉ thuộc nhóm `*-exploit` (Filament, Bybit, WazirX...). Đây là hack, không phải phishing.
- Cả hai repo chỉ có 30 thẻ `Fake_Phishing`, phần lớn là contract token giả (`bridged-token`, `synthetix`). 29 thẻ chưa có trong `labels.csv`.

Vì vậy không suy ngày từ lịch sử commit. Danh sách Phish/Hack đầy đủ của Etherscan không nằm trong hai bản chụp này. Mục 4 (PhishEye) vẫn chờ người dùng kiểm tra repo.

---

### Bước 2 — Chọn cửa sổ chính (cổng duyệt) ✅ đã chốt 01–12/2023

```bash
R --yes sql/02a_label_activity.sql sql/02b_contract_labels.sql
.venv/bin/python scripts/02_choose_window.py     # ghi qc/label_density.csv, qc/window_candidates.csv
```

1. Chỉ xét `label_type = 'phish'`. Tính tổng trượt 12 tháng cho các cửa sổ bắt đầu từ 01/2021, **tháng cuối chậm nhất là 12/2023**.
2. Chọn cửa sổ có tổng lớn nhất. Nếu hai cửa sổ xấp xỉ nhau (chênh dưới 5%), ưu tiên cửa sổ muộn hơn.
3. `02a` chỉ đếm giao dịch thường, nên là cận dưới của mức hoạt động. Số chính thức của seed lấy từ `05a`.
4. Sau khi duyệt: điền `T0`, `T1` vào `config_main.yaml`, chạy `R --yes sql/02d_block_range.sql` cho cả hai config, ghi khoảng block vào manifest.

**2e. Phân rã nhãn trong cửa sổ và chốt cohort seed (cổng duyệt).** Chạy trước khi chạy Bước 3 cho cả năm.

```bash
R sql/02e_label_breakdown.sql      # dry-run trước; lưu kết quả vào qc/label_breakdown.csv
```

```sql
-- sql/02e_label_breakdown.sql
WITH lab AS (
  SELECT address, sources FROM `{P}.{SH}.labels` WHERE label_type = 'phish'
),
win AS (                                   -- hoạt động trong cửa sổ
  SELECT x.a AS address, LOGICAL_OR(x.has_value) AS has_value_tx
  FROM (
    SELECT from_address AS a, (value > 0 OR receipt_gas_used > 21000) AS has_value
    FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
    UNION ALL
    SELECT to_address, value > 0
    FROM `{SRC}.transactions`
    WHERE block_timestamp >= TIMESTAMP('{T0}') AND block_timestamp < TIMESTAMP('{T1}')
  ) x
  JOIN lab ON x.a = lab.address
  GROUP BY x.a
),
pre AS (                                   -- có giao dịch thường trước COHORT_START
  SELECT DISTINCT x.a AS address
  FROM (
    SELECT from_address AS a FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{COHORT_START}')
    UNION ALL
    SELECT to_address FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{COHORT_START}') AND value > 0
  ) x
  JOIN lab ON x.a = lab.address
)
SELECT
  CASE
    WHEN STRPOS(l.sources, 'scamsniffer') > 0
         AND (STRPOS(l.sources, 'muldi') > 0 OR STRPOS(l.sources, 'b4e') > 0) THEN 'both'
    WHEN STRPOS(l.sources, 'scamsniffer') > 0 THEN 'scamsniffer'
    ELSE 'muldi_b4e'
  END AS source_group,
  IF(p.address IS NULL, 'fresh', 'legacy') AS cohort,
  COUNT(*) AS active_in_window,
  COUNTIF(w.has_value_tx) AS with_value_tx
FROM lab l
JOIN win w USING (address)
LEFT JOIN pre p USING (address)
GROUP BY source_group, cohort
ORDER BY source_group, cohort;
```

Ghi chú:
- Chuỗi trong `STRPOS` phải khớp giá trị thật của cột `sources` (xem `qc/labels.json`); sửa nếu khác.
- `02e` tính cả contract drainer, và `legacy` chỉ xét giao dịch thường. Vì vậy đây là ước lượng để ra quyết định; số seed chính thức lấy từ `05a`, dựa trên `04c`.
- `with_value_tx` loại các địa chỉ chỉ còn nhận chuyển ETH value 0 trong cửa sổ.

Quy tắc quyết định, dựa trên tổng `with_value_tx` của các dòng `cohort = 'fresh'`:

| Số phisher `fresh` có giao dịch có giá trị | Quyết định |
|---|---|
| ≥ 1.500 | Áp dụng cohort với `COHORT_START = 2022-01-01`. Nhãn ngoài cohort không làm seed |
| 800 – 1.500 | Áp dụng cohort, và làm 1f để bổ sung nhãn cùng thời |
| < 800 | Không lọc cohort (đặt `COHORT_START = 1970-01-01`), nhưng bắt buộc báo cáo theo `source_group` và `cohort`, và ghi hạn chế; hoặc mentor cân nhắc lùi cửa sổ về 06/2022–05/2023 |

Ghi kết quả và quyết định vào manifest. Mentor duyệt.

**Kết quả 12/11/2026** (`qc/label_breakdown.csv`; 245,3 GB). Khi thực thi, SQL trên được tách thành hai file và giữ nguyên logic:
- `02e_label_breakdown_addr.sql` quét một lần và lưu từng địa chỉ vào `{DS}.label_breakdown_addr`, kèm cờ `is_contract` lấy từ `label_contracts`.
- `02e_label_breakdown.sql` gộp từ bảng đó, ra đúng các cột trên và thêm hai cột chỉ tính EOA.

| `source_group` | `cohort` | `active_in_window` | `with_value_tx` | EOA hoạt động | EOA có giá trị |
|---|---|---:|---:|---:|---:|
| `muldi_b4e` | `fresh` | 47 | 33 | 33 | 33 |
| `muldi_b4e` | `legacy` | 95 | 88 | 89 | 88 |
| `scamsniffer` | `fresh` | 2.686 | 2.614 | 2.472 | 2.466 |
| `scamsniffer` | `legacy` | 26 | 26 | 26 | 26 |
| `both` | — | 0 | 0 | 0 | 0 |

- Tổng `with_value_tx` của `fresh` là **2.647** (chỉ EOA: 2.499), vượt mốc 1.500. Theo quy tắc, áp dụng cohort với `COHORT_START = 2022-01-01`; **chờ mentor duyệt**.
- Cột EOA hoạt động cộng lại đúng 2.620, khớp `02a`.
- Nếu áp cohort, seed dương dự kiến khoảng 2.499, trong đó 98,7% là ScamSniffer. Bị loại 115 EOA `legacy`, gồm 89 MulDiGraph/B4E và 26 ScamSniffer. Số chính thức lấy từ `05a`, sau `04c`.
- 33 EOA MulDiGraph/B4E là `fresh` vì không có giao dịch thường trước 2022 (chiều nhận chỉ xét value > 0). `04c` xét thêm token và internal, nên một số địa chỉ có thể chuyển sang `legacy`.
- Phân rã theo từng địa chỉ của 2.620 EOA, bỏ cả các lần nhận dust: `qc/02e_phish2023_breakdown_ethhg_main.csv`.

---

### Bước 3 — Bảng cạnh và đánh dấu sơ bộ cạnh rác

Cạnh rác được đánh dấu ngay ở bảng rút gọn; Bước 4–6 chỉ dùng cạnh sạch. Cạnh rác **không bị xoá**, vẫn được trích ở Bước 7 kèm lý do.

> **v0.5:** mô tả quy tắc mạo danh dưới đây là **v1** (symbol **hoặc** name). Từ 7f vòng 1 (#50–#51) quy tắc đang dùng là **v2**: trùng **cả** symbol và name của cùng một token Uniswap đã có contract trước `T1`, cộng token ngụy trang ký tự và ETH gốc (`IMPERSONATION_MATCH = symbol_and_name`; 8.349 → 2.593 token). Các số liệu 19.084 token và 11,85% bên dưới là của v1; số của v2: cạnh token rác 11,40% (#51).

**3a. Danh mục token, token giả và token mạo danh** (chạy cho từng cửa sổ) ✅ chạy lại 12/11/2026 theo quyết định của mentor (quy tắc mạo danh, whitelist thêm 64 địa chỉ):

```bash
# Trước tiên nối các địa chỉ đã soát vào maps/token_whitelist_extra.csv
.venv/bin/python scripts/03_token_whitelist.py
bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 --allow_quoted_newlines ethhg_shared.token_whitelist maps/token_whitelist.csv \
  address:STRING,symbol:STRING,name:STRING,source:STRING
R --yes sql/03a_fake_candidates.sql sql/03a_fake_tokens.sql sql/03a_qc_fake_top.sql
```

- **Whitelist (danh mục):** 6.213 token (Uniswap 484, CoinGecko 6.111, thêm tay 65: GALA v1 và 64 token thật từ bản soát lại top 199 ngày 12/11), đã đưa về chữ thường, có cột `name`. File thêm tay: `maps/token_whitelist_extra.csv`, cột `address, symbol, name, note`; danh sách 64 địa chỉ và lý do ở `maps/token_whitelist_extra_additions.csv`. Whitelist còn được `03d` dùng: token trong whitelist không bị xét `mass_airdrop`.
- **Ứng viên (`03a_fake_candidates`, sửa 12/11):** token ngoài whitelist có **symbol hoặc name** trùng một token trong whitelist sau chuẩn hoá: NFKC, đổi chữ Cyrillic/Greek đồng dạng sang Latin, bỏ khoảng trắng, ký tự vô hình và `$` ở đầu, viết hoa. Bỏ `SLP`, `BPT`, `UNI-V2`, `LP`, `CAKE-LP`. Kèm chỉ số hành vi trong `[T0, T1)` và cột `match_*` (khớp theo đường nào; `match_uni_sym_exact` là quy tắc cũ). Dry-run 2023 quét **129 GB** (khoảng $0,73).
- **Token giả và mạo danh (`03a_fake_tokens`, sửa 12/11):** chỉ xét token có `decimals`, không phải ERC-721, có giao dịch trong cửa sổ. Mỗi token một lý do (`fake_reason`):
  - `spoofed_events` (cạnh `fake_token`): `tx_initiators < FAKE_MAX_INITIATORS` và `self_share < FAKE_MAX_SELF_SHARE`. Áp cho mọi ứng viên, vì đã có bằng chứng hành vi.
  - `impersonation` (cạnh `impersonation_token`): còn lại, nếu trùng symbol/name của danh mục `IMPERSONATION_CATALOG` (mặc định `uniswap`, cộng tài sản gốc ETH: symbol ETH, name ETHER/ETHEREUM), **hoặc** chỉ trùng danh mục nhờ ký tự ngụy trang (`disguised`, ví dụ "UЅDТ", "ЕТН" viết bằng chữ Cyrillic) với bất kỳ phần nào của danh mục.
  - Lý do chọn `uniswap` thay vì cả danh mục: khớp theo CoinGecko thêm khoảng 29 nghìn token / 16 triệu lượt chuyển, phần lớn là ký hiệu chung (CAT, DOG, INU, LOVE, X) và token ra đời sau 2023 (danh sách chụp năm 2025), tức trùng tình cờ. Đổi sang `all` chỉ cần chạy lại từ `03a_fake_tokens`, không quét lại.
  - **Quyết định 12/11 (Claude đóng vai mentor theo yêu cầu người dùng):** giữ `IMPERSONATION_CATALOG = uniswap`, cộng ETH gốc và mọi token ngụy trang ký tự. Đăng ký trước cách xử lý nếu 7f không đạt: nếu mẫu 50 cạnh `impersonation_token` dưới 90% đúng là rác, **thu hẹp** chứ không mở rộng (chỉ giữ token trong list Uniswap đã có contract trước `T1`, cộng `disguised`), và không thêm tay. Báo cáo phương án `all` như một ablation độ nhạy ở 7f.
  - Bảng vẫn tên `fake_tokens` (mỗi địa chỉ một dòng), nên `03c`, `04c`, `07d`, `07e` JOIN qua `address` như cũ. Quy tắc không dùng nhãn và đóng băng trước OOT.
- **Căn cứ ngưỡng** (data owner soát top 199 của 2023): 117 token đầu độc có tối đa 79 người khởi tạo và `self_share < 0.005`; mọi ERC-20 có giao dịch thật có từ 413 người khởi tạo. Bản soát `fake_top_review_reviewed.csv` chưa có trên server.
- **Chạy lại:** đổi ngưỡng thì chạy từ `03a_fake_tokens`; đổi whitelist thì chạy từ `03a_fake_candidates`. Sau đó đều phải chạy lại từ `03c`, vì nhãn `fake_token` đi vào `ev_clean`.
- **Tương thích:** các bước sau (`03c`, `04c`, `07d`, `07e`) chỉ JOIN qua cột `address`; bảng mới vẫn có cột này và mỗi địa chỉ một dòng. Bảng trên BigQuery vẫn là danh sách cũ 97.896 token theo ký hiệu cho tới khi chạy lệnh trên.
- **Danh sách phụ thuộc cửa sổ, không còn là bảng dùng chung tĩnh.** Khi mở lại OOT, phần đóng băng là quy tắc và ngưỡng; danh sách phải tính lại cho 2024, nếu không sẽ bỏ sót token đầu độc mới của 2024 (Bước 10).
- **Dùng thông tin cả cửa sổ:** chỉ số tính trên cả năm, nên việc đánh dấu một cạnh tháng 1 phụ thuộc cả dữ liệu sau đó. Không rò rỉ nhãn, nhưng phải kể trong phần giới hạn khi chia tập theo thời gian.
- **Tái lập:** bảng `tokens` công khai có thể thay đổi theo thời gian, nên phải ghi ngày tạo `fake_tokens` và lưu bản xuất của nó vào manifest.
- **Bắt buộc soát tay** kết quả `03a_qc_fake_top`: 200 ứng viên nhiều lượt chuyển nhất kèm cột `is_fake`, kiểm tra cả token thật bị xếp giả lẫn token giả lọt lưới. Token thật bị xếp nhầm thì thêm vào `token_whitelist_extra.csv` và chạy lại 3a. Danh sách này chỉ phủ phần đầu; phần đuôi chỉ được kiểm tra gián tiếp qua mẫu cạnh ở 7f.

**Điểm chờ quyết định về token giả** (điểm 1 đã được mentor quyết định 12/11: chặn bằng quy tắc mạo danh ở trên, không dùng danh sách tay):

| # | Vấn đề | Hệ quả | Hạn quyết định |
|---|---|---|---|
| 1 | ~~Quy tắc không bắt được 14 token mạo danh có người dùng thật giao dịch~~ | **Đã giải quyết 12/11:** quy tắc mạo danh (`fake_reason = impersonation`) bắt cả 51 token soát tay đánh giả/mạo danh/spam (`qc/03a_imperson_coverage.csv`) | — |
| 2 | `04c` loại `fake_tokens` khi quét **lịch sử trước `T0`** (trước 11/11 là `08b`, trước `T1`), nhưng danh sách chỉ xét hành vi trong cửa sổ và bỏ các ứng viên không có giao dịch trong cửa sổ | Token giả chỉ hoạt động trước 2023 được tính là thật, nên `first_seen_global` của người nhận có thể sớm hơn thực tế, và điều đó ảnh hưởng tới phép chia tập. QC #19 không phát hiện được lỗi này | Trước `04c` |
| 3 | `fake_tokens` và `fake_token_candidates` nằm ở `{SH}`, trong khi danh sách phụ thuộc cửa sổ | Chạy 3a với config khác sẽ **ghi đè** danh sách của cửa sổ chính, mà `04c`, `07d`, `07e`, `08d` của cửa sổ chính vẫn đọc bảng này. Phải chuyển hai bảng sang `{DS}` | Trước khi chạy 3a với bất kỳ config nào khác `config_main.yaml` |

**3b–3e. Các bảng cạnh:**

```bash
R sql/03b_token_events.sql sql/03c_ev_window.sql sql/03d_junk_tx.sql sql/03e_ev_clean.sql
R --yes sql/03q_junk_share.sql sql/03q_unparsed.sql
```

| File | Nội dung |
|---|---|
| `03b_token_events` | Mọi event Transfer, TransferSingle, TransferBatch trong cửa sổ, từ `logs`. `std`: `erc20`, `erc721`, `erc1155`, `transfer_unindexed`, `unparsed` |
| `03c_ev_window` | Tx, internal, token; có `tx_hash`, `token_address`, `junk_hint` (`zero_eth`, `dust_eth`, `fake_token`, `impersonation_token`, `zero_token`). Khi chỉ `fake_tokens` đổi: chạy `03c_patch_fake_reason.sql` rồi `03c_patch_check.sql` (phải ra 0 dòng) thay vì chạy lại cả file |
| `03d_junk_tx` | Giao dịch chuyển một token ngoài danh mục cho ít nhất `AIRDROP_FANOUT` người nhận |
| `03e_ev_clean` | View cạnh sạch, dùng cho Bước 4–6 |

**Kết quả 3a theo quy tắc mạo danh (12/11/2026, chạy lại).**
- 311.043 ứng viên, 59.412 có giao dịch trong 2023. `fake_tokens` có **19.084 token** (15,36 triệu lượt chuyển): `spoofed_events` 10.735 token (10,89 triệu; gồm đủ 4.556 token của quy tắc cũ), `impersonation` 8.349 token (4,47 triệu; 260 token ngụy trang ký tự). Bản trước lưu ở `ethhg_shared.fake_tokens_behav_1112`.
- **Độ phủ** trên danh sách tay (`qc/03a_imperson_coverage.csv`): bắt đủ **51/51** token soát tay đánh `fake`, `impersonator`, `spam_airdrop` (bản 41 token và bản 82 token). Con số này **không phải bằng chứng độc lập**: các token đó vốn được tìm ra từ tập ứng viên trùng symbol. 64 token thật trong top 199 nằm trong whitelist nên không bị bắt; nếu không có whitelist, quy tắc sẽ bắt nhầm 37 token có thể chia nhỏ có người dùng thật, tức độ chính xác ở phần đầu chỉ khoảng 30%. Phần đuôi và năm 2024 không có whitelist che, nên độ chính xác thật phải đo ở 7f.
- **Bằng chứng độc lập:** sau khi chạy lại, số EOA `poisoning` có cạnh sạch giảm từ 1.267.887 xuống 351.763: khoảng 916 nghìn ví poisoning chỉ hoạt động qua token giả hoặc mạo danh. Nhãn poisoning không được dùng khi xây quy tắc.
- Token "D三G三N" (chữ Hán 三) không bị bắt: không phải ký tự đồng dạng Latin, giữ nguyên.

**Kết quả 3a theo quy tắc hành vi (12/11/2026, bản trước khi có quy tắc mạo danh).**
- 99.175 ứng viên, trong đó 13.710 có giao dịch trong 2023. `fake_tokens` có **4.556 token**, chiếm 5.441.565 lượt chuyển. Danh sách cũ theo ký hiệu (97.896 token) lưu ở `ethhg_shared.fake_tokens_symbol_rule_0411`.
- Trong top 200 (`qc/03a_qc_fake_top_ethhg_main.json`), 199 token trùng với bản soát 04/11, trong đó 117 token có `is_fake = TRUE`. Con số này khớp với 117 token đầu độc của bản soát.
- Có 1 token mới ở hạng 200: MC "Memecoin" `0x28a3…6fda`, với 964 người khởi tạo và `self_share` 0,40. Quy tắc xếp nó là thật. Token này thuộc nhóm token mạo danh có người dùng thật (điểm chờ quyết định 1).
- **Soát phần đuôi** (`qc/03a_fake_review_1112.csv`, cột `verdict` để trống):
  - 637 ứng viên đạt cả hai ngưỡng nhưng là NFT, nên không xếp giả, đúng như thiết kế.
  - 9 token có thể chia nhỏ, `self_share` gần 0 nhưng có từ 100 người khởi tạo trở lên. Đây là ứng viên **lọt lưới**: ZRO "LayerZero" `0xc92e…5885` (ZRO thật chưa có trong 2023), WETH "Wrapped ETH" `0xe0b4…a9f8`, ANIME, BIGTIME... Cũng có thể là token thật giao dịch chủ yếu qua DEX, nên phải soát tay.
  - 31 token sao chép ký hiệu, có giao dịch thật nhưng ít.

**Kết quả 3b–3e (12/11/2026).** Quét 1.776 GB.
- `token_events`: 436.023.235 event (erc20 368,9 triệu, erc721 53,4 triệu, erc1155 13,6 triệu, `transfer_unindexed` 134.831, `unparsed` **1**), nên QC #16 đạt.
- `ev_window`: 988,7 triệu cạnh.

| Nguồn | Sạch | Rác |
|---|---:|---:|
| tx | 381.353.362 | `zero_eth` 1.430.678; `dust_eth` 316.611 (cộng hai lý do: 0,46% cạnh tx; riêng `dust_eth` 0,08%) |
| internal | 169.561.042 | — |
| token | 392.307.506 | `mass_airdrop` 20.938.452; `zero_token` 17.335.711; `fake_token` 5.441.565 (**10,03%**) |

Cạnh token bị đánh dấu là **10,03%, vừa vượt ngưỡng cảnh báo 10%**. Phần lớn đến từ `mass_airdrop` (4,8%) và `zero_token` (4,0%); `fake_token` chỉ 1,25%. Cần xem ở 7f.

**Sau khi chạy lại theo quy tắc mạo danh (12/11/2026):** `03c_patch_fake_reason` (188 GB; kiểm tra 0 cạnh mồ côi), `03d` (136 GB, whitelist mới), `03q` (74 GB).

| Nguồn | Sạch | Rác |
|---|---:|---:|
| tx | 381.353.362 | `zero_eth` 1.430.678; `dust_eth` 316.611 (0,46%) |
| internal | 169.561.042 | — |
| token | 384.370.570 | `mass_airdrop` 18.973.800 (4,35%); `zero_token` 17.319.299 (3,97%); `fake_token` 10.885.648 (2,50%); `impersonation_token` 4.473.917 (1,03%) — tổng **11,85%** |

`mass_airdrop` giảm vì 64 token thật mới vào whitelist được miễn, và vì cạnh của token nay bị gắn `fake_token`/`impersonation_token` không còn tính là airdrop. Mentor đã quyết định để 7f kiểm tra độ chính xác thay vì xét con số 10%.

**Dấu hiệu bất thường:**
- Trên 10% cạnh token bị đánh dấu ở cửa sổ chính → rà lại danh mục token. Pilot 15/06/2023 đã ở mức 11,6% (fake 5,8%, zero 3,6%, airdrop 2,2%), nên phải xem kỹ khi có số cả năm.
- OOT có tỉ lệ cạnh rác **thấp hơn** cửa sổ chính → rà lại quy tắc.

---

### Bước 4 — Hoạt động địa chỉ và danh sách contract

```bash
R sql/04a_contract_addrs.sql sql/04b_addr_activity.sql sql/04c_first_seen_pre.sql
```

**Kết quả 4b chạy lại (12/11/2026, sau quy tắc mạo danh):** `addr_activity` có **53.300.626** địa chỉ, gồm **43.529.891** EOA; nhãn hoạt động: 2.921 `phish` (không đổi), 361.301 `poisoning` (trước 1.277.425).

**Kết quả 4a, 4b (12/11/2026, bản đầu):** `addr_activity` có 55.511.632 địa chỉ, gồm 45.740.497 EOA. Nhãn hoạt động trên cạnh sạch: 2.921 `phish` (2.653 EOA) và 1.277.425 `poisoning`. Tỉ lệ tự nhiên khoảng 58 phisher EOA trên 1 triệu EOA. Trong 2.505 phisher EOA `fresh` của `02e`, có 2.501 địa chỉ nằm trong `addr_activity`; 4 địa chỉ ScamSniffer chỉ có cạnh rác.

Bậc tính **trên cạnh sạch**, nên địa chỉ chỉ nhận spam không được coi là hoạt động. Ghi vào QC: số địa chỉ, số EOA, số nhãn theo `label_type`, tỉ lệ tự nhiên = `phish` hoạt động / EOA hoạt động; báo thêm các số này **trong cohort**.

**4d. Tuổi tài khoản theo một định nghĩa (v0.5, D1; thay 4c cho Bước 5 và 8b).** `sql/04d_first_active.sql` tính `first_active` cho mọi địa chỉ của `ev_window` trên toàn lịch sử tới `T1`, từ các sự kiện không spam được: gửi giao dịch (kể cả thất bại), nhận ETH ≥ `DUST_ETH` trong giao dịch thành công (`receipt_status` NULL trước Byzantium coi là thành công), tạo contract (kể cả contract do EOA tạo trực tiếp, qua `receipt_contract_address`), nhận internal ETH ≥ dust, nhận token trong whitelist. Bước 5 và 8b dùng `first_seen_global = LEAST(COALESCE(first_active, 9999-12-31), first_seen_window)`, nên `first_seen_global ≤ first_seen_window` theo định nghĩa và cohort chỉ phụ thuộc phần trước `T0`. `04c` và `first_seen_pre` giữ nguyên để so sánh (`05q_age_def_compare`), không chạy lại.

**4c. Thời điểm xuất hiện trước cửa sổ** (v0.4; từ v0.5 chỉ dùng để so sánh) (mới, 11/11; 12/11 lưu thêm mốc theo nguồn `fs_tx`, `fs_trace`, `fs_token` — xem `sql/04c_first_seen_pre.sql`, khối SQL dưới là bản 11/11). Khi chỉ `fake_tokens` đổi và `addr_activity` giữ nguyên tập địa chỉ, chạy `sql/04c_refresh_token.sql` (chỉ quét `token_transfers`). Tính một lần cho mọi địa chỉ trong `addr_activity`, để Bước 5 lọc cohort và `08b` dùng lại. `sql/04c_first_seen_pre.sql` là nguồn chuẩn; khối SQL dưới là bản 11/11 (từ 12/11 tính cho mọi địa chỉ của `ev_window`).

```sql
-- sql/04c_first_seen_pre.sql
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen_pre` AS
WITH h AS (
  SELECT from_address AS a, block_timestamp AS ts FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}')
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.transactions`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND (value > 0 OR receipt_gas_used > 21000)
  UNION ALL
  SELECT tt.to_address, tt.block_timestamp FROM `{SRC}.token_transfers` tt
    LEFT JOIN `{P}.{SH}.fake_tokens` f ON tt.token_address = f.address
    WHERE tt.block_timestamp < TIMESTAMP('{T0}') AND tt.value != '0' AND f.address IS NULL
  UNION ALL
  SELECT to_address, block_timestamp FROM `{SRC}.traces`
    WHERE block_timestamp < TIMESTAMP('{T0}') AND trace_address IS NOT NULL
      AND status = 1 AND (value > 0 OR trace_type = 'create')
)
SELECT act.address, MIN(h.ts) AS first_seen_pre
FROM `{P}.{DS}.addr_activity` act
JOIN h ON h.a = act.address
GROUP BY act.address;
```

Địa chỉ không có dòng trong `first_seen_pre` là địa chỉ xuất hiện lần đầu trong cửa sổ. Từ đây: `first_seen_global = COALESCE(first_seen_pre, first_seen_window)`.

**Kết quả 4c chạy lại (12/11/2026, 981 GB):** 16.470.607 địa chỉ có hoạt động trước 2023; 34.408.775 EOA thuộc cohort. Với 6.728.124 địa chỉ, lần xuất hiện sớm nhất trước 2023 là một lần nhận token, nên danh sách token giả ảnh hưởng trực tiếp tới tuổi tài khoản.

**Kết quả 4c (12/11/2026, bản đầu, 980,8 GB):** 16.477.367 trong 55.511.632 địa chỉ có hoạt động trước 2023. Với `COHORT_START = 2022-01-01`, 36.615.690 trong 45.740.497 EOA thuộc cohort. `fake_tokens` dùng ở đây là danh sách theo cửa sổ 2023 (điểm chờ quyết định 2 của 3a).

`05a` (chạy thử, chỉ đếm, chưa điền `N_NEG`):

| `source_group` | `eoa_usable` | `eoa_usable_cohort` | `eoa_legacy_dropped` | `contract_dropped` |
|---|---:|---:|---:|---:|
| `muldi_b4e` | 130 | **34** | 96 | 21 |
| `scamsniffer` | 2.523 | **2.496** | 27 | 247 |
| `poisoning` (không làm seed) | 1.267.887 | 1.267.885 | 2 | 9.538 |

Nếu mentor duyệt cohort, seed dương là **2.530** (98,7% ScamSniffer), và `N_NEG = 100 × 2.530 = 253.000`. Chưa điền vào config.

**Mentor duyệt cohort (12/11):** mốc `COHORT_START = 2022-01-01`; lớp dương là "EOA bị ScamSniffer gắn cờ trong thời kỳ drainer". `05a` chạy lại sau quy tắc mạo danh: seed dương vẫn **2.530** (34 + 2.496), `poisoning` dùng được 351.763. **`N_NEG = 253.000`** đã điền vào `config_main.yaml`. Đối soát với `02e` (2.620 EOA, 115 cũ) ở `PROCESS_LOG` #38 và `qc/05q_cohort_reconcile.csv`: chênh lệch hoàn toàn do định nghĩa (37 EOA chỉ có cạnh internal/token, 4 EOA chỉ có cạnh rác, 2 EOA có hoạt động trước 2022 không phải giao dịch thường).

---

### Bước 5 — Chọn seed

**Bắt buộc:** `maps/entity_labels.csv` phải có nội dung và đã tải vào `ethhg_shared.entity_labels` trước khi chạy bước này.

```bash
.venv/bin/python scripts/05_entity_labels.py
bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 --allow_quoted_newlines ethhg_shared.entity_labels maps/entity_labels.csv \
  address:STRING,entity_type:STRING,name:STRING,source:STRING,license:STRING,ntype_rule:STRING
R --yes sql/05q_entity_coverage.sql sql/05q_unlabeled_hubs.sql
```

**Bản hiện tại** (12/11/2026, đã tải lên) có 10.518 địa chỉ: 9.287 `dex`, 826 `exchange`, 336 `bridge`, 54 `mixer`, 10 `infra`, 5 `service`. Không địa chỉ nào trùng nhãn `phish`.

**Bổ sung 12/11.**
- Thêm 12 sàn vào bảng `EXCHANGES` của `05_entity_labels.py`: Bitvavo, ChangeNOW, Coinhako, CoinList, CoinW, Hoo.com, LAToken, MaskEX, Paxos, Revolut, Shakepay, Uphold. Sửa mẫu loại `pay\b` thành `\bpay\b`, vì mẫu cũ chặn nhầm tên sàn "Shakepay".
- Kết quả: thêm 130 địa chỉ, không địa chỉ nào bị bớt hay đổi loại. 11 trong top 100 hub chưa có nhãn nay đã có nhãn.
- **Chuyển `service`/`infra` sang quy tắc (12/11, mentor):** chỉ gán từ nhãn công khai hoặc quy tắc on-chain; mỗi dòng có cột **`ntype_rule`** (`label:<nhãn>`, `label-role:<dự án L2>`, `onchain:<quy tắc>`, `manual-public-label:<nhãn>`). `maps/entity_labels_extra.csv` chỉ còn 2 dòng `exchange`; script dừng nếu file này có `service`/`infra`.
  - `service` (88): nhãn `payments`, `alphapo`, `coinspaid`, `bitpay`, `gambling`; nhãn `circle`/`centre` chỉ lấy ví "Circle", "Circle: Deposit", "Circle: BUIDL Off-Ramp".
  - `infra` (271): nhãn `mev-builder` (trừ "MEV Bot"); tên thẻ vai trò (batcher, batch submitter/poster/committer, sequencer, proposer, L2 operator) trong nhãn của các dự án L2; và `sql/05c_infra_onchain.sql` → `maps/entity_labels_onchain.csv` (90 địa chỉ mới; 21 GB), chạy **một lần cho 2023–2024** để phủ cả OOT trước khi đóng băng `maps/`:
    - `block_fee_recipient`: địa chỉ nhận phí của ≥ 0,1% số block trong một năm (51 địa chỉ: beaverbuild, Titan, rsync, Flashbots, BuilderNet, vault của Lido, Rocket Pool...);
    - `blob_sender`: ví gửi ≥ 100 giao dịch blob trong ≥ 30 ngày của 2024 (77 địa chỉ, gồm batcher Base `0x5050…76c9` mà hai repo không có). Điều kiện số ngày loại các ví blobscription cuối 03/2024.
  - Bỏ "ZachXBT: Old Donate" (ví quyên góp, không phải service).
  - **Bản hiện tại** (12/11, đã tải lên kèm cột `ntype_rule`): **10.862** địa chỉ: 9.287 `dex`, 826 `exchange`, 336 `bridge`, 271 `infra`, 88 `service`, 54 `mixer`. Lệnh tải: thêm `,ntype_rule:STRING` vào schema.
- 89 hub còn lại nằm trong `qc/05q_unlabeled_hubs_review.csv` để soát tay trên Etherscan web:
  - 17 hub có thẻ ở nhóm chưa ánh xạ **đã được thêm** (12/11) qua `maps/entity_labels_extra.csv`, file mà `05_entity_labels.py` gộp vào:
    - `infra` (10): MEV builder, L2 batcher, L2 operator;
    - `service` (5): Stake.com, AlphaPo, CoinsPaid, Circle, ZachXBT: Old Donate. ZachXBT là ví quyên góp cũ, không phải dịch vụ; được thêm để không làm seed không nhãn;
    - `exchange` (2): ChangeNOW (thẻ trống), Bitstamp: Deployer.
  - 72 hub không có thẻ nào.

- **Nguồn:** [brianleect/etherscan-labels](https://github.com/brianleect/etherscan-labels) (commit `923aba7`, dừng ở 10/2023) và [dawsbot/eth-labels](https://github.com/dawsbot/eth-labels) (commit `d9b21ae`, 09/2026). Hai repo ghi giấy phép MIT, nhưng nhãn gốc lấy từ Etherscan; **chưa xác minh điều khoản, phải kiểm tra trước khi công bố**.
- **Bộ lọc:** nguồn có nhiều rác, ví dụ nhóm `bilaxy` chứa thẻ "Binance Dep:" (địa chỉ nạp tiền của người dùng). Với sàn, tên thẻ phải chứa tên sàn; mọi nhóm đều loại thẻ vesting, token, quản trị, địa chỉ nạp tiền. Script dừng nếu 9 địa chỉ đối chứng bị xếp sai.
- **Độ phủ** (06/2023, chỉ giao dịch thường):

| Nhóm | Có nhãn | Tỉ lệ hoạt động được phủ |
|---|---:|---:|
| Top 100 EOA | 40 (37 sàn) | 53% |
| Top 1.000 EOA | 105 | 40% |
| Top 5.000 EOA | 137 | 32% |
| Top 100 contract | 21 | 43% |
| Top 5.000 contract | 105 | 31% |

- **Hạn chế:**
  - Các hub lớn chưa có nhãn nằm trong `qc/05q_unlabeled_hubs_ethhg_main.json`, ví dụ một EOA có 349.312 giao dịch trong tháng. `HUB_DEG` vẫn chặn mở rộng từ chúng, nhưng chúng vẫn có thể thành seed không nhãn và mang loại `eoa` ở Bước 9b.
  - 89,5% nhãn `dex` là pool Balancer, SushiSwap cũ; cặp Uniswap gần như không có nhãn và phải nhờ quy tắc 8 của Bước 9b.
  - Có thẻ bị xếp chưa thật đúng, ví dụ "0x: Uniswap Bridge" thành `bridge`.
  - Bản dawsbot chụp năm 2026 nên có thông tin sau cửa sổ. Điều này chỉ ảnh hưởng tới loại node, không ảnh hưởng nhãn phishing.

```bash
R --yes sql/05a_count_pos.sql      # đặt N_NEG = SEED_NEG_RATIO × eoa_usable của phish vào config
R sql/05b_seeds.sql
```

**Sửa `05a`, `05b` cho cohort** (11/11). Thêm vào cả hai file:

```sql
-- JOIN thêm (05a: vào FROM; 05b: vào CTE eoa)
LEFT JOIN `{P}.{DS}.first_seen_pre` fs USING (address)

-- Điều kiện cohort
COALESCE(fs.first_seen_pre, a.first_seen_window) >= TIMESTAMP('{COHORT_START}')
```

- **`05b`:** thêm điều kiện cohort vào `WHERE` của CTE `eoa`. Vì cả `pos` và `neg` đều lấy từ `eoa`, hai lớp được lọc giống hệt nhau.
- **`05a`:** thêm cột `source_group` (cùng biểu thức `CASE` như `02e`) vào `GROUP BY`; thêm hai cột `eoa_usable_cohort` (có điều kiện cohort) và `eoa_legacy_dropped` (ngoài cohort).
- Đặt `N_NEG = SEED_NEG_RATIO × tổng eoa_usable_cohort` của `phish`.

**Độ chín của nhãn theo tháng xuất hiện đầu tiên** (`sql/05q_label_maturity.sql`, 7,8 GB; `qc/05q_label_maturity.csv`). Cùng bộ lọc EOA với `05b`. Tỉ lệ phisher trên 100 nghìn EOA theo tháng của `first_seen_global`:

| Tháng | 01/23 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12/23 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Seed dương | 271 | 278 | 262 | 258 | 247 | 155 | 146 | 212 | 109 | 82 | 9 | 1 |
| /100k EOA | 14,2 | 14,1 | 11,4 | 11,3 | 10,5 | 6,5 | 5,6 | 9,3 | 4,9 | 3,7 | 0,38 | 0,04 |

Nhãn **chưa chín** ở cuối năm: ScamSniffer không thêm địa chỉ sau 02/12/2023, và tài khoản xuất hiện từ 09/2023 có tỉ lệ dương giảm mạnh. Chia 70/10/20 theo thời gian sẽ đặt tập test vào khoảng 10–12/2023, nơi gần như không có nhãn dương; phải báo cáo và để mentor quyết định cách chia (Mục 10). Các tháng 2022 chỉ gồm địa chỉ còn hoạt động trong 2023, nên không so trực tiếp với 2023.

**Kết quả `05b` (12/11/2026):** 2.530 seed dương, 253.000 seed không nhãn.

**Kiểm tra tay 100 seed dương** (`sql/05q_pos_sample100.sql`, `qc/05q_pos_sample100_review.csv`; 10 MulDiGraph/B4E + 90 ScamSniffer, chọn theo hash): 75 có cờ Phish/Hack trên Etherscan (62 do nguồn độc lập với ScamSniffer), 5 liên kết trực tiếp với ví Fake_Phishing, 5 có hành vi giống drainer, 13 không rõ, 2 đáng nghi (một địa chỉ nạp tiền Binance, một ví giao dịch DeFi bình thường). Có bằng chứng ủng hộ 85/100; ước lượng nhiễu nhãn dương rõ ràng khoảng 2%, phần không kiểm chứng được khoảng 13%. 4/100 seed chỉ có bậc 1. Giữ nguyên lớp dương; ghi tỉ lệ này vào `qc_report.md`.

**Quy ước:**
- `label = 1` là phishing; `label = NULL` là **không nhãn** (PU), không phải "bình thường".
- Địa chỉ `poisoning` không là seed dương và không làm seed không nhãn. Chúng vẫn có thể vào đồ thị qua mở rộng. Việc đưa poisoning vào lớp dương là quyết định của mentor; mặc định là không.
- `contract_dropped` của `phish` ghi vào QC là `drainer_contract`. `excluded` chỉ khác 0 ở OOT.
- **Cohort:** địa chỉ `phish` ngoài cohort (`first_seen_global < COHORT_START`) không làm seed dương, cũng không làm seed không nhãn. Chúng vẫn có thể vào đồ thị qua mở rộng và vẫn mang `label = 1` trong `labels.parquet`, kèm `cohort = 'legacy'`. Đánh giá chỉ tính trên seed. Có dùng chúng làm nhãn đã biết trong masked label embedding hay không là quyết định ở bước mô hình; mặc định là không.

---

### Bước 6 — Mở rộng k-hop (cổng duyệt quy mô)

```bash
R sql/06a_hop1.sql sql/06b_hop2.sql
R --yes sql/06c_scale_qc.sql
```

- **Hop 1:** mọi seed vào đồ thị. Seed có bậc không vượt `HUB_DEG` mở rộng toàn bộ láng giềng. **v0.5 (D2):** seed là hub mở rộng tất định tối đa `HUB_SEED_CAP` (1.000) láng giềng (thứ tự `FARM_FINGERPRINT(address || SALT)`); các láng giềng này có `expandable = FALSE`, không vào frontier hop 2. Nếu `node_set` vượt `NODE_MAX`, giảm `HUB_SEED_CAP` xuống 300 trước khi chỉnh tham số khác.
- **Hop 2:** từ node hop 1 không phải seed, không phải hub, rút mẫu theo `HOP2_PERMILLE`. Nếu `K_HOP = 1`, sao chép `nodes_hop1` thành `node_set`.

**Cổng quy mô:**
- `nodes_hop1` đã vượt `NODE_MAX`: giảm `SEED_NEG_RATIO` hoặc `HUB_DEG`, vì `HOP2_PERMILLE` không tác động lên hop 1. Cần mentor duyệt. Đổi `SEED_NEG_RATIO` thì chạy lại từ 5b.
- `node_set` vượt `NODE_MAX`: giảm `HOP2_PERMILLE`, rồi đến `HUB_DEG`.
- Dưới 1 triệu node: tăng `HOP2_PERMILLE`.
- OOT nên dùng cùng tham số với cửa sổ chính; nếu buộc phải chỉnh, ghi vào manifest như một khác biệt về pipeline.
- Mentor duyệt quy mô từng cửa sổ.

**Kết quả cả năm 2023 (12/11/2026):** 255.530 seed (2.530 dương; 56 seed là hub, không mở rộng) → 852.921 node hop 1 → **2.630.484 node** (`HUB_DEG` 5.000, `HOP2_PERMILLE` 100), dưới `NODE_MAX`. Cổng quy mô đạt; không chỉnh tham số. Quét 331 GB.

Pilot 1 ngày: 16.160 seed → 33.499 node hop 1 → 67.023 node. Không suy ra được quy mô cả năm từ con số này, vì bậc của node tăng theo độ dài cửa sổ.

---

### Bước 7 — Trích cạnh và đánh dấu cạnh rác

Mỗi bảng chỉ giữ cạnh có **cả hai đầu mút** trong `node_set`. **Cạnh rác vẫn được trích** và đánh dấu riêng.

```bash
R sql/07a_e_tx.sql sql/07b_e_internal.sql sql/07c_e_token.sql
R sql/07d_e_poison.sql sql/07e_e_junk.sql sql/07g_deg_junk.sql
R --yes sql/07h_poison_coverage.sql
```

- **7a.** `sub_id` là chuỗi rỗng, để JOIN theo `(tx_hash, sub_id)` hoạt động đúng.
- **7b** (12/11/2026): không đọc `traces.input`, nên `method_id` của cạnh internal luôn null. Chi phí giảm từ 1.769 GB xuống 471 GB. Cột này không dùng cho `etype` (9c), `07d` hay `07e`.
- **7c.** Lọc từ `token_events`. Tỉ lệ `unparsed` lấy từ `03q_unparsed`, không cần quét lại (QC #16). Mint/burn có đầu `0x0`, tự bị loại khỏi danh sách cạnh.
- **7d. Dò poisoning**, không dùng nhãn. Một cạnh giá trị thấp (ERC-20 số lượng 0, token giả, ETH dưới `DUST_ETH`) là poisoning nếu một đầu có 4 ký tự hex đầu và 4 ký tự hex cuối trùng với đối tác thật của đầu kia, và đầu kia đã giao dịch thật với đối tác đó trong `POISON_LOOKBACK_H` giờ. Xét cả hai chiều. Chỉ thấy đối tác nằm trong `node_set`.
- **7e.** Thứ tự ưu tiên của lý do chính: `poison_lookalike` > `fake_token` = `impersonation_token` > `mass_airdrop` > `zero_value_token` > `zero_eth` > `dust_eth`. Một token chỉ có một `fake_reason`, nên hai lý do ngang hàng không bao giờ cùng gắn một cạnh. `07d` coi cả hai là ứng viên poisoning và không coi là cạnh thật.
- **7g. `deg_junk`:** đếm trên toàn `ev_window`, kể cả cạnh có đầu mút ngoài `node_set`, nên phản ánh đúng mức bị spam của node.
- **7h. Độ phủ poisoning:** báo số nhãn poisoning trong `node_set` và số cạnh `poison_lookalike`. Cạnh rác có đầu ngoài `node_set` không vào `edges.parquet`, nên thử nghiệm ablation chỉ thấy phần nhỏ của poisoning. Nếu mentor muốn nghiên cứu poisoning như một quan hệ, phải quyết định đưa lookalike chạm tới seed vào đồ thị. Mặc định là không.

**7f. Hiệu chỉnh ngưỡng cạnh rác (cổng duyệt).** Làm **trên cửa sổ chính, trước khi chạy OOT**.

1. **Độ chính xác:** lấy ngẫu nhiên 50 cạnh mỗi lý do, kiểm tra tay trên Etherscan web. Đạt khi ≥ 90% đúng là rác. Nếu một lý do có dưới 50 cạnh, kiểm tra toàn bộ và ghi rõ cỡ mẫu.
   - **`mass_airdrop`: lấy mẫu phân tầng theo token** (mentor 12/11), không ngẫu nhiên theo cạnh: chia 50 cạnh cho các token đóng góp nhiều cạnh nhất, cộng một phần cho đuôi (ví dụ 30 cạnh từ top 10 token, 20 cạnh từ phần còn lại). Kiểm tra riêng phân phối token hợp lệ và chuyển hàng loạt qua Disperse.
   - **`impersonation_token`:** đo riêng (ngang hàng `fake_token`). Mẫu phải có token MC "Memecoin" `0x28a3…6fda` và các token trùng symbol tình cờ với token hợp lệ chưa có trong danh mục; đây là chỗ quy tắc dễ bắt nhầm. Token lọt hay bắt nhầm ghi lý do, **không thêm tay vào quy tắc**.
   - **So ảnh hưởng của cạnh rác giữa hai lớp seed** (mentor 12/11): với seed dương và seed không nhãn, đo (a) tỉ lệ cạnh bị đánh dấu rác trên tổng cạnh của seed, (b) số seed có bậc trên cạnh sạch dưới `MIN_DEG`. Tính từ `e_*` và `e_junk` của Bước 7, gần như không quét thêm. Nếu seed dương mất cạnh nhiều hơn hẳn seed không nhãn, bộ lọc đang thay đổi cấu trúc phân biệt hai lớp: báo cáo, và ablation với `edges.parquet` càng cần thiết.
   - Báo lại các tỉ lệ cạnh rác sau mỗi lần chạy lại 3a.
2. **Độ phủ (chỉ báo cáo):** tỉ lệ cạnh chạm địa chỉ `poisoning` bị đánh dấu, lấy từ `07h`.
3. Nếu không đạt: chỉnh `DUST_ETH`, `AIRDROP_FANOUT`, `POISON_LOOKBACK_H`, `FAKE_MAX_INITIATORS`, `FAKE_MAX_SELF_SHARE`, `IMPERSONATION_CATALOG` hoặc danh mục token, rồi **chạy lại từ Bước 3 đến hết 7h** (tốn khoảng $20–25 mỗi lần). Chạy lại ít hơn sẽ làm `node_set` và seed không khớp với `ev_clean`.
**Kết quả vòng 7f thứ nhất (12/11/2026; `qc/07f_sample_1112.csv`, PROCESS_LOG #49–#50).**

| Lý do | Cạnh trong đồ thị | Đúng / 50 | Ghi chú |
|---|---:|---:|---|
| `zero_eth` | 511.530 | 50 | 40 là tự gửi |
| `dust_eth` | 54.081 | 50 | 34 là tự gửi |
| `zero_value_token` | 1.238.368 | 50 | 37 cặp có cạnh sạch khác |
| `poison_lookalike` | 120.466 | 50 | 43 chạm nhãn poisoning |
| `fake_token` | 345.025 | 50 | 6 chỉ có căn cứ hành vi |
| `mass_airdrop` | 3.780.874 | 44 (có trọng số 85–90%) | WETH thật bị gắn ăn theo; bot MEV; Bulksender hợp lệ |
| `impersonation_token` | 984.266 | **21 (không đạt)** | Trùng ký hiệu tình cờ với dự án tên riêng |

So hai lớp seed: tỉ lệ cạnh rác 1,9% (dương) và 5,0% (không nhãn), không seed nào dưới `MIN_DEG`. Bộ lọc không làm seed dương mất cạnh nhiều hơn.

Sửa đổi cho vòng 2 (chạy lại từ 3a đến 7): mạo danh v2 (trùng cả symbol và name của cùng một token Uniswap có trước `T1`, cộng ngụy trang và ETH gốc); `mass_airdrop` đánh dấu theo cặp (giao dịch, token). Vòng 2 lấy mẫu mới (đổi hạt giống), 50 cạnh đuôi cho `mass_airdrop`.

**Vòng 2 (12/11/2026; `qc/07f_sample_r2_1112.csv`, PROCESS_LOG #51–#52).** Mẫu mới cho hai lý do có quy tắc đổi. `impersonation_token` (v2) **đạt 49/50** (424.814 cạnh trong đồ thị). `mass_airdrop` (khoá theo cặp giao dịch–token) **chưa đạt**: top 10 token 27/30, đuôi 38/50 (có trọng số khoảng 78%). Mười phân phối hợp lệ (presale drop, Disperse của deployer, thưởng holder) đều gửi số lượng khác nhau; spam gửi cùng số lượng. Sửa cho vòng 3: `03d` v3 (`AIRDROP_UNIFORM = 0.8`, `AIRDROP_TRADE_RATIO = 0.5` cho ERC-20; NFT giữ fanout), `04c` phủ mọi địa chỉ của `ev_window`.

**Vòng 3 (v0.5, D5; `sql/07f_sample_r3.sql`, hạt giống `7f3`).** Sau khi chạy lại từ `03d` v3 tới 07h. Cỡ mẫu: `mass_airdrop` 40 cạnh top 10 token (4 × 10) + 80 cạnh phần đuôi; `impersonation_token` 50 cạnh mới (gộp vòng 2 thành n = 100). **Quy tắc đạt (đăng ký trước khi xem mẫu):** tỉ lệ đúng ≥ 0,90 (có trọng số theo tầng với `mass_airdrop`) và cận dưới Clopper–Pearson 95% ≥ 0,80 (đuôi: ≥ 72/80; mạo danh gộp: ≥ 90/100). **Không đạt:** không chạy lại; lý do đó vào `CLEAN_KEEP_REASONS` (giữ trong `edges_clean`, vẫn mang `junk_reason` để ablation) và ghi giới hạn.

**Kết quả vòng 3 (27/11, #55): ĐẠT.** `impersonation_token` gộp 97/100 (cận dưới 0,915); `mass_airdrop` top-10 40/40, đuôi 77/80 (cận dưới 0,894), có trọng số 0,965. Ngưỡng đóng băng: `qc/freeze_v1_hashes.txt`. Chi tiết từng cạnh: `qc/07f_sample_r3_review_1127.csv`.

4. **Sau khi mentor duyệt, đóng băng ngưỡng.** OOT dùng đúng ngưỡng này.
5. Nếu cửa sổ chính có quá ít poisoning, có thể hiệu chỉnh trên 10–12/2023 với `config_cal.yaml`, dataset `ethhg_cal` (tạo từ `config_main.yaml`, đổi `dataset`, `T0`, `T1`), chạy Bước 3b–3e và 7. Không chạy 3a với config này khi `fake_tokens` còn ở `{SH}`, vì sẽ ghi đè danh sách của cửa sổ chính. Ghi chi phí vào manifest.

---

### Bước 8 — Thuộc tính node và xuất dữ liệu

```bash
R sql/08a_contract_info.sql
R sql/08b_first_seen.sql
for f in sql/08c_export_*.sql; do R --yes "$f"; done
R --yes sql/08d_export_shared_*.sql     # chỉ cần một lần
gcloud storage cp -r gs://project-f616f6ea-ee60-4853-ab8-ethhg/ethhg/v1/ethhg_main    ./raw/main/
gcloud storage cp -r gs://project-f616f6ea-ee60-4853-ab8-ethhg/ethhg/v1/ethhg_oot2024 ./raw/oot2024/
gcloud storage cp -r gs://project-f616f6ea-ee60-4853-ab8-ethhg/ethhg/v1/ethhg_shared  ./raw/shared/
```

- **8a.** Gồm cả token contract ngoài `node_set`, đánh dấu bằng `in_node_set`. Pilot quét 97 GB theo dry-run (tính phí 56 GB). **v0.5 (D9):** không lưu bytecode (chỉ `bytecode_len`, `bytecode_sha256`); thêm `eip1167_impl` (minimal proxy 45 byte), `sighashes_sorted`, `sighash_cluster`.
- **8e (mới).** `sql/08e_impl_info.sql`: loại của implementation EIP-1167 cho quy tắc 7.
- **8c.** Bỏ (v0.5, D10): đồ thị cuối được dựng trên BigQuery ở Bước 9, nên không cần xuất bảng trung gian.
- **8b (sửa 11/11).** Không quét lịch sử nữa. Phần lịch sử trước `T0` đã có ở `04c`, với cùng các quy tắc: bỏ qua lần nhận token số lượng 0, token giả, ETH thuần giá trị 0, và dùng `receipt_gas_used > 21000` thay cho `input != '0x'`. Mọi node trong `node_set` đều có trong `addr_activity`, nên đều có giá trị, kể cả node chỉ nhận ERC-1155.

```sql
-- sql/08b_first_seen.sql
CREATE OR REPLACE TABLE `{P}.{DS}.first_seen` AS
SELECT n.address,
       COALESCE(p.first_seen_pre, a.first_seen_window) AS first_seen_global
FROM `{P}.{DS}.node_set` n
JOIN `{P}.{DS}.addr_activity` a USING (address)
LEFT JOIN `{P}.{DS}.first_seen_pre` p USING (address);
```
- **Kiểm tra:** số dòng đọc bằng DuckDB phải bằng số dòng trên BigQuery; ghi cả hai vào manifest.

---

### Bước 9 — Dựng đồ thị cục bộ

> **v0.5 (D9):** Bước 9 chạy trên BigQuery. Thứ tự: `09a_method_rank.sql` → `scripts/09a_method_groups.py` → tải `ethhg_shared.method_groups`; `09b_contract_clusters.sql` → `scripts/09b_name_clusters.py` → tải `ethhg_shared.contract_clusters`; `09c_token_meta` → `09d_nodes` → `09e_edges` → `09f_labels` → `09q_*` → `09g_export_*` → tải về → `scripts/09h_verify_parquet.py`. Bảng methodId và tên cụm sinh tự động (selector trong `maps/method_groups_seed.csv` và quy tắc trong `maps/cluster_rules.csv` đã kiểm bằng keccak256); dòng `needs_review` soát sau, sửa thì chạy lại từ `09d`.

Chạy cho cửa sổ chính trước. OOT dùng nguyên `maps/` đã đóng băng.

**9a. Nhóm methodId** (chỉ xây trên cửa sổ chính)
1. Xếp hạng methodId trong `e_tx` theo tần suất; lấy top-K phủ ít nhất `METHOD_COVERAGE`.
2. Tra chữ ký qua 4byte.directory, openchain/Sourcify. Một methodId có thể ứng với nhiều chữ ký.
3. Gán vào `maps/method_groups.csv` (`method_id, signature, group`). Các nhóm: `transfer`, `approve_permit` (approve, increaseAllowance, setApprovalForAll, permit và biến thể), `swap`, `deposit_withdraw`, `nft_ops`, `other`. Mọi dòng phải kiểm chứng lại.
4. Chủ động thêm các selector nhóm permit dù không lọt top-K, và ghi rõ dòng nào được thêm theo cách này.
5. MethodId không có trong bảng được gán `other`.

**9b. Gán loại node.** Quy tắc đầu tiên khớp sẽ thắng. Chỉ xét dòng `contract_info` có `in_node_set = true`.

| # | Điều kiện | Loại node |
|---|---|---|
| 1 | Có trong `maps/entity_labels.csv` | `exchange` / `dex` / `bridge` / `mixer` / `service` / `infra` (hai loại sau thêm 12/11, mentor duyệt): `service` = cổng thanh toán, cờ bạc, ví nhận tiền của nhà phát hành stablecoin (người dùng chủ động gửi tiền, gần `exchange`, có thể là kênh rút của phisher); `infra` = MEV builder, fee recipient lớn, L2 batcher/sequencer/proposer (nhận giao dịch theo cơ chế giao thức). `ntype_rule` lấy từ cột cùng tên của `entity_labels` |
| 2 | Không có trong `contract_info`, **hoặc** `is_7702_delegation = true` | `eoa` |
| 3 | Có trong `fake_tokens` (cả `spoofed_events` lẫn `impersonation`), **hoặc** token contract có tỉ lệ cạnh rác ≥ `SPAM_TOKEN_SHARE` | `spam_token` |
| 3b | **(v0.5)** Interface pool DEX: Uniswap V2 pair (`getReserves` 0x0902f1ac, `swap` 0x022c0d9f, `token0` 0x0dfe1681, `token1` 0xd21220a7) hoặc V3 pool (`slot0` 0x3850c7bd, `swap` 0x128acb08, `token0`, `token1`). Phải đứng trước quy tắc 6 vì pair V2 là ERC-20 (LP token) | `dex` |
| 4 | Phát ra event ERC-1155 trong cửa sổ | `nft` |
| 5 | `is_erc721 = true` hoặc phát ra Transfer 4 topic | `nft` |
| 6 | `is_erc20 = true` hoặc phát ra Transfer 3 topic | `erc20` |
| 7 | Bytecode là minimal proxy EIP-1167 (`0x363d3d373d3d3d363d73`) | Lấy loại của implementation |
| 8 | Thuộc cụm lớn theo hash của `function_sighashes` đã sắp xếp, có tên trong `maps/contract_clusters.csv` (tự động theo `maps/cluster_rules.csv`: `smart_wallet` cho Safe, ERC-4337; `dex` cho Curve, Balancer; còn lại đặt tay theo interface, không theo nhãn) | Tên cụm |
| 9 | Còn lại | `contract_other` |

Ghi chú:
- Nhãn `phish`, `poisoning` **không bao giờ** được dùng để gán loại node, kể cả với contract drainer, vì sẽ rò rỉ nhãn sang láng giềng.
- Ví nóng của sàn được gán `exchange` và không thuộc tập node cần phân loại. `service` và `infra` cũng vậy: không làm seed (`05b` loại mọi địa chỉ trong `entity_labels`) và không thuộc tập node cần phân loại.
- Loại từ `entity_labels` chỉ đến từ nhãn công khai hoặc quy tắc on-chain (cột `ntype_rule`), không bao giờ suy từ nhãn phishing.
- Ghi cột `ntype_rule`.
- **Ngưỡng bắt buộc:** `contract_other` dưới 50% tổng số contract.

**9c. Gán loại cạnh.**

| Bảng nguồn | Điều kiện | `etype` |
|---|---|---|
| `e_tx` | `is_create` | `create` |
| `e_tx` | `method_id IS NULL` | `eth_transfer` |
| `e_tx` | còn lại | `call_<group>` |
| `e_internal` | `trace_type = 'create'` | `create` |
| `e_internal` | còn lại | `internal` |
| `e_token` | `std = 'erc20'` | `erc20_transfer` |
| `e_token` | `std IN ('erc721','erc1155')` | `nft_transfer` |
| `e_token` | `std = 'transfer_unindexed'` | `nft_transfer` nếu token có `is_erc721 = true` trong `contract_info`, ngược lại `erc20_transfer`; báo cáo số token không có dòng trong `contract_info` |

Sau đó JOIN với `e_junk` theo `(tx_hash, sub_id, src_table)` để ghi `junk_reason` (lý do chính) và `junk_reasons` (tất cả, nối bằng `|`).

**9d. Ghi đầu ra** vào `graph/v1/<cửa sổ>/` (v0.5, D10: xuất `edges_clean` và `edges_junk`; `edges` = hợp hai phần):

| File | Nội dung | Dùng cho |
|---|---|---|
| `edges.parquet` | **Mọi** cạnh, kèm `junk_reason` | Lưu trữ, ablation |
| `edges_clean.parquet` | Cạnh có `junk_reason IS NULL` | **Đầu vào mặc định của mô hình và phép đo heterophily** |
| `nodes.parquet` | Mọi node | |
| `labels.parquet` | Nhãn | |

`edges.parquet`:

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `edge_id` | int64 | |
| `src`, `dst` | string | Chữ thường |
| `etype` | string | Theo 9c |
| `ts` | int64 | Unix giây |
| `block_number` | int64 | |
| `tx_hash`, `sub_id` | string | Bộ `(tx_hash, sub_id, etype)` là duy nhất |
| `value_eth` | float64 | ETH; với token, giá trị đã chia decimals nếu có |
| `amount_raw` | string | Wei (cạnh tx, internal). **v0.5:** null với cạnh token |
| `amount_hex` | string | **v0.5:** dữ liệu gốc của cạnh token (uint256 vượt BIGNUMERIC nên không đổi sang thập phân trên BigQuery); token id với ERC-721 |
| `token_address` | string | Chỉ cạnh token; có thể nằm ngoài `node_set` |
| `gas`, `gas_used` | int64 | Null với cạnh token |
| `gas_price` | int64 | Chỉ cạnh tx |
| `is_error` | bool | Chỉ cạnh tx; internal và token đã lọc thành công |
| `method_id` | string | |
| `junk_reason`, `junk_reasons` | string | Null nếu là cạnh sạch |

`nodes.parquet`: `node_id`, `address`, `ntype`, `ntype_rule`, `is_contract`, `created_at`, `first_seen_global`, `first_active`, `fa_tx_out`, `first_seen_window`, `last_seen_window`, `deg_window` (trên cạnh sạch), `deg_junk` (từ `07g`, null là 0), `is_seed`, `is_hub`, `is_hub_seed`, `via_hub_sample_only`. **Cột nào được dùng làm đặc trưng, cột nào bị cấm: `maps/feature_policy.csv` (D4).**

`labels.parquet`: `address`, `node_id`, `label` (1 = `phish`; null = không nhãn), `label_type`, `is_drainer_contract`, `sources`, `source_group` (`scamsniffer` / `muldi_b4e` / `both` / nguồn bổ sung ở 1f), `cohort` (`fresh` nếu `first_seen_global ≥ COHORT_START`, ngược lại `legacy`), `first_listed`, `listed_before_t0` (v0.5), `in_seed`, `first_seen_global`.

---

### Bước 10 — Cửa sổ OOT 2024 (⏸ tạm hoãn)

Không chạy bước này cho tới khi có quyết định mới. Khi mở lại, chỉ bắt đầu sau khi: mentor đã quyết định vai trò OOT, cửa sổ chính đã qua QC, và ngưỡng 7f đã đóng băng.

1. **Đóng băng:** ghi hash của mọi file trong `maps/` và của `config_main.yaml` vào manifest; từ đây không sửa các file này.
2. **Cấu hình:** `config_oot2024.yaml` chỉ khác ở `dataset`, `T0`, `T1`, `EXCLUDE_TABLE`, `N_NEG`, `COHORT_START`. `HOP2_PERMILLE` được chỉnh nếu vượt trần, phải ghi lại.
3. **Token giả:** quy tắc, `FAKE_MAX_INITIATORS`, `FAKE_MAX_SELF_SHARE` và whitelist giữ nguyên như cửa sổ chính, nhưng **danh sách phải tính lại cho 2024** bằng `03a_fake_candidates`, `03a_fake_tokens`, `03a_qc_fake_top`. Dùng lại danh sách 2023 sẽ bỏ sót token đầu độc mới của 2024. Điều kiện trước: đã chuyển hai bảng này sang `{DS}` (Bước 3a, điểm chờ quyết định 3). Kết quả soát trên 2024 chỉ để báo cáo, không dùng để chỉnh ngưỡng.
4. **Chạy** `3b`–`3e`, 4, 5, 6, 7, 8 với `--config config_oot2024.yaml`. Các bước 1, 2a dùng chung, không chạy lại.
5. **Bước 9** dùng nguyên `maps/`. Báo thêm độ phủ của bảng methodId trên 2024 (thấp hơn là phát hiện về drift, **không** sửa bảng) và tỉ lệ `contract_other`.
6. **Chống rò rỉ:** seed OOT đã loại seed cửa sổ chính; báo số seed OOT có `first_seen_global < 2024-01-01` như một tập con riêng; báo chồng lấn `node_set`.
7. **Đầu ra:** `graph/v1/oot2024/`, cùng schema.

---

## 6. Ghi manifest

`run_sql.py` ghi mỗi lần chạy vào `runs_<dataset>.jsonl`. Cuối quy trình, gộp vào `manifest.json`:
- nguồn dữ liệu, ngày chạy, ngày hết hạn gói dùng thử;
- `T0`, `T1`, khoảng block của từng cửa sổ;
- toàn bộ tham số và mọi lần chỉnh;
- nguồn nhãn: URL, ngày tải, checksum, commit của ScamSniffer, MD5 của bộ poisoning (`qc/labels.json`);
- số dòng từng bảng ở BigQuery và Parquet;
- tổng GB đã quét và chi phí theo cửa sổ;
- hash các file trong `maps/` tại thời điểm đóng băng.

---

## 7. Kiểm tra chất lượng — `qc_report.md`, mỗi cửa sổ một cột

| # | Kiểm tra | Ngưỡng đạt | Nếu không đạt |
|---|---|---|---|
| 1 | Mọi địa chỉ khớp regex `^0x[0-9a-f]{40}$` | 100% | Tìm bước làm sai định dạng |
| 2 | Mọi `ts` trong `[T0, T1)` | 100% | Kiểm tra lọc thời gian |
| 3 | `(tx_hash, sub_id, etype)` không trùng | 0 dòng | Kiểm tra các JOIN |
| 4 | Trace gốc ≈ số giao dịch trong ngày (`00c`) | Lệch < 1% | Sửa cách nhận diện trace gốc |
| 5 | Số node | 1–3 triệu | Quay lại Bước 6 |
| 6 | `contract_other` / tổng contract | < 50% (cửa sổ chính) | Thêm cụm ở 9b; OOT chỉ báo cáo |
| 7 | Số seed `phish`; tỉ lệ lớp trong seed và tỉ lệ tự nhiên | Báo cáo | — |
| 8 | Đối chiếu tay Etherscan web: 20 địa chỉ (10 phisher, 10 không nhãn) | Thiếu ≤ 20% ở mỗi loại cạnh | Rà điều kiện lọc |
| 9 | Phân bố `etype` trên `edges_clean`; báo cáo cả phân bố `ntype` | Không `etype` nào quá 90% | Xem lại cách nhóm |
| 10 | Mọi node có ít nhất 1 cạnh sạch | 100% | Loại node cô lập, ghi lý do |
| 11 | Số node `is_7702_delegation = true` | 0 | Kiểm tra 8a |
| 12 | Tỉ lệ cạnh rác theo `junk_reason` | Báo cáo; dự kiến OOT cao hơn | Nếu ngược lại, rà quy tắc |
| 13 | Độ chính xác đánh dấu cạnh rác (7f) | ≥ 90% mỗi lý do | Chỉnh ngưỡng, chỉ trên cửa sổ chính |
| 14 | Số nhãn theo `label_type` và nguồn; OOT tách theo nửa năm | Báo cáo | — |
| 15 | Độ phủ `method_groups.csv` | ≥ `METHOD_COVERAGE` ở cửa sổ chính; OOT chỉ báo cáo | — |
| 16 | Tỉ lệ event Transfer `unparsed` (`03q_unparsed`) | < 1% | Bổ sung cách đọc event ở `03b` |
| 17 | Chồng lấn hai cửa sổ: seed, `node_set`, số seed OOT là tài khoản cũ | Seed chồng lấn = 0 | Kiểm tra `EXCLUDE_TABLE` |
| 18 | Top 200 ứng viên đã soát tay theo cột `is_fake` (`03a_qc_fake_top`) | Không có token thật nào `is_fake = TRUE`; token `is_fake = FALSE` có người dùng thật được báo cáo riêng | Thêm vào `token_whitelist_extra.csv`, chạy lại 3a |
| 19 | Mọi node có `first_seen_global`, và không muộn hơn `first_seen_window` (v0.5: đúng theo định nghĩa `LEAST`) | 100% | Kiểm tra 8b |
| 20 | Số seed là hub; độ phủ poisoning (`06c`, `07h`) | Báo cáo | — |
| 21 | Phân rã nhãn `phish` theo `source_group` × `cohort` × có giao dịch có giá trị (`02e`); số seed dương theo `source_group` (`05a`) | Báo cáo | — |
| 22 | Mọi seed có `first_seen_global ≥ COHORT_START` | 100% | Kiểm tra điều kiện cohort ở `05b` |
| 23 | Phân bố tuổi tài khoản (`T1 − first_seen_global`) của seed dương và seed không nhãn: trung vị, IQR | Báo cáo | Nếu chênh lớn, ghi nhận: tuổi có thể là tín hiệu thật hoặc là lối tắt; Mục 10 có baseline kiểm tra |
| 24 | (v0.5, D1) So tuổi cũ và mới (`05q_age_def_compare`): số địa chỉ vào và ra cohort theo lớp | Báo cáo | Nếu một lớp đổi cohort nhiều hơn hẳn lớp kia, ghi nhận như một phát hiện về nhiễu tuổi |
| 25 | (v0.5, D2) Seed hub theo lớp; node chỉ vào qua mẫu của seed hub (`06c`, `09q_qc`) | Báo cáo; `q10_isolated_seeds` = 0 | Tăng `HUB_SEED_CAP` nếu còn seed cô lập |
| 26 | (v0.5, D6) Ô khớp bậc × tháng (`05q_degree_match_pool`) | `frac_pos_with_5x` ≥ 0,9 ở mức theo tháng, quý hoặc quý và bin đôi | **27/11: không đạt** (0,80 / 0,79 / 0,86) → D11: AUROC phân tầng (Mục 10.14) |
| 27 | (v0.5, D3) Seed dương có `first_listed` < `T0` (`05q_first_listed_seeds`) | Báo cáo | — |
| 28 | (v0.5) Parquet khớp BigQuery, `node_id` duy nhất, mọi đầu mút cạnh có trong `nodes`, đủ cột theo `feature_policy.csv` (`09h_verify_parquet.py`) | `ok = true` | Tải lại hoặc xem 9g |

Mentor duyệt `qc_report.md` trước khi bàn giao.

---

## 8. Xử lý sự cố

| Tình huống | Cách xử lý |
|---|---|
| Dry-run báo quét quá lớn | Thu hẹp cửa sổ, hoặc kiểm tra điều kiện `block_timestamp` có thật sự là hằng số. `--max-gb` chặn mặc định ở 4.000 GB |
| Lỗi location khi JOIN | Ba dataset và bucket phải cùng ở US |
| `bq` báo không tìm thấy `gcloud` | Thêm `~/google-cloud-sdk/bin` vào PATH |
| Tín dụng hoặc gói sắp hết | Dừng phân tích phụ; ưu tiên xong 8c và tải về |
| Quá ít `phish` trong cửa sổ chính | Mở rộng lên 18–24 tháng trong 2021–2023 (mentor duyệt) |
| Hop 1 vượt trần | Giảm `SEED_NEG_RATIO` hoặc `HUB_DEG` (mentor duyệt), chạy lại từ 5b |
| OOT bùng nổ số node | Xem QC #12. **Không** chỉnh ngưỡng đã đóng băng; ghi nhận rồi chỉ giảm `HOP2_PERMILLE` |
| Token thật bị gắn `fake_token` | Thêm vào `token_whitelist_extra.csv`, chạy lại từ 3a. Nếu đã đóng băng, ghi vào QC để sửa ở phiên bản sau |
| Event Transfer có số topic khác 1, 3, 4 | Tính vào `unparsed`, xem QC #16 |
| Proxy contract bị xếp sai loại | Xử lý ở quy tắc 7, báo cáo số proxy còn lại |

---

## 9. Phạm vi sử dụng cửa sổ OOT

- OOT **chỉ dùng để test**. Không dùng để chọn mô hình, chọn ngưỡng phân loại hay chỉnh tham số.
- Mọi lựa chọn phải chốt trên validation của cửa sổ chính.
- Với nhãn hiện có, chênh lệch hiệu năng giữa test trong cửa sổ và OOT **không được** diễn giải là phishing thay đổi theo thời gian, vì OOT không có phisher mới của 2024.
- Không kết luận nguyên nhân của thay đổi (ví dụ do AI) khi chưa có bằng chứng.

---

## 10. Bàn giao cho bước sau

1. **26 đặc trưng EOA** và đặc trưng contract: tính lại tại từng mốc t*, chỉ dùng cạnh trong `edges_clean` có `ts ≤ t*`. `deg_junk` chỉ dùng trong ablation, vì nó tính trên cả cửa sổ và có thể chứa thông tin sau t*.
2. **Chia tập 70/10/20** trên các seed của cửa sổ chính (đã thuộc cohort), theo `first_seen_global`; mỗi tài khoản thuộc một tập. Tập phát triển cắt từ đầu train. Thêm một lượt chia theo thành phần liên thông. **Lưu ý 12/11 (`05q_label_maturity`):** tỉ lệ dương theo tháng xuất hiện giảm từ khoảng 14/100k (01/2023) xuống 3,7 (10/2023), 0,38 (11/2023) và 0,04 (12/2023), vì ScamSniffer ngừng thêm địa chỉ từ 02/12/2023. Tập test theo thời gian vì vậy có nhãn chưa chín; mentor cần quyết định giữ cách chia này kèm cảnh báo, cắt mốc nhãn (ví dụ chỉ đánh giá tài khoản xuất hiện trước 10/2023), hay dùng đánh giá PU ở mục 10.
   **Quyết định 12/11 (Claude đóng vai mentor theo yêu cầu người dùng):** giữ cửa sổ, cohort và seed; chỉ đổi cách đánh giá. Mốc độ chín `L` = tháng cuối cùng trước khi tỉ lệ dương/100k EOA giảm xuống dưới 50% trung vị 01–06/2023 (5,68) và ở dưới đó tới hết cửa sổ, tức **L = hết 08/2023** (quy tắc đặt **sau khi** đã xem `qc/05q_label_maturity.csv`, nên không phải đăng ký trước; v0.5 sửa cách gọi). **v0.5:** tính lại `05q_label_maturity` với tuổi mới (D1) theo đúng quy tắc trên; nếu `L` đổi, dùng `L` mới và ghi lại. Chia 70/10/20 theo `first_seen_global` **chỉ trên seed có `first_seen_global` ≤ 2023-08-31** (ước tính: train khoảng 1.796 dương, val khoảng 170, test khoảng 363, tỉ lệ dương test khoảng 0,98%). Seed xuất hiện sau `L` (201 dương, khoảng 70 nghìn không nhãn) vẫn nằm trong đồ thị, **không dùng nhãn khi huấn luyện**, và tạo tập `test_late` báo cáo riêng, có ghi rõ là nhãn chưa chín. So sánh: chia theo thời gian trên toàn bộ seed thì test chỉ có khoảng 78 dương, tỉ lệ dương khoảng 0,15%, thấp hơn train khoảng 8 lần. Không ảnh hưởng Bước 5–8.
3. **OOT đang tạm hoãn.** Nếu mở lại, OOT là tập test thứ hai (Mục 9).
4. Thực hiện danh sách kiểm tra rò rỉ trong Mục 6.2 của bản đề xuất.
5. Chuyển sang `HeteroData` để dùng với H2GB.
6. Đo heterophily trên `edges_clean`, báo cáo thêm trên `edges.parquet`.
7. **Báo cáo theo nguồn nhãn:** AUPRC trên toàn tập test và riêng từng `source_group`. Phép đo heterophily (cổng G0) cũng báo cáo theo `source_group`.
8. **Baseline kiểm tra lối tắt:** một mô hình chỉ dùng tuổi tài khoản. Nếu AUPRC của nó vượt xa đường cơ sở, phân tích điều đó trước khi kết luận về mô hình đồ thị.
9. **Baseline dạng bảng mạnh:** thêm CatBoost hoặc LightGBM trên cùng 26 đặc trưng tính theo t*. Bài FDB (Grover et al., arXiv 2208.14417v3, mục 4.2.2): AUC validation cục bộ và holdout của AutoGluon trên `ieeecis` chênh 0,114 (0,969 so với 0,855), tác giả cho là "có thể" do k-fold không theo thời gian. Trên Elliptic (Bitcoin), một nghiên cứu 2026 cho thấy Random Forest trên đặc trưng thô vượt mọi GNN khi đánh giá inductive nghiêm ngặt.
10. **(Tuỳ chọn) Đánh giá PU theo độ chín của nhãn:** giữ nhãn của tài khoản xuất hiện sớm, ẩn nhãn phần còn lại, đo mức suy giảm. (v0.5: bản arXiv hiện hành của FDB không có "Mục 6" hay giao thức PU; đây là giao thức của dự án, không trích FDB.)
11. Phân tích AUPRC theo tháng (Mục 11, phần 6.6).
12. So sánh heterophily giữa thời kỳ cũ và 2023 (Mục 11, phần C2).
13. **(v0.5, D4) Chính sách đặc trưng:** theo `maps/feature_policy.csv`. Mọi đặc trưng **và** message passing của GNN chỉ dùng cạnh có `ts ≤ t*`. Cột `forbidden` không được dùng; `ablation_only` chỉ dùng trong ablation. Báo thêm ablation không `ntype` (nhãn thực thể lấy từ snapshot sau cửa sổ).
14. **(v0.5, D6 sửa bởi D11 ngày 27/11) Kiểm soát bậc:** QC #26 không đạt ở cả ba mức ô (0,80 / 0,79 / 0,86, hụt ở bậc ≥ 2^9). Thước đo chính: **AUROC phân tầng** theo ô quý × cặp bin log2 bậc sạch tại t* (xác suất một dương xếp trên một không nhãn cùng ô, trung bình có trọng số theo số dương). Phụ: AUPRC tập khớp với k = min(5, số không nhãn ở test cùng ô), chọn tất định theo hash; báo số dương có ít hơn 5. Kèm baseline chỉ-bậc trên tập chính.
15. **(v0.5, D7) Hạ tầng chung:** chia dương ở test theo việc có dương ở train cùng nhóm hạ tầng (`qc/10_infra_groups.csv`) hay không; báo AUPRC riêng hai nhóm (cùng toàn bộ không nhãn ở test). Chỉ để báo cáo.
16. **(v0.5, D3) Nhãn đã gắn cờ trước T0:** báo riêng dương có `listed_before_t0`.

---

## 11. Nội dung cập nhật cho bản đề xuất (04/11/2026)

Số hiệu 6.1, 6.6 và C2 trong mục này là số hiệu của **bản đề xuất**, không phải của SOP. Phần 6.6 và C2 là **kế hoạch phân tích**; chưa có kết quả, vì chưa có đồ thị 2023.

### 6.1 — Cửa sổ dữ liệu

Cửa sổ chính là **01/01/2023 – 01/01/2024** (block 16.308.190–18.908.894), chọn theo mật độ nhãn đo trên BigQuery.

| Chỉ số (chỉ giao dịch thường) | Giá trị |
|---|---:|
| Tổng trượt 12 tháng của số phisher hoạt động | 8.339 |
| Phisher EOA có hoạt động trong cửa sổ | 2.620 |
| Số seed dự kiến với tỉ lệ 1:100 | 264.620 |

- Cửa sổ 12/2022–11/2023 có tổng cao hơn khoảng 2% (8.509). Cửa sổ 2023 được chọn theo quy tắc ưu tiên cửa sổ muộn hơn khi hai cửa sổ xấp xỉ nhau.
- **OOT 2024 tạm hoãn**, vì danh sách ScamSniffer không thêm địa chỉ nào sau 02/12/2023.
- **Phụ thuộc một nguồn nhãn:** mỗi tháng của 2023, 94–98% phisher hoạt động đến từ ScamSniffer. MulDiGraph và B4E chỉ đóng góp 15–37 địa chỉ/tháng.
- **Số chính thức** của seed lấy từ `05a` sau khi có `T0`, `T1`, vì `02a` không đếm internal tx và token.

### 6.6 — Phân tích AUPRC theo tháng

**Mục đích:** xem hiệu năng có ổn định qua các tháng trong cửa sổ hay không. Đây là phân tích mô tả, không dùng để chọn mô hình, chọn ngưỡng hay chỉnh tham số.

**Cách đo:**
1. Dùng các mô hình đã chốt trên validation, chạy trên tập test của cửa sổ chính (chia theo `first_seen_global`, Mục 10).
2. Xếp mỗi tài khoản test vào tháng của mốc đánh giá t*.
3. Mỗi tháng báo cáo: số dương, số không nhãn, tỉ lệ dương, AUPRC, AUPRC chia tỉ lệ dương, và khoảng tin cậy 95% bootstrap theo node.
4. Tháng có dưới 30 dương thì gộp với tháng kế tiếp; nếu vẫn thiếu, báo cáo theo quý. Ghi rõ mọi lần gộp.
5. Coi tài khoản không nhãn là âm tính, nên AUPRC là cận dưới (PU).

**So sánh giữa các tháng phải dùng AUPRC chia tỉ lệ dương**, vì AUPRC phụ thuộc trực tiếp vào tỉ lệ dương, mà tỉ lệ này thay đổi theo tháng.

**Các yếu tố gây nhiễu, phải nêu cùng kết quả:**

| Yếu tố | Hệ quả |
|---|---|
| ScamSniffer chốt danh sách ở 02/12/2023; phisher hoạt động giảm từ 864 (04/2023) xuống 353 (12/2023) | Cuối năm có thể nhiều phisher chưa được gắn nhãn, nên AUPRC có thể giảm dù mô hình không kém đi |
| Tập test gồm các tài khoản xuất hiện muộn nhất | Có thể chỉ phủ vài tháng cuối năm. **Phải đo phân bố tháng của tập test sau Bước 8** rồi mới chốt cách trình bày |
| Không biết thời điểm gắn nhãn (`first_listed` để trống) | Không tách được hành vi trước và sau khi bị gắn cờ |

**Không kết luận** rằng hành vi phishing thay đổi chỉ từ chênh lệch AUPRC theo tháng. Muốn kiểm tra ngoài thời gian phải có OOT với nguồn nhãn mới.

### C2 — So sánh heterophily giữa thời kỳ cũ và 2023

**Câu hỏi:** mức dị nhãn của phisher năm 2023 có khác thời kỳ cũ hay không, và khác ở quan hệ nào.

**Dữ liệu:**

| Thời kỳ | Bộ dữ liệu | Khoảng thời gian | Số đo đã có (`stats_out`) |
|---|---|---|---|
| Cũ | MulDiGraph | 08/2015–01/2019 | H_edge 0,0069; H_adj 0,9978; H² 0,9987 |
| Cũ | B4E | 06/2017–02/2022 | H_edge 0,0403; H_adj 1,0120; H² 1,0022 |
| 2023 | EthHG `edges_clean` | 01–12/2023 | Chưa có, chờ Bước 9 |

**Cách so sánh:**
1. Dùng cùng công cụ và cùng tham số: `compute_stats.py`, cùng số lần bootstrap, hoán vị và cùng `--hub-cap`.
2. **So cùng dạng đồ thị:** gộp EthHG thành đồ thị đồng loại để so trực tiếp với MulDiGraph và B4E. Số đo theo metapath của EthHG báo cáo riêng, vì đồ thị cũ không có loại node và cạnh tương ứng.
3. **Ưu tiên `H_adj`, `h_class`, `LI`, kèm khoảng tin cậy và giá trị null hoán vị.** Không so `H_edge` trực tiếp, vì nó phụ thuộc tỉ lệ lớp: 1:2.551 ở MulDiGraph, 1:679 ở B4E, so với khoảng 1:100 trong seed của EthHG.
4. **Cắt cùng độ dài:** đo thêm trên một lát 12 tháng của mỗi bộ cũ, ví dụ năm 2018 của MulDiGraph, vì bộ cũ kéo dài nhiều năm còn EthHG chỉ 12 tháng.
5. **Báo cáo hai cận PU**, và đo EthHG trên cả `edges_clean` lẫn `edges.parquet`. Bộ cũ không qua lọc cạnh rác, nên `edges.parquet` là phép so gần hơn về mặt này.

**Giới hạn:**
- Thời kỳ lẫn với nguồn nhãn: 2023 chủ yếu là ScamSniffer, thời kỳ cũ là MulDiGraph và B4E. Nhãn cũ chỉ còn 15–37 địa chỉ hoạt động mỗi tháng trong 2023, nên không tách được hai yếu tố này.
- Cách lấy mẫu đồ thị cũng khác nhau. Trên một ngày mẫu, MulDiGraph gồm phần lớn giao dịch thường và một phần nhỏ internal, token, trong khi EthHG phân biệt các loại cạnh.
- Vì vậy kết quả chỉ được trình bày như **khác biệt quan sát được**, không phải tác động của thời gian.

---

## Phụ lục — Thứ tự chạy (trạng thái 27/11/2026)

Thứ tự chi tiết, ước tính GB và điểm dừng của phần còn lại: `RUNBOOK_v0.5.md`.

| Bước | File | Cổng duyệt | Trạng thái |
|---|---|---|---|
| 0 | `00_schema`, `00b`, `00c` | | ✅ Xong |
| 1 | `01a`, `01_build_labels`, `bq load`, `01_exclude_empty`, `01b` | | ✅ Xong (SPN bỏ) |
| 1 | `01c_scamsniffer_first_listed`, `01_build_labels`, `bq load` (v0.5, D3) | | ✅ #54 |
| 2 | `02a`, `02b`, `02_choose_window`, `02d`, `02e_*` | Mentor: cửa sổ, OOT, cohort | ✅ Chốt 01–12/2023, OOT hoãn, cohort 2022-01-01 |
| 3 | `03_token_whitelist`, `03a_*` (mạo danh v2), `03b`, `03c` (+ `03c_patch_*`, `03c_resync_tokens`), `03e`, `03q_*` | | ✅ Xong tới vòng 2 của 7f (#51) |
| 3 | `03d` v3 (`mass_airdrop` đồng loạt, loại lô mua của bot) | Mentor: #52 (Claude vai mentor) | ✅ #54 |
| 4 | `04a`, `04b`, `04c` | | ✅ Vòng 2; `04b` chạy lại ở B3 |
| 4 | `04d_first_active` (v0.5, D1), `05q_age_def_compare` | | ✅ #54 (1.414 GB) |
| 5 | `05_entity_labels`, `05c_infra_onchain`, `05q_*` | | ✅ 10.862 địa chỉ, `ntype_rule` |
| 5 | `05a`, `set_n_neg.py`, `05b`, `05q_degree_match_pool`, `05q_first_listed_seeds`, `05q_label_maturity` | | ✅ #54: 2.531 dương, 253.100 không nhãn |
| 6 | `06a` (hub có trần, D2), `06b`, `06c` | Quy mô (quy tắc tự áp dụng ở RUNBOOK) | ✅ #54: 2.671.855 node |
| 7 | `07a`–`07e`, `07g`, `07h` | | ✅ #54 |
| 7f | Vòng 1 ✅ (#49), vòng 2 ✅ (#51), vòng 3 ✅ ĐẠT (#55) | Quy tắc đạt đăng ký trước → đóng băng ngưỡng | ✅ Đóng băng `qc/freeze_v1_hashes.txt` |
| 8 | `08a` (v0.5), `08e`, `08b` | | ⏳ RUNBOOK C1–C2 |
| 9 | `09a`–`09g`, scripts `09a`, `09b`, `10`, `09h` | Mentor: QC | ⏳ RUNBOOK C3–C16 |
| QC | `qc_report.md`, `manifest.json` | Mentor | ⏳ Sau C16 |
| 10 | OOT 2024 | | ⏸ Tạm hoãn |
