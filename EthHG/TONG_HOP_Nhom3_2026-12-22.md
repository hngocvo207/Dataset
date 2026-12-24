# Tổng hợp Nhóm 3 (Bài 1): việc đã làm, paper DaaS, lựa chọn và đề xuất

Dec 22, 2026 · Claude Code trên server `bailab-worker-64`

> **Cập nhật cuối ngày 22/12:** USER đã dán lại `RUNBOOK_paper.md` và trả lời một phần các câu hỏi. Script đã đổi tên cho khớp số thứ tự của runbook (`eval_lib.py`, `22a_daas_relations.py`, `24a_baselines_min.py`). Quyết định mới, đối chiếu L1 và L2 với runbook cũ, nhóm 107 ví và các mục còn chờ: xem `RUNBOOK_bai1.md` Mục 3–4 và `qc/22_prereg.json`. Phần dưới đây giữ nguyên như lúc viết, trừ tên file.

Tài liệu này gom bốn phần: (1) việc đã làm ngày 22/12, (2) nội dung paper DaaS, (3) giải thích các lựa chọn đã thực hiện, (4) đề xuất cho 17 câu hỏi còn chờ bạn hoặc mentor quyết định.

Quy ước: mọi con số ở đây hoặc lấy từ file trong repo, hoặc đo trực tiếp trên dữ liệu ngày 22/12 (có ghi file hoặc truy vấn). Chỗ nào là **đề xuất** thì ghi rõ là đề xuất, chưa phải quyết định. Viết tắt: ĐX v2 = `De_xuat_EthHG_v2.md`; KH = `Kế hoạch nhiệm vụ EthHG – Bài 1.md`; TT = `Tom_tat_chuyen_chat_EthHG.md`.

## Tóm tắt

- **Đã xong, không cần quyết định:** môi trường chạy thí nghiệm; thư viện số đo (khớp đúng số cũ); việc 3.2 (baseline chỉ-tuổi, chỉ-bậc trên tập chia chính thức); bảng quan hệ DaaS; lời giải cho việc 1.4; runbook mới `RUNBOOK_bai1.md`; nhật ký PROCESS_LOG #60.
- **Phát hiện quan trọng nhất:** ở mức L1, cách chọn mốc thời gian quyết định G1 có kết luận được hay không. Xét liên kết trên cả năm thì chỉ còn **15/375** ví DaaS ở khoảng test; chỉ xét liên kết mô hình có thể đã thấy thì còn **331/375**.
- **`RUNBOOK_paper.md`** lúc viết chưa tìm thấy; USER đã dán lại cuối ngày 22/12 (xem ghi chú cập nhật ở đầu).
- **Chưa làm:** tách L0–L2, chấm G1, G2, baseline và ablation đầy đủ, G3. Các việc này cần câu trả lời ở Mục 4.
- **Chưa commit, chưa chạy BigQuery, chưa sửa ĐX v2.**

## 1. Việc đã làm ngày 22/12

| # | Việc | File | Kết quả chính |
| --- | --- | --- | --- |
| 1 | Kiểm tra server có đủ file cho Nhóm 3 không | — | Dữ liệu đủ cho G1, G2, baseline; thiếu runbook, script Nhóm 3, môi trường; G3 cần BigQuery |
| 2 | Tìm `RUNBOOK_paper.md` | — | Không có trên server, Drive, artifact |
| 3 | Môi trường thí nghiệm | `.venv_exp/` | torch 2.9.1 (CUDA chạy được), PyG 2.8, duckdb 2.0.1, pyarrow 27.0, lightgbm 4.7 |
| 4 | Thư viện số đo | `scripts/eval_lib.py` | Tự kiểm đạt; tính lại số 16/12 khớp đúng |
| 5 | Việc 3.2 | `scripts/24a_baselines_min.py` → `qc/24a_baselines_min.{json,md}` | Xem 1.2 |
| 6 | Bảng quan hệ DaaS | `scripts/22a_daas_relations.py` → `graph/v1/xsource/daas_relations.parquet`, `qc/22a_daas_relations.json` | Xem 1.3 |
| 7 | Việc 1.4 | Ghi trong `RUNBOOK_bai1.md` Mục 4.3 | Xem 1.4 |
| 8 | Runbook mới | `RUNBOOK_bai1.md` | Thứ tự chạy, trạng thái, 17 câu hỏi |
| 9 | Nhật ký | `PROCESS_LOG_EthHG.md` #60 | |
| 10 | Bỏ `.venv_exp/` khỏi git | `../.gitignore` | |

### 1.1 Thư viện số đo (`scripts/eval_lib.py`)

Gồm các metric ở ĐX v2 §6.4: AUROC kèm khoảng tin cậy 95%, AUROC khớp bậc, AUPRC ở tỉ lệ 1:100, recall ở FPR 1% và 0,1%, precision@100, precision quy về tỉ lệ thật 1:13.800, và hàm bootstrap theo nhóm (dùng cho băng).

**Kiểm hồi quy:** tính lại từ `graph/v1/xsource/scores.parquet` của lần chạy 16/12:

| | AUROC | AUPRC 1:100 | Recall FPR 1% | AUROC khớp bậc |
| --- | ---: | ---: | ---: | ---: |
| Chỉ bậc, số đã công bố | 0,756 | 0,094 | 0,237 | 0,578 |
| Chỉ bậc, tính lại | 0,756 | 0,094 | 0,237 | 0,578 |
| LightGBM, số đã công bố | 0,809 | 0,357 | 0,430 | 0,770 |
| LightGBM, tính lại | 0,809 | 0,357 | 0,430 | 0,770 |

### 1.2 Việc 3.2: baseline tối thiểu trên tập chia chính thức

Nguồn: `qc/24a_baselines_min.md`. Phish ScamSniffer, nền là seed không nhãn của cùng tập.

| Tập | Baseline | Số phish | AUROC [95%] | AUPRC 1:100 | Recall FPR 1% |
| --- | --- | ---: | --- | ---: | ---: |
| val | Chỉ bậc | 169 | 0,790 [0,748; 0,833] | 0,112 | 0,219 |
| val | Chỉ tuổi | 169 | 0,489 [0,443; 0,535] | 0,010 | 0,006 |
| test | Chỉ bậc | 359 | 0,718 [0,688; 0,749] | 0,073 | 0,189 |
| test | Chỉ tuổi | 359 | 0,551 [0,523; 0,580] | 0,011 | 0,000 |

- Khác bản thử 16/12 (0,756 và 0,471) vì bản thử chia theo first_seen và có áp quy tắc che. Bản này dùng đúng train/val/test của `12_split.py`.
- Hướng điểm chọn trên train: chỉ-bậc giữ nguyên; chỉ-tuổi đảo (ví càng trẻ càng nghi).
- **Test_late:** chỉ-tuổi lật chiều (AUROC 0,774 theo dấu gốc): phish được gắn nhãn muộn là ví già hơn nền. Thêm một dấu hiệu nhãn tháng 9–12 chưa chín.
- **Train có 42 phish và 14.664 ví không nhãn chưa có cạnh sạch nào trước t\*(train)** (val thiếu 1 ví, test thiếu 5 ví). Baseline giữ các ví này với bậc 0. Mô hình có huấn luyện cần một quy tắc riêng (câu 17).
- Có thêm bảng cho mọi phish, gồm cả 34 phish MulDiGraph/B4E, và cho test_late trong file `.md`.

### 1.3 Bảng quan hệ DaaS

Nguồn: `qc/22a_daas_relations.json`.

| Mục | Số |
| --- | ---: |
| Giao dịch chia tiền trong danh sách DaaS | 87.077 |
| … có cạnh trong đồ thị EthHG | 26.576 (30,5%) |
| … có cả operator lẫn affiliate trong đồ thị | 8.164 |
| Affiliate dựng được quan hệ với operator | 719 (với 19 operator) |
| Affiliate dựng được quan hệ với contract | 986 (với 131 contract) |
| Affiliate chỉ gắn với một operator | 473/719 = 65,8% (paper §6.3: 60,4%) |
| Địa chỉ mang hai vai trò (affiliate và contract) | 2 |

Operator có nhiều affiliate nhất là `0x29488e…` (226 affiliate), đúng operator của Inferno Drainer mà paper nêu ở §7.

Đo thêm (truy vấn ngày 22/12, chưa phải kết quả chính thức):

- 85 phish train là affiliate DaaS, 3 phish train là operator DaaS.
- Ở khoảng test có 375 affiliate DaaS ngoài seed (EOA), 2 operator.
- Số affiliate khoảng test **còn lại** sau L1, theo từng cách định nghĩa:

| Định nghĩa L1 | Còn lại / 375 |
| --- | ---: |
| Cả năm, contract hoặc operator | 15 |
| Cả năm, chỉ contract | 44 |
| Cả năm, chỉ operator | 157 |
| Theo mốc t\*, contract hoặc operator | 331 |

"Theo mốc t\*" nghĩa là phía phish train chỉ tính liên kết có từ trước t\*(train), phía ví đang chấm chỉ tính liên kết có từ trước t\* của khoảng chấm.

### 1.4 Việc 1.4: ba chỗ lệch số trong ĐX v2

| Chỗ lệch | Giải thích từ dữ liệu |
| --- | --- |
| 2.531 so với 2.524 phish | 7 phish nằm trong 909 seed cô lập (`split = 'excluded'`), đã ghi ở PROCESS_LOG #57 |
| 253.100 so với 252.198 ví không nhãn | 902 ví không nhãn trong cùng 909 seed đó |
| "1.765/1.948" | 1.948 là số phish có ít nhất một láng giềng chung với phish khác (cạnh sạch cả năm; bỏ hub, token, sàn, DEX, bridge, mixer, service, infra), từ `sql/09q_pos_shared_nb.sql` và `scripts/10_infra_groups.py`. Có 70 nhóm, nhóm lớn nhất 1.765 phish |

Đề xuất sửa câu ở ĐX v2 §6.1 (chưa sửa, vì ĐX là tài liệu của bạn): *"1.765 trong 1.948 phish có láng giềng chung với phish khác (trên tổng 2.531) nằm trong cùng một thành phần."*

## 2. Paper DaaS

He et al., *Unmasking the Shadow Economy: A Deep Dive into Drainer-as-a-Service Phishing on Ethereum*, ACM IMC 2025, tr. 430–444, DOI 10.1145/3730567.3764476. Repo: `blocksecteam/DaaS_dataset`.

### 2.1 DaaS là gì

- **Wallet drainer** là bộ công cụ tự động: dụ người dùng kết nối ví, quét token và tạo giao dịch lừa để rút sạch ví (§1, §2.2).
- **Drainer-as-a-Service** có hai vai (§2.3, §4.1):
  - **Operator** viết bộ công cụ và các contract chia tiền.
  - **Affiliate** dựng trang lừa, kéo nạn nhân, và cung cấp một địa chỉ Ethereum để nhận tiền.
- Có ba kiểu thu tiền: mua một lần; phí thuê bao kèm chia phần trăm; chỉ chia phần trăm sau khi lừa được. **Paper chỉ xét hai kiểu sau**, vì chỉ hai kiểu này để lại dấu vết chia tiền trên chuỗi (§2.3).
- **Quy trình bốn bước** (§4.1, Hình 2): operator quảng bá; affiliate chứng minh lượng người tiếp cận được và đưa địa chỉ ví; operator làm bộ công cụ riêng cho affiliate; affiliate dựng trang và phát tán.

### 2.2 Giao dịch chia tiền (§4.2, §4.3)

- **ETH:** nạn nhân chuyển ETH vào hàm payable của contract (tên kiểu "claim", "mint"), rồi contract chia cho operator và affiliate.
- **ERC-20:** nạn nhân cấp quyền cho contract, rồi contract gọi `transferFrom` để chuyển **thẳng từ ví nạn nhân** tới operator và affiliate.
- **NFT:** NFT bị bán trên chợ (Blur, OpenSea) lấy ETH, rồi ETH được chia.
- Một giao dịch chia tiền có **hai lần chuyển theo tỉ lệ cố định**: operator nhận phần nhỏ, affiliate phần lớn. Tỉ lệ của operator gồm 10%, 12,5%, 15%, 17,5%, 20%, 25%, 30%, 33%, 40%; phổ biến nhất là 20% (46,0%), 15% (19,3%), 17,5% (9,2%), đo trên 5.099 giao dịch của 30 contract.

### 2.3 Cách dựng bộ dữ liệu (§5.1)

1. Thu contract lừa đảo từ Chainabuse, nhãn Etherscan và bộ dữ liệu công khai, trong đó có **ScamSniffer scam-database** và TxPhishScope (tài liệu tham khảo [63], [65]).
2. Một contract là contract chia tiền nếu có giao dịch gồm hai lần chuyển, cùng xuất phát từ một tài khoản, theo đúng tỉ lệ ở trên.
3. Tách operator và affiliate theo số tiền: operator nhận ít hơn.
4. **Mở rộng dần (snowball):** từ giao dịch của các operator và affiliate đã biết, tìm thêm contract chia tiền mới, rồi tìm thêm operator và affiliate mới, lặp tới khi không còn gì mới.

### 2.4 Quy mô và độ tin cậy (§5.2, §6)

| | Bộ khởi đầu | Sau khi mở rộng |
| --- | ---: | ---: |
| Contract chia tiền | 391 | 1.910 |
| Operator | 48 | 56 |
| Affiliate | 3.970 | 6.087 |
| Giao dịch chia tiền | 49.837 | 87.077 |

- Thời gian: 01/03/2023 – 01/04/2025. 76.582 nạn nhân; operator thu 23,1 triệu USD, affiliate 111,9 triệu USD.
- **Kiểm tra độ đúng:** ba chuyên gia, mỗi tài khoản do hai người soát, xem 10 giao dịch chia tiền gần nhất. Tổng cộng 39.037 giao dịch (44,8%), khoảng 584 giờ công. **Không có dương tính giả**, hai người luôn kết luận giống nhau.
- **Tập trung:** 14 operator chiếm 75,7% lợi nhuận của operator; 7,4% affiliate chiếm 75,6% lợi nhuận của affiliate.
- **Affiliate:** 60,4% chỉ gắn với một operator, 90,2% gắn với tối đa ba operator. "Gắn với" nghĩa là cùng nhận tiền trong một giao dịch chia tiền (§6.3).
- **Vòng đời operator:** từ vài ngày (`0x0000b6…`: 2 ngày) tới hàng trăm ngày (`0x63605e…`: 383 ngày).
- **Chỉ 10,8% tài khoản DaaS đã được Etherscan gắn nhãn** (§8.1).

### 2.5 Nhóm DaaS (§7, Bảng 2)

- Cách gom: hai operator chung nhóm nếu giao dịch với nhau hoặc cùng giao dịch với một tài khoản phishing có nhãn Etherscan. Sau đó contract và affiliate được xếp theo operator của chúng.
- Kết quả có 9 nhóm. **Angel, Inferno và Pink chiếm 93,9% lợi nhuận.**

| Nhóm | Contract | Operator | Affiliate | Hoạt động |
| --- | ---: | ---: | ---: | --- |
| Angel | 1.239 | 29 | 3.338 | 04/2023 – vẫn hoạt động |
| Inferno | 435 | 7 | 1.958 | 05/2023 – 11/2024 |
| Pink | 6 | 2 | 279 | 04/2023 – 05/2024 |
| Ace | 94 | 10 | 335 | 10/2023 – vẫn hoạt động |
| Pussy | 2 | 2 | 30 | 03/2023 – 10/2023 |
| Venom | 1 | 1 | 77 | 04/2023 – 08/2023 |
| Medusa | 130 | 1 | 56 | 05/2024 – vẫn hoạt động |
| 0x0000b6 | 2 | 3 | 8 | 07/2023 – 08/2023 |
| Spawn | 1 | 1 | 6 | 05/2023 – 09/2023 |

- Vòng đời contract chính: Angel 102,3 ngày, Inferno 198,6 ngày, Pink 96,8 ngày. **Operator đổi contract định kỳ để che giấu** (§7.2).

### 2.6 Giới hạn tác giả tự nêu (§5.2, §9)

- Độ đúng phụ thuộc bộ khởi đầu: nếu bộ khởi đầu có báo cáo sai thì lỗi lan theo.
- Tài khoản DaaS không nối với bộ khởi đầu qua giao dịch thì bị sót.
- Nhạy với thay đổi mô hình kinh doanh. Không vào được nhóm Telegram dành cho affiliate cấp cao.

### 2.7 Repo và giấy phép

- Repo chỉ có 4 danh sách phẳng: `affiliate_accounts.log` (6.087), `operator_accounts.log` (56), `profit_sharing_contracts.log` (1.910), `profit_sharing_transactions.log` (87.077).
- **Không có bảng nhóm DaaS và không có cột nối affiliate với operator.**
- Paper chỉ nói sẽ "chia sẻ cho cộng đồng nghiên cứu"; README chỉ có cách trích dẫn, **không có giấy phép**.

### 2.8 Ý nghĩa đối với EthHG

1. **DaaS không độc lập với ScamSniffer.** Bộ khởi đầu của họ có ScamSniffer. Trên dữ liệu EthHG: 85 phish train là affiliate DaaS, 3 là operator. Điều này khớp với giới hạn đã ghi ở ĐX v2 §6.1.
2. **Ví DaaS được tìm thấy *chính nhờ* chung hạ tầng.** Cách mở rộng dần đi theo contract và operator dùng chung, nên mức L1 là bắt buộc nếu muốn nói "tìm phisher bị bỏ sót".
3. **Độ đúng cao, độ phủ thấp.** Không dương tính giả nên dùng làm phish để chấm được. Nhưng DaaS chỉ phủ hai kiểu có chia tiền trên chuỗi, và chỉ 10,8% đã có nhãn Etherscan. Con số này là bằng chứng trực tiếp cho tiền đề của Bài 1: danh sách đen bỏ sót nhiều.
4. **Rất tập trung**, nên năm 2023 gần như không có affiliate nào thuộc nhóm "chưa từng dính" tới phish train (13/19 operator trong đồ thị đã liên kết với phish train). Năm 2024, Medusa (từ 05/2024) là nhóm mới, nhưng nhỏ (56 affiliate).
5. **Operator đổi contract nhưng giữ affiliate**, nên liên kết qua operator bền hơn liên kết qua contract.
6. **Quy tắc suy nạn nhân trong TT khớp §4.2:** với token và NFT, nạn nhân là ví "from" của `transferFrom`; với ETH, nạn nhân là ví gửi.
7. **Giấy phép:** vẫn phải gửi thư xin phép (việc 1.2). Email tác giả liên hệ có ở trang 1 của paper.

## 3. Các lựa chọn đã thực hiện và lý do

Các lựa chọn này chỉ là cách làm kỹ thuật, không thay đổi thiết kế thí nghiệm. Bạn đổi được bất kỳ lúc nào.

| Lựa chọn | Lý do |
| --- | --- |
| Venv riêng `.venv_exp/` kế thừa miniconda base, không cài vào base | Base còn phục vụ dự án khác (Dynamic_Fusion…); cài thêm vào base có thể đổi phiên bản numpy hoặc pyarrow mà torch đang dùng |
| Thư viện số đo giữ đúng công thức của `21_cross_source.py` | Số mới phải so được với số 16/12; đã kiểm khớp đúng |
| Baseline dùng tập chia chính thức, không áp quy tắc che | Mọi seed đều có đủ cạnh, nên quy tắc che không cần thiết ở đây |
| Hướng điểm chọn trên train, cố định cho val và test | Là tham số duy nhất được chọn, và chỉ chọn trên train nên không tốn "lượt chấm test". AUROC theo dấu gốc vẫn ghi để so với 16/12 |
| Seed chưa có cạnh trước t\* được giữ với bậc 0 | Bậc 0 là giá trị thật, không phải ước đoán. Bỏ ví thì baseline trông tốt hơn thực tế. Số ví được điền ghi rõ trong kết quả |
| Quan hệ DaaS dựng theo giao dịch, không theo chiều cạnh | Với ERC-20, tiền đi thẳng từ nạn nhân tới operator và affiliate, không qua contract (paper §4.2) |
| Vai trò lấy từ danh sách DaaS, không suy từ tỉ lệ chia tiền | Danh sách đã được ba chuyên gia soát; suy lại từ tỉ lệ chỉ thêm sai số |
| Bảng quan hệ ghi thời điểm liên kết đầu tiên, chưa lọc | Để cùng một bảng dùng được cho cả hai phương án ở câu 3 |
| Không tự sửa ĐX v2, không commit, không chạy BigQuery | ĐX là tài liệu của bạn; commit và chi tiền cần bạn đồng ý |
| Runbook viết mới, ghi rõ không phải bản khôi phục | Tránh trình bày nội dung không còn bằng chứng như thể là bản gốc |

**Một lần tôi đổi ý:** ở câu 3, lúc đầu tôi đề xuất xét liên kết trên cả năm cho chặt. Sau khi đo trên dữ liệu (Mục 1.3) tôi đổi sang "theo mốc t\*". Lý do ở Mục 4, câu 3.

## 4. Đề xuất cho các câu hỏi còn chờ

Cột "Ai quyết": **B** = bạn, **M** = mentor (vì thay đổi kết quả hoặc ngưỡng đã chốt).

### Việc 3.1: cổng G1

**Câu 1. Nhóm 107 ví được định nghĩa thế nào?** (B)

- Dữ liệu: 130 ví nối cả `0xb613db4e…` và `0x7dbffd0a…` (cạnh sạch). Trong đó 87 phish test và 32 phish train. `0x7dbffd0a…` chính là một phish train. Cả hai địa chỉ không có trong danh sách DaaS.
- **Đề xuất:** nếu không truy được con số 107, định nghĩa lại là "ví kề cả hai địa chỉ", ghi số thật, và chấm lại khi bỏ nhóm này.
- Lý do: định nghĩa phải tái tạo được. Đưa ra một con số không truy được nguồn vào bài là rủi ro khi bị phản biện.

**Câu 2. Định nghĩa L1.** (B, M ký)

- **Đề xuất:** một ví thuộc L1-bị-loại nếu chung **contract chia tiền DaaS hoặc operator DaaS** với một phish train. Quan hệ lấy từ bảng của bước 22a.
- Lý do:
  - Đây đúng là định nghĩa "liên kết" của paper (§6.3).
  - Operator đổi contract mỗi khoảng 100–200 ngày (§7.2): chỉ xét contract sẽ sót liên kết, chỉ xét operator sẽ bỏ qua contract dùng chung.
  - "Contract" chỉ hiểu là contract DaaS. Contract nhỏ dùng chung nói chung đã thuộc phạm vi L2.

**Câu 3. Mốc thời gian khi xét "chung" hoặc "kề".** (M)

- **Đề xuất:** bản chính chỉ loại liên kết mô hình **có thể đã thấy**: phía phish train dùng liên kết có từ trước t\*(train), phía ví đang chấm dùng liên kết có từ trước t\* của khoảng chấm. Bản cả năm báo kèm làm phân tích độ nhạy. Áp cùng quy tắc cho nhóm ScamSniffer: cột `infra_shared_with_train` hiện có (nguồn của 264/359 và nhóm 115 ví) đang tính trên cả năm.
- Lý do:
  - L1 sinh ra để chặn việc mô hình *nhận lại hạ tầng đã gặp khi train*. Liên kết hình thành sau t\*(train) thì mô hình không thể đã học.
  - Bản cả năm chỉ còn 15/375 ví, dưới ngưỡng 50 của chính kế hoạch, nên G1 thành "chưa kết luận" ngay từ L1.
  - Bản cả năm thực chất hỏi câu khác ("có tìm được affiliate của nhóm DaaS chưa từng dính tới phish train không"). Năm 2023 gần như không kiểm tra được câu đó vì DaaS quá tập trung (Mục 2.8, ý 4).
- Cần mentor ký vì lựa chọn này quyết định G1 có kết luận được hay không.

**Câu 4. Chi tiết của L2.** (B)

- **Đề xuất:**
  - Ngưỡng "≤ 5.000 láng giềng" dùng cột `is_hub` sẵn có trong `nodes` (hơn 5.000 láng giềng trong cả cửa sổ; 17.681 node), đúng tham số `HUB_DEG = 5000` của config.
  - Bỏ node trung gian loại token, sàn, DEX, bridge, mixer, service, infra, giống `sql/09q_pos_shared_nb.sql`.
  - Mốc thời gian theo quy tắc ở câu 3.
- Lý do:
  - Dùng lại định nghĩa đã có thì L2 nhất quán với nhóm hạ tầng và báo cáo G0.
  - Hai ví cùng chạm một token phổ biến hay một sàn không nói lên chung hạ tầng lừa đảo, đúng tinh thần hạ trọng số hub ở ĐX v2 §4.2.

**Câu 5. Nhóm chấm G1.** (B)

- **Đề xuất:** chỉ affiliate EOA ngoài seed. Operator báo riêng (khoảng test chỉ có 2). Contract bị loại vì không phải EOA.
- Lý do: affiliate là vai tương ứng với địa chỉ phishing mà ScamSniffer liệt kê. Operator là tâm của cả nhóm, theo định nghĩa không bao giờ "không chung hạ tầng".

**Câu 6. Cấu hình đóng băng của GraphSAGE và LightGBM.** (B)

- **Đề xuất:** dùng đúng tham số viết tay trong `21_cross_source.py`:
  - LightGBM: lr 0,03, 31 lá, 300 vòng.
  - GraphSAGE: 2 bước, lấy 15 và 8 láng giềng, kích thước ẩn 64, 15 epoch.
  - Lặp 5 seed.
- Lý do: bộ này chưa từng được chỉnh theo nhãn val hay test, nên là cấu hình "chốt trước" thật sự. Chỉnh lại bây giờ thì phải chọn trên val, mà val đã bị đọc ở lần chạy 16/12.

**Câu 7. Băng và bootstrap theo băng.** (B)

- **Đề xuất:**
  - Băng: nối hai phish khi chung ít nhất 2 láng giềng thỏa điều kiện L2 (ĐX v2 §6.4), dựng trên **mọi** phish (train và đang chấm). Phish không thuộc băng nào là một băng riêng.
  - Bootstrap: lấy mẫu lại phish theo băng, nền theo từng ví, 1.000 lần. Hàm đã có sẵn trong `eval_lib.py`.
- Lý do: phish cùng băng không độc lập. Nền không có cấu trúc băng nên lấy mẫu từng ví. Dựng băng trên mọi phish thì một phish test nối với phish train được nhận ra là cùng băng.

### Việc 3.4: cổng G2 (phát hiện sớm)

**Câu 8. Train trên cạnh đầy đủ hay cạnh đã cắt?** (B)

- **Đề xuất:** train **theo đúng mốc quan sát**: với mốc X (1 giờ, 1 ngày, 7 ngày, 30 ngày), mỗi ví train chỉ thấy X đầu tiên kể từ lần xuất hiện, và mỗi mốc có một mô hình riêng. Mô hình train trên cạnh đầy đủ báo kèm làm tham chiếu.
- Lý do:
  - Mô hình học trên ví "đã trưởng thành" rồi chấm ví mới một ngày tuổi thì lệch phân phối. G2 sẽ đo độ lệch đó chứ không đo khả năng phát hiện sớm.
  - H3 so với mô hình chỉ-bậc *ở cùng mốc*, nên mô hình cũng phải thấy cùng lượng thông tin.
- **Giới hạn từ dữ liệu:** chỉ ví xuất hiện lần đầu từ 01/01/2023 mới quan sát được những ngày đầu, vì đồ thị chỉ có cạnh năm 2023. Như vậy train còn 1.304/1.795 phish và 78.852/127.293 ví không nhãn; val đủ 100%.

**Câu 9. Ảnh chụp đặc trưng láng giềng.** (B)

- **Đề xuất:**
  - Ví val: dùng ảnh chụp tại t\*(train), có sẵn trong `f18_train.parquet` và `cent_train.parquet`. Mọi ví val xuất hiện sau t\*(train) nên đúng yêu cầu "trước khi ví xuất hiện".
  - Ví train (nếu chọn đề xuất câu 8): tính thêm ảnh chụp đầu mỗi tháng 01–05/2023 và dùng ảnh gần nhất trước lúc ví xuất hiện. Cách này cần chạy thêm `14_features18.py` 5 lần, không tốn BigQuery.
- Lý do: tính ảnh chụp riêng cho từng ví thì quá tốn; ảnh chụp theo tháng vẫn đúng nguyên tắc không nhìn tương lai.

### Việc 3.5: baseline và ablation

**Câu 10. Lưới 20 cấu hình cho từng mô hình.** (B, M duyệt)

- **Đề xuất cách làm:** tìm ngẫu nhiên 20 cấu hình trong khoảng định trước, seed cố định, chọn theo AUPRC trên val, rồi đóng băng. Khoảng tham số (đề xuất, chờ duyệt):

| Mô hình | Tham số và khoảng |
| --- | --- |
| Logistic regression | C ∈ [1e-3, 10] (log), L1 hoặc L2 |
| LightGBM | learning_rate ∈ [0,01; 0,1]; num_leaves ∈ {15, 31, 63, 127}; min_child_samples ∈ {20, 50, 100}; feature_fraction ∈ [0,6; 1]; lambda_l2 ∈ [0; 10]; 100–1.000 vòng, dừng sớm trên val |
| MLP | 2–3 lớp, độ rộng {64, 128, 256}, dropout [0; 0,5], lr [1e-4; 3e-3] |
| GraphSAGE, R-GCN, HGT | Kích thước ẩn {64, 128}, số láng giềng lấy mẫu {(15, 8), (25, 10)}, dropout [0; 0,5], lr [5e-4; 5e-3], weight decay [0; 1e-3] |
| TGAT | Như trên, thêm số láng giềng theo thời gian {10, 20} và số đầu attention {2, 4} |

- Lý do: tìm ngẫu nhiên công bằng hơn lưới đầy đủ khi ngân sách cố định 20 lượt. Khoảng phải chốt *trước* khi chạy thì mới đúng tinh thần "chốt trước" của ĐX v2 §6.3.

**Câu 11. TGAT hay TGN?** (B)

- **Đề xuất:** TGAT.
- Lý do:
  - TGN giữ bộ nhớ cho mọi node, nên phải chạy lại toàn bộ luồng sự kiện (hàng trăm triệu cạnh) trên GPU 12 GB.
  - TGAT chỉ lấy mẫu láng giềng theo thời gian quanh ví cần chấm, nên chi phí tỉ lệ với số ví cần chấm (khoảng 250 nghìn seed).
  - Bộ lấy mẫu láng giềng sắp theo thời gian đã có sẵn trong `21_cross_source.py` (lớp `Graph`). TGAT gần như là bản có attention của GraphSAGE đang dùng.
- Theo ĐX v2 §6.3, mô hình thời gian là mô hình bị cắt đầu tiên nếu thiếu thời gian.

**Câu 12. Có báo F1 không?** (B)

- **Đề xuất:** có, nhưng chỉ trong bảng phụ. Ngưỡng chọn để F1 trên val lớn nhất, áp nguyên cho test, ghi rõ tỉ lệ 1:100.
- Lý do: phần lớn bài phishing Ethereum báo F1 (ví dụ Kanezashi et al. F1 0,8124, ĐX v2 §1), nên cần để người đọc so sánh. Nhưng F1 phụ thuộc tỉ lệ phish và ngưỡng, nên không làm metric chính.

**Câu 17. 14.706 seed train chưa có cạnh trước t\*(train).** (B)

- **Đề xuất:** bỏ khỏi tập huấn luyện của mô hình có học, giữ trong baseline (đã làm), và ghi số lượng trong bài.
- Lý do: ở t\* các ví này chưa có quan sát nào, nên mô hình không học được gì từ chúng ngoài "không có cạnh". Chỉ mất 42/1.795 phish (2,3%).

### Việc 3.3: cổng G3 (cửa sổ 2024)

**Câu 13. BigQuery.** (B)

- **Đề xuất:** trước hết chạy **dry-run**: chỉ ước số byte, không tốn tiền. Bạn cần xác nhận tài khoản Google Cloud còn credit (gói dùng thử hết hạn 02/2027) và trần 5 TB (ĐX v2 §7).
- Phương án rẻ hơn để **chỉ đếm** EOA DaaS mới năm 2024: tra giao dịch đầu tiên của khoảng 6.100 địa chỉ DaaS qua API Routescan, như đã dùng ở PROCESS_LOG #58. Chưa thử nên chưa biết giới hạn tần suất có cho phép không.
- Claude sẽ không chạy BigQuery khi chưa được bạn cho phép.

**Câu 14. Đĩa.** (B)

- Đĩa còn khoảng 127 GB; TT ước cửa sổ 2024 cần thêm khoảng 170 GB. Con số 170 GB là ước tính của TT, chưa kiểm.
- **Đề xuất:** một ổ cứng ngoài giải quyết luôn hai việc: chỗ cho dữ liệu 2024 và bản sao lưu ngoài server mà việc 1.1 vẫn còn thiếu.

**Câu 15. Ngưỡng G3: 300 hay 500 EOA.** (M)

- **Đề xuất gửi mentor:** giữ ngưỡng như ĐX v2 (300 đi tiếp, 150–299 thu hẹp), nhưng **đếm cả trước và sau khi áp L1** so với phish train 2023.
- Lý do: bài học ở G1 cho thấy lọc hạ tầng có thể loại phần lớn ví. Nhóm Angel và Ace vẫn hoạt động suốt 2024 (Bảng 2), nên ví DaaS 2024 rất có thể chung operator với phish 2023. Đếm trước khi lọc thì có thể dựng xong rồi mới thấy không đủ ví để kết luận.

### Câu đã xong

**Câu 16. Môi trường:** đã xong (`.venv_exp/`).

## 5. Việc tiếp theo

| Khi có | Claude làm |
| --- | --- |
| Câu 1, 2, 3, 4, 7 | Script tách L0–L2, băng, nhóm 107 ví |
| Thêm câu 5, 6 | Chấm G1, áp quy tắc G1 của ĐX v2 §5 |
| Câu 8, 9 | G2 trên val |
| Câu 10, 11, 12, 17 | Baseline và ablation đầy đủ |
| Câu 13, 14, 15 | G3 |

Việc không phụ thuộc câu trả lời và có thể làm tiếp nếu bạn muốn: thử nhanh xem API Routescan có đủ để đếm EOA DaaS năm 2024 không (câu 13); đọc định dạng B4E và MulDiGraph cho việc 3.6.

## 6. File liên quan

| File | Nội dung |
| --- | --- |
| `RUNBOOK_bai1.md` | Runbook mới, thứ tự chạy, trạng thái |
| `scripts/eval_lib.py` | Thư viện số đo |
| `scripts/24a_baselines_min.py`, `qc/24a_baselines_min.{json,md}` | Việc 3.2 |
| `scripts/22a_daas_relations.py`, `qc/22a_daas_relations.json`, `graph/v1/xsource/daas_relations.parquet` | Quan hệ DaaS |
| `PROCESS_LOG_EthHG.md` #60 | Nhật ký |
| `../DaaS_dataset/` | Repo DaaS (commit `fcbd9db`) |
