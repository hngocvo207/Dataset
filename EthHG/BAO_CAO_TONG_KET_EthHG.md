# Báo cáo tổng kết: xây dựng bộ dữ liệu EthHG

| Mục | Nội dung |
|---|---|
| Ngày | 15/12/2026; cập nhật 16/12/2026 |
| SOP | `SOP_crawl_EthHG_v0.5-bq.md`, thứ tự chạy theo `RUNBOOK_v0.5.md` |
| Thời gian thực hiện | 03/11/2026 – 15/12/2026 |
| Nhánh git | `g0-prep` (đã push, **chưa gộp** vào `main`) |
| Báo cáo chi tiết | `qc_report.md` (kiểm tra chất lượng), `g0_report.md` (cổng G0), `PROCESS_LOG_EthHG.md` (nhật ký #1–#57) |

## 1. Trả lời ngắn: đã hoàn thành chưa?

**Phần kỹ thuật thì xong, nhưng theo SOP thì chưa thể coi là hoàn tất.**

- **Đã xong:** toàn bộ Bước 0–9 của SOP trên BigQuery, xuất và tải đồ thị về server, `manifest.json`, `qc_report.md`. Ngoài phạm vi SOP, đã làm thêm phần chuẩn bị cho bước sau: chia tập, tính đặc trưng tại t\*, đo dị nhãn (cổng G0).
- **Theo SOP, còn thiếu hai điều kiện** (cập nhật 16/12):
  1. Mentor chưa duyệt `qc_report.md`. SOP Mục 7 yêu cầu duyệt trước khi bàn giao.
  2. Nhiều quyết định do Claude đóng vai mentor đưa ra, cần mentor thật ký lại (Mục 8).
- **Đã xong ngày 16/12:** QC #8 đạt (thiếu 0 cạnh trên 4.779 mục explorer); soát xong 75 methodId và 70 cụm contract (9 methodId đổi nhóm, 12 cụm có tên; áp dụng ở lần dựng sau, xem `qc_report.md` Mục 5); nguyên nhân 909 seed cô lập đã xác nhận bằng BigQuery.
- **Có chủ ý không làm:** Bước 10 (cửa sổ OOT 2024) tạm hoãn theo quyết định ngày 04/11, vì danh sách ScamSniffer không thêm địa chỉ nào sau 02/12/2023.

### Trạng thái theo bước của SOP

| Bước | Nội dung | Trạng thái |
|---|---|---|
| 0 | Môi trường, kiểm tra độ đầy đủ dữ liệu BigQuery | ✅ |
| 1 | Nhãn: MulDiGraph, B4E, ScamSniffer, poisoning | ✅ (SPN bỏ vì không được cấp quyền) |
| 2 | Chọn cửa sổ | ✅ 01–12/2023, cohort từ 01/01/2022 |
| 3 | Bảng cạnh, token giả, đánh dấu cạnh rác | ✅ sau ba vòng hiệu chỉnh |
| 4 | Hoạt động địa chỉ, tuổi tài khoản | ✅ |
| 5 | Nhãn thực thể, chọn seed | ✅ 2.531 phish, 253.100 không nhãn |
| 6 | Mở rộng 2 bước (cổng quy mô) | ✅ 2.671.855 node, dưới trần 3 triệu |
| 7 | Trích cạnh, kiểm tra độ chính xác cạnh rác (7f) | ✅ vòng 3 đạt, ngưỡng đã đóng băng |
| 8 | Thuộc tính node, xuất dữ liệu | ✅ |
| 9 | Nhóm methodId, cụm contract, xuất Parquet, kiểm chứng | ✅ phần chạy; ⏳ phần soát tay |
| QC | `qc_report.md`, `manifest.json` | ✅ bản nháp; ⏳ chờ mentor duyệt |
| 10 | OOT 2024 | ⏸ tạm hoãn |

## 2. Mục tiêu và phạm vi

EthHG là đồ thị dị loại (nhiều loại node, nhiều loại cạnh) các giao dịch Ethereum năm 2023, dùng để phát hiện tài khoản phishing. So với các bộ trước, EthHG có ba khác biệt chính:

- **Nhiều loại cạnh hơn:** ngoài giao dịch ETH thường còn có giao dịch nội bộ (internal), chuyển token ERC-20/NFT, và lời gọi contract được phân nhóm theo methodId.
- **Nhãn mới hơn:** chủ yếu từ ScamSniffer (2023), thay cho MulDiGraph và B4E (thời kỳ 2016–2021).
- **Cạnh rác được lọc có kiểm chứng:** airdrop hàng loạt, token giả hoặc mạo danh, giao dịch đầu độc địa chỉ (address poisoning), giao dịch không có giá trị.

## 3. Bộ dữ liệu cuối cùng

### Đồ thị (`graph/v1/main/`, 129 GB, không đưa lên git)

| Thành phần | Số lượng |
|---|---|
| Node | 2.671.855 |
| Cạnh sạch (`edges_clean`) | 513.324.872 |
| Cạnh rác (`edges_junk`, giữ cho ablation) | 5.630.456 |
| Cặp (nguồn, đích, loại cạnh) sau khi khử trùng | 89.767.239 |
| Dòng nhãn | 274.722 |

**Loại node** (12 loại): EOA 2.448.384; DEX 68.596; ERC-20 63.017; contract khác 60.769; NFT 29.476; token spam 1.044; sàn 321; bridge 126; hạ tầng 54; ví thông minh 43; dịch vụ 13; mixer 12.

**Loại cạnh** (11 loại, tính trên cạnh sạch):

| Loại | Tỉ trọng |
|---|---|
| `erc20_transfer` | 39,3% |
| `internal` | 24,4% |
| `call_swap` | 8,5% |
| `call_transfer` | 7,2% |
| `call_other` | 6,1% |
| `call_approve_permit` | 4,2% |
| `eth_transfer` | 4,0% |
| `nft_transfer` | 3,1% |
| `call_nft_ops` | 2,2% |
| `call_deposit_withdraw` | 1,0% |
| `create` | 0,03% |

### Nhãn

| Nguồn | Số địa chỉ phish hợp lệ | Ghi chú |
|---|---|---|
| ScamSniffer (commit `9b076e5`) | 4.599 | GPL-3.0; 2.497 seed trong cohort |
| B4E | 5.651 | 34 seed MulDiGraph/B4E trong cohort |
| MulDiGraph | 1.165 | (gộp chung nhóm với B4E) |
| Poisoning (Tsuchiya et al.) | 6.492.214 | CC BY-NC-ND 4.0; 18.904 nằm trong đồ thị |

Seed: **2.531 phish** và **253.100 không nhãn** (tỉ lệ 1:100, lấy mẫu đều theo hash). Nhãn theo kiểu PU: tài khoản không nhãn **không** phải âm tính thật.

### Chia tập (`split/seeds.parquet`)

Chia theo thời điểm tài khoản xuất hiện lần đầu, tỉ lệ 70/10/20 trên các seed xuất hiện trước 01/09/2023. Mỗi tập có một mốc t\* chung: đặc trưng và message passing chỉ được dùng cạnh có `ts ≤ t*`.

| Tập | Phish | Không nhãn | Tỉ lệ phish | t\* (UTC) |
|---|---|---|---|---|
| train | 1.795 | 127.293 | 1,39% | 30/05/2023 14:24 |
| val | 169 | 18.272 | 0,92% | 30/06/2023 15:56 |
| test | 359 | 36.524 | 0,97% | 31/08/2023 23:59 |
| test_late | 201 | 70.109 | 0,29% | 31/12/2023 23:59 |
| bị loại (seed cô lập) | 7 | 902 | — | — |

- 4 phép kiểm tra rò rỉ thời gian đều bằng 0.
- `test_late` báo cáo riêng, vì nhãn cuối năm chưa chín: số phish trên 100 nghìn EOA mới giảm từ 8,79 (08/2023) xuống 0,04 (12/2023).

### Đặc trưng (`features/`, tính cho mọi node tại cả 4 mốc t\*)

| Nhóm | Số đặc trưng | Trạng thái |
|---|---|---|
| Cơ bản (bậc, số tiền, thời gian sống...) | 12 | ✅ Khớp hàm gốc 9.600/9.600 giá trị |
| Tần suất theo cửa sổ 30/180 ngày | 6 | ✅ Như trên |
| Centrality | 6 thay cho 8 | ✅ Đổi định nghĩa, xem Mục 6.9 |

Mỗi đặc trưng có hai phạm vi: `tx_*` (chỉ giao dịch ngoài, so được với MulDiGraph/B4E) và `all_*` (mọi cạnh sạch). Có thêm cột `age_days` cho baseline chỉ dùng tuổi tài khoản.

## 4. Quá trình thực hiện

| Thời gian | Việc chính | Nhật ký |
|---|---|---|
| 03/11 | Rà dữ liệu sẵn có; thử lộ trình miễn phí AWS + DuckDB; chuyển sang BigQuery (gói dùng thử); viết 46 file SQL; dựng nhãn; chạy thử một ngày 15/06/2023 | #1–#13 |
| 04/11 | Chốt cửa sổ 2023, hoãn OOT; dựng nhãn thực thể; soát 200 token giả đầu bảng (phát hiện GALA v1 là token thật) | #14–#21 |
| 11–12/11 | Viết lại quy tắc token giả theo hành vi; chạy Bước 3–7 cho cả năm; kiểm tra tay 100 seed phish; 7f vòng 1 và 2 | #22–#52 |
| 27/11 | SOP v0.5 (quyết định D1–D11); chạy runbook giai đoạn A, B, C; 7f vòng 3 đạt và đóng băng ngưỡng; tải đồ thị 136 GB về server | #53–#56 |
| 14–15/12 | Manifest, QC, chia tập, đặc trưng, đo G0 (không tốn BigQuery) | #57 |

Điểm chung của quy trình:

- Mọi truy vấn chạy qua `scripts/run_sql.py`: luôn chạy thử (dry-run) trước, chặn nếu vượt mức GB đã duyệt, ghi log vào `runs_ethhg_main.jsonl`.
- Ngưỡng lọc rác được đăng ký trước, rồi kiểm bằng mẫu mới ở mỗi vòng.
- Sau khi đạt, 10 file cấu hình và bảng ánh xạ được đóng băng bằng sha256 (`qc/freeze_v1_hashes.txt`). Lần kiểm cuối ngày 15/12 vẫn 10/10 khớp.

## 5. Kết quả chính

### Kiểm tra chất lượng (28 mục, chi tiết ở `qc_report.md`)

- **Đạt hoặc chỉ cần báo cáo:** 24 mục, gồm #8 (làm ngày 16/12).
- **Không đạt (3 mục), đều đã có cách xử lý:**
  - #10 và #25: 909 seed không còn cạnh sạch nào, đã loại khỏi các tập (Mục 6.8).
  - #26: không đủ tài khoản không nhãn có cùng bậc để ghép cặp với phish; đã chuyển sang AUROC phân tầng theo bậc (D11).
- **Không áp dụng:** #17 (OOT).

**Độ chính xác của lọc rác (7f vòng 3):**
- Token mạo danh: 97/100 cạnh đúng là rác (cận dưới 95%: 0,915).
- Airdrop hàng loạt: 40/40 ở 10 token lớn nhất và 77/80 ở phần đuôi, có trọng số 0,965.
- Mọi lý do đều đạt ngưỡng 90% của SOP.

### Cổng G0 (chi tiết ở `g0_report.md`)

**Giả thuyết H1 không bị bác bỏ trên tập train.** Mức phisher tụ lại với nhau (lift₊) khác rõ theo loại quan hệ, và ổn định ở cả hai cách xử lý tài khoản không nhãn. Ví dụ:

- Cùng nhận ETH từ một EOA: lift₊ 17,7.
- Cùng thao tác một NFT: 10,2.
- Cùng swap trên một DEX: 1,4.

Phần lớn tín hiệu vẫn giữ khi bỏ 5 node trung gian lớn nhất. Riêng quan hệ qua sàn giao dịch thì phụ thuộc vài ví lớn. Kết quả trên cả cửa sổ 2023 nhất quán với train, và thêm cạnh rác gần như không đổi số đo.

**So với bộ cũ** (đồ thị bỏ kiểu, coi node khác là âm): H_adj của EthHG là 0,987, MulDiGraph 0,998, B4E 1,012. H_adj gần 1 nghĩa là nhãn ở hai đầu cạnh gần như không liên quan.

### Chi phí

| Khoản | Số liệu |
|---|---|
| BigQuery | 135 lần chạy qua `run_sql.py`, 17.031 GB tính phí, khoảng $96,8 theo giá niêm yết $6,25/TiB |
| Tải đồ thị về (egress) | Khoảng $16, người dùng đã duyệt |
| BigQuery, 16/12 (QC #8, #10/#25, soát bảng ánh xạ) | 3 truy vấn, 197 GB, nằm trong 1 TiB miễn phí của tháng 12 |
| Tổng theo `INFORMATION_SCHEMA` | Tháng 11: 259 job, 18.123 GB (khoảng $103 theo giá niêm yết); tính cả truy vấn kiểm tra chạy ngoài `run_sql.py` |

Chưa trừ 1 TiB miễn phí mỗi tháng và tín dụng dùng thử, cũng chưa đối chiếu với trang billing. Gói dùng thử hết hạn 02/2027.

## 6. Khó khăn và cách xử lý

### 6.1. Nguồn dữ liệu và chi phí

- **Dữ liệu sẵn có không đủ:** không có giao dịch nội bộ, log sự kiện, danh sách contract, cũng không có công cụ Google Cloud. Đã thử lộ trình miễn phí (bộ dữ liệu công khai của AWS + DuckDB) và vẫn giữ làm dự phòng ở `aws_pipeline/`. Khi có gói dùng thử thì chuyển sang BigQuery, vì nguồn này có sẵn cột contract và giá trị chính xác tới wei.
- **Chi phí lớn hơn ước tính ban đầu** (khoảng 6 TB, $30–40): thực tế khoảng 17 TB, chủ yếu do ba vòng hiệu chỉnh lọc rác, mỗi vòng chạy lại Bước 3–7. Đã giảm bằng các bản vá chạy lại cục bộ, ví dụ `03c_patch_fake_reason` 188 GB thay cho 1,2 TB, và `07b` bỏ đọc cột `input` (1.769 GB còn 471 GB).

### 6.2. Định nghĩa token giả

- **Lần đầu quá rộng:** gắn cờ cả token LP và GALA v1, một token thật có 104.682 người gửi.
- **Bản dựa trên ký hiệu** gắn cờ 97.896 token, sau đó được thay bằng **quy tắc theo hành vi** trong cửa sổ.
- **Bản soát tay ngày 04/11 bị mất:** các file `token_whitelist_extra_additions.csv` và `fake_top_review_reviewed.csv` không có trên server. Ngày 12/11 phải soát lại 82 token bằng bằng chứng on-chain và Etherscan.

### 6.3. Lọc cạnh rác phải qua ba vòng mới đạt

| Vòng | Token mạo danh | Airdrop hàng loạt | Xử lý |
|---|---|---|---|
| 1 | 21/50, **không đạt** (tên riêng trùng ký hiệu tình cờ) | 85–90% có trọng số | Thu hẹp mạo danh: phải trùng cả ký hiệu và tên |
| 2 | 49/50 | 78%, **không đạt** (phân phối hợp lệ bị bắt nhầm) | Airdrop phải rải cùng số lượng và loại trừ lô mua của bot |
| 3 | 97/100 | 0,965 | Đạt; đóng băng ngưỡng |

Thay đổi ở vòng 2 **không nằm trong phương án đã đăng ký trước**; điều này đã được ghi rõ ở #50.

### 6.4. SOP bị quay về bản cũ

Bản SOP sửa ngày 11/11 được dựng từ một bản v0.4 cũ hơn bản trên server, nên mất quy tắc token giả theo hành vi và nhiều mục khác. Bản trên server trước đó không còn trên đĩa, nên 13 chỗ được dựng lại từ transcript các phiên 03–06/11. Thư mục `sql/` được coi là nguồn đúng.

### 6.5. Nhãn

- **Phụ thuộc gần như một nguồn:** 94–98% phisher hoạt động trong 2023 đến từ ScamSniffer, và danh sách này đứng yên từ 02/12/2023. Đây cũng là lý do hoãn OOT 2024.
- **Nhãn cuối năm chưa chín:** xử lý bằng mốc L = hết 08/2023 và tập `test_late` riêng.
- **Độ tin cậy nhãn:** kiểm tra tay 100 seed phish trên Etherscan cho 85/100 có bằng chứng ủng hộ, 13 không rõ, 2 đáng nghi.
- **Nhóm Phish/Hack của Etherscan trong hai repo nhãn không dùng được:** nhóm này lẫn nạn nhân và các vụ hack.

### 6.6. Tuổi tài khoản lệch giữa hai lớp

Định nghĩa tuổi cũ lấy mốc là lần nhận token đầu tiên. Mốc này đúng ở 15,4% tài khoản không nhãn nhưng chỉ 5,3% phish, nên có thể tạo lối tắt cho mô hình. Đã thống nhất lại định nghĩa (D1). Sau khi thống nhất, tuổi gần như không còn phân biệt hai lớp trên train (AUROC 0,485).

### 6.7. Hạ tầng dùng chung giữa các phisher

- 1.765 trong 1.948 phish thuộc cùng một nhóm có láng giềng chung.
- 264 trong 359 phish của tập test dùng chung hạ tầng với train.
- Hệ quả: điểm test một phần đo khả năng nhận lại nhóm cũ, và khoảng tin cậy bootstrap hẹp hơn thực tế. SOP đã quy định báo riêng phần không dùng chung (D7).

### 6.8. 909 seed cô lập (phát hiện muộn)

- **Nguyên nhân:** `06a`/`06b` loại địa chỉ `0x0`, nên các seed chỉ có giao dịch mint/burn mất hết cạnh. Ngày 16/12 đã xác nhận bằng BigQuery: cả 909 seed có 0 sự kiện sạch với địa chỉ nào khác `0x0` (`qc/19_qc10_isolated_cause.json`).
- **Xử lý:** loại 909 seed (7 phish) khỏi các tập, không chạy lại BigQuery.
- **Hệ quả cần ghi trong bài báo:** cạnh mint/burn với `0x0` vắng ở mọi node.
- **Lỗi báo cáo:** báo cáo ngày 27/11 (#56) ghi QC sạch mà bỏ sót lỗi này. Đã đính chính ở #57 và trong `qc_report.md`.

### 6.9. 8 đặc trưng centrality không tính được theo định nghĩa cũ

Mã cũ tính centrality trên đồ thị con 2 bước quanh mỗi tài khoản. Trên EthHG, đồ thị con này có trung vị 290 nghìn node với seed phish, tức 18% cả đồ thị. Một ca mất khoảng 8 phút, và Katz không hội tụ mà hàm gốc âm thầm ghi 0.

**Quyết định của người dùng (15/12):**
- Tính Katz, eigenvector, hệ số cụm và số láng giềng một lần trên toàn đồ thị tại mỗi t\*.
- Bỏ betweenness và closeness.
- Tham số Katz lấy từ mốc train rồi dùng chung cho mọi mốc, để không dùng thông tin tương lai.

Kết quả: 24 đặc trưng thay vì 26, không còn giống hệt mã cũ, cần ghi rõ trong bài báo.

### 6.10. Hiện vật do lấy mẫu trong phép đo dị nhãn

Phish được lấy toàn bộ, còn tài khoản không nhãn chỉ khoảng 0,73% cohort. Vì vậy, trên các cạnh nối seed với seed, H_adj thô là 0,357, trông như đồng nhãn mạnh. Sau khi hiệu chỉnh theo xác suất được giữ, con số là 0,969. **Không được trích dẫn số thô.**

### 6.11. Sự cố vận hành

- **Lỗi SQL nhỏ** (tên CTE trùng tên cột ở `05q_age_def_compare`, `09q_pos_shared_nb`): phải chạy lại khoảng 410 GB.
- **`set -e` không dừng chuỗi chạy nền:** nay chạy từng file một và kiểm tra mã thoát.
- **Lệnh tải của runbook lỗi** vì thư mục đích phải có sẵn: chuyển sang `gcloud storage rsync`.
- **`pkill` khớp nhầm cả shell đang chạy nó:** hai lần, không mất dữ liệu.
- **Tạo key cho tài khoản dịch vụ bị chính sách tổ chức chặn:** tài khoản `claude-ethhg` được tạo nhưng không có key.
- **Ổ đĩa server từng đầy 90%:** nay 78%, còn 194 GB trống. Server chỉ có một ổ và **chưa có bản sao lưu ngoài server**.

## 7. Công việc bàn giao theo SOP Mục 10

| # | Việc SOP giao cho bước sau | Trạng thái |
|---|---|---|
| 1 | 26 đặc trưng EOA tại từng t\* | ✅ 24 đặc trưng (đổi centrality). ⏳ Đặc trưng cho contract chưa làm |
| 2 | Chia 70/10/20 theo thời gian, `test_late` | ✅. ⏳ Tập phát triển cắt từ đầu train và lượt chia theo thành phần liên thông chưa làm |
| 3 | OOT | ⏸ Hoãn |
| 4 | Danh sách kiểm tra rò rỉ (Mục 6.2 đề xuất) | ◐ Đã kiểm rò rỉ thời gian; chưa đi hết danh sách |
| 5 | Chuyển sang `HeteroData` | ⏳ Mới có `graph.npz`/`types.npz` cho `compute_stats.py` |
| 6 | Đo dị nhãn trên cạnh sạch và cả cạnh rác | ✅ |
| 7 | Báo theo nguồn nhãn | ⏳ Chưa làm cho G0 (nhóm MulDiGraph/B4E chỉ có 34 phish) |
| 8, 9, 14 | Baseline chỉ-tuổi, baseline bảng (CatBoost/LightGBM), kiểm soát bậc | ⏳ Bước mô hình. Đã biết trước: chỉ số láng giềng đơn lẻ đạt AUROC 0,79 trên train |
| 10, 11 | Đánh giá PU theo độ chín, AUPRC theo tháng | ⏳ Bước mô hình |
| 12 | So dị nhãn thời kỳ cũ và 2023 | ◐ Đã có bảng so EthHG với MulDiGraph/B4E; chưa viết phân tích C2 |
| 13 | Chính sách đặc trưng | ✅ Tuân thủ `maps/feature_policy.csv` |
| 15, 16 | Báo riêng theo hạ tầng chung và nhãn gắn trước T0 | ⏳ Bước mô hình; dữ liệu cần thiết đã có |

## 8. Quyết định cần mentor thật ký lại

Các quyết định sau do Claude đóng vai mentor theo yêu cầu người dùng, hoặc do người dùng chốt trong quá trình làm:

| Quyết định | Nội dung |
|---|---|
| D1 | Thống nhất định nghĩa tuổi tài khoản |
| D2 | Seed là hub được mở rộng có trần 1.000 |
| D5 | Ngưỡng đạt của 7f vòng 3 |
| D6 / D11 | Kiểm soát bậc bằng AUROC phân tầng |
| #44 | Mốc độ chín L = hết 08/2023 và tập `test_late` |
| #50 | Thu hẹp quy tắc mạo danh (ngoài phương án đăng ký trước) |
| #52 | Quy tắc airdrop v3 |
| 14/12 | t\* là mốc chung của từng tập; loại 909 seed cô lập không chạy lại BigQuery |
| 15/12 | Thay 8 centrality bằng bộ tính trên toàn đồ thị |

## 9. Việc còn lại

**Để đóng bước xây dựng dữ liệu:**

1. Mentor duyệt `qc_report.md` và `g0_report.md`, ký các quyết định ở Mục 8.
2. ~~Đối chiếu 20 địa chỉ (QC #8)~~: xong 16/12, đạt.
3. ~~Soát 75 methodId và 70 cụm contract~~: xong 16/12. Còn chờ mentor chọn thời điểm áp dụng: dựng lại từ `09d` ngay, hoặc gộp vào lần dựng sau (đề xuất). Ảnh hưởng: 0,24% cạnh sạch đổi `etype`, 1.875 node đổi `ntype`.
4. Xem lại địa chỉ `0x4e5b…972f`: đang là EOA thường nhưng gửi ETH tới 8.438 tài khoản, nhiều khả năng là ví dịch vụ.
5. Gộp nhánh `v0.5-phase-c-run` và `g0-prep` vào `main`.

**Dọn dẹp và an toàn:**

6. Sao lưu `graph/v1/main` (129 GB) ra ngoài server.
7. Xoá tài khoản dịch vụ `claude-ethhg` (vẫn còn tồn tại).
8. Xoá bảng `ethhg_shared.labels_bak_v04` khi không cần nữa.
9. Quyết định giữ hay xoá bản xuất trong bucket GCS (tốn phí lưu trữ hằng tháng), trước khi gói dùng thử hết hạn 02/2027.
10. ~~Cập nhật phần Tóm tắt, Việc còn lại và Chi phí của `PROCESS_LOG_EthHG.md`~~: xong 16/12. Bảng Phụ lục của SOP vẫn ghi trạng thái tháng 11.

**Giấy phép khi công bố:** dữ liệu poisoning cấm bản phái sinh (CC BY-NC-ND 4.0), ScamSniffer là GPL-3.0, nhãn thực thể lấy từ Etherscan chưa xác minh điều khoản. Nên công bố script tái tạo thay vì danh sách địa chỉ đã xử lý.

## 10. Vị trí file

| Đường dẫn | Nội dung |
|---|---|
| `SOP_crawl_EthHG_v0.5-bq.md`, `RUNBOOK_v0.5.md` | Quy trình và thứ tự chạy |
| `config_main.yaml`, `maps/` | Tham số và bảng ánh xạ (đã đóng băng) |
| `sql/`, `scripts/` | Pipeline BigQuery (`00`–`10`) và xử lý cục bộ (`11`–`18`) |
| `graph/v1/main/{nodes,edges_clean,edges_junk,labels}/` | Đồ thị Parquet |
| `graph/v1/main/split/`, `graph/v1/main/features/` | Chia tập; đặc trưng `f18_*` và `cent_*` cho từng t\* |
| `graph/v1/g0/` | Đầu vào và kết quả đo dị nhãn |
| `qc/` | Kết quả kiểm tra từng bước |
| `manifest.json` | Nguồn, tham số, số dòng, chi phí, hash file đóng băng |
| `qc_report.md`, `g0_report.md`, `PROCESS_LOG_EthHG.md` | Các báo cáo chi tiết |
