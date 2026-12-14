# Báo cáo kiểm tra chất lượng EthHG — cửa sổ chính 01–12/2023

| Mục | Nội dung |
|---|---|
| Trạng thái | **Nháp, chờ mentor duyệt** (SOP Mục 7: duyệt trước khi bàn giao) |
| Ngày | 15/12/2026 |
| Bản dữ liệu | `graph/v1/main`, SOP v0.5-bq; phiên bản file và truy vấn ghi trong `manifest.json` |
| Cửa sổ OOT 2024 | Tạm hoãn, nên báo cáo chỉ có một cột |

## 1. Kết luận

Dữ liệu dùng được để đo dị nhãn và dựng đặc trưng. Trong 28 mục kiểm tra:

- **3 mục không đạt:** #10 và #25 (cùng một nguyên nhân: 909 seed cô lập), #26 (khớp bậc × tháng). Cả ba đã có cách xử lý, nêu ở Mục 3.
- **1 mục chưa làm:** #8, đối chiếu tay 20 địa chỉ trên Etherscan.
- **1 mục không áp dụng:** #17, vì OOT tạm hoãn.
- Các mục còn lại đạt, hoặc là mục chỉ báo cáo.

**Cần mentor quyết định:** Mục 5.

## 2. Bảng kiểm tra

| # | Kiểm tra | Ngưỡng | Kết quả | Đánh giá |
|---|---|---|---|---|
| 1 | Định dạng địa chỉ | 100% | 0 địa chỉ sai | Đạt |
| 2 | `ts` trong cửa sổ | 100% | 0 cạnh ngoài cửa sổ | Đạt |
| 3 | `(tx_hash, sub_id, etype)` không trùng | 0 | 0 | Đạt |
| 4 | Trace gốc so với số giao dịch | Lệch < 1% | Lệch 0 ở cả hai ngày thử (1.224.101 và 1.137.118) | Đạt |
| 5 | Số node | 1–3 triệu | 2.671.855 | Đạt |
| 6 | `contract_other` / tổng contract | < 50% | 27,24% của 223.093 contract | Đạt |
| 7 | Số seed | Báo cáo | 2.531 phish, 253.100 không nhãn (1:100) | Báo cáo |
| 8 | Đối chiếu tay Etherscan, 20 địa chỉ | Thiếu ≤ 20% mỗi loại cạnh | Mẫu đã có (`qc/09q_manual_sample_ethhg_main.json`), chưa đối chiếu | **Chưa làm** |
| 9 | Phân bố `etype` | Không loại nào > 90% | Lớn nhất `erc20_transfer` 39,33% | Đạt |
| 10 | Mọi node có ít nhất 1 cạnh sạch | 100% | 909 node không có, đều là seed (7 phish) | **Không đạt** |
| 11 | Node ủy quyền EIP-7702 | 0 | 0 | Đạt |
| 12 | Cạnh rác theo lý do | Báo cáo | Cạnh token rác 10,88% trên toàn cửa sổ; chi tiết ở Mục 4 | Báo cáo |
| 13 | Độ chính xác đánh dấu rác (7f vòng 3) | ≥ 90% mỗi lý do | Mạo danh 97/100 (cận dưới CP 0,915); airdrop 0,965 có trọng số | Đạt |
| 14 | Nhãn theo nguồn | Báo cáo | Seed phish: ScamSniffer 2.497, MulDiGraph/B4E 34 | Báo cáo |
| 15 | Độ phủ `method_groups.csv` | ≥ `METHOD_COVERAGE` | 0,9003 | Đạt |
| 16 | Event `unparsed` | < 1% | 1 trên khoảng 436 triệu | Đạt |
| 17 | Chồng lấn hai cửa sổ | 0 | — | Không áp dụng |
| 18 | Soát tay token giả | Không có token thật bị đánh dấu giả | 199 token đầu bảng đã soát, 82 token được soát lại | Đạt |
| 19 | `first_seen_global` đủ và hợp lệ | 100% | 0 giá trị thiếu, 0 giá trị muộn hơn mốc trong cửa sổ | Đạt |
| 20 | Seed hub; độ phủ poisoning | Báo cáo | 56 seed hub (10 phish); 18.904 địa chỉ poisoning trong đồ thị, 132.215 cạnh | Báo cáo |
| 21 | Nhãn phish theo nguồn × cohort | Báo cáo | ScamSniffer 2.686 mới / 26 cũ; MulDiGraph/B4E 47 mới / 95 cũ | Báo cáo |
| 22 | Seed thuộc cohort | 100% | 0 seed ngoài cohort | Đạt |
| 23 | Tuổi tài khoản tại cuối cửa sổ | Báo cáo | Trung vị 279 ngày (phish), 216 ngày (không nhãn) | Báo cáo |
| 24 | Tuổi theo định nghĩa cũ và mới | Báo cáo | 3 phish rời cohort, 0 vào. Mốc cũ là lượt nhận token ở 5,27% phish và 15,4% không nhãn | Báo cáo |
| 25 | Seed hub; `q10_isolated_seeds` | 0 | 909 seed cô lập; 18.367 node chỉ vào qua mẫu của seed hub | **Không đạt** |
| 26 | `frac_pos_with_5x` | ≥ 0,9 | 0,80 (tháng) / 0,79 (quý) / 0,86 (quý, bin đôi) | **Không đạt** |
| 27 | Phish đã bị gắn nhãn trước cửa sổ | Báo cáo | 317 trước, 30 trong cửa sổ, 2.184 không rõ ngày | Báo cáo |
| 28 | Parquet khớp BigQuery | `ok = true` | Đạt; `node_id` duy nhất, mọi đầu mút cạnh có trong `nodes` | Đạt |

## 3. Các mục không đạt

### #10 và #25: 909 seed cô lập

**Nguyên nhân.** `06a` và `06b` loại địa chỉ `0x0` khỏi tập node, còn mọi láng giềng khác của seed thường đều được giữ. Vì vậy các seed này chỉ giao dịch với `0x0` (mint hoặc burn token). Kết luận suy ra từ SQL và kiểm tra cục bộ: không seed nào là hub và `0x0` không có trong `nodes`. Chưa xác nhận bằng truy vấn BigQuery.

**Xử lý.** Loại khỏi cả bốn tập, ghi `split = excluded` trong `split/seeds.parquet`: 7 phish (0,28% số phish) và 902 không nhãn. Còn 2.524 phish và 252.198 không nhãn.

**Hệ quả phải ghi trong bài báo.** Cạnh mint/burn với `0x0` vắng mặt ở *mọi* node, không riêng 909 seed này.

### #26: không đủ ứng viên khớp bậc

Đã có quyết định D11: báo cáo AUROC phân tầng theo bậc × tháng thay cho ghép cặp.

## 4. Số liệu bổ sung

**Cạnh rác được giữ trong `edges_junk`** (5.630.456 cạnh):

| Lý do | Số cạnh |
|---|---|
| `mass_airdrop` | 3.019.141 |
| `zero_value_token` | 1.195.381 |
| `zero_eth` | 515.433 |
| `impersonation_token` | 414.512 |
| `fake_token` | 299.626 |
| `poison_lookalike` | 132.215 |
| `dust_eth` | 54.148 |

**Chia tập theo thời điểm xuất hiện** (`qc/12_split_summary.json`). Cả 4 kiểm tra rò rỉ thời gian đều bằng 0.

| Tập | Phish | Không nhãn | Tỉ lệ phish | Mốc t\* (UTC) |
|---|---|---|---|---|
| train | 1.795 | 127.293 | 1,39% | 30/05/2023 14:24 |
| val | 169 | 18.272 | 0,92% | 30/06/2023 15:56 |
| test | 359 | 36.524 | 0,97% | 31/08/2023 23:59 |
| test_late | 201 | 70.109 | 0,29% | 31/12/2023 23:59 |

`test_late` tách riêng vì nhãn cuối năm chưa chín: số phish trên 100 nghìn EOA mới giảm từ 8,79 (tháng 8) xuống 4,79 (tháng 9) và 0,04 (tháng 12). Điểm số trên tập này không so trực tiếp với test.

## 5. Điểm cần mentor quyết định hoặc soát

1. **Duyệt cách xử lý #10/#25:** loại 909 seed, không chạy lại BigQuery.
2. **#8:** cần người đối chiếu tay 20 địa chỉ trên Etherscan.
3. **75 trong 307 methodId** còn `needs_review`, chiếm 15,84% số lời gọi đã ánh xạ; 37 chưa tra được tên. Kết quả theo từng loại `call_*` là tạm thời cho đến khi soát xong.
4. **70 cụm contract** còn chờ soát tên.
5. **Hạ tầng chung giữa các tập:** nhóm lớn nhất gồm 1.765 trong 1.948 phish có hạ tầng chung. 264 trong 359 phish của test dùng chung hạ tầng với train, nên điểm test một phần đo khả năng nhận lại nhóm cũ. Nên báo riêng 95 phish còn lại.
6. **32.239 proxy** chưa tìm được contract đích, giữ ở loại hiện tại.
