# Ghi chú thực thi cho RUNBOOK_paper.md (Bài 1)

Dec 22, 2026 · cập nhật sau phản hồi của USER cùng ngày

**Tài liệu gốc là `RUNBOOK_paper.md`** (USER dán lại ngày 22/12, đã lưu trong thư mục này). File này không thay thế runbook đó, chỉ ghi: những gì đã chạy, tên file thực tế, các quyết định của USER ngày 22/12, và những chỗ còn chờ. Nếu hai file mâu thuẫn, theo `RUNBOOK_paper.md` cho tới khi USER quyết khác.

## 1. Môi trường

Chạy mọi lệnh từ `Dataset/EthHG/`.

| Môi trường | Dùng cho | Ghi chú |
| --- | --- | --- |
| `.venv_exp/` | Script 21 trở đi | venv tạo từ miniconda base (`--system-site-packages`): torch 2.9.1+cu128 (CUDA chạy được), PyG 2.8; cài thêm duckdb 2.0.1, pyarrow 27.0, lightgbm 4.7. Không sửa miniconda base |
| `.venv/` | Script BigQuery (01–20) | Như `RUNBOOK_v0.5.md` |
| `../venv/` | `../compute_stats.py` (cổng G0) | |

Phần cứng (P0.2, đo 22/12): RTX 3060 12 GB, RAM 62 GB, 20 nhân, đĩa còn khoảng 127 GB.

## 2. Tên file thực tế so với RUNBOOK_paper

Số thứ tự đã đổi ngày 22/12 để không trùng với tên runbook đặt trước.

| RUNBOOK_paper | File thực tế | Trạng thái |
| --- | --- | --- |
| P0.5 `qc/22_prereg.json` | `qc/22_prereg.json` | **NHÁP**, còn mục chờ USER (Mục 4). Commit bản chốt trước khi chấm G1 |
| P1 `scripts/22_disjoint.py` | Chưa viết; đầu vào L1 là `scripts/22a_daas_relations.py` | Chờ prereg chốt |
| P2a `scripts/23_early.py` | Chưa viết | |
| P2b `scripts/24_baselines.py` | Mốc tối thiểu đã có: `scripts/24a_baselines_min.py` → `qc/24a_baselines_min.{json,md}` | Chỉ bậc và chỉ tuổi xong; các mô hình khác chờ lưới tham số |
| P3 `qc/25_oot24.*` | Thử API thay BigQuery: `scripts/25a_routescan_probe.py` → `qc/25a_routescan_probe.json` | Chạy ngày 22/12: 100/100 địa chỉ lấy đủ, 0 lần thử lại, 8,1 giây mỗi địa chỉ (ước 13,8 giờ cho 6.143). 11 địa chỉ có trong EthHG đều khớp `first_seen_global` tới phút. Script chưa gọi `token1155tx` (ERC-1155), nên nếu dùng để đếm thì cần thêm |
| — | `scripts/eval_lib.py` | Thư viện số đo, công thức như hàm `measure` của 21, đã kiểm khớp |

Dữ liệu có địa chỉ DaaS chỉ nằm trong `graph/` (đã bị `.gitignore` loại): `graph/v1/xsource/daas_relations.parquet`, `daas_relations_detail.json`, `routescan_probe.parquet`. File trong `qc/` chỉ có số đếm hoặc tiền tố 8 ký tự (RUNBOOK_paper Mục 2: không đưa danh sách DaaS lên repo công khai).

## 3. Quyết định của USER ngày 22/12

| # | Quyết định | Đã ghi vào |
| --- | --- | --- |
| 1 | Thêm bước prereg: L1, L2, quy tắc mốc t\*, băng, cấu hình đóng băng, ngưỡng G1 vào `qc/22_prereg.json`, commit **trước** khi chấm G1 | `qc/22_prereg.json` |
| 3 | Bản chính dùng **theo mốc t\***: phía phish train chỉ dùng liên kết có từ trước t\*(train), phía ví đang chấm chỉ dùng liên kết có từ trước t\* của khoảng chấm. Báo kèm: cả năm, cả năm chỉ operator, theo mốc t\*. Nhóm còn lại gọi là **"chưa chung hạ tầng tại thời điểm train"**. Quyết định được đưa ra **sau khi** đã xem số ví còn lại | prereg `muc_tach_ha_tang` |
| 4 | Phish đứng một mình là một băng riêng; với nhóm DaaS, bootstrap thêm theo operator DaaS | prereg `bang` |
| 5 | G1 giữ cấu hình của `21_cross_source.py` để so được với 16/12; val vẫn dùng để chọn cấu hình ở P2b | prereg `mo_hinh_G1` |
| 6 | Nhóm 107 ví: định nghĩa mới là kề cả hai địa chỉ, cạnh sạch, t_e ≤ t\* | prereg `nhom_107_vi` |
| 7 | Khi chấm, giữ phish chưa có cạnh với điểm thấp nhất | prereg `vi_bac_0_sau_che` |
| 8 | Thử API Routescan trên 100 địa chỉ DaaS; chưa chạy BigQuery | `scripts/25a_routescan_probe.py` |

## 4. Kết quả ngày 22/12 và các mục còn chờ

Các số dưới đây là đo thăm dò, chưa phải kết quả chính thức. Kết quả chính thức sẽ do `22_disjoint.py` sinh ra sau khi prereg chốt.

### 4.1 L1: hai cách định nghĩa cho kết quả khác nhau

RUNBOOK_paper 5.1 viết: *"bỏ ví có chung với phish train một node nằm trong danh sách contract hoặc operator của DaaS"*, tức là **kề cùng một node DaaS**. Cách Claude đề xuất trước đó là **cùng tham gia giao dịch chia tiền** (bảng `22a`). Số ví còn lại ở khoảng test (phish train = 1.769 seed ScamSniffer khoảng train của 21):

| Định nghĩa L1 | ScamSniffer (528) | DaaS (375) | U1 (54.887) | U2 (60.000) |
| --- | ---: | ---: | ---: | ---: |
| Giao dịch chia tiền, cả năm | | 15 | | |
| Giao dịch chia tiền, cả năm, chỉ operator | | 157 | | |
| Giao dịch chia tiền, theo mốc t\* | 520 | 331 | 54.887 | 60.000 |
| Kề cùng node DaaS, cả năm | 482 | 13 | 54.790 | 59.422 |
| Kề cùng node DaaS, cả năm, chỉ operator | 514 | 273 | 54.858 | 59.807 |
| Kề cùng node DaaS, theo mốc t\* | 513 | 293 | 54.874 | 59.894 |
| Kề cùng node DaaS, theo mốc t\*, chỉ operator | 524 | 315 | 54.876 | 59.912 |

Ba dòng đầu dùng phish train theo tập chia chính thức (1.795), các dòng sau dùng tập của 21 (1.769); `22_disjoint.py` sẽ tính lại tất cả trên cùng một tập.

- Ở nhóm DaaS, 44 ví bị loại theo cách giao dịch **nằm trọn** trong 82 ví bị loại theo cách kề node.
- **Cách giao dịch không áp được cho nhóm nền**: chỉ ví có trong danh sách DaaS mới có quan hệ giao dịch chia tiền, nên U1 và U2 không bao giờ bị loại. Điều này trái nguyên tắc "cùng một bộ lọc cho phish và nền" của RUNBOOK_paper 5.1. Cách kề node loại cả 13 ví U1 và 106 ví U2.
- **Đề xuất (CHỜ USER):** L1 = hợp hai cách. Trên dữ liệu hiện tại kết quả bằng cách kề node: còn 293/375 ví DaaS. Các con số báo kèm mà USER chọn ở mục 3 (15, 157, 331) tính theo cách giao dịch; nếu đổi định nghĩa thì đổi thành 13, 273, 293.
- Đồ thị có 221 node DaaS (contract hoặc operator, trong đó 21 operator). 17 node chung với phish train trước t\*(train); 64 node nếu tính cả năm.

### 4.2 L2: loại node

| Nguồn | Loại node trung gian được tính |
| --- | --- |
| RUNBOOK_paper 5.1 | `eoa`, `contract_other` |
| `sql/09q_pos_shared_nb.sql` (nhóm hạ tầng, G0) | `eoa`, `contract_other`, `smart_wallet` (loại `erc20`, `nft`, `spam_token`, `exchange`, `dex`, `bridge`, `mixer`, `service`, `infra`) |

Đồ thị có 12 loại node. **Cả hai nguồn đều không tính NFT.** Hai nguồn chỉ khác ở `smart_wallet` (43 node). Không ví nào bị loại thêm vì `smart_wallet`, nên hai cách cho cùng kết quả.

Số ví còn lại ở khoảng test khi thêm từng loại vào phần cấu trúc của L2 (theo mốc t\*, ≤ 5.000 láng giềng tính tại t\*(test), cộng ví kề trực tiếp phish train; chưa cộng L1):

| Loại node được tính | ScamSniffer | DaaS | U1 | U2 |
| --- | ---: | ---: | ---: | ---: |
| Chỉ ví kề trực tiếp | 379 | 305 | 54.857 | 59.451 |
| `eoa`, `contract_other` (runbook) | 216 | 105 | 53.658 | 55.089 |
| + `nft` | 193 | 95 | 53.523 | 54.566 |
| + `erc20` | 160 | 67 | 52.276 | 51.604 |
| + `dex` | 203 | 83 | 53.191 | 53.170 |
| + `bridge` | 216 | 102 | 53.619 | 55.017 |
| + `mixer` | 214 | 105 | 53.642 | 55.069 |
| + `exchange`, `infra`, `spam_token`, `service` (từng loại) | 216 | 105 | gần như không đổi | gần như không đổi |
| Mọi loại | 152 | 58 | 51.779 | 50.403 |

L2 cộng dồn (L1 cả hai cách, theo mốc t\*, cộng phần cấu trúc `eoa` + `contract_other`): ScamSniffer còn 216, **DaaS còn 102**, U1 53.652, U2 55.040. Thêm `nft`: DaaS còn 95.

- **NFT:** báo cáo G0 cho thấy "cùng thao tác một NFT" có lift₊ 10,2 và ổn định khi bỏ 5 node lớn nhất, nên NFT dùng chung là tín hiệu thật. Nhưng một bộ sưu tập NFT có ≤ 5.000 người dùng có thể là bộ sưu tập bình thường. Thêm NFT chỉ loại thêm 7 ví DaaS và 23 ví ScamSniffer.
- **Đề xuất (CHỜ USER):** giữ đúng runbook (`eoa`, `contract_other`) cho bản chính; báo bản có thêm `nft` làm phân tích độ nhạy.

### 4.3 Nhóm 107 ví

- **Không tái tạo được 107.** SQL ở RUNBOOK_paper 5.2 (phish ScamSniffer, khoảng test, `deg_mask > 0`, có trong 09q với `nb LIKE '0xb613db4e%'`) cho **87**. Trong 09q còn 98 phish khoảng train nối với `0xb613db4e…`. Không biến thể nào (thêm late, bỏ `deg_mask > 0`) ra 107.
- **Định nghĩa mới** (kề cả hai địa chỉ, cạnh sạch): 130 ví = 87 phish test + 32 phish train + 11 ví khác. Mọi cạnh của nhóm xảy ra ngày 16–17/08/2023, nên với t\*(test) vẫn đủ 130 ví. Nếu dùng t\* của tập chứa ví thì 32 phish train **không** thuộc nhóm, vì t\*(train) là 30/05/2023 (CHỜ USER chọn mốc).
- **11 ví khác:** đều là EOA ngoài seed, không nhãn, xuất hiện lần đầu 16–17/08/2023, có 2–3 cạnh trong cả cửa sổ:

```
0x51facea3c708b7686a9114a6f55a70a65ad70e14   0x6a7d63f13daf12109c6a7ba27404682203af9e80
0xedd022687cca0c7829fea43cfce763f8e2642249   0x197b20d989cfbf5911e0dff31f10ba7a6ef1d3a2
0xc79750725ce44a0d854266a7d0d19ddc6bf28a2d   0xaa8b7dd2f91c38f1d72ccf39bbfb302945e0ff3a
0xf9d5ec72fc31022f23698c1dd3497d29d9531e96   0x898dfe414a9182372f0f7b936e186f5ed792b183
0x12b2dde192fe5d70663592505611f1501f43a544   0xa34d430682fd2a8e080f902fc74e8ee154d90176
0x1a4f644994c015cdcd5fbcdaefa71814066f891c
```

- **Mẫu giao dịch (một phần câu 1 ở RUNBOOK_paper 5.2):** `0x7dbffd0a…` gửi **đúng 0,05 ETH** tới cả 130 ví trong hai ngày 16–17/08/2023. Sau đó 130 ví này chuyển 169 lần, mỗi lần từ 0,041 đến 0,093 ETH (trung vị 0,045), tới `0xb613db4e…`, tất cả trong ngày 17/08/2023. `0x7dbffd0a…` chính là một phish train.
- **Với điểm 16/12 (một phần câu 2):** GraphSAGE bắt được **0/87** ví này ở FPR 1% (điểm trung vị 0,0009, bậc sau che trung vị 2). Bỏ nhóm này thì recall trên 411 ví ScamSniffer còn lại là 0,827, so với 0,683 khi tính cả 498 ví. Như vậy nhóm này **kéo recall xuống**, không phải đẩy lên. Câu 3 và 4 của 5.2 làm trong `22_disjoint.py`.

### 4.4 Ví bậc 0 sau khi che (mục 7)

Lần chạy 16/12 bỏ ví bậc 0 ở cả phish lẫn nền. Ở khoảng test: ScamSniffer 30, DaaS 4, U1 6.915, U2 937 ví. USER đã quyết **giữ phish bậc 0 với điểm thấp nhất**. Còn chờ cách xử lý nền bậc 0:

- **A (đề xuất):** loại như 21. Phish bậc 0 luôn bị tính là bỏ sót, nên đây là trường hợp xấu nhất cho mô hình.
- **B:** giữ với điểm thấp nhất bằng nhau. Phish bậc 0 sẽ được tính một nửa khi hòa trong AUROC.

### 4.5 Bootstrap theo operator DaaS (mục 4)

375 ví DaaS khoảng test: 223 ví có quan hệ với operator, 152 ví không có. Hai cách gán (CHỜ USER):

- **Operator chính (đề xuất):** mỗi ví gán cho operator có nhiều giao dịch chia tiền chung nhất. Có 11 operator, nhóm lớn nhất 116 ví; 152 ví không có operator, mỗi ví là một nhóm.
- **Cụm operator:** nối các operator có chung affiliate, gần với cách gom nhóm DaaS ở paper §7. 19 operator gom còn 4 cụm, một cụm chứa 219/375 ví, nên bootstrap ở mức này gần như chỉ có một nhóm lớn. Báo kèm.

### 4.6 Các mục chờ khác

Giữ như `TONG_HOP_Nhom3_2026-12-22.md` Mục 4, cùng một số đối chiếu với runbook cũ:

- **Câu 8 và 9 (G2):** RUNBOOK_paper 6.1 đã quy định:
  - Chỉ dùng ví có first_seen từ 01/01/2023.
  - t0 là cạnh sạch đầu tiên, lấy từ `ends.duckdb`.
  - Ví chỉ được tính ở mốc h khi t0 + h ≤ t\* của tập chứa nó.
  - GNN cắt ở cả hai bước lấy láng giềng.
  - Ảnh chụp đặc trưng cuối mỗi tháng, lấy ảnh tháng liền trước t0.
  
  Khi làm P2a sẽ theo đúng các điểm này. Riêng câu "train trên cạnh đã cắt hay đầy đủ" runbook không nói: đề xuất của Claude vẫn là train theo đúng mốc.
- **Câu 10 (lưới tham số):** khi chạy P2b, cấu hình đóng băng ghi vào `qc/24_frozen.json`, commit trước khi chấm test (RUNBOOK_paper 6.3).
- **Câu 17:** RUNBOOK_paper 6.3 ghi "train trên toàn bộ tập train, mọi nguồn nhãn; bỏ 12 seed không nhãn có trong DaaS". Đề xuất bỏ 14.706 seed chưa có cạnh trước t\*(train) khỏi tập huấn luyện vẫn chờ USER.
- **Câu 11, 12, 14, 15:** như file tổng hợp.

## 5. Lưu ý khi chạy tiếp

- Không chạy lại `11_manifest.py`: script này ghi đè `maps_after_stage_c` bằng hash sau khi soát.
- `edges_*` trong `EthHG_v1_backup_2026-12-21` là hard link tới `graph/v1/main/edges_*`: không sửa file cạnh tại chỗ.
- Test 2023 đã bị đọc nhãn ở lần chạy 16/12 (ĐX v2 §6.5).
- Bảng quan hệ DaaS suy từ nhãn, chỉ dùng để lọc khi đánh giá và nhóm khi bootstrap, không dùng làm đặc trưng.
