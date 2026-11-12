# Đề xuất hợp nhất: Graph Transformer đa loại, đa nhãn cho phát hiện gian lận Ethereum

Oct 31, 2026 · @Uyen Vo

## Tóm tắt điều hành

**Kết luận:** đề xuất khả thi và đáng làm, nhưng chỉ ở dạng thu hẹp. Có ba điều kiện: rút phạm vi về một bài toán chính (phishing), sửa tuyên bố novelty, và dựng loại node từ dữ liệu on-chain thay vì nhãn Etherscan.

Vì sao phải sửa novelty: khi rà tài liệu, đã có công trình đo heterophily trên Ethereum (BPA-GNN, IEEE JETCAS 2023) và Graph Transformer dị loại cho phishing Ethereum (PDHG, ESWA 2025; Xu et al., ICICS 2023). Chưa thấy công trình nào làm đồng thời cả bốn: dị loại, dị nhãn theo từng meta-relation, thuộc tính cạnh và mặt nạ thời gian. Đó là khoảng trống hẹp nhưng có thật.

**Ba đóng góp đề xuất** (thay cho câu "nằm ở giao của hai nhóm"):

1. **C1 — Dữ liệu và giao thức:** đồ thị Ethereum dị loại, có hướng, đa cạnh, có thuộc tính và thời gian (gọi tạm *EthHG*), kèm giao thức chia theo thời gian kiểu inductive không rò rỉ; tái đánh giá BERT4ETH, ETH-GBERT, KGBERT4Eth, PhishEye dưới giao thức này.
2. **C2 — Đo lường:** hồ sơ heterophily theo từng meta-relation, đã hiệu chỉnh cho mất cân bằng lớp và nhãn PU; kiểm chứng heterophily có thực sự làm hại encoder hiện có hay không; so sánh hồ sơ này giữa thời kỳ nhãn cũ (MulDiGraph, B4E) và thời kỳ drainer (EthHG-2023).
3. **C3 — Phương pháp:** *H²-EthFormer*, dựng trên khung UnifiedGT của H2GB, với attention có dấu theo meta-relation và cổng thuộc tính cạnh (SMRA), mặt nạ nhân quả theo thời gian và nhánh R-GCN song song.

**Venue phù hợp:** KDD (ADS hoặc Research), WWW, CIKM, ICAIF; hoặc tạp chí IEEE TIFS / TKDE. Nếu kết quả phương pháp yếu, C1 + C2 vẫn đủ cho một bài benchmark/phân tích.

**Thời gian thực hiện ước tính:** 9 tháng (tháng 11/2026 – tháng 7/2027), có ba cổng quyết định; hai cổng then chốt là G0 sau Bước 0 (đo heterophily) và G2 sau khi thử SMRA (Mục 8).

## 1. Bối cảnh và động lực

Các mô hình phát hiện gian lận Ethereum mạnh nhất hiện nay dựa chủ yếu vào chuỗi giao dịch và đặc trưng chuyên gia; phần đồ thị đóng góp rất ít. Trong KGBERT4Eth, bỏ hẳn knowledge graph chỉ làm F1 giảm 1,07 điểm tuyệt đối ở phishing (88,02 → 86,95 trên MulDiGraph) và 1,61 điểm ở deanonymization (90,52 → 88,91).

Dữ liệu Ethereum có ba tính chất mà encoder đồng loại xử lý kém:

- **Dị loại (heterogeneous):** nhiều loại thực thể (EOA, token contract, NFT contract, DEX, bridge, mixer, sàn) và nhiều loại tương tác (chuyển ETH, internal tx, chuyển token, gọi hàm contract).
- **Có khả năng dị nhãn (heterophilic):** phisher nhận tiền từ nạn nhân là tài khoản bình thường. Đây là giả thuyết, không phải tiền đề, và phải đo trước khi chọn kiến trúc (Mục 6, Bước 0).
- **Cạnh giàu thông tin:** mỗi giao dịch có value, gas, trạng thái lỗi, methodId, thời điểm; đồ thị có hướng và đa cạnh.

**Bài học từ Kanezashi et al. (2022)** — công trình GNN dị loại đầu tiên cho fraud Ethereum, được tóm tắt ở bản thứ ba:

- R-GCN đạt F1 0,8124 và PR-AUC 0,8896, cao nhất; HGT có recall cao nhất (0,7940). Vì vậy R-GCN là baseline bắt buộc và là nhánh song song hợp lý.
- Thêm one-hot loại node vào GCN/GAT/SAGE không thu hẹp khoảng cách với R-GCN: mô hình hoá quan hệ khác với chỉ đưa loại node làm đặc trưng.
- Loại node lấy từ nhãn Etherscan khiến **95,2% node rơi vào loại mặc định "account"**. Tính dị loại gần như bị xóa mất; đây là rủi ro trực tiếp cho đề xuất này.
- Chia 80/20 theo giao dịch nhưng một số tài khoản có mặt ở cả train và test; chính tác giả thừa nhận điều này có thể làm đẹp kết quả.
- Seed cân bằng 1.165 : 1.165 nên PR-AUC không phản ánh tỉ lệ phishing tự nhiên.

**Bài học từ FDB (Grover et al., 2023)** — benchmark gồm 9 bộ dữ liệu gian lận công khai dạng bảng:

- Phần lớn bộ dữ liệu thiếu timestamp, ID thực thể và quan hệ; FDB để GNN lại cho công việc sau. EthHG nhắm đúng khoảng trống này: đồ thị thật, thời gian thật, ID thật.
- Đánh giá không theo thời gian làm kết quả quá lạc quan: AutoGluon trên `ieeecis` chênh 0,114 AUC giữa validation cục bộ (0,969) và tập holdout (0,855).
- Mô hình cây với đặc trưng tổng hợp theo lịch sử là mốc khó vượt, nên phải có trong baseline.

## 2. Phát biểu bài toán

Bài toán là node classification inductive theo thời gian trên đồ thị giao dịch Ethereum dị loại, có hướng, đa cạnh, với nhãn thưa, mất cân bằng và dạng PU (positive–unlabeled).

```latex
G_t = (V_t, E_t, \tau, \phi), \quad \tau: V_t \to \mathcal{A}, \quad \phi: E_t \to \mathcal{R}, \quad e = (u, v, r, \mathbf{x}_e, t_e) \in E_t,\ t_e \le t
```

- Mỗi node v có loại τ(v) ∈ 𝒜 (EOA, ERC-20, NFT contract, DEX, bridge, mixer, sàn, contract khác) và đặc trưng riêng theo loại.
- Mỗi cạnh e có loại φ(e) ∈ ℛ (chuyển ETH, internal tx, chuyển ERC-20, chuyển NFT, gọi hàm theo nhóm methodId), vector thuộc tính xₑ và thời điểm tₑ.
- Meta-relation của cạnh u → v là bộ ba ⟨τ(u), φ(e), τ(v)⟩, như trong HGT.
- Chỉ một tập nhỏ EOA có nhãn dương (phishing); phần còn lại là không nhãn, không phải "bình thường chắc chắn".

**Mục tiêu:** học f(G\_t\*, v) → ŷᵥ cho tài khoản v xuất hiện sau mốc cắt, chỉ dùng cạnh có tₑ ≤ t\* (thời điểm dự đoán).

| Tác vụ | Loại | Vai trò trong bài |
| --- | --- | --- |
| Phishing detection | Nhị phân, lớp dương rất hiếm | Tác vụ chính, mọi kết luận dựa vào đây |
| Account deanonymization (Airdrop Hunter, ICO Wallet, MEV Bot, Synthetix) | Đa lớp | Tác vụ phụ, chỉ chạy nếu còn thời gian; kiểm tra khả năng chuyển giao |

**Ngoài phạm vi:** pretraining chịu dị nhãn (thay TLP, cổng tương thích trong MiAS), edge classification, phát hiện thời gian thực. Để cho giai đoạn sau.

## 3. Công trình liên quan và khoảng trống

Khoảng trống còn lại hẹp hơn hai bản đề xuất gốc mô tả. Tuyên bố "các mô hình Ethereum hiện nay coi mạng giao dịch là đồng loại" sẽ bị reviewer bác ngay, vì đã có ít nhất năm công trình Ethereum dị loại và một công trình Ethereum dị nhãn.

| Công trình | Dị loại | Xử lý dị nhãn | Thuộc tính cạnh | Thời gian | Ghi chú cho đề xuất |
| --- | --- | --- | --- | --- | --- |
| [PhishEye / PhishTGL](https://www.alphaxiv.org/abs/2605.01207) (arXiv 2026) | Có ở cấu trúc đồ thị (2 loại node, 5 loại cạnh); mô hình chỉ dùng loại làm đặc trưng, trọng số dùng chung | Không | Có | Có (temporal GNN) | Đối thủ gần nhất về dữ liệu; F1 tài khoản 94,19%, nhưng đánh giá chính chia ngẫu nhiên 7:3, transductive, tối đa 50 giao dịch mỗi địa chỉ; có công bố code và dữ liệu nên vào baseline tầng A |
| [RAMA](https://neurips.cc/virtual/2026/poster/154374) (NeurIPS 2026) | Không nêu | Không (xử lý cạnh nhiễu bằng resistance distance) | Không nêu | Không nêu | Chứng tỏ chủ đề được venue hàng đầu nhận |
| [IGT4ETH](https://ojs.aaai.org/index.php/AAAI/article/view/39536) (AAAI 2026) | Chưa đọc được | Chưa đọc được | — | — | Graph Transformer pretrain cho Ethereum; phải đọc trước khi viết |
| [PDHG](https://www.sciencedirect.com/science/article/abs/pii/S0957417425035341) (ESWA 2025) | Có (HGT) | Không | Có edge embedding | Không nêu | Graph Transformer dị loại cho phishing Ethereum — baseline bắt buộc |
| [KGBERT4Eth](https://arxiv.org/html/2509.03860v1) (arXiv 2025) | Knowledge graph | Không | Một phần | Qua chuỗi | Không so với GNN dị loại hay dị nhãn nào; code ở link ẩn danh |
| [ETH-GBERT](https://arxiv.org/html/2501.02032v1) (arXiv 2025) | Không | Không | Qua văn bản | Qua chuỗi | Đầu vào văn bản chứa trường tag=1 → nguy cơ rò rỉ nhãn |
| [LMAE4Eth](https://arxiv.org/html/2509.03939v1) (arXiv 2025) | Không | Không | Qua văn bản | Qua chuỗi | Có giao thức chia theo thành phần liên thông; F1 0,896 trên MulDiGraph |
| [BPA-GNN](https://scholars.cityu.edu.hk/en/publications/both-homophily-and-heterophily-matter-bi-path-aware-graph-neural-/) (JETCAS 2023) | Không | **Có** | Không nêu | Không | Đã quan sát heterophily trên Ethereum → không được nói "đầu tiên" |
| [Xu et al.](https://pure.bit.edu.cn/en/publications/illegal-accounts-detection-onethereum-using-heterogeneous-graph-t) (ICICS 2023) | Có (GTN, metapath) | Không | Không nêu | Không | Graph Transformer Network dị loại |
| [ATGraph](https://www.mdpi.com/1424-8220/23/1/463) (Sensors 2023) | Có (account + transaction node) | Không | Qua node giao dịch | Có timestamp | Biến đa cạnh thành node |
| [Kanezashi et al.](https://arxiv.org/abs/2203.12363) (MLG 2022) | Có (nhãn Etherscan) | Không | Không | Chia theo thời gian | 95,2% node là "account" |
| [H2GB / H2G-former](https://arxiv.org/html/2407.10916v2) (KDD 2025) | Có | Có | Không | Không | Khung UnifiedGT; không có dữ liệu Ethereum |
| FraudGT (ICAIF 2024) | Không | Không | **Có** (edge-gated) | Cần kiểm tra | Graph Transformer cho giao dịch tài chính |
| CARE-GNN, H2-FDetector, GHRN | Đa quan hệ, một loại node | Có | Không | Không | Fraud dị nhãn tổng quát |

**Khoảng trống còn lại:** chưa có công trình nào (trong phạm vi đã rà) làm đồng thời (a) đo heterophily theo từng meta-relation trên đồ thị Ethereum dị loại, có hiệu chỉnh mất cân bằng; (b) mô hình dị loại–dị nhãn dùng thuộc tính cạnh và mặt nạ thời gian; (c) đánh giá lại các mô hình Ethereum ngôn ngữ dưới giao thức không rò rỉ.

**Cách viết novelty an toàn:** "Chúng tôi là những người đầu tiên đặc trưng hoá heterophily theo meta-relation trên đồ thị Ethereum dị loại và cho thấy \[kết quả đo\]" — chỉ viết sau khi đã đọc toàn văn IGT4ETH, PhishEye và bản preprint SSRN *Heterophily-Aware Graph Learning for Ethereum Phishing Detection via Semantic Motif Disentanglement* (chưa truy cập được, cần kiểm tra).

## 4. Phương pháp đề xuất: H²-EthFormer

Giữ khung 6 thành phần của UnifiedGT (H2GB) và lấy H2G-former làm cấu hình khởi điểm, nhưng đóng góp phương pháp tập trung vào **một** cơ chế có động lực rõ: attention có dấu theo meta-relation, có cổng thuộc tính cạnh (SMRA). Các thành phần còn lại chọn bằng thực nghiệm và trình bày như lựa chọn thiết kế, không như đóng góp.

Lý do không để "survey từng thành phần rồi ghép" làm đóng góp chính: reviewer KDD/WWW sẽ gọi đó là tổ hợp module có sẵn. H2G-former được chọn vì khung module, không vì hiệu năng: trên IEEE-CIS-G nó đạt F1 31,55 ± 0,92, thấp hơn SHGN (31,66 ± 0,86) và ngang R-GCN (31,44 ± 0,96).

### 4.1 Luồng xử lý

Lấy mẫu đồ thị con quanh tài khoản đích, chỉ gồm cạnh có tₑ ≤ t\* → mã hoá node, cạnh, thời gian và nhãn đã biết → L lớp, mỗi lớp gồm SMRA có mặt nạ chạy song song với nhánh R-GCN, rồi FFN theo loại node → đầu phân loại.

&#91;embedded content: kiến trúc H²-EthFormer · 6 thành phần theo UnifiedGT\]

SMRA (ô viền màu) là thay đổi chính so với H2G-former; nhánh R-GCN là thành phần thêm mới; ràng buộc tₑ ≤ t\* áp dụng ở cả lấy mẫu lẫn attention.

### 4.2 Cơ chế cốt lõi: SMRA

Với node đích v, láng giềng u nối qua cạnh e có meta-relation r = ⟨τ(u), φ(e), τ(v)⟩ và Δt = t\* − tₑ:

```latex
s_{uv} = \frac{\big(K_{\tau(u)} h_u\big)^{\top} W^{\mathrm{att}}_{r} \big(Q_{\tau(v)} h_v\big)}{\sqrt{d}} + b_r(\mathbf{x}_e) + \beta_r(\Delta t), \qquad \alpha_{uv} = \operatorname{softmax}_{u \in \mathcal{N}^{M}(v)}\big(s_{uv}\big)
```

```latex
g_{uv} = \tanh\big(\mathbf{w}_r^{\top}[\,h_u \,\Vert\, h_v \,\Vert\, \mathbf{x}_e\,]\big) \in (-1, 1), \qquad h'_v = \mathrm{FFN}_{\tau(v)}\Big(h_v + \sum_{r}\sum_{u \in \mathcal{N}^{M}_r(v)} \alpha_{uv}\, g_{uv}\, W^{\mathrm{msg}}_r V_{\tau(u)} h_u + \mathrm{RGCN}(h)_v\Big)
```

- **α (softmax) quyết định nhìn vào ai**; **g (có dấu) quyết định làm mượt hay làm nổi khác biệt**. Khi g < 0, thông điệp thành hạng tử thông cao (kiểu FAGCN), tránh kéo biểu diễn phisher về phía nạn nhân.
- **bᵣ(xₑ)** là edge bias từ log(value), gas, isError, chiều (kế thừa FraudGT); **βᵣ(Δt)** là mã hoá thời gian tương đối (RTE của HGT hoặc Time2Vec).
- **𝒩ᴹ(v)** là tập láng giềng qua mặt nạ M: k-hop **và** tₑ ≤ t\* (mặt nạ nhân quả theo thời gian).
- Tuỳ chọn (ablation): khởi tạo hoặc chính tắc hoá g theo lift₊ đo ở Bước 0, nối trực tiếp kết quả đo lường với thiết kế.

Nếu có thời gian, một mệnh đề trên mô hình sinh đồ thị (CSBM dị loại) cho thấy khi lift khác nhau giữa các meta-relation, tổng hợp có dấu theo từng quan hệ tách lớp tốt hơn softmax dùng chung. Một kết quả như vậy nâng mạnh khả năng được nhận ở track Research.

### 4.3 Bảng thành phần

| Thành phần | Khởi điểm (H2G-former) | Lựa chọn đề xuất | Ứng viên so sánh | Tiêu chí chọn |
| --- | --- | --- | --- | --- |
| (1) Graph sampling | HGSampling | HGSampling có ràng buộc tₑ ≤ t\* | Neighbor sampling (GraphSAGE), cân bằng nhãn (PC-GNN), chống ngụy trang (CARE-GNN), láng giềng gần nhất theo thời gian (TGN) | Giữ láng giềng hiếm; không vượt mốc thời gian; đủ nhanh |
| (2) Graph encoding | Masked label embedding | MLE + RTE + ports/ego-ID cho đa cạnh có hướng | Time2Vec/TGAT; PE/SE (Graphormer, GraphGPS); embedding chuỗi (BERT4ETH) | Mang thông tin thời gian; không rò rỉ nhãn |
| (3) Graph attention | HGT attention | **SMRA** (đóng góp chính) | Edge-gated (FraudGT); FAGCN, BWGNN; AHGNN, H2-FDetector | AUPRC; cải thiện tập trung ở node có lift thấp |
| (4) Attention masking | k-hop mask | k-hop + nhân quả thời gian | 1-hop; distance bias (GOAT); cắt cạnh dị nhãn (GHRN) | Bắt được chuyển tiền qua trung gian, ít nhiễu từ hub |
| (5) Heterogeneous GNN | Không có | Nhánh R-GCN song song | Simple-HGN, HAN, H2SGNN, Hetero2Net | Ổn định, nhẹ; R-GCN mạnh nhất ở Kanezashi et al. |
| (6) FFN | Type-specific FFN | Giữ nguyên | FFN riêng cho node và cạnh (FraudGT) | Ít tham số |
| Đầu ra và loss | MLP + cross-entropy | MLP + focal loss hoặc CE có trọng số | nnPU cho nhãn PU | AUPRC ở tỉ lệ 1:100 của EthHG |

**Input:** node có loại và đặc trưng theo loại (EOA dùng 26 đặc trưng chuyên gia của KGBERT4Eth, tính lại chỉ trên đồ thị trước t\*; contract dùng bộ riêng); cạnh có loại, log(value), gas, gasPrice, isError, tₑ, Δt, chiều; nhãn đã biết của node train cho masked label embedding. **Output:** xác suất phishing của mỗi EOA; phụ: trọng số α và dấu g theo meta-relation để giải thích.

## 5. Câu hỏi nghiên cứu và giả thuyết

Mỗi giả thuyết có tiêu chí bác bỏ rõ ràng, để kết quả âm tính vẫn viết được thành bài.

| RQ | Câu hỏi | Giả thuyết | Bị bác bỏ nếu |
| --- | --- | --- | --- |
| RQ1 | Đồ thị Ethereum dị loại có dị nhãn theo meta-relation, vượt quá mức do mất cân bằng tạo ra không? | H1: mức dị nhãn khác nhau rõ giữa các meta-relation; có quan hệ gom phisher (lift₊ > 1) và quan hệ nối phisher với nạn nhân | Class-adjusted homophily và label informativeness gần như bằng nhau trên mọi meta-relation, ổn định qua hai cận PU |
| RQ2 | Dị nhãn có làm hại encoder hiện có không? | H2: khoảng cách AUPRC giữa GNN đồng loại và MLP thu hẹp (hoặc đổi dấu) ở nhóm node có lift thấp | Hiệu năng GNN không phụ thuộc vào mức dị nhãn của node |
| RQ3 | SMRA + thuộc tính cạnh + mặt nạ thời gian có cải thiện so với baseline mạnh nhất dưới giao thức không rò rỉ không? | H3: vượt baseline mạnh nhất đã tái lập trên EthHG và ít nhất 2/3 tập phishing công khai, có ý nghĩa thống kê | Không vượt R-GCN/SHGN đã tinh chỉnh cùng ngân sách |
| RQ4 | Lợi ích đến từ đâu? | H4: bỏ cổng có dấu g làm giảm AUPRC nhiều nhất, và giảm tập trung ở node lift thấp | Ablation cho thấy lợi ích chủ yếu do tăng tham số hoặc do đặc trưng cạnh |
| RQ5 (phụ) | Mô hình có chuyển sang deanonymization không? | H5: macro-F1 không thấp hơn KGBERT4Eth tái lập | — (kết quả báo cáo, không phải luận điểm chính) |

**Vì sao phải hiệu chỉnh mất cân bằng.** Khi tỉ lệ phishing chỉ cỡ 0,04% (1.165 / 2.973.489 trên MulDiGraph), gần như mọi láng giềng của phisher đều khác nhãn một cách tầm thường. Vì vậy h₊ (tỉ lệ láng giềng khác nhãn) gần 1 không chứng minh điều gì — reviewer sẽ bắt đúng lỗi này. Bước 0 dùng bốn thước đo:

- **lift₊** (từ bản chi tiết): tỉ lệ láng giềng là phisher so với mức kỳ vọng ngẫu nhiên.
- **Class-adjusted homophily** (Lim et al., 2021) và **label informativeness** (Platonov et al., 2023): không bị thổi phồng bởi mất cân bằng.
- **Chỉ số H²** của H2GB trên metapath độ dài 2: để so trực tiếp với các bộ dữ liệu trong H2GB.
- **Độ phân biệt phân bố láng giềng** (Ma et al., 2022): dị nhãn chỉ có hại khi phân bố láng giềng của phisher và của tài khoản thường giống nhau. Điều này giải thích vì sao R-GCN vẫn đạt F1 0,81 dù dữ liệu dị nhãn.

Nhãn PU xử lý bằng hai cận như bản chi tiết: coi mọi láng giềng không nhãn là benign, hoặc chỉ đếm láng giềng có nhãn.

Chạy cùng bốn thước đo trên MulDiGraph và B4E (nhãn thời kỳ cũ) và trên IEEE-CIS-G (H2GB đã báo H² = 0,9846, MLH = 0,1352) để có mốc so sánh. Trên EthHG, báo cáo thêm theo từng nguồn nhãn (ScamSniffer, MulDiGraph/B4E).

## 6. Thiết kế thực nghiệm

Kết quả chính nằm trên EthHG tự dựng; các tập công khai dùng để so với công trình trước. Lý do: các tập công khai gần như là đồ thị EOA–giao dịch đồng loại, nên không đủ để kiểm tra giả thuyết dị loại.

### 6.1 Dữ liệu

| Tập | Quy mô | Phishing có nhãn | Tác vụ | Vai trò |
| --- | --- | --- | --- | --- |
| EthHG (tự dựng) | Mục tiêu 1–3 triệu node; cửa sổ 01/2023–12/2023 (block 16.308.190–18.908.894) | 10.262 địa chỉ (MulDiGraph, B4E, ScamSniffer); seed chỉ lấy trong cohort tài khoản mới | Cả hai | Dữ liệu chính, dị loại đầy đủ |
| MulDiGraph (XBlock; các bản gốc ghi "MultiGraph") | 2.973.489 node, 13.551.303 cạnh | 1.165 | Phishing | So với KGBERT4Eth, ETH-GBERT, Kanezashi et al. |
| B4E (BERT4ETH) | 597.258 node, 11.678.901 giao dịch | 3.220 | Phishing | Dùng chung bởi BERT4ETH, ETH-GBERT, KGBERT4Eth |
| SPN | 496.740 node, 831.082 cạnh | 5.619 | Phishing | Chỉ KGBERT4Eth dùng; tác giả không chia sẻ dữ liệu (11/2026), chỉ dùng số trong bài |
| Transaction Network (Wu et al.) | \~60.000 node, \~200.000 cạnh | 1.259 (+ số bình thường bằng nhau) | Phishing | Tái lập ETH-GBERT trên tập gốc |
| Nhãn danh tính (theo KGBERT4Eth) | 972 Airdrop Hunter, 178 ICO Wallet, 331 MEV Bot, 524 Synthetix | — | Deanonymization | Tác vụ phụ |
| PhishEye | 161.658 địa chỉ, 416.541 giao dịch (2015 – 03/2023) | 1.000 (đã xác minh chéo) | Phishing | Tái lập PhishEye; cần kiểm tra repo có địa chỉ thật và giấy phép |
| IEEE-CIS-G (qua H2GB) | 153.880 node, 2.873.472 cạnh; 12 loại node | Khoảng 4% giao dịch là gian lận | Gian lận giao dịch thẻ | Tầng B, ngoài miền; không có thuộc tính cạnh |

Số liệu quy mô lấy từ [LMAE4Eth](https://arxiv.org/html/2509.03939v1), [ETH-GBERT](https://arxiv.org/html/2501.02032v1) và [KGBERT4Eth](https://arxiv.org/html/2509.03860v1); cần đối chiếu lại với file tải về.

**Cách dựng EthHG** (thay đổi quan trọng nhất so với hai bản gốc):

- **Nguồn giao dịch:** bảng `transactions`, `traces`, `token_transfers`, `contracts` của [Google BigQuery crypto\_ethereum](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset) (schema [ethereum-etl](https://ethereum-etl.readthedocs.io/en/latest/schema/)), không dùng Etherscan API để thu giao dịch. Internal tx lấy từ `traces`.
- **Loại node từ dữ kiện on-chain:** EOA vs contract theo có bytecode; ERC-20 / ERC-721 / ERC-1155 theo cờ `is_erc20`, `is_erc721` và event; DEX, bridge, mixer, sàn từ nhãn công khai khi có; phần còn lại gom cụm theo tập methodId/bytecode. Mục tiêu: loại "khác" dưới 50% contract, thay vì 95% "account" như Kanezashi et al.
- **Loại cạnh:** chuyển ETH, gọi hàm (nhóm methodId phổ biến: transfer, approve, swap, deposit, …), internal tx, chuyển ERC-20, chuyển NFT.
- **Nhãn:** hợp nhãn phishing của MulDiGraph, B4E và ScamSniffer (10.262 địa chỉ); SPN không lấy được. Nhãn address poisoning (Tsuchiya et al., USENIX Security 2025) chỉ dùng để đánh dấu cạnh rác, không làm lớp dương. Endpoint xuất nhãn của Etherscan chỉ có ở gói Enterprise, giới hạn 100 lượt/ngày ([tài liệu](https://docs.etherscan.io/api-reference/endpoint/exportaddresstags)), nên không được là nguồn nhãn chính.
- **Lấy mẫu seed 1 phishing : 100 không nhãn**, gần tỉ lệ thật hơn mức 1:1 của Kanezashi et al.; báo cáo cả tỉ lệ trong seed lẫn tỉ lệ tự nhiên của cửa sổ.
- **Cửa sổ và cohort seed:** cửa sổ 01–12/2023 được chọn theo mật độ nhãn (2.620 phisher EOA hoạt động). Seed dương và seed không nhãn đều phải là tài khoản xuất hiện lần đầu từ 2022 trở đi, để nhãn gắn từ các năm trước không bị hiểu là hành vi 2023 và tuổi tài khoản không thành lối tắt. Mốc chốt sau khi phân rã nhãn theo nguồn.
- **Lớp không nhãn (PU):** tài khoản không có trong danh sách phishing là "không nhãn", không phải "bình thường". Kiểm tra tay 200 seed không nhãn trong tập test để ước lượng độ nhiễu.
- **Cạnh rác:** chuyển giá trị 0, dust, token giả, airdrop hàng loạt và address poisoning được đánh dấu bằng quy tắc không dùng nhãn. Mở rộng đồ thị chỉ đi qua cạnh sạch; mô hình mặc định dùng cạnh sạch, ablation dùng cả cạnh rác.
- **Cửa sổ ngoài thời gian 2024: tạm hoãn.** Nhãn hiện có không có phisher mới của 2024 (ScamSniffer không thêm địa chỉ từ 12/2023), nên chưa đo được thay đổi hành vi. Mở lại khi có nguồn nhãn 2024 có ngày gắn cờ.

### 6.2 Giao thức chia và chống rò rỉ

Chia inductive theo thời gian 70 / 10 / 20: seed trong cohort xếp theo thời điểm xuất hiện đầu tiên; mỗi tài khoản chỉ thuộc một tập. Kiểm tra theo danh sách sau:

- [ ] Không có cạnh với tₑ > t\* trong đồ thị khi dự đoán.
- [ ] 26 đặc trưng (độ trung tâm, số dư, thời gian hoạt động) tính lại chỉ trên đồ thị trước t\*.
- [ ] Masked label embedding chỉ dùng nhãn node train; nhãn node validation/test luôn bị che.
- [ ] Rà mọi trường đầu vào văn bản của baseline ngôn ngữ; ETH-GBERT chạy có và không có trường tag.
- [ ] Loại tài khoản test đã xuất hiện trong corpus pretraining của BERT4ETH/KGBERT4Eth.
- [ ] Tập phát triển để chọn thành phần cắt từ đoạn đầu của train, tách khỏi validation chính.
- [ ] Bổ sung một lượt chia theo thành phần liên thông (như LMAE4Eth) để kiểm tra độ bền.
- [ ] So phân bố tuổi tài khoản của seed dương và seed không nhãn; chạy một baseline chỉ dùng tuổi tài khoản để phát hiện lối tắt.
- [ ] Loại node không bao giờ suy từ nhãn phishing, kể cả với contract drainer.

### 6.3 Baseline (chia hai tầng để kiểm soát khối lượng)

| Nhóm | Tầng A — bắt buộc | Tầng B — nếu còn thời gian |
| --- | --- | --- |
| Không dùng đồ thị | MLP, XGBoost, CatBoost hoặc LightGBM trên cùng đặc trưng node; mô hình chỉ dùng tuổi tài khoản (kiểm tra lối tắt) | — |
| Đồng loại | GraphSAGE, GraphSAGE + one-hot loại node | GCN, GAT |
| Đồng loại dị nhãn | FAGCN, BWGNN | GOAT, BPA-GNN (nếu có code) |
| Dị loại | R-GCN, HGT, SHGN | HAN |
| Dị loại dị nhãn | H2G-former | AHGNN, H2SGNN, Hetero2Net |
| Fraud | GHRN, FraudGT | CARE-GNN, H2-FDetector |
| Thời gian | TGN hoặc TGAT | — |
| Ethereum | BERT4ETH, ETH-GBERT, KGBERT4Eth, PhishEye (PhishTGL), PDHG (nếu có code) | LMAE4Eth, ZipZap, IGT4ETH |
| Ngoài miền | — | IEEE-CIS-G qua H2GB (SMRA không có thuộc tính cạnh) |

Mỗi baseline Ethereum có ba con số: số gốc trong paper, số tái lập theo cách chia gốc, số tái lập theo giao thức chung. Báo cáo trên cả tỉ lệ 1:100 của EthHG và tập cân bằng 1:1 như ETH-GBERT. Sau khi chốt kiến trúc, mô hình đề xuất và mọi baseline có cùng ngân sách tinh chỉnh (ví dụ 20 lượt) trên validation.

### 6.4 Metric và kiểm định

- **Metric chính:** AUPRC trên tập test (tỉ lệ seed 1:100), kèm tỉ lệ dương của tập test (đường cơ sở của AUPRC). **Phụ:** F1 lớp gian lận với ngưỡng chọn trên validation, Recall@k với k = 1% tập test; macro-F1 cho deanonymization.
- **Số lần chạy:** 10 seed thay vì 5. Với 5 cặp, kiểm định Wilcoxon signed-rank hai phía có p nhỏ nhất là 2/32 = 0,0625, nên không bao giờ đạt p < 0,05 — một lỗi bản chi tiết sẽ gặp.
- **Kiểm định:** Wilcoxon trên cặp (tập dữ liệu × seed), cộng paired bootstrap trên node test cho từng tập; báo cáo mean ± std và khoảng tin cậy 95%.
- **Chi phí:** thời gian huấn luyện mỗi epoch, bộ nhớ GPU đỉnh, độ trễ suy luận trên 1.000 tài khoản.

### 6.5 Quy trình chọn thành phần (giữ từ bản chi tiết)

1. **Bước 0 — đo heterophily** theo Mục 5. Kết quả quyết định hướng cho (3): có metapath lift₊ > 1 ổn định qua hai cận thì khai thác metapath đó; không có thì ưu tiên bộ lọc thông cao và thuộc tính cạnh.
2. **Lập phiếu ứng viên:** 3–5 ứng viên mỗi thành phần, ghi ý tưởng, độ phức tạp, có code không, đã thử trên fraud chưa.
3. **Chạy cấu hình khởi điểm:** H2G-former nguyên bản trên EthHG bằng thư viện [H2GB](https://github.com/junhongmit/H2GB/).
4. **Thay từng thành phần một**, giữ nguyên phần còn lại; chọn theo AUPRC trên tập phát triển riêng.
5. **Ghép lựa chọn tốt nhất**, rồi ablation bỏ từng thành phần.

### 6.6 Ablation và phân tích

- Bỏ cổng có dấu g (về lại softmax HGT); bỏ edge bias bᵣ(xₑ); bỏ mặt nạ thời gian; bỏ nhánh R-GCN; bỏ masked label embedding.
- Gộp loại node thành một; gộp loại cạnh thành một — đo giá trị thật của tính dị loại.
- Phân tích theo nhóm: AUPRC theo bậc lift của node (trả lời RQ2, RQ4).
- Stress test: thêm cạnh đồng nhãn/dị nhãn tổng hợp với tỉ lệ tăng dần.
- Giải thích: phân bố dấu g theo meta-relation, đối chiếu với lift₊ đo ở Bước 0.
- Theo nguồn nhãn: AUPRC và hồ sơ heterophily riêng cho ScamSniffer và cho MulDiGraph/B4E.
- Theo thời gian: AUPRC theo từng tháng của tập test, thay cho cửa sổ ngoài thời gian đang hoãn.
- Ảnh hưởng của cạnh rác: so mô hình trên cạnh sạch và trên mọi cạnh (cạnh rác mang loại riêng).

## 7. Đánh giá tính khả thi

**Đánh giá chung: khả thi về kỹ thuật, rủi ro chính nằm ở novelty và dữ liệu, không ở tính toán.** Hai bản đề xuất gốc đều quá rộng cho một bài: hai tác vụ, sáu thành phần cần survey, một bộ dữ liệu mới, tái lập ba mô hình Ethereum và khoảng 20 baseline. Bản hợp nhất cắt về một tác vụ chính, một cơ chế chính và baseline hai tầng.

| Khía cạnh | Mức rủi ro | Bằng chứng | Biện pháp |
| --- | --- | --- | --- |
| Novelty | Cao | BPA-GNN đã làm dị nhãn trên Ethereum; PDHG, Xu et al., PhishEye đã làm dị loại; IGT4ETH (AAAI 2026) là Graph Transformer cho Ethereum | Định vị ở giao của bốn yếu tố (Mục 3); đóng góp đo lường C2 đứng độc lập; đọc toàn văn các bài trên trước tháng 12/2026 |
| Tính dị loại của dữ liệu | Cao | Nhãn Etherscan cho 95,2% node loại "account" | Loại node từ bytecode, chuẩn ERC, methodId; dị loại nằm chủ yếu ở loại cạnh |
| Thu thập dữ liệu | Trung bình | Etherscan API giới hạn tốc độ; export nhãn cần gói Enterprise | BigQuery crypto\_ethereum cho giao dịch; nhãn từ các tập công khai; thu hẹp cửa sổ thời gian; gói dùng thử hết hạn 02/2027 nên dữ liệu phải về máy trước 15/01/2027 |
| Heterophily có thật hay không | Trung bình | R-GCN đã đạt F1 0,81 — có thể heterophily không gây hại | Cổng quyết định sau Bước 0; kết quả âm tính vẫn là đóng góp C2 |
| Tái lập baseline Ethereum | Trung bình | KGBERT4Eth chưa bình duyệt, code ở link ẩn danh; ETH-GBERT có số liệu không nhất quán giữa bảng và văn bản | Kiểm tra code ngay tháng đầu; báo cáo ba con số; ghi chú khi không chạy được |
| Kỹ thuật | Thấp–trung bình | H2GB có sẵn HGSampling, HGT, masked label, type-specific FFN, cài qua PyPI | Viết mới SMRA, edge bias, mặt nạ thời gian (ước 2–3 tuần) |
| Tính toán | Thấp | H2GB chạy trên ogbn-mag và OAG với lấy mẫu đồ thị con | 1–2 GPU 24–48 GB đủ cho đồ thị 1–3 triệu node; tốn nhất là baseline ngôn ngữ |
| Thời gian | Trung bình | 9 tháng cho một bài đầy đủ | Mốc dừng ở Mục 8; tầng B baseline có thể bỏ |
| Nhãn lệch thời gian | Cao | Nhãn MulDiGraph/B4E gắn cờ từ các năm trước, cửa sổ là 2023; ScamSniffer không có ngày gắn cờ | Cohort seed theo tuổi tài khoản; báo cáo theo nguồn nhãn; tìm nguồn nhãn có ngày (nhóm Phish/Hack của Etherscan qua lịch sử commit) |
| Cạnh rác từ 2022 | Trung bình | Ngày thử 15/06/2023: 11,6% cạnh token bị đánh dấu rác | Đánh dấu không dùng nhãn; kiểm tra tay ≥ 90% chính xác; mở rộng chỉ qua cạnh sạch |
| Thiếu bộ SPN | Thấp | Tác giả không chia sẻ dữ liệu (11/2026) | Còn ba tập công khai cho RQ3; so với KGBERT4Eth trên SPN chỉ dùng số trong bài |

### Phản biện dự kiến và cách chuẩn bị

| Reviewer sẽ nói | Chuẩn bị sẵn |
| --- | --- |
| "Tổ hợp HGT + FAGCN + R-GCN, đóng góp gia tăng." | SMRA có động lực từ số đo Bước 0; ablation cho thấy lợi ích tập trung ở node lift thấp; nếu được, thêm mệnh đề CSBM |
| "Dị nhãn chỉ là hệ quả của mất cân bằng." | Class-adjusted homophily, label informativeness, lift₊; hai cận PU |
| "Thiếu baseline: PDHG, BPA-GNN, PhishTGL, IGT4ETH, LMAE4Eth." | Bảng tầng A/B; nêu rõ mô hình nào không có code |
| "Số của bạn thấp hơn ETH-GBERT (94,71 trên MulDiGraph)." | Chỉ ra trường tag=1 trong đầu vào; báo cáo có/không tag và ba con số |
| "Vì sao không dùng temporal GNN (TGN, TGAT)?" | Baseline TGN/TGAT ở tầng A; lập luận snapshot + mặt nạ nhân quả rẻ hơn và đủ cho dự đoán theo tài khoản |
| "Graph Transformer có cần không khi R-GCN đã tốt?" | So với nhánh R-GCN đơn lẻ; phân tích trường hợp chuyển tiền qua nhiều bước trung gian |
| "Dữ liệu không công bố được." | Công bố script BigQuery, danh sách địa chỉ và mốc thời gian; kiểm tra điều khoản của nguồn nhãn; ScamSniffer theo GPL-3.0, bộ poisoning theo CC BY-NC-ND 4.0, nên chỉ công bố script tái tạo |
| "Lớp âm của bạn có sạch không?" | Gọi là lớp không nhãn (PU); kiểm tra tay 200 seed không nhãn trong tập test; nnPU làm ablation |
| "Nhãn cũ có còn đúng với cửa sổ 2023 không?" | Cohort seed; kết quả theo nguồn nhãn; baseline chỉ dùng tuổi tài khoản |
| "Thiếu kiểm tra ngoài thời gian." | Chia inductive theo thời gian trong cửa sổ; AUPRC theo tháng; nêu rõ vì sao cửa sổ 2024 chưa làm được |

### Rủi ro vận hành (gộp từ bản chi tiết)

| Rủi ro | Dấu hiệu sớm | Phương án dự phòng |
| --- | --- | --- |
| Code KGBERT4Eth không chạy lại được | Repo thiếu file hoặc checkpoint; lệch hơn 5 điểm F1 so với paper | Báo số gốc kèm chú thích |
| Không đủ internal tx, token transfer | Dữ liệu thiếu hơn 20% | BigQuery `traces`; thu hẹp khoảng thời gian |
| Phần lớn contract không có nhãn | Hơn 50% contract rơi vào loại "khác" | Gom loại theo bytecode hoặc tập methodId |
| Không có metapath gom phisher | lift₊ ≈ 1 trên mọi metapath | (3) chuyển trọng tâm sang bộ lọc thông cao và thuộc tính cạnh |
| Heterophily không gây hại (H2 bị bác bỏ) | GNN đồng loại tốt đều ở mọi bậc lift | Chuyển trọng tâm sang C1 + C2, viết bài benchmark/phân tích |
| Công trình đối thủ ra trước | Preprint mới về Ethereum dị loại–dị nhãn | Theo dõi arXiv hàng tuần; dữ liệu và giao thức C1 vẫn giữ giá trị |

## 8. Kế hoạch, tài nguyên và venue

Kế hoạch 9 tháng, từ tháng 11/2026 đến tháng 7/2027, có ba cổng quyết định. Mỗi cổng trả lời một câu: đi tiếp theo hướng phương pháp, hay chuyển sang bài benchmark/phân tích (C1 + C2).

&#91;embedded content: lộ trình 9 tháng · 5 pha, 3 cổng\]

Cổng G2 (cuối tháng 4/2027) là điểm quyết định lớn nhất: nếu SMRA không vượt R-GCN và SHGN, dự án vẫn có bài từ C1 + C2 thay vì mất trắng.

**Tài nguyên tối thiểu:**

- Nhân lực: 1 người làm toàn thời gian + mentor họp hàng tuần; thêm 1 người hỗ trợ tái lập baseline nếu có.
- Tính toán: 1–2 GPU 24–48 GB; RAM 128 GB cho tiền xử lý đồ thị.
- Dữ liệu: tài khoản Google Cloud cho BigQuery. Chi phí tính theo dung lượng quét; luôn lọc theo cột thời gian đã phân vùng và xuất một lần ra Parquet. Đang dùng gói dùng thử (hết hạn 02/2027, budget alert 50.000 VND); ước tính khoảng 6 TB, tức $30–40 cho cửa sổ 2023.

**Venue** (lịch dưới đây suy từ các năm trước, cần kiểm tra trang chính thức):

| Venue | Hạn nộp dự kiến | Phù hợp với |
| --- | --- | --- |
| KDD 2027 chu kỳ 2 | Khoảng tháng 2/2027 ([ước tính](https://www.opencurious.com/ai-conference-deadlines/kdd-2027)) | Quá sớm cho bài phương pháp |
| CIKM 2027 | Thường tháng 5 | Bài C1 + C2 (resource/applied) nếu muốn công bố sớm |
| ICAIF 2027 | Thường tháng 8 | Bài đầy đủ, cộng đồng tài chính |
| KDD 2028 chu kỳ 1 | Thường cuối tháng 7 | Mục tiêu chính: ADS hoặc Research |
| WWW 2028 | Thường tháng 10 | Phương án dự phòng sau KDD |
| IEEE TIFS / TKDE | Không hạn | Bản mở rộng sau hội nghị |

## 9. Đối chiếu ba bản gốc

Bản chi tiết (ngày 29/10, có Bước 0) làm xương sống; bản ngắn gần như là tập con của nó; bản tóm tắt Kanezashi et al. cung cấp bài học về dữ liệu và cách đánh giá.

| Nội dung | Bản ngắn | Bản chi tiết | Bản tóm tắt bài báo | Bản hợp nhất |
| --- | --- | --- | --- | --- |
| Tuyên bố dị nhãn | Khẳng định | Giả thuyết, đo ở Bước 0 | Cần đo trực tiếp | Giả thuyết + hiệu chỉnh mất cân bằng (4 thước đo) |
| Novelty | Không nêu | "Giao của hai nhóm" | Không chỉ "thay RGCN bằng Transformer" | Giao của bốn yếu tố; ghi nhận BPA-GNN, PDHG, PhishEye |
| Loại node | Nhãn Etherscan | Nhãn Etherscan | 95,2% là "account" | Dữ kiện on-chain (bytecode, ERC, methodId) |
| Nguồn giao dịch | Etherscan API / XBlock | Etherscan API / XBlock | — | BigQuery crypto\_ethereum |
| Đặc trưng node | 26 đặc trưng dùng chung | Theo loại node | — | Theo loại node, tính lại trước t\* |
| Đóng góp phương pháp | (3) và (4) | (3) chính, (4) phụ | Edge-aware gating, xử lý thời gian | Một cơ chế: SMRA (có công thức) + mặt nạ nhân quả |
| Nhánh GNN (5) | Không có khởi điểm | R-GCN | R-GCN mạnh nhất | R-GCN, có bằng chứng từ Kanezashi et al. |
| Chọn thành phần | Trên validation | Trên dev set riêng | — | Dev set riêng (giữ) |
| Baseline | 9 mô hình | \~20 mô hình | GCN…RGCN | Hai tầng; thêm PDHG, TGN/TGAT, one-hot type |
| Thống kê | 5 seed | 5 seed + Wilcoxon | Nhiều seed, mean ± std | 10 seed; Wilcoxon theo (tập × seed) + bootstrap |
| Ngưỡng kỳ vọng | Bỏ đồ thị giảm ≥ 3 điểm F1 | ≥ 3 điểm so MLP/XGBoost | — | Giữ ≥ 3 điểm, đo bằng AUPRC và F1 |
| Câu hỏi mở về 1,1 / 1,6 | — | Chưa rõ tuyệt đối hay tương đối | — | Đã giải: điểm F1 tuyệt đối (1,07 và 1,61) |
| Deanonymization | Tác vụ phụ | Tác vụ phụ | — | Chỉ chạy nếu còn thời gian |
| Tên dữ liệu | "MultiGraph" | "MultiGraph" | — | MulDiGraph |

**Sửa lỗi thực tế đã kiểm chứng:** con số H2G-former 31,55 vs SHGN 31,66 trên IEEE-CIS-G là F1 và đúng; ETH-GBERT thực sự đưa trường tag vào đầu vào văn bản; KGBERT4Eth không so với GNN dị loại nào.

## Nguồn

**Đã mở và đối chiếu trong lần hợp nhất này:**

- [Kanezashi et al. — Ethereum Fraud Detection with Heterogeneous Graph Neural Networks](https://arxiv.org/abs/2203.12363)
- [Lin et al. — When Heterophily Meets Heterogeneity (H2GB), KDD 2025](https://arxiv.org/html/2407.10916v2) · [mã nguồn H2GB](https://github.com/junhongmit/H2GB/)
- [KGBERT4Eth](https://arxiv.org/html/2509.03860v1)
- [ETH-GBERT — Dynamic Feature Fusion for Blockchain Fraud Detection](https://arxiv.org/html/2501.02032v1)
- [LMAE4Eth](https://arxiv.org/html/2509.03939v1)
- [PDHG — Ethereum phishing detection via heterogeneous graph transformer (ESWA)](https://www.sciencedirect.com/science/article/abs/pii/S0957417425035341)
- [BPA-GNN — Both Homophily and Heterophily Matter (IEEE JETCAS 2023)](https://scholars.cityu.edu.hk/en/publications/both-homophily-and-heterophily-matter-bi-path-aware-graph-neural-/)
- [PhishEye / PhishTGL — Phishing Detection in Ethereum via Temporal Graph Contrastive Learning](https://www.alphaxiv.org/abs/2605.01207)
- [RAMA (NeurIPS 2026)](https://neurips.cc/virtual/2026/poster/154374)
- [Xu et al. — Illegal Accounts Detection on Ethereum Using Heterogeneous Graph Transformer Networks (ICICS 2023)](https://pure.bit.edu.cn/en/publications/illegal-accounts-detection-onethereum-using-heterogeneous-graph-t)
- [ATGraph (Sensors 2023)](https://www.mdpi.com/1424-8220/23/1/463)
- [Etherscan — Export Address Tags endpoint](https://docs.etherscan.io/api-reference/endpoint/exportaddresstags)
- [Google Cloud — Ethereum in BigQuery](https://cloud.google.com/blog/products/data-analytics/ethereum-bigquery-how-we-built-dataset) · [ethereum-etl schema](https://ethereum-etl.readthedocs.io/en/latest/schema/)
- [Lịch KDD 2027 (ước tính, không chính thức)](https://www.opencurious.com/ai-conference-deadlines/kdd-2027)

**Bổ sung 11/2026:**

- [Grover et al. — Fraud Dataset Benchmark and Applications (FDB)](https://arxiv.org/abs/2208.14417)
- [ScamSniffer — scam-database](https://github.com/scamsniffer/scam-database)
- [Tsuchiya et al. — Blockchain Address Poisoning Companion Dataset](https://kilthub.cmu.edu/articles/dataset/Blockchain_Address_Poisoning_Companion_Dataset_/29212703/1)
- [Kaggle — IEEE-CIS Fraud Detection](https://www.kaggle.com/competitions/ieee-fraud-detection/data)

**Chưa đọc được toàn văn — cần đọc trước khi viết:** [IGT4ETH (AAAI 2026)](https://ojs.aaai.org/index.php/AAAI/article/view/39536); [Heterophily-Aware Graph Learning for Ethereum Phishing Detection (SSRN)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6060615); [LETAGNN (ESWA 2026)](https://www.sciencedirect.com/science/article/abs/pii/S0957417426024371) — cùng dùng nhãn và thời gian, có thể trùng với masked label embedding + mặt nạ thời gian.

**Tài liệu nền tảng có trong hai bản gốc** (không mở lại lần này): BERT4ETH (WWW 2023), HGT (WWW 2020), R-GCN, Simple-HGN, FAGCN, BWGNN, GHRN, CARE-GNN, PC-GNN, H2-FDetector, FraudGT (ICAIF 2024), Multi-GNN (ports, ego-ID), UniMP, GOAT, Gophormer, nnPU; Lim et al. 2021 (class-adjusted homophily), Platonov et al. 2023 (label informativeness), Ma et al. 2022 (Is homophily a necessity?).
