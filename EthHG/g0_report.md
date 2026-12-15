# Cổng G0: đo dị nhãn trên EthHG

| Mục | Nội dung |
|---|---|
| Trạng thái | **Nháp, chờ mentor duyệt.** Cả năm bản đã chạy xong (15/12) |
| Ngày | 15/12/2026 |
| Dữ liệu | Cạnh sạch có `ts` ≤ t\* của train (30/05/2023); nhãn của 1.753 seed phish và 112.629 seed không nhãn |
| Công cụ | `../compute_stats.py`, 100 lần bootstrap, 49–99 lần hoán vị nhãn |

## 1. Kết luận

**H1 không bị bác bỏ trên tập train.** Mức dị nhãn khác nhau rõ giữa các meta-relation, và có những quan hệ gom phisher (lift₊ > 1) ổn định ở cả hai cận PU. Đề xuất qua cổng G0 cho phần này.

Ba giới hạn đi kèm kết luận:

1. **CI hẹp hơn thực tế.** Bootstrap coi các tài khoản độc lập, trong khi 1.765 trong 1.948 phish có hạ tầng chung nằm trong cùng một nhóm.
2. **Vế thứ hai của H1 (quan hệ nối phisher với nạn nhân) chưa đo được**, vì dữ liệu không có nhãn nạn nhân.
3. **Bậc là tín hiệu đơn giản mà mạnh.** Chỉ số láng giềng khác nhau (giao dịch ngoài) đã đạt AUROC 0,79 trên train. Mô hình phải được so với baseline này.

## 2. Đồ thị bỏ kiểu

| Cách đo | H_adj | Ghi chú |
|---|---|---|
| EthHG train, chỉ cạnh seed–seed, thô | 0,357 | **Không trích dẫn riêng**, xem dưới |
| EthHG train, chỉ cạnh seed–seed, đã hiệu chỉnh lấy mẫu | 0,969 | `qc/16_g0_sampling_correction.json` |
| EthHG train, coi mọi node khác là âm | 0,987 | Cận "benign" |
| MulDiGraph | 0,998 | Cận "benign" (kết quả cũ) |
| B4E | 1,012 | Cận "benign" (kết quả cũ) |

H_adj bằng 0 là đồng nhãn hoàn toàn, bằng 1 là nhãn hai đầu cạnh không liên quan.

Số thô 0,357 là hiện vật lấy mẫu. Seed phish được lấy toàn bộ, seed không nhãn chỉ được lấy 0,73% của cohort, nên cạnh phish–phish còn đủ trong khi các cạnh khác mất gần hết. Sau khi chia lại cho xác suất được giữ, EthHG gần 1, hơi nghiêng về đồng nhãn so với MulDiGraph và B4E.

## 3. Theo metapath

lift₊ = tỉ lệ láng giềng phish của một phisher, chia cho tỉ lệ phish trung bình; ngoặc vuông là CI 95%. "Bỏ hub" là bỏ cạnh chạm node có bậc trên 10.000. Cột cuối tính lại cột "chỉ seed" sau khi bỏ 5 node trung gian có nhiều cặp phish nhất, để xem tín hiệu có phụ thuộc vài địa chỉ không (`qc/18_g0_concentration.json`).

| Quan hệ giữa hai tài khoản | Số phish | lift₊, chỉ seed | lift₊, node khác là âm | lift₊, node khác là âm, bỏ hub | lift₊ chỉ seed, bỏ 5 node trung gian lớn nhất (số phish còn lại) |
|---|---|---|---|---|---|
| Cùng nhận ETH từ một EOA | 867 | 17,7 [16,6; 19,2] | 52,1 [47,5; 57,0] | 53,6 [49,8; 58,7] | 21,0 (793) |
| Cùng gửi ETH tới một EOA | 895 | 15,7 [14,8; 16,8] | — | 90,8 [84,1; 99,9] | 15,9 (881) |
| Cùng gọi một contract khác | 446 | 9,9 [9,0; 10,9] | 33,1 [25,4; 41,1] | 69,4 [49,8; 92,0] | 10,4 (243) |
| Cùng nhận ETH nội bộ từ một contract khác | 627 | 5,1 [4,8; 5,7] | 55,5 [44,0; 69,0] | 179,8 [151,6; 213,1] | 15,5 (330) |
| Cùng thao tác một NFT | 354 | 10,2 [9,3; 11,2] | 21,0 [16,9; 25,5] | 22,5 [18,4; 26,5] | 10,5 (347) |
| Cùng approve một NFT | 579 | 3,8 [3,5; 4,1] | 3,7 [3,3; 4,1] | 4,3 [3,9; 5,0] | 3,8 (574) |
| Cùng approve một ERC-20 | 783 | 3,3 [3,1; 3,6] | 3,2 [2,9; 3,6] | 7,7 [6,9; 8,6] | 4,6 (609) |
| Cùng transfer một ERC-20 | 880 | 4,7 [4,3; 5,1] | 5,1 [4,3; 5,9] | 16,6 [14,7; 19,4] | 8,1 (523) |
| Cùng rút ETH từ một sàn | 193 | 7,9 [6,3; 10,0] | 4,2 [3,2; 5,4] | 1,1 [0,0; 3,5] | 2,6 (75) |
| Cùng gọi một bridge | 51 | 10,2 [7,3; 14,4] | 4,0 [2,5; 6,7] | 6,0 [2,8; 14,8] | 27,3 (21) |
| Cùng swap trên một DEX | 612 | 1,4 [1,3; 1,5] | 1,2 [1,1; 1,3] | 1,7 [1,2; 2,8] | 2,8 (92) |
| Cùng rút từ một mixer | 24 | 1,3 [1,0; 1,8] | 1,9 [1,3; 2,9] | 1,9 [1,3; 2,8] | — (0) |

"—" là metapath không nằm trong nhóm được chọn để tính ở bản đó.

**Đọc bảng:**

- **Tín hiệu bền:** cùng nhận hoặc cùng gửi ETH qua một EOA, cùng thao tác hoặc approve một NFT. Bỏ 5 node trung gian lớn nhất, lift không giảm và hầu hết phish vẫn còn trong phép đo.
- **Contract khác:** lift cũng không giảm, nhưng khoảng một nửa số phish chỉ nối với nhau qua 5 contract lớn nhất. Đó là các contract có hàng nghìn tới hàng chục nghìn tài khoản dùng, gồm `0x0000…5127` và `0x0000…e581`. Cần soát tên cụm trước khi diễn giải.
- **Sàn:** lift giảm từ 7,9 xuống 2,6, và ở cận còn lại về khoảng 1 khi bỏ hub. Tín hiệu nằm chủ yếu ở vài ví sàn lớn.
- **DEX:** lift chỉ 1,2–1,7, gần như không phân biệt.
- **Bridge và mixer:** ít phish (51 và 24), nên chưa kết luận được.
- **Một địa chỉ cần soát loại:** `0x4e5b…972f` đang là EOA thường nhưng gửi ETH tới 8.438 tài khoản (94 phish, 436 seed không nhãn). Nhiều khả năng là ví của một dịch vụ.

## 4. Ý nghĩa cho mô hình

- Các quan hệ cần trọng số riêng: lift trải từ khoảng 1 (DEX) tới trên 50 (EOA, contract khác) ở cùng một cận.
- Nên có ablation bỏ ví sàn và contract lớn nhất, vì phần tín hiệu ở đó phụ thuộc vài địa chỉ.
- Cần báo riêng kết quả trên 95 phish của test không dùng chung hạ tầng với train.
- Kết quả theo `call_*` là tạm thời: 75 trong 307 methodId còn chờ soát.

## 5. Các bản mô tả và kiểm tra độ nhạy

Chạy xong 15/12. Các bản này chứa nhãn của val và test, nên chỉ dùng để mô tả, **không** dùng để chọn kiến trúc. Số đo trên đồ thị bỏ kiểu; ngoặc vuông là CI 95%.

| Bản | Nội dung | H_adj seed–seed (thô) | lift₊ chỉ seed | H_adj, node khác là âm | lift₊, node khác là âm |
|---|---|---|---|---|---|
| `EthHG_train` | Cạnh ≤ t\* train, seed train | 0,357 | 2,34 [2,16; 2,50] | 0,987 | 34,3 [28,9; 39,5] |
| `EthHG_full` | Cả cửa sổ 2023, mọi seed | 0,301 | 2,93 [2,78; 3,09] | 0,987 [0,985; 0,988] | 58,5 [52,8; 66,3] |
| `EthHG_allphish` | Như full, thêm 187 phish ngoài seed | 0,364 | 2,74 [2,64; 2,84] | — | — |
| `EthHG_junk` | Như full, thêm cạnh rác | 0,300 | 2,97 [2,84; 3,14] | — | — |

- **Cả cửa sổ cho cùng kết luận với train:** các meta-relation khác nhau rõ, và có quan hệ gom phisher ở cả hai cận (`graph/v1/g0/stats_full/g0_summary.md`).
- **Cạnh rác gần như không đổi số đo.** Lọc rác không tạo ra hay xoá tín hiệu dị nhãn.
- **Thêm phish ngoài seed không làm lift tăng** (2,74 so với 2,93). Dự đoán ban đầu là sẽ tăng giả, vì các node này vào đồ thị nhờ kề seed; dữ liệu không ủng hộ dự đoán đó. Bản chính vẫn chỉ dùng nhãn seed để định nghĩa nhất quán.
- **`EthHG_homo`** (bỏ kiểu): H² trên đồ thị 2 bước là 0,910, chỉ ở cận seed–seed nên chưa so được với MulDiGraph (0,999) và B4E (1,002), vốn đo theo cách coi node khác là âm. Ở cách đo so được (cột thứ năm), EthHG là 0,987, so với MulDiGraph 0,998 và B4E 1,012.
- **Chưa làm:** đo riêng theo `source_group` (SOP Mục 10, mục 7). MulDiGraph/B4E chỉ có 34 seed phish, nên khó cho kết quả ổn định.
