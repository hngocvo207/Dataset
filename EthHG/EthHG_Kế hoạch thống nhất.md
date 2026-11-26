# EthHG — Kế hoạch thống nhất

Nov 11, 2026 · @Uyen Vo

Pipeline EthHG đã chốt cửa sổ 01–12/2023 trên BigQuery và đang dừng trước lượt chạy cả năm. Việc gấp nhất là chạy `02e` để chốt cohort seed, rồi mới chạy Bước 3–8.

## Đã chốt

Các quyết định dưới đây không bàn lại, trừ khi có số liệu mới.

| Nội dung | Quyết định | Lý do chính |
| --- | --- | --- |
| Nguồn giao dịch | BigQuery `crypto_ethereum`, gói dùng thử; không dùng Etherscan API | API theo từng địa chỉ, giới hạn lượt gọi, không tái lập được |
| Cửa sổ chính | 01/01/2023 – 01/01/2024, block 16.308.190–18.908.894 | Mật độ nhãn cao nhất trong 2021–2023; đủ dị loại (DeFi, NFT, mixer, bridge) |
| Cửa sổ OOT 2024 | Tạm hoãn | Chỉ còn khoảng 113 phisher, toàn nhãn cũ; ScamSniffer không thêm địa chỉ nào từ 12/2023 |
| Nhãn dương | `phish`: 10.262 địa chỉ (MulDiGraph 1.165, B4E 5.651, ScamSniffer 4.599) | SPN chưa có quyền truy cập |
| Poisoning | 6.492.214 địa chỉ, không làm seed, không mô hình hoá như quan hệ trong v1 | Không phải phishing; chỉ dùng để đánh dấu cạnh rác |
| Lớp không nhãn | `label = NULL` (PU), không gọi là "normal" | Không có nguồn xác nhận địa chỉ sạch |
| Tỉ lệ seed | 1 phish : 100 không nhãn, lọc giống hệt nhau | Gần tỉ lệ thật mà đồ thị vẫn trong 1–3 triệu node |
| Mở rộng | 2-hop, rút mẫu hop 2; hub (bậc > 5.000) vào đồ thị nhưng không mở rộng | Giữ quy mô, tránh bùng nổ quanh sàn |
| Cạnh rác | Đánh dấu 6 lý do, không xoá; mở rộng chỉ qua cạnh sạch; `edges_clean` là đầu vào mặc định | Spam và poisoning từ 2022 làm nhiễu đồ thị |
| MulDiGraph, B4E | Benchmark độc lập (đồ thị gốc của chúng) và nguồn nhãn chỉ trong cohort seed | Nhãn cũ không mô tả hành vi trong 2023 |
| `entity_labels` | Bắt buộc trước Bước 5; bản đầu có 10.371 địa chỉ | Tránh chọn ví sàn làm seed không nhãn |
| SPN | Bỏ hẳn; nhãn phiên bản ghi là v1 | Tác giả không đồng ý chia sẻ (11/2026); so với KGBERT4Eth trên SPN chỉ dùng số trong bài của họ |
| Gói dùng thử Google Cloud | Hết hạn tháng 02/2027; budget alert 50.000 VND (khoảng $2); xong Bước 8 chậm nhất 15/01/2027 | Dữ liệu phải về máy và có hai bản sao trước khi mất quyền truy cập |

Chi phí ước tính cho cửa sổ 2023: khoảng 6 TB, tức $30–40; mỗi lần chạy lại Bước 3–7 thêm $20–25.

## Thứ tự công việc

Bước 0–2 đã xong. Từ đây đi theo thứ tự dưới; bước có **cổng** phải chờ mentor duyệt mới đi tiếp.

1. Đưa SOP v0.4 (bản sửa 11/11) lên server; sửa `05a`, `05b`, `08b`; thêm `02e`, `04c`.
2. Chạy `02e`: phân rã 2.620 phisher theo nguồn nhãn × cũ/mới × có giao dịch có giá trị. **Cổng: mentor chốt cohort seed.**
3. Song song: soát tay top 200 token giả; bổ sung `entity_labels` cho các hub lớn chưa có nhãn.
4. Chạy Bước 3–4 cho cả năm (cạnh, cạnh sạch, hoạt động địa chỉ, `04c`).
5. Chạy Bước 5–6 (seed theo cohort, mở rộng). **Cổng: mentor duyệt quy mô node.**
6. Chạy Bước 7, kiểm tra tay 50 cạnh rác mỗi lý do. **Cổng: mentor duyệt và đóng băng ngưỡng cạnh rác.** Không đạt thì chạy lại từ Bước 3.
7. Chạy Bước 8: xuất Parquet, tải về, giữ hai bản sao ngoài server; xong chậm nhất 15/01/2027 (gói dùng thử hết hạn tháng 02/2027).
8. Viết script Bước 9, gán tay `method_groups` và `contract_clusters`, dựng đồ thị, làm QC #1–23. **Cổng: mentor duyệt QC.**
9. Bàn giao: tính 26 đặc trưng theo t\*, chia 70/10/20 trong cohort, kiểm tra tay 200 seed không nhãn trong test, rồi đo heterophily (cổng G0 của đề xuất).

## Việc của bạn

Hai việc đầu chặn tiến độ của bên thực thi, nên làm trước.

- [x] Chép SOP v0.4 bản sửa 11/11 lên server, đè bản cũ, và báo bên thực thi.
- [ ] Gửi mentor kết quả `02e` khi có, để chốt cohort seed.
- [ ] Mở repo PhishEye, kiểm tra có địa chỉ thật, khoảng thời gian và giấy phép hay không.
- [ ] Kiểm tra giấy phép trước khi công bố: MulDiGraph, B4E, hai repo nhãn Etherscan, ScamSniffer (GPL-3.0), bộ poisoning (CC BY-NC-ND 4.0).
- [ ] Cập nhật doc đề xuất:
  - Mục 3: dòng PhishEye ghi "dị loại ở cấu trúc đồ thị, mô hình chỉ dùng loại làm đặc trưng"; trích FDB ở động lực C1.
  - Mục 6.1: cửa sổ 2023, nguồn nhãn, cohort seed; thêm IEEE-CIS-G vào tầng B.
  - Mục 6.3: thêm PhishEye và CatBoost/LightGBM vào tầng A; thêm baseline chỉ dùng tuổi tài khoản.
  - Mục 6.6: AUPRC theo tháng của tập test; kết quả theo `source_group`.
  - C2: so hồ sơ heterophily giữa MulDiGraph/B4E (thời kỳ cũ) và EthHG-2023.

## Việc của bên thực thi

Xếp theo thứ tự chạy; mọi SQL mới phải dry-run trước.

- [x] Thêm `02e_label_breakdown.sql`, `04c_first_seen_pre.sql`; sửa `05a`, `05b` cho cohort và `08b` để đọc `04c`. Kiểm tra chuỗi nguồn trong `02e` khớp cột `sources`.
- [x] Chạy `02e`, lưu `qc/label_breakdown.csv`. (12/11: `fresh` có giá trị 2.647, EOA 2.499)
- [x] Soát tay top 200 token giả (`03a_qc_fake_top`); token thật thêm vào `token_whitelist_extra.csv` (QC #18). (12/11: soát lại 82 token, 64 token thật vào whitelist)
- [x] Bổ sung `entity_labels` cho các hub lớn chưa có nhãn trong `05q_unlabeled_hubs`. (12/11: `service`/`infra` theo quy tắc, cột `ntype_rule`, phủ cả 2024)
- [x] (Mentor 12/11) Quy tắc mạo danh trong 3a, chạy lại 3a → 05a; đối soát 02e ↔ 05a; `N_NEG = 253.000`; độ chín nhãn theo tháng.
- [ ] (Mentor 12/11) Kiểm tra tay 100 seed dương, sau khi chạy `05b`.
- [x] (Song song, không chặn) Mục 1f: kiểm tra nhóm Phish/Hack trong hai repo nhãn, suy ngày lên danh sách từ lịch sử commit. (12/11: không có nhãn phishing dùng được, xem SOP 1f)
- [ ] Sau cổng cohort: chạy Bước 3–6 cho cả năm, báo quy mô node. (12/11: xong Bước 3–4 và `05a`; còn `05b`, Bước 6)
- [ ] Chạy Bước 7; kiểm tra tay 50 cạnh rác mỗi lý do (mục 7f). Pilot đã có 11,6% cạnh token bị đánh dấu, vượt ngưỡng cảnh báo 10%.
- [ ] Chạy Bước 8, tải về, giữ hai bản sao ngoài server trước hạn gói dùng thử.
- [ ] Viết script Bước 9; gán tay `method_groups.csv` (có nhóm `approve_permit`) và `contract_clusters.csv`; đóng băng `maps/`.
- [ ] Viết `qc_report.md` cho QC #1–23, kể cả phân bố tuổi tài khoản của hai lớp (QC #23).
- [ ] Sau khi chia tập: kiểm tra tay 200 seed không nhãn trong tập test trên Etherscan web, để ước lượng độ nhiễu của lớp không nhãn.

## Còn mở

Quyết định về cohort seed là quan trọng nhất, vì nó quyết định lớp dương của EthHG thực sự là gì.

| Câu hỏi | Ai quyết | Khi nào | Phương án mặc định |
| --- | --- | --- | --- |
| ~~Có lọc cohort seed không, mốc `COHORT_START` là gì~~ | Mentor | **Đã chốt 12/11** | `2022-01-01`; 2.530 seed dương, `N_NEG = 253.000` |
| ~~Token mạo danh xét theo list Uniswap hay cả CoinGecko~~ | Claude (đóng vai mentor, 12/11) | **Đã chốt** | `uniswap` + ETH + ngụy trang; nếu 7f < 90% thì thu hẹp, không thêm tay |
| ~~Chia tập khi nhãn chưa chín ở cuối 2023~~ | Claude (đóng vai mentor, 12/11) | **Đã chốt** | Mốc độ chín L = hết 08/2023; chia 70/10/20 trên seed ≤ L; seed sau L thành `test_late` báo cáo riêng; không đổi đồ thị |
| Ngưỡng cạnh rác có đạt độ chính xác ≥ 90% không | Mentor | Sau Bước 7 | Giữ ngưỡng hiện tại, chỉnh nếu kiểm tra tay không đạt. 12/11: rác token 11,85%; 7f lấy mẫu airdrop theo token và so hai lớp seed |
| Quy mô node có nằm trong 1–3 triệu không | Mentor | Sau Bước 6 | Chỉnh `HOP2_PERMILLE` trước, rồi đến `HUB_DEG` |
| Có thêm nguồn nhãn cùng thời (Etherscan Phish/Hack, PhishEye) không | Bạn + mentor | Khi xong mục 1f | Chưa dùng |
| Nhãn cũ ngoài cohort có dùng trong masked label embedding không | Bạn | Bước mô hình | Không |
| Có đưa poisoning vào lớp dương hoặc thành quan hệ riêng không | Mentor | Phiên bản sau | Không |
| Mở lại OOT 2024 | Mentor | Khi có nguồn nhãn 2024 có ngày, ≥ khoảng 500 EOA mới | Hoãn |
