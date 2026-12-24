# Nhật ký thực hiện EthHG: SOP và xử lý dữ liệu BigQuery

| Mục | Nội dung |
|---|---|
| Cập nhật | 22/12/2026 |
| SOP hiện hành | `SOP_crawl_EthHG_v0.5-bq.md` (thứ tự chạy: `RUNBOOK_v0.5.md`) |
| Project | `project-f616f6ea-ee60-4853-ab8` (gói dùng thử, location US) |
| Trạng thái | Giai đoạn A, B, C xong (#54, #56). Đã chia tập, tính đặc trưng, đo G0 bản train (#57). QC #8 đạt, nguyên nhân 909 seed cô lập đã xác nhận, soát xong `method_groups`/`contract_clusters` (#58). Chờ mentor duyệt `qc_report.md` và `g0_report.md` |

## 1. Tóm tắt

**Trạng thái 16/12/2026.** Bước 0–9 của SOP v0.5 đã chạy xong trên BigQuery (#54, #56); đồ thị `graph/v1/main` (2.671.855 node, 518.955.328 cạnh) đã tải về và khớp BigQuery (`09h` ok). Sau đó đã có `manifest.json`, `qc_report.md`, chia tập, đặc trưng tại t\*, G0 bản train (#57), rồi QC #8 và soát hai bảng ánh xạ (#58). Toàn bộ 28 mục QC đã có kết quả: #10, #25, #26 không đạt nhưng đã có cách xử lý, #17 không áp dụng.

**Việc tiếp theo:** mentor duyệt `qc_report.md` (Mục 6) và `g0_report.md`, ký các quyết định Claude đóng vai mentor (danh sách ở `BAO_CAO_TONG_KET_EthHG.md` Mục 8), chọn thời điểm áp dụng bảng ánh xạ đã soát. Danh sách đầy đủ ở Mục 8 bên dưới.

| Đã có | Chưa có |
|---|---|
| Nhãn: 10.262 `phish`, 6.492.214 `poisoning`; seed 2.531 phish, 253.100 không nhãn | Nhãn SPN (chờ tác giả cấp quyền) |
| Đồ thị `graph/v1/main` (129 GB trên máy; đã sao lưu trên server ở #59, chưa có bản sao ngoài server) | Cửa sổ OOT 2024 (tạm hoãn) |
| `manifest.json`, `qc_report.md` (nháp), `split/`, `features/`, `g0_report.md` | Mentor duyệt QC và G0 |
| `maps/method_groups.csv`, `maps/contract_clusters.csv` đã soát xong (16/12) | Đồ thị dựng lại với bảng ánh xạ đã soát |

BigQuery đã tính phí **18.123 GB qua 259 job trong tháng 11** và **197 GB qua 3 job tới 16/12** (theo `INFORMATION_SCHEMA`, xem Mục 7). Chưa đối chiếu trên trang billing.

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

| 36 | Điền `verdict` cho 41 token trong `qc/03a_fake_review_1112.csv` (1 token mới trong top 200 và 40 token phần đuôi). Bằng chứng on-chain: `sql/03a_qc_review_evidence.sql` (160 GB) và đo cạnh đã bị `03d` đánh dấu (121 GB). Bằng chứng Etherscan web (12/11): holder, cờ cảnh báo, mã nguồn đã xác minh | `fake` 26 (21 tin cậy cao; 4 bị Etherscan gắn cờ SUSPICIOUS hoặc Phish/Hack; phần lớn là airdrop event giả, nhiều người nhận nhưng rất ít holder), `impersonator` 7 (có giao dịch DEX thật, cùng nhóm với 14 token mạo danh), `spam_airdrop` 2, `unclear` 6. **Chưa đổi `fake_tokens`.** Các token `fake` còn 5.772 cạnh sạch, `impersonator` còn 9.334, nhỏ so với 392 triệu cạnh token sạch. Thêm các cột bằng chứng và `confidence`, `ly_do`; bản trước lưu ngoài repo |
| 37 | Soát lại 82 token **không** bị xếp giả trong top 199 của `03a_qc_fake_top`, vì bản soát 04/11 (`fake_top_review_reviewed.csv`, `token_whitelist_extra_additions.csv`) đã mất. Bằng chứng on-chain: `sql/03a_qc_review_evidence_top82.sql` (190,6 GB; gộp luôn số cạnh `03d` đã đánh dấu nên chỉ quét `token_events` một lần), bảng `ethhg_main.fake_review_top82`. Etherscan web 12/11: tải được 76/82 trang (43, 46, 47, 49, 51, 52 bị chặn hoặc 403) | `legit` 64 (NFT 27, dự án 9, memecoin 28), `impersonator` 15, `fake` 1 (USDT 0x4033, Etherscan gắn Phish/Hack), `unclear` 2 (BLZ, AUSD). Khớp gần với bản 04/11 (68 token thật, 14 mạo danh). Phát hiện: RPL 0xb4ef là RPL v1 của Rocket Pool (token thật, giống GALA v1). Đã dựng lại `maps/token_whitelist_extra_additions.csv` (64 địa chỉ, **chưa** nối vào `token_whitelist_extra.csv`) và `qc/fake_top_review_reviewed.csv` (199 dòng; 117 dòng `fake` lấy theo quy tắc, chưa soát lại từng token). Chi tiết ở `qc/03a_top82_review_1112.csv`. Cạnh còn sạch: impersonator 186.724, fake 12.147. Whitelist 64 địa chỉ sẽ gỡ cờ mass_airdrop cho 22.841 cạnh |
| 38 | Đối soát cohort 02e với 05a theo yêu cầu mentor (12/11): `sql/05q_cohort_reconcile.sql` (7,5 GB, chỉ đọc bảng đã có), danh sách địa chỉ lệch ở `qc/05q_cohort_reconcile.csv` | Khớp hoàn toàn, xem bảng đối soát ngay dưới |
| 39 | Quyết định mentor 12/11, mục 2: **quy tắc mạo danh** trong 3a. Whitelist thêm cột `name` và 64 địa chỉ (`maps/token_whitelist_extra.csv`, 6.213 token). `03a_fake_candidates` mới: symbol hoặc name trùng danh mục sau chuẩn hoá ký tự (129 GB). `03a_fake_tokens` mới: `fake_reason` = `spoofed_events` / `impersonation`; mạo danh xét list Uniswap + ETH gốc + mọi token ngụy trang ký tự (`IMPERSONATION_CATALOG = uniswap` trong config). Bản cũ lưu ở `ethhg_shared.fake_tokens_behav_1112` | 19.084 token: `spoofed_events` 10.735 (10,9 triệu lượt chuyển; gồm đủ 4.556 token cũ), `impersonation` 8.349 (4,47 triệu; 260 ngụy trang như "UЅDТ", "ЕТН"). Độ phủ 51/51 token soát tay (`qc/03a_imperson_coverage.csv`), nhưng không độc lập. Khớp theo cả CoinGecko sẽ thêm khoảng 29 nghìn token trùng tình cờ, nên chưa dùng; chờ mentor xác nhận |
| 40 | Chạy lại chuỗi: `03c_patch_fake_reason` (188 GB, thay cho `03c` 1,2 TB) + `03c_patch_check` (0 cạnh mồ côi), `03d` (136 GB), `03q` (74 GB), `04b` (169 GB), `04c` có mốc theo nguồn (981 GB), `05a` (7 GB) | Cạnh token rác **11,85%** (airdrop 4,35%, zero 3,97%, fake 2,50%, mạo danh 1,03%). `addr_activity` 53,3 triệu (43,5 triệu EOA); EOA `poisoning` có cạnh sạch giảm từ 1.267.887 xuống 351.763. Seed dương vẫn **2.530** → `N_NEG = 253.000` (đã điền config) |
| 41 | Quyết định mentor 12/11, mục 3: `service`/`infra` chỉ từ nhãn công khai hoặc quy tắc on-chain, cột `ntype_rule`. `05_entity_labels.py` có quy tắc nhãn (`payments`, `gambling`, `mev-builder`, vai trò L2...); `sql/05c_infra_onchain.sql` (2 × 21 GB) cho 2023–2024: `block_fee_recipient` (≥ 0,1% block/năm) và `blob_sender` (≥ 100 blob tx trong ≥ 30 ngày) | `entity_labels` 10.862 địa chỉ: `infra` 271 (90 từ quy tắc on-chain, gồm batcher Base), `service` 88. 15/16 dòng thêm tay trước đây được quy tắc phủ lại; bỏ ZachXBT. Đã tải lên kèm `ntype_rule`; cập nhật Mục 2 đề xuất và bảng 9b SOP |
| 42 | Việc mentor giao 11/11: độ chín của nhãn theo tháng xuất hiện (`sql/05q_label_maturity.sql`, 7,8 GB; `qc/05q_label_maturity.csv`) | Tỉ lệ dương/100k EOA: 14,2 (01/2023) → 4,9 (09) → 3,7 (10) → 0,38 (11) → 0,04 (12). **Nhãn chưa chín ở cuối năm**; chia theo thời gian sẽ đặt test vào vùng gần như không có nhãn. Chờ mentor |
| 43 | Mục 4 của mentor (7f): thêm vào SOP lấy mẫu `mass_airdrop` phân tầng theo token, đo riêng `impersonation_token` (có MC "Memecoin"), so tỉ lệ cạnh bị loại và số seed dưới `MIN_DEG` giữa hai lớp | Làm ở Bước 7. Chưa kiểm tra tay 100 seed dương (cần `05b`) |
| 44 | Người dùng yêu cầu Claude đóng vai mentor, quyết định hai điểm còn mở dựa trên số liệu đã chạy | (1) Giữ `IMPERSONATION_CATALOG = uniswap` + ETH + ngụy trang; đăng ký trước: 7f < 90% thì thu hẹp, không thêm tay; báo `all` như ablation. (2) Mốc độ chín L = hết 08/2023 (quy tắc: tháng cuối trước khi tỉ lệ dương ở dưới 50% trung vị 01–06/2023 tới hết cửa sổ); chia 70/10/20 trên seed ≤ L (test khoảng 363 dương, 0,98%), seed sau L thành `test_late` (201 dương). Không đổi cửa sổ, cohort, seed hay đồ thị, nên Bước 5b–8 chạy tiếp được. Mentor thật có thể đổi; khi đó chỉ ảnh hưởng 3a (điểm 1) hoặc Bước 9 (điểm 2) |
| 45 | Chạy `05b` (7,3 GB) | `seeds`: 2.530 dương + 253.000 không nhãn |
| 46 | Chạy Bước 6: `06a` (164 GB), `06b` (164 GB), `06c` | 255.530 seed (56 seed là hub, không mở rộng) → 852.921 node hop 1 → **2.630.484 node**, trong khoảng 1–3 triệu và dưới `NODE_MAX` 3.000.000: cổng quy mô đạt theo quy tắc, không chỉnh tham số |
| 47 | Kiểm tra tay 100 seed dương (mentor 11/11): mẫu `sql/05q_pos_sample100.sql` (phân tầng: 10 MulDiGraph/B4E, 90 ScamSniffer; hash + SALT), tra Etherscan web 12/11, kết quả `qc/05q_pos_sample100_review.csv` | Etherscan gắn Phish/Hack: **75** (62 do nguồn độc lập với ScamSniffer như BlockSec, AnciliaInc, MistTrack; 13 do chính ScamSniffer). Không nhãn nhưng liên kết với ví Fake_Phishing (cùng ví cấp vốn/đích): 5. Hành vi giống drainer (Transfer From, bán NFT qua Seaport): 5. Không rõ: 13. Đáng nghi: 2 (một địa chỉ nạp tiền Binance trong nhóm MulDiGraph/B4E; một ví giao dịch DeFi bình thường). Có bằng chứng ủng hộ: 85/100. 4 seed chỉ có bậc 1 (gần như không có cấu trúc) |
| 48 | Bước 7: sửa `07b` không đọc `traces.input` (1.769 → 471 GB; `method_id` của cạnh internal để null, không dùng ở 9c/7d/7e). Chạy `07a`–`07h` (1,60 TB) | `e_tx` 169,97 triệu, `e_internal` 125,15 triệu, `e_token` 219,66 triệu cạnh. `e_junk`: mass_airdrop 3,78 triệu, zero_value_token 1,24 triệu, impersonation_token 984 nghìn, zero_eth 512 nghìn, fake_token 345 nghìn, poison_lookalike 120 nghìn, dust_eth 54 nghìn. Poisoning: 14.910 nhãn trong `node_set` |
| 49 | 7f (mentor 12/11): `sql/07f_class_compare.sql` (2,8 GB), `sql/07f_sample.sql` (95 GB; 50 cạnh/lý do, airdrop phân tầng theo token, impersonation có MC), kiểm tra pair on-chain cho cạnh giá trị thấp (159 GB, cluster không cắt được), Etherscan web cho 37 giao dịch/token. Kết quả theo cạnh: `qc/07f_sample_1112.csv` | **So hai lớp:** tỉ lệ cạnh rác gộp 1,9% (dương) và 5,0% (không nhãn); trung bình theo seed 2,25% và 2,73%; seed có ≥ 50% cạnh rác 0,6% và 1,6%; 0 seed dưới `MIN_DEG` ở cả hai lớp (trước khi thành seed, 4/2.657 phisher bị loại vì chỉ có cạnh rác). Seed dương **không** mất cạnh nhiều hơn. Bậc sạch trung vị 34 (dương) và 3 (không nhãn): lối tắt theo bậc cần đo ở QC #23. **Độ chính xác:** `zero_eth`, `dust_eth`, `zero_value_token` 50/50 (không có giá trị kinh tế; phần lớn tự gửi hoặc cặp có cạnh sạch khác); `poison_lookalike` 50/50 (43 chạm nhãn poisoning, 7 xác nhận trên Etherscan); `fake_token` 50/50 (6 chỉ có căn cứ hành vi); `mass_airdrop` 44/50, có trọng số theo tầng **85–90%** (sai: 3 cạnh WETH thật bị gắn ăn theo vì `03d` đánh dấu cả giao dịch, 1 bot MEV mua CHICKY, 1 Bulksender hợp lệ; 1 mơ hồ); `impersonation_token` **21/50 (42–52%) — không đạt**: 24 cạnh là dự án tên riêng trùng ký hiệu tình cờ (token bot Telegram, Espresso, Kernel, Time...) |
| 50 | Quyết định (Claude đóng vai mentor): (1) `impersonation_token` không đạt → thu hẹp thành **v2**: trùng **cả symbol và name** của cùng một token Uniswap đã có contract trước `T1` (name trùng, hoặc chứa nguyên tên token gốc như một cụm từ), cộng token ngụy trang và ETH gốc. Phương án đăng ký trước (chỉ lọc theo ngày) ước tính không đủ, nên ghi rõ đây là thay đổi so với đăng ký. Xem trước (`imp_v2_preview`, 5,7 GB): 8.349 → 2.593 token (4,47 → 2,59 triệu lượt chuyển); trên mẫu cũ còn 15 cạnh, 14 đúng (lạc quan vì cùng mẫu); phải kiểm lại bằng mẫu mới. (2) `mass_airdrop` sát ngưỡng → đánh dấu theo cặp (giao dịch, token) thay vì cả giao dịch, rồi lấy mẫu lại với 50 cạnh phần đuôi. (3) Hai sửa đổi gộp vào một lần chạy lại từ 3a đến 7 | Người dùng duyệt (12/11); chạy ở #51 |
| 51 | Vòng 2: `03a_fake_tokens` v2 (`IMPERSONATION_MATCH = symbol_and_name`; 5.756 token bị gỡ, 0 thêm), `03c_resync_tokens.sql` (xoá rồi nạp lại cạnh của token đổi trạng thái từ `token_events`; 312,6 GB; tổng cạnh token giữ 436.023.234, 0 cạnh mồ côi), `03d` theo cặp (giao dịch, token), `03q`, `04b`, `04c`, `05a`, `05b`, Bước 6, Bước 7, `07f_class_compare`, `07f_sample_r2` (mẫu mới, hạt giống `7f2`). Tổng khoảng 3,9 TB | Cạnh token rác **11,40%** (airdrop 4,33%, zero 3,97%, fake 2,50%, mạo danh 0,59%). Seed dương vẫn 2.530; **2.635.498 node**. So hai lớp: rác 1,9% (dương) và 4,8% (không nhãn). **`impersonation_token` đạt: 49/50** (sai: "alphAI" bị bắt vì chữ α). **`mass_airdrop` chưa đạt:** top 10 token 27/30 (3 mơ hồ: Loyalty Labs), phần đuôi 38/50; sai 12 = 10 phân phối hợp lệ (presale drop, Disperse của deployer, thưởng holder; đều **gửi số lượng khác nhau**) + 2 bot. Có trọng số khoảng 78%. Kết quả: `qc/07f_sample_r2_1112.csv` |
| 52 | Quyết định (Claude đóng vai mentor): `mass_airdrop` **v3** cho ERC-20: thêm điều kiện rải đồng loạt (`AIRDROP_UNIFORM = 0.8`: ≥ 80% event cùng một số lượng) và loại lô mua của bot (`AIRDROP_TRADE_RATIO = 0.5`: số lượt token whitelist trong giao dịch < 0,5 × người nhận); NFT giữ quy tắc fanout. `03d` đọc `token_events` (cần `amount_hex`). Xem trước (`tmp_air_v3`, 102 GB): gỡ cờ 29.290 cặp ERC-20 (4,0 triệu event), giữ 33.490 cặp ERC-20 + 21.549 cặp NFT. Trên các mẫu đã soát (127 cặp): mọi cạnh v3 còn gắn đều là rác, trừ 1 cạnh Noox mơ hồ; nhưng đây là đánh giá trên chính mẫu đã dùng để thiết kế, nên cần vòng 3 với mẫu mới. Đồng thời `04c` nay tính cho mọi địa chỉ của `ev_window`, để lần đổi quy tắc rác sau không phải chạy lại 04c | Chờ người dùng duyệt chi phí vòng 3, khoảng 3,5 TB (khoảng $20) |
| 53 | Kiểm chứng SOP v0.4 và quyết định v0.5 (Claude đóng vai mentor và người thực thi theo yêu cầu người dùng; không có quyền BigQuery, nên chỉ viết SQL/script, người dùng chạy theo `RUNBOOK_v0.5.md`). Đã xác minh: ScamSniffer GPL-3.0, commit `9b076e5` cho đúng 4.599 địa chỉ, danh sách `address` đứng yên từ 12/2023; B4E `phisher_account.txt` 5.651 địa chỉ duy nhất; đơn giá $6,25/TiB; block 16.308.190; FDB 11,4% (mục 4.2.2). Kiểm cú pháp 86 file SQL bằng sqlglot (BigQuery); selector bằng keccak256. | **D1** tuổi tài khoản thống nhất (`04d_first_active`); **D2** seed hub mở rộng có trần `HUB_SEED_CAP` = 1.000; **D3** `first_listed` từ `blacklist/archive/` (718/4.599 nhãn, 2022-05-31..2023-01-09); **D4** `maps/feature_policy.csv`, message passing chỉ dùng `ts ≤ t*`; **D5** 7f vòng 3 (n = 120 airdrop, +50 mạo danh), quy tắc đạt và dự phòng `CLEAN_KEEP_REASONS` đăng ký trước; **D6** tập khớp bậc × tháng cho đánh giá; **D7** nhóm hạ tầng chỉ để báo cáo; **D8** đồng bộ SOP; **D9** Bước 9 trên BigQuery, quy tắc 3b (pool DEX theo interface) trước quy tắc 6; **D10** xuất `edges_clean` + `edges_junk`, bỏ `08c` thô. Duyệt chi phí vòng 3 của #52, gộp với D1–D2 vào một lần chạy (≈ 3,7 TB). **Mentor thật nên ký lại trước khi công bố:** D1, D2, D5 (ngưỡng đạt), D6, quyết định #44 (mốc L), #50, #52 |
| 54 | Chạy RUNBOOK v0.5 trên server (27/11, Claude Code trên server theo yêu cầu người dùng), giai đoạn A và B1–B13. **A:** `01c` ra 808 địa chỉ (718 trong `all.json`), sha256 CSV khớp `qc/01c_scamsniffer_first_listed.json` của branch; `01_build_labels` ra 10.262 phish (718 có `first_listed`) + 6.492.214 poisoning; nạp lại `ethhg_shared.labels` (bản cũ ở `ethhg_shared.labels_bak_v04`). **B:** `03d` v3, `03q`, `04b`, `04d` (1.414 GB), `05q_age_def_compare`, `05a`, `set_n_neg`, `05b`, `05q_degree_match_pool`, `05q_first_listed_seeds`, `05q_label_maturity`, `06a`–`06c`, `07a`–`07h`, `07f_class_compare`, `07f_sample_r3`. **Sự cố:** `05q_age_def_compare.sql` lỗi ở dry-run (CTE tên `cls` trùng tên cột, nên `cls` trỏ vào cả dòng STRUCT); sửa bằng cách đổi tên CTE thành `classed`. Lần chạy đầu `05a` bị bỏ qua theo lỗi đó, nên `N_NEG` lấy từ `05a` cũ; đã chạy lại `05q_age_def_compare`, `05a`, `set_n_neg`, `05b`–`06c` (≈ 410 GB). Tổng giai đoạn B ≈ **4,33 TB** (ước tính 3,7 TB; dưới cổng 8 TB) | Seed dương **2.531** (muldi_b4e 34, scamsniffer 2.497), `N_NEG` = **253.100**. Tuổi mới so với cũ: phish 3 địa chỉ rời cohort, 0 vào; unlabeled +132.854 vào, −74.511 rời. Cổng quy mô **đạt**: `nodes_total` 2.671.855 (hop 1: 872.860, trong đó 18.367 chỉ vào qua mẫu hub; 56 seed hub, 10 dương), giữ `HUB_SEED_CAP` = 1.000. Cạnh token rác **10,88%** (`mass_airdrop` v3 4,33% → 3,82%; zero 3,97%; fake 2,50%; mạo danh 0,59%). Poisoning: 18.904 nhãn trong `node_set`, 132.215 cạnh. Mẫu 7f vòng 3: 170 cạnh (`mass_airdrop` 120 = 80 tầng đuôi + 40 top-10; `impersonation_token` 50 ngẫu nhiên) ở `qc/07f_sample_r3_ethhg_main.json`, **chờ soát tay**. Dừng sau B13 theo runbook; giai đoạn C chưa chạy |
| 55 | Kiểm chứng giai đoạn B và soát tay 7f vòng 3 (27/11, Claude vai mentor, từ GitHub). **Đối chiếu QC:** seed dương 2.531, `N_NEG` 253.100 = 100 × 2.531; `nodes_total` 2.671.855 < 3.000.000; cạnh token rác 10,88% (khớp `03q`); tuổi mới: phish 3 rời cohort, 0 vào; unlabeled có mốc cũ là nhận token 15,4% so với 5,3% ở phish (nhiễu tuổi lệch lớp, D1 đúng hướng); seed hub 10 dương / 46 không nhãn (tỉ lệ ở dương cao gấp ~22 lần, D2 cần thiết); 317 seed dương (12,5%) đã bị ScamSniffer gắn cờ trước T0, 30 trong 01–08/01/2023; mốc độ chín tính lại với tuổi mới vẫn **L = hết 08/2023** (trung vị 01–06/2023 = 11,18, ngưỡng 5,59). **7f vòng 3** (`qc/07f_sample_r3_review_1127.csv`, `qc/07f_r3_result_1127.json`): 65 cạnh soát trên Etherscan, 17 cạnh có `from` là hợp đồng nổi tiếng (USDC, DAI, WBTC, stETH, Uniswap, EthDev, Beacon deposit, Blur…) nên là event giả mạo, 88 cạnh dùng lại verdict cấp token của vòng 2 hoặc cùng token trong vòng 3. `impersonation_token` gộp **97/100** (CP 95% dưới 0,915; tính chặt swap thật của meme coin sao chép là sai: r3 43/50, gộp 92/100); `mass_airdrop` v3 top-10 **40/40**, đuôi **77/80** (CP dưới 0,894), có trọng số 0,965 (1 sai: deployer phát NFT qua Bulksender; 2 mơ hồ: NFT GORJS Dream, RLB Mysterybox) | **7f đạt** theo quy tắc đăng ký trước → `CLEAN_KEEP_REASONS` giữ `''`; **đóng băng ngưỡng** (`qc/freeze_v1_hashes.txt`). **D11 (sửa D6):** pool khớp bậc không đạt 0,9 ở cả ba mức (tháng 0,80; quý 0,79; quý × bin đôi 0,86; hụt ở bin bậc ≥ 2^9). Không thêm seed. Bước 10 dùng **AUROC phân tầng** theo ô quý × bin đôi (mọi dương có ≥ 1 không nhãn cùng ô) làm thước đo kiểm soát bậc chính; AUPRC tập khớp lấy k = min(5, số có trong ô), báo số dương thiếu đủ 5. Sửa `09q_pos_shared_nb` (CTE `pos` → `pos_seeds`). Cho phép chạy giai đoạn C |
| 56 | Chạy giai đoạn C (C1–C16) trên server (27/11, Claude Code trên server theo yêu cầu người dùng). Trước khi chạy: `sha256sum -c` của `qc/freeze_v1_hashes.txt` ra 10/10 OK, sau giai đoạn C kiểm lại vẫn OK. C1–C3 `08a`, `08e`, `08b`, `09a_method_rank`; C4 `09a_method_groups.py` (openchain, 4byte); C5 nạp `ethhg_shared.method_groups`; C6 `09b_contract_clusters`; C7 `09b_name_clusters.py`; C8 nạp `ethhg_shared.contract_clusters`; C9–C11 `09c`–`09f`, `09q_qc`, `09q_manual_sample`, `09q_pos_shared_nb`; C12 `10_infra_groups.py`; C13–C14 xuất `09g_*` và `08d_export_shared_*` lên GCS. Tổng BigQuery ≈ **895 GB** (runbook ước tính 0,9 TB). **C15:** đồ thị xuất ra **136,2 GB** (`edges_clean` 134,9 GB, 500 file), runbook không ước tính phần này; người dùng duyệt tải về (egress ≈ $16). Lệnh `gcloud storage cp -r … ./graph/v1/main` của runbook lỗi vì thư mục đích phải có sẵn; lần tải thứ hai bị dừng khi phiên kết thúc, nên phần còn lại tải bằng `gcloud storage rsync -r`. `/EthHG/graph/` được thêm vào `.gitignore`; ổ đĩa server còn 89 GB (90%) | `method_groups`: 307 methodId phủ 90,0% lượt gọi, **75 `needs_review`**, 37 không tra được. `contract_clusters`: 70 cụm (17.577 contract), tự đặt tên 1 cụm (`smart_wallet`, 43 contract), **70 `needs_review`**. `09q_qc`: q1 (địa chỉ cạnh lỗi), q2 (ts ngoài cửa sổ), q3 (trùng `edge_id` và khoá) đều = 0; etype lớn nhất `erc20_transfer` 39,3%. Nhóm hạ tầng: 1.948 dương trong 70 nhóm, **nhóm lớn nhất 1.765** (nên xem láng giềng chung nào nối gần hết dương trước khi dùng cho báo cáo). **C16 `09h_verify_parquet`: `"ok": true`**: 2.671.855 node, 518.955.328 cạnh (513.324.872 sạch + 5.630.456 rác), 274.722 nhãn; khớp BigQuery; 0 `node_id` trùng, 0 đầu mút thiếu, đủ cột theo `feature_policy`. Chờ: soát `needs_review`, `qc_report.md`, `manifest.json`, sao lưu ngoài server |
| 57 | Chuẩn bị cổng G0 (14–15/12, Claude Code trên server, nhánh `g0-prep`; không tốn BigQuery). `11_manifest.py`, `qc_report.md` nháp, `12_split.py`, `13_to_npz.py` + `../compute_stats.py` (thêm cờ `--step0-per-middle`, mặc định tắt), `14_features18.py`, `15_centrality_bench.py`, `16`–`18`. **Đính chính #56:** QC có 909 seed cô lập (7 phish), #10 và #25 không đạt; nguyên nhân suy từ SQL: `06a`/`06b` loại `0x0` nên seed chỉ mint/burn mất hết cạnh. Đã loại khỏi các tập, không chạy lại BigQuery | Tập (phish/không nhãn): train 1.795/127.293, val 169/18.272, test 359/36.524, test_late 201/70.109; t\* là mốc chung của từng tập; rò rỉ thời gian = 0. 18 đặc trưng khớp hàm gốc (9.600 giá trị, 0 lệch). **8 centrality theo đồ thị con 2 bước không khả thi** (trung vị 290 nghìn node mỗi phish, khoảng 8 phút một ca, Katz không hội tụ) → theo quyết định của người dùng, tính Katz, eigenvector, hệ số cụm và số láng giềng một lần trên toàn đồ thị tại mỗi t\*, bỏ betweenness và closeness (`17_centrality.py`). G0 bản train: H1 không bị bác bỏ, xem `g0_report.md`, chờ mentor duyệt |
| 58 | Đóng các mục còn mở của `qc_report.md` (16/12, Claude Code trên server, nhánh `g0-prep`). (1) **QC #8**: `scripts/19_qc8_crosscheck.py` lấy cạnh của 20 địa chỉ mẫu từ parquet cục bộ và lấy giao dịch trong cửa sổ từ API tương thích Etherscan của Routescan (Etherscan web không lọc được theo cửa sổ; Blockscout giới hạn 10 lượt gọi mỗi ~20 phút nên bỏ). (2) **Xác nhận #10/#25**: `scripts/19_qc10_isolated_cause.py` (BigQuery 180 GB). (3) **Soát bảng ánh xạ**: `scripts/20_review_evidence.py` (BigQuery 17,2 GB) lấy contract đích của 75 methodId và loại node của 70 cụm; `scripts/20_contract_names.py` tra tên contract đã verify; name tag lấy từ Etherscan web; `scripts/20_apply_review.py` ghi quyết định vào `maps/` | **#8 đạt:** 4.779 mục explorer có đối tác trong `node_set`, thiếu 0 ở cả 4 loại; 11 cạnh đồ thị không có ở Routescan là chỗ Routescan bỏ sót (đã đối chiếu một giao dịch trên Etherscan web). **#10/#25:** cả 909 seed chỉ có sự kiện sạch với `0x0` (2.234 sự kiện, 2.227 là mint/burn token), 0 với địa chỉ khác, nên nguyên nhân ở #57 là đúng. **methodId:** 9/75 đổi nhóm (Blur, Reservoir → `nft_ops`; 1inch Resolver, Banana Gun → `swap`; `removeLiquidityETHWithPermit` → `deposit_withdraw`; 3 hàm điều phối chung của bot → `other`); nếu dựng lại, 1.210.150 cạnh (0,24% cạnh sạch) đổi `etype`. **Cụm:** 12/70 có tên (9 `smart_wallet`, 2 `dex`, 1 `nft`); 1.875 node đổi `ntype`, `contract_other` từ 27,24% xuống 26,40%. Đồ thị v1 **chưa** dựng lại; đề xuất gộp vào lần dựng sau, chờ mentor. File: `qc/19_*`, `qc/20_*`, `qc_report.md` Mục 3–6 |
| 59 | Sao lưu dữ liệu EthHG v1 từ Google Cloud về server (21–22/12, Claude Code trên server theo yêu cầu người dùng). **Nơi lưu:** `bailab-worker-64:/home/ngocvo/Desktop/ngocvo/EthHG_v1_backup_2026-12-21` (ngoài repo git). Gồm toàn bộ bucket GCS (`gsutil -m cp -n -r`: node, cạnh sạch, cạnh rác, nhãn, 4 bảng `ethhg_shared`), `split/`, `features/` (24 đặc trưng × 4 mốc t\*), `labels/`, `qc/`, `maps/`, `sql/`, `scripts/` (kèm git bundle toàn bộ lịch sử), `docs/`. 1.000 file cạnh đã tải từ 27/11 nên dùng hard link tới `graph/v1/main/edges_*`, không tải lại; phần khác là bản chép riêng | **Dung lượng 141,5 GB** (131,8 GiB), 1.297 file và `MANIFEST.sha256`; chiếm thêm trên đĩa khoảng 5,6 GB. MD5 khớp GCS 1.031/1.031 file. Số dòng khớp BigQuery (node 2.671.855; cạnh 513.324.872 + 5.630.456 = 518.955.328; nhãn 274.722). `sha256sum -c MANIFEST.sha256` ngày 22/12: **1.297/1.297 OK**. SHA-256 của `MANIFEST.sha256`: `41865521…4771d`. **Còn thiếu:** bản này nằm cùng ổ đĩa với bản làm việc, nên chưa thay được bản sao ngoài server (Mục 8, việc 5). Các bảng BigQuery trung gian chưa xuất (`ev_window`, `token_events`, `e_*`, `seeds`, `contract_info`, `token_meta`…) không nằm trong bản sao lưu |
| 60 | Nhóm 3 Bài 1, các việc chưa cần quyết định (22/12, Claude Code trên server theo yêu cầu người dùng; không tốn BigQuery). `RUNBOOK_paper.md` đã mất (không có trên server, Drive, artifact) nên viết mới `RUNBOOK_bai1.md` từ ĐX v2, KH, TT và paper DaaS (IMC 2025), ghi rõ là bản mới. Môi trường `.venv_exp/` (venv từ miniconda base, thêm duckdb, pyarrow, lightgbm; không sửa base). `scripts/eval_lib.py`: thư viện số đo, tính lại số của 21 từ `scores.parquet` khớp đúng. `scripts/24a_baselines_min.py`: việc 3.2 trên tập chia chính thức. `scripts/22a_daas_relations.py`: quan hệ affiliate–operator/contract từ giao dịch chia tiền, chỉ mô tả, chưa áp quy tắc lọc | **3.2 (test, phish ScamSniffer):** chỉ bậc AUROC 0,718 [0,688; 0,749], recall FPR 1% 0,189; chỉ tuổi 0,551, recall 0. Train có 42 phish và 14.664 ví không nhãn chưa có cạnh trước t\*(train), giữ với bậc 0. Ở test_late chỉ-tuổi lật chiều (0,774 theo dấu gốc). **DaaS:** 26.576/87.077 giao dịch chia tiền có trong đồ thị; 719 affiliate gắn với 19 operator; 65,8% chỉ một operator (paper 60,4%). Mức L1 phụ thuộc mốc thời gian: theo cả năm chỉ còn 15/375 affiliate khoảng test, theo mốc t\* còn 331/375; chờ người dùng và mentor. **1.4:** 2.531→2.524 và 253.100→252.198 là 7 phish và 902 ví không nhãn trong 909 seed cô lập (#57); 1.948 = phish có láng giềng chung, nhóm lớn nhất 1.765. Câu hỏi còn mở: `RUNBOOK_bai1.md` Mục 5 |
| 61 | Xử lý phản hồi Nhóm 3 ngày 22/12 của người dùng (Claude Code trên server, nhánh `paper-v1` tách từ `g0-prep`; không tốn BigQuery). (1) Người dùng dán lại `RUNBOOK_paper.md`, lưu nguyên văn; `RUNBOOK_bai1.md` viết lại thành ghi chú thực thi cho runbook đó. Đổi tên script để không trùng tên runbook đã đặt: `eval_lib.py`, `22a_daas_relations.py`, `24a_baselines_min.py`. (2) `qc/22_prereg.json` bản NHÁP: ngưỡng G1–G4, mốc t\* theo từng ví, băng, cấu hình 21 cho G1; còn mục `CHO_USER`. (3) So L1 (theo giao dịch / theo kề) và L2 (loại node theo runbook, có thêm nft để so) trên cửa sổ test của 21. (4) Kiểm tra nhóm 107. (5) `scripts/25a_routescan_probe.py` thử Routescan trên 100 địa chỉ DaaS. (6) `qc/22a_daas_relations.json` bỏ 12 địa chỉ đầy đủ, chỉ giữ tiền tố 8 ký tự; `.gitignore` thêm `/DaaS_dataset/` và `.venv_exp/` | L1 còn lại (DA/375): theo giao dịch cả năm 15, cả năm chỉ operator 157, theo mốc t\* 331; theo kề cả năm 13, theo mốc t\* 293. Định nghĩa theo giao dịch không loại được ví nền U1/U2. L2 (eoa + contract_other, ≤5.000 láng giềng, theo mốc t\*): SS 216, DA 105; thêm nft: SS 193, DA 95. Nhóm 107: truy vấn của runbook cho 87 ví test, không biến thể nào ra 107; định nghĩa mới (kề cả hai địa chỉ, cạnh sạch) cho 130 = 87 test + 32 train + 11 ví ngoài seed; mọi cạnh ở 16–17/08/2023. Routescan: 100/100, 0 lần thử lại, 8,1 giây mỗi địa chỉ, ước 13,8 giờ cho 6.143 địa chỉ; 11/11 khớp `first_seen_global` tới phút (bản đầu báo 5 lệch do so TIMESTAMPTZ với TIMESTAMP, đã sửa và tính lại từ parquet, không gọi API lại). Chưa gọi `token1155tx`. Chưa chấm G1. File: `RUNBOOK_paper.md` (cập nhật Mục 11), `RUNBOOK_bai1.md`, `qc/22_prereg.json`, `qc/25a_*` |
| 62 | Chốt `qc/22_prereg.json` theo trả lời 6 mục prereg của người dùng (22/12; không tốn BigQuery, chưa chấm G1). L1 theo kề làm bản chính, theo giao dịch đối chiếu; L2 eoa + contract_other, có NFT đối chiếu; quần thể chấm = ví có ≥1 cạnh sạch ≤ t\*(test), áp cho cả phish và nền; băng trên toàn bộ phish; bootstrap DaaS theo operator chính; nhóm hub dùng t\*(test); G1 quyết bằng ước lượng điểm recall ở FPR 1%, CI báo kèm; 11 ví ngoài nhãn của nhóm hub giữ không nhãn và đưa vào mẫu soát P4; ghi rõ L1/L2 chọn sau khi xem số ví còn lại, trước khi xem recall. Định nghĩa nạn nhân DaaS (để báo FPR riêng) do Claude điền | Quần thể chấm khoảng test: bỏ SS 0, DA 1, U1 98, U2 508 ví (script 21 bỏ theo bậc sau che: SS 30, DA 4, U1 6.915, U2 937). 17 node DaaS (contract/operator) kề phish train ≤ t\*(train); L1 theo kề loại DA 82/377, SS 15/528, U1 13, U2 106. Nạn nhân DaaS trong nền khoảng test: 55 (U1 12, U2 43), L1 loại 30. 3/11 ví ngoài nhãn của nhóm hub nằm trong nền U2. Chờ mentor: câu 10 (khoảng tham số), câu 15 (ngưỡng G3). File: `qc/22_prereg.json`, `RUNBOOK_paper.md` Mục 11 |
| 63 | G3 (P3a): `scripts/25b_routescan_firstseen.py` chạy nền trên server từ 22/12 22:31 theo yêu cầu người dùng (không tốn BigQuery). Pha B: tập S = 17 node contract/operator DaaS kề phish train (1.769) trước t\*(train); lấy mọi giao dịch 2024 của S qua Routescan (5 loại) để áp L1 theo kề cho năm 2024. Pha A: 6.143 địa chỉ operator ∪ affiliate, 5 loại giao dịch (thêm `token1155tx`), ngày xuất hiện đầu = sớm nhất qua mọi loại; `eth_getCode` cho địa chỉ xuất hiện đầu năm 2024 để kiểm tra EOA. Tóm tắt: đếm theo tháng, chọn cửa sổ theo RUNBOOK_paper 7.1, đếm trước và sau L1. Chạy lại được, ghi dần vào `graph/v1/xsource/routescan_fs/` (có địa chỉ, không lên git) | Đang chạy. Node operator nhiều giao dịch nhất bị lỗi 502 với trang 10.000 bản ghi; script tự giảm cỡ trang. Kết quả sẽ ghi ở dòng sau và `qc/25b_routescan_firstseen.json` |
| 64 | P1: push nhánh `paper-v1` lên GitHub theo yêu cầu người dùng. Sửa lỗi prereg trước khi chấm (e62c8a3): cột điểm G1 là `sage_SS` (mô hình học từ ScamSniffer, RQ2), không phải `sage_DA`. Viết `scripts/22_disjoint.py`; lần chạy đầu dừng ở bước đo vì GraphSAGE (cả `sage_SS` và `sage_DA`) không có điểm cho ví có bậc 0 sau che, mà prereg giữ các ví này trong quần thể và ghi 'dùng điểm có sẵn'. Chưa tính số đo hiệu năng nào; đang chờ người dùng quyết cách xử lý | Số ví còn lại khớp prereg: L0 SS 528 / DaaS 374 / U1 54.789 / U2 59.492; L1 SS 513 / DaaS 292; L2 SS 216 / DaaS 101 / U1 53.554 / U2 54.532. Ví bậc 0 sau che ở L2: DaaS 3, SS 30, U1 6.817, U2 429. Băng: 3.465 phish, 1.852 băng (1.790 băng lẻ), băng lớn nhất 1.404 phish |
| 65 | P1, cổng G1: người dùng chọn A (ví không có điểm GraphSAGE nhận điểm thấp nhất, phish và nền hòa), ghi vào prereg và push trước khi chấm (b0d0dc0). Chạy `scripts/22_disjoint.py`: L0–L2, các bản đối chiếu, băng, bootstrap 1.000 lần, nhóm hub, nạn nhân DaaS. Thêm một phân tích sau (ghi rõ không thuộc prereg) về việc ví trúng dồn vào một băng | **G1 = 0,356** (101 phish DaaS ở L2, 54.532 nền U2) → **đi tiếp**. CI 95% theo băng [0,073; 0,447], theo operator [0,233; 0,429], recall TB theo băng 0,158; giữ phish không cạnh: 0,353; GraphSAGE học trên DaaS: 0,178. Phân tích sau: 61/101 ví thuộc một băng 1.404 phish (770 phish train), recall 0,49; ngoài băng đó 6/40 = 0,15 (dưới 50, chưa kết luận). Nhóm operator lớn nhất chiếm 30% nên không cần báo recall khi bỏ nhóm. SS (sage_SS, nền U1): L0 AUROC 0,855, recall 0,646; L2 (216 ví) 0,853 / 0,630. Nạn nhân DaaS: 55 ví, 3 vượt ngưỡng G1 (FPR 0,055); còn 20 ở L2. Nhóm hub: 130 ví (87 SS test, 32 SS train, 3 U2, 8 ngoài scores); 87 ví test recall 0, điểm trung vị 0,0009; bỏ nhóm ở L0: AUROC SS 0,855 → 0,926, recall 0,646 → 0,773; L2 đã loại hết nhóm. `0x7dbf…` (phish train) gửi đúng 0,05 ETH tới cả 130 ví từ 16/08/2023; 130 ví gửi 169 lần (0,041–0,093 ETH) tới `0xb613…` ngày 17/08/2023. File: `qc/22_disjoint.{json,md}` |
| 66 | P4, đợt 1: `scripts/26_audit_sample.py` lấy mẫu soát nhãn (hạt giống cố định). 70 phish ScamSniffer tập test chính thức, phân tầng theo băng, tối đa 5 ví mỗi băng; 30 DaaS affiliate dùng ở P1; 100 seed không nhãn tập test chính thức; 11 ví ngoài nhãn của nhóm hub. Trộn ngẫu nhiên, chia lô 25 ví vào `audit/batch_XX.csv` (gitignore, vì có địa chỉ DaaS lẫn trong mẫu). Đáp án lưu ngoài repo (`~/Desktop/ngocvo/EthHG_audit_private/`), chỉ commit SHA-256. Không tìm thấy file 'Hướng dẫn gán nhãn địa chỉ Ethereum cho người mới' trên máy, nên cột của file lô theo đúng yêu cầu của runbook | 211 ví, 9 lô; 359 phish ScamSniffer tập test chính thức, 62 băng có ví được chọn, tối đa 5 ví mỗi băng. Đợt 2 (50 ví không nhãn điểm cao nhất) chờ mô hình tốt nhất trên val ở P2b. File: `qc/26_audit_sample_dot1.json` |
| 67 | P2a, cổng G2: `scripts/23_early.py` (chỉ tập val; tập test chưa dùng). Đối tượng: seed train/val có first_seen từ 01/01/2023 (1.304 phish / 78.851 không nhãn train; 169 / 18.270 val), mọi nguồn nhãn; t0 = cạnh sạch đầu tiên; mốc 1 giờ / 1 ngày / 7 ngày / 30 ngày, mỗi mốc một mô hình; đặc trưng láng giềng từ ảnh chụp cuối tháng trước t0 (`graph/v1/main/features/snap_2023MM.parquet`, mới); GraphSAGE cắt cả hai bước ở t0 + h; cấu hình đóng băng của 21, 5 seed. Không áp quy tắc che của 21 (runbook 6.1 không yêu cầu). Thêm phân tích sau (không thuộc ngưỡng): phish val không chung hạ tầng với train | **G2 = đi tiếp.** Mốc 1 ngày: GraphSAGE AUROC 0,959 so với chỉ-bậc 0,567, chênh 0,392, CI theo băng [0,349; 0,485]; mốc 7 ngày chênh 0,231 [0,168; 0,379]. Mốc 1 giờ GraphSAGE đã đạt 0,913. Mốc 30 ngày chỉ còn 12 phish val (khoảng val dài 1 tháng). LightGBM train trên cạnh đầy đủ chấm ví mới: 0,816 ở 1 ngày, thấp hơn LightGBM train đúng mốc (0,862). Phân tích sau: 44 phish val không chung hạ tầng (dưới 50, chưa kết luận) vẫn có GraphSAGE 0,953 ở 1 ngày. DaaS val: 30/132 ví bị phát hiện trước giao dịch chia tiền đầu tiên, sớm hơn trung vị 3,9 ngày. File: `qc/23_early.{json,md}` |
| 68 | P3a, cổng G3 (không tốn BigQuery): `scripts/25b_routescan_firstseen.py` chạy xong 6.143 địa chỉ DaaS (operator ∪ affiliate) qua Routescan, 23/12; 24/12 sửa lỗi DuckDB ở bước tóm tắt, chạy lại 12 địa chỉ lỗi. Ngày xuất hiện đầu = sớm nhất qua 5 loại giao dịch (có ERC-1155); kiểm tra EOA bằng `eth_getCode`; L1 năm 2024 = có giao dịch 2024 với một trong 17 node contract/operator DaaS (8 contract, 9 operator) kề phish train trước t\*(train) | 6.143/6.143 địa chỉ, 0 lỗi; xuất hiện đầu năm 2024: 3.644 (3.514 mã rỗng, 129 EIP-7702, 1 contract), EOA: 3.612 affiliate, 31 operator. Theo tháng 2024: 422, 352, 451, 335, 330, 323, 261, 209, 227, 252, 231, 250. **Cửa sổ chọn theo 7.1: 01–03/2024, 1.225 EOA DaaS mới trước L1, 1.174 sau L1** (1.161 affiliate); mọi cửa sổ 3 tháng đều trên 680. G3 theo ngưỡng 300: đi tiếp cả trước và sau L1 (ngưỡng chờ mentor, câu 15). Ngày đầu đến từ tokentx ở 3.119 địa chỉ (có thể là token rác gửi tới trước khi ví dùng thật), internal 1.850, txlist 900, NFT 284, ERC-1155 35. Đối chiếu EthHG: 1.101/1.108 khớp tới phút, Routescan sớm hơn 4, muộn hơn 3. File: `qc/25b_routescan_firstseen.json` |

**Đối soát cohort 02e ↔ 05a (12/11/2026, #38).** 02e đếm 2.620 EOA (115 cũ) và 2.499 seed (mới, có giao dịch có giá trị). 05a đếm 2.653 EOA (123 cũ) và 2.530 seed. Hai bên khác nhau ở **định nghĩa**: 02e chỉ nhìn giao dịch thường; 05a nhìn cạnh sạch (tx, internal, token) trong `addr_activity` và lịch sử trước cửa sổ của `04c` (gồm cả nhận token, internal và lời gọi có `receipt_gas_used > 21000`). Mọi chênh lệch đều nằm ở ba nhóm:

| Mã | Có ở | Số địa chỉ | Lý do (suy ra từ định nghĩa hai bên) |
|---|---|---:|---|
| R1 | chỉ 05a | 37 (31 mới, 6 cũ) | Không có giao dịch thường nào trong 2023 (02e tính cả value 0), nhưng có cạnh sạch, nên cạnh đó là internal hoặc token |
| R3 | chỉ 02e | 4 (đều mới; 1 có giao dịch có giá trị) | Có giao dịch thường trong 2023 nhưng mọi cạnh đều bị gắn rác (ETH value 0/dust không calldata, token rác), nên không vào `addr_activity` |
| R6 | cả hai, khác cohort | 2 (02e mới, 05a cũ) | Không có giao dịch thường trước 2022, nhưng `04c` thấy hoạt động trước 2022 qua nhận token, internal hoặc lời gọi value 0: `0x3659…595e` (2021-08-04), `0xbebb…425c` (2021-02-12) |
| — | khớp | 2.614 | |

- EOA: 2.620 − 4 (R3) + 37 (R1) = **2.653**.
- EOA cũ: 115 + 2 (R6) + 6 (R1 cũ) = **123**.
- Seed: 2.499 − 1 (R3 có giá trị) − 2 (R6) + 3 (khớp, mới, nhưng 02e không thấy giao dịch có giá trị) + 31 (R1 mới) = **2.530**.
- Không có địa chỉ nào lệch vì định nghĩa contract (`label_contracts` ↔ `contract_addrs`) hay vì `exclude_empty`. Định nghĩa của 05a là định nghĩa dùng cho seed; 02e chỉ là ước lượng trước khi có Bước 3–4.


**Chi phí #37–#43 (12/11):** khoảng 1.958 GB (190,6 GB soát 82 token + 1.767 GB chạy lại), khoảng $11. Tổng tháng 11 qua `run_sql.py` khoảng 5,8 TB, tức khoảng $30 vượt mức 1 TB miễn phí.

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

**Tổng theo `INFORMATION_SCHEMA.JOBS_BY_PROJECT` (truy vấn ngày 16/12/2026):**

| Tháng | Job | GB tính phí | Theo giá niêm yết $6,25/TiB |
|---|---:|---:|---:|
| 11/2026 | 259 | 18.122,8 | $103,02 |
| 12/2026 (tới 16/12) | 3 | 197,4 | $1,12 (nằm trong 1 TiB miễn phí của tháng) |

Chưa trừ 1 TiB miễn phí mỗi tháng và tín dụng dùng thử. Phí tải đồ thị về (egress) khoảng $16. Bảng dưới đây là chi tiết lúc 04/11, giữ để đối chiếu.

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

Cập nhật 16/12/2026; bảng cũ ngày 04/11 đã xong hết trừ việc 3 (SPN) và 11 (OOT).

| # | Việc | Người làm | Ghi chú |
|---|---|---|---|
| 1 | Duyệt `qc_report.md` (Mục 6) và `g0_report.md`; ký D1, D2, D5, D6/D11, #44, #50, #52 và các quyết định 14–15/12 | Mentor | Điều kiện bàn giao theo SOP Mục 7 |
| 2 | Chọn thời điểm áp dụng `method_groups`/`contract_clusters` đã soát: dựng lại từ `09d` ngay hay gộp vào lần dựng sau | Mentor | Đề xuất gộp; ảnh hưởng 0,24% cạnh sạch |
| 3 | Xem lại `0x4e5b…972f`: EOA thường nhưng gửi ETH tới 8.438 tài khoản | Người dùng hoặc mentor | Nhiều khả năng là ví dịch vụ |
| 4 | Gộp `v0.5-phase-c-run` và `g0-prep` vào `main` | Người dùng | |
| 5 | Chép `EthHG_v1_backup_2026-12-21` (141,5 GB, #59) ra ngoài server rồi chạy `sha256sum -c MANIFEST.sha256` ở đó | Người dùng | Server chỉ có một ổ đĩa |
| 6 | Xoá tài khoản dịch vụ `claude-ethhg`, bảng `ethhg_shared.labels_bak_v04`; quyết định giữ hay xoá bản xuất trên GCS | Người dùng | Trước khi gói dùng thử hết hạn 02/2027 |
| 7 | Cập nhật bảng Phụ lục của SOP | Claude | Vẫn ghi trạng thái tháng 11 |
| 8 | Xin quyền SPN; xem lại OOT khi có nguồn nhãn 2024 | Người dùng, mentor | |

### Rủi ro còn mở (ghi ngày 04/11, một phần đã xử lý)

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
