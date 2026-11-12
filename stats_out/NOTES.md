# Quy ước tính số liệu (compute_stats.py)

- **#Nodes (types) / #Edges (types)**: như Table 1 của H2GB. Số cạnh đếm cả đa cạnh (mỗi giao dịch
  là một cạnh). Nếu không có `edge_type`, số kiểu cạnh = số cặp (kiểu nguồn, kiểu đích) khác 0
  (cách của Kanezashi et al.).
- **#C (ratio)**: số lớp; với bài toán nhị phân ghi tỷ lệ lớp đa số : lớp thiểu số như H2GB.
- **H_edge, H_node, H_adj**: tính trên đồ thị vô hướng đơn (bỏ đa cạnh, bỏ self-loop) cảm sinh bởi
  các node đã gán nhãn, bỏ qua kiểu node/cạnh. H_adj = 1 − ((1 − H_edge) − Σ_k (D_k/2|E|)²) /
  (1 − Σ_k (D_k/2|E|)²), trong đó D_k là tổng bậc của các node lớp k (công thức Table 2 H2GB).
  H_adj có thể > 1.
- **MLH, H²**: trung bình (và max) của H_edge, H_adj trên các đồ thị cảm sinh từ metapath có hướng
  độ dài 2 A −R1→ B −R2→ C, với A, C là kiểu node nhiệm vụ (mặc định: các kiểu có node nhãn dương;
  đổi bằng `--task-types`). Quan hệ là bộ ba chuẩn tắc (src_type, edge_type, dst_type), cạnh đã khử
  trùng lặp; cạnh cảm sinh (u, w) yêu cầu u ≠ w và cả hai đầu mút có nhãn.
  - chế độ `exact`: cạnh (u, w) có mặt nếu tồn tại ít nhất một đường đi (đúng định nghĩa H2GB).
  - chế độ `paths`: mỗi đường đi đóng góp một cạnh (trọng số theo số đường đi) — xấp xỉ, chi phí O(|E|),
    dùng khi số đường đi vượt `--max-pairs`. Cột `mode` cho biết chế độ đã dùng.
  - với đồ thị đồng nhãn chỉ có một metapath node→node→node, nên H² = H_adj trên đồ thị 2-hop.
  - mọi metapath của một dataset dùng CHUNG một chế độ (exact chỉ khi mọi metapath ≤ `--max-pairs`).
- **Entropy kiểu node**: entropy Shannon của phân bố kiểu node chia cho log(T); 0 với đồ thị đồng nhãn.
- **Entropy quan hệ** (`rel_entropy`, trục hoành của dataset_map): entropy của phân bố cạnh theo quan
  hệ chuẩn tắc (kiểu nguồn, kiểu cạnh, kiểu đích), chia cho log(số quan hệ khác 0). Đo dị loại ở mức
  cạnh; có ý nghĩa hơn entropy kiểu node khi gần như mọi node cùng một kiểu.
- **lift_pos_neighbor** (node_types.csv): tỷ lệ láng giềng là node dương của các node kiểu t, chia cho
  tỷ lệ chung trên toàn đồ thị. >1: kiểu t hay nối với phisher hơn trung bình.
- **Split chẩn đoán rò rỉ** (`temporal_edge_splits.csv`): cắt theo phân vị của `edge_time`. Node
  "active" trong split nếu có ít nhất một cạnh trong split. `pct_nodes_seen_in_train` = % node active
  ở split đó đã active ở train (vấn đề rò rỉ minh họa ở Figure 4 của Kanezashi et al.).
- **Split inductive** (`inductive_splits.csv`, Mục 6.2 của đề xuất): node xếp theo thời điểm cạnh đầu
  tiên (hoặc `node_time` với `--node-time-source node_time`), cắt theo phân vị số node (mặc định
  70/10/20); mỗi node thuộc đúng một tập. `usable = NO` khi val/test có ít hơn `--min-pos` node dương.
  `edges_available_at_end` = số cạnh có t ≤ thời điểm cuối của split (đồ thị được phép dùng).

## Bước 0 (step0_measures.csv, table3_step0, g0_summary.md)

Mọi số đo tính từ ma trận Nsym[k,l] = số đầu mút cạnh lớp k có láng giềng lớp l (mỗi cạnh vô hướng
đếm hai lần), trên (a) toàn đồ thị bỏ kiểu (đơn, vô hướng, không self-loop) và (b) đồ thị cảm sinh từ
từng metapath độ dài 2 (cùng định nghĩa như H²).
- **H_adj**: như H2GB. ≈1 nghĩa là trộn nhãn ngang ngẫu nhiên; <1 đồng nhãn; >1 dị nhãn.
- **h_class** (Lim et al. 2021, class-insensitive homophily): (1/(C−1)) Σ_k max(0, h_k − |C_k|/n), với
  h_k = Nsym[k,k]/D_k và |C_k|/n là tỷ lệ lớp k trong các node của phạm vi. 0 = không đồng nhãn.
- **LI** (Platonov et al. 2023, label informativeness theo cạnh): I(y_u; y_v)/H(y_v)
  = 2 − H(Nsym/2|E|) / H(D/2|E|). 0 = nhãn láng giềng không cho thông tin gì về nhãn node.
- **lift₊ theo bậc** (`lift_deg`): (Nsym[+,+]/D₊) / (D₊/2|E|) — tỷ lệ láng giềng dương của các node
  dương so với kỳ vọng theo mô hình cấu hình (giữ bậc). >1: phisher gom lại.
- **lift₊ theo node** (`lift_node`): trung bình trên các node dương của (số láng giềng dương / bậc),
  chia cho tỷ lệ node dương trong phạm vi.
- **Cận PU**: `labeled` = chỉ node có nhãn; `benign` = node không nhãn coi là âm tính. `benign*` =
  dataset không có node không nhãn (nhãn gốc đã coi mọi node không nhãn là âm tính), chỉ có một cận.
- **CI 95%**: bootstrap theo node (Poisson, `--n-boot` lần); mỗi node mang theo toàn bộ ego của nó.
  CI phản ánh độ bất định do mẫu node, không do cấu trúc đồ thị.
- **Null / p**: hoán vị nhãn giữa các node trong phạm vi (tách theo kiểu node), giữ nguyên cấu trúc
  và bậc (`--n-perm`, `--n-perm-metapath` lần). `_null` = trung bình null; `_p` = p hai phía.
  Đây là phép thử "dị nhãn có vượt mức do mất cân bằng lớp tạo ra không".
- **Biến thể `deg<=K`** (với `--hub-cap K`): bỏ mọi cạnh chạm node có bậc > K, để kiểm tra kết quả
  không do vài hub chi phối.
- **Metapath trong Bước 0** mặc định có thêm quan hệ ngược (`rev_…`), để bắt được mẫu
  account → X ← account (nhiều phisher cùng gửi tiền vào một sàn). Bảng 2 (H²) giữ cách cũ, chỉ theo
  chiều cạnh, trừ khi có `--add-reverse`. `--step0-directed` tắt quan hệ ngược ở Bước 0.
- **g0_summary.md**: metapath "gom phisher" = lift₊ theo node có CI dưới > 1, lớn hơn null, và
  p < 0.05. Không dùng lift₊ theo bậc làm tiêu chí vì nó bị chặn trên bởi 2|E|/D₊ khi phisher chiếm
  phần lớn bậc. "Khác biệt giữa các meta-relation" = CI của LI hoặc h_class giữa hai metapath không
  chồng nhau. Đây là tín hiệu để thảo luận ở cổng G0, không thay cho đánh giá của nhóm.
