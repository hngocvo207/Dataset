# RUNBOOK_paper — đưa EthHG tới bản nộp, bắt đầu 17/12/2026

File này là chỉ dẫn cho Claude Code chạy trên server có đồ thị EthHG. Đọc hết file trước khi làm bước đầu tiên.

| Mục | Nội dung |
|---|---|
| Mục tiêu | Có bản thảo nộp được trong khoảng **18–22/01/2027** |
| Nơi nộp dự kiến | *Blockchain: Research and Applications* (không có hạn cứng); ECML PKDD 2027 là phương án hội nghị |
| Thư mục làm việc | `Dataset/EthHG/`, nhánh `paper-v1` |
| Trần BigQuery | **5 TB** cho toàn bộ runbook này |
| Người quyết định | Chủ dữ liệu (gọi là **USER**). Claude không đóng vai mentor trong runbook này |

## 1. Bối cảnh tối thiểu

- EthHG v1: đồ thị Ethereum 2023, 2.671.855 node, 513.324.872 cạnh sạch, 2.531 seed phish, 253.100 seed không nhãn (PU).
- 98,7% seed phish đến từ ScamSniffer. Danh sách này không thêm địa chỉ nào sau 02/12/2023.
- Nguồn nhãn thứ hai: repo `blocksecteam/DaaS_dataset` (6.087 affiliate, 56 operator, 1.910 contract, 87.077 mã giao dịch; 03/2023–04/2025). Chưa thấy giấy phép.
- Script `scripts/21_cross_source.py` đã chạy ngày 16/12. Kết quả ở `qc/21_cross_source.{json,md}`, điểm từng ví ở `graph/v1/xsource/scores.parquet`.

Kết quả khoảng test của lần chạy đó, train trên ScamSniffer:

| Mô hình | Test | Nền | AUROC | Recall ở FPR 1% |
|---|---|---|---:|---:|
| LightGBM | ScamSniffer (498) | U1 | 0,809 | 0,430 |
| LightGBM | DaaS (373) | U2 | 0,853 | 0,359 |
| GraphSAGE | ScamSniffer (498) | U1 | 0,889 | 0,683 |
| GraphSAGE | DaaS (373) | U2 | 0,971 | 0,617 |
| Chỉ bậc | DaaS (373) | U2 | 0,777 | 0,016 |

**Quy tắc "che".** Seed có đủ cạnh trong cửa sổ; node ngoài seed chỉ có cạnh tới node khác trong đồ thị. Mọi phép so giữa seed và node ngoài seed phải dùng cùng quy tắc quan sát của script 21: chỉ giữ cạnh tới `nb` khi `nb` là seed khác, hoặc `nb` kề ít nhất một seed khác.
Nhóm nền: U1 = seed không nhãn (đi với ScamSniffer); U2 = EOA ngoài seed (đi với DaaS).

**Câu hỏi của bài báo.** Cho một danh sách đen không đầy đủ và lịch sử giao dịch tới thời điểm t, xếp hạng các ví chưa bị gắn nhãn để tìm phisher bị bỏ sót, càng sớm càng tốt.

## 2. Cách Claude làm việc

**Tự làm, không cần hỏi:** viết script, chạy truy vấn cục bộ, train mô hình, dry-run BigQuery, commit vào nhánh `paper-v1`, ghi nhật ký. Không dừng để hỏi những việc đã có trong file này. Khi một luồng phải chờ USER, chuyển ngay sang luồng khác.

**Phải dừng và hỏi USER:**

1. Trước khi chạy thật nhóm truy vấn BigQuery đầu tiên (báo tổng dry-run), và mỗi khi dự kiến tổng vượt 5 TB hoặc một file vượt 2 TB.
2. Trước khi push, gộp vào `main`, xóa dữ liệu, hoặc tạo tài nguyên tính phí khác.
3. Ở các cổng G1–G4 nếu kết quả rơi vào nhánh "dừng".
4. Trước mọi bước công khai: đưa dữ liệu lên Zenodo, gửi thư, nộp bài. USER tự bấm nút công bố.

**Không bao giờ:**

- Sửa `config_main.yaml`, các file `maps/` đã đóng băng, hoặc các bảng `ethhg_main.*`, `ethhg_shared.*`.
- Đổi ngưỡng ở Mục 3 sau khi đã thấy kết quả.
- Điền thay USER cột kết luận khi soát nhãn, hoặc cho USER xem nhãn nguồn trước khi soát xong.
- Đưa danh sách DaaS, danh sách poisoning, file đáp án soát nhãn, khóa hoặc token lên git. Repo đang công khai.
- Dùng tập test để chọn tham số. Mọi lựa chọn chỉ dựa vào train và val.
- Viết số liệu vào bài mà không có file trong `qc/` tạo ra số đó. Kết quả xấu vẫn phải ghi.

**Sau mỗi bước:** cập nhật bảng ở Mục 11, thêm một dòng vào `PROCESS_LOG_EthHG.md` (bắt đầu từ số tiếp theo), commit. Báo USER tối đa 5 dòng: làm được gì, con số chính, có gì bất thường, bước kế tiếp.

## 3. Ngưỡng chốt trước (USER xác nhận ở bước P0, sau đó không đổi)

| Cổng | Phép đo | Đi tiếp | Thu hẹp tuyên bố | Dừng |
|---|---|---|---|---|
| **G1** | GraphSAGE, DaaS mức L2 (Mục 5), nền U2 cùng mức L2, recall ở FPR 1% | ≥ 0,30 | 0,10 – 0,30 | < 0,10: bỏ câu "tìm phisher bị bỏ sót" |
| **G2** | Mô hình tốt nhất trừ mô hình chỉ-bậc ở mốc 1 ngày, AUROC, tập val | Cận dưới 95% > 0,05 | Chỉ đạt ở mốc 7 ngày | Không đạt cả ở 7 ngày: bỏ phần phát hiện sớm |
| **G3** | Số EOA DaaS mới trong cửa sổ 2024 | ≥ 300 | 150 – 299 | < 150: không dựng cửa sổ 2024 |
| **G4** | Tỉ lệ phish được USER xác nhận, trong các ca có kết luận | ≥ 80% | 65 – 80% | < 65%: không công bố nhãn như nhãn sạch |

Nhóm có dưới 50 phish thì ghi "chưa kết luận", không ghi "đạt" hay "không đạt".

## 4. P0 — Chuẩn bị (17/12, nửa ngày)

1. `git checkout -b paper-v1`. Commit `scripts/21_cross_source.py` và `qc/21_cross_source.*` nếu chưa có.
2. Ghi phần cứng: `nproc`, `free -g`, `df -h`, `nvidia-smi`. Không có GPU thì giảm số lần lặp của mô hình nặng, không bỏ LightGBM và GraphSAGE.
3. **Sao lưu.** Kiểm tra bản xuất trong bucket GCS còn đủ không (so số file và dung lượng với `manifest.json`). Bản này sẽ mất khi gói dùng thử hết hạn, nên hỏi USER nơi lưu thứ hai rồi sao chép và so checksum.
4. **BigQuery.** Nhờ USER mở trang Billing, đọc ngày hết hạn chính xác và số tín dụng còn lại. Ghi vào nhật ký. Mọi việc ở P3 phải xong trước ngày đó ít nhất 10 ngày.
5. Trình bảng Mục 3 để USER xác nhận. Lưu thành `qc/22_prereg.json` và commit **trước** khi chạy P1.
6. Soạn thư xin phép nhóm tác giả DaaS (`docs/mail_daas.md`) để USER gửi ngay hôm nay. Hỏi ba việc: được dùng để đánh giá không, được phát hành lại không, và giấy phép là gì.

**Xong khi:** có `qc/22_prereg.json`, có bản sao lưu thứ hai hoặc lịch sao lưu, thư đã tới tay USER.

## 5. P1 — Tách ví DaaS và kiểm tra nhóm 107 ví (17–18/12)

Viết `scripts/22_disjoint.py`. Chỉ dùng điểm có sẵn trong `scores.parquet`, không train lại.

**5.1. Ba mức tách**, tính từ `graph/v1/g0/edges_dedup.parquet` (bỏ cạnh rác, chỉ cạnh có `ts` ≤ t\* test):

- **L0:** mọi ví, như lần chạy 16/12.
- **L1:** bỏ ví có chung với phish train một node nằm trong danh sách contract hoặc operator của DaaS.
- **L2:** bỏ ví kề trực tiếp một phish train, hoặc có chung với phish train bất kỳ láng giềng nào thuộc loại `eoa` hay `contract_other` và có không quá 5.000 láng giềng khác nhau.

"Phish train" là seed ScamSniffer ở khoảng train. Áp dụng **cùng một bộ lọc** cho phish và cho nhóm nền; nếu chỉ lọc phish thì kết quả bị lệch. Làm cho cả DaaS (nền U2) và ScamSniffer (nền U1).

Với mỗi mức, báo: số ví còn lại, bậc trung vị, AUROC, AUROC khớp bậc, AUPRC quy về 1:100, recall ở FPR 1%, khoảng tin cậy 95%. Dùng lại hàm `measure` của script 21.

**5.2. Nhóm 107 ví.** Hai địa chỉ trung tâm:

```
0xb613db4e13ed468dfcf88d269a0af3d7a4df1ef5
0x7dbffd0aaff69c5967fa04dcdce5553fbcc11ec3
```

```sql
WITH s AS (SELECT * FROM 'graph/v1/xsource/scores.parquet' WHERE win='test' AND deg_mask>0),
c AS (SELECT DISTINCT pos FROM 'qc/09q_pos_shared_nb_ethhg_main.json' WHERE nb LIKE '0xb613db4e%'),
u AS (SELECT quantile_cont(sage_SS, 0.99) t FROM s WHERE grp='U1')
SELECT c.pos IS NOT NULL AS cum_b613, count(*) so_vi, median(deg_mask) bac,
       avg((sage_SS > u.t)::INT) recall_fpr1, median(sage_SS) diem
FROM s CROSS JOIN u LEFT JOIN c ON c.pos = s.address
WHERE s.grp='SS' GROUP BY 1;
```

Trả lời bốn câu, mỗi câu kèm số:

1. Các ví này có cùng mẫu giao dịch không (nhận từ `0x7dbf…`, chuyển tới `0xb613…`, cùng số tiền, cùng ngày)?
2. Bỏ nhóm này thì AUROC và recall trên ScamSniffer thay đổi bao nhiêu?
3. Trong train có ví cùng nhóm không, và bao nhiêu?
4. Hai địa chỉ trung tâm là ví cá nhân, ví dịch vụ hay ví gom tiền? Nêu bằng chứng, không đoán.

**5.3. Định nghĩa băng dùng cho cả bài.** Nối hai phish khi chung ít nhất 2 láng giềng thỏa điều kiện L2, rồi lấy thành phần liên thông. Ví không nối với ai là một băng riêng. Từ đây mọi bảng phải có thêm **recall trung bình theo băng**, và khoảng tin cậy bootstrap lấy mẫu theo băng (1.000 lần).

**Ra:** `qc/22_disjoint.json`, `qc/22_disjoint.md`, `graph/v1/xsource/gangs.parquet`. **Cổng G1.**

## 6. P2 — Phát hiện sớm và baseline (18–24/12, song song với P3)

**6.1. Phát hiện sớm: `scripts/23_early.py`.**

- Chỉ dùng ví có `first_seen_global` từ **01/01/2023**. Đồ thị không có những giờ đầu của ví năm 2022.
- Gốc thời gian `t0` = cạnh sạch đầu tiên của ví, tính từ bảng cạnh đầy đủ (`ends.duckdb`), không dùng bảng đã khử trùng.
- Mốc quan sát `h` ∈ {1 giờ, 1 ngày, 7 ngày, 30 ngày}. Tại mốc `h`, chỉ dùng cạnh có `ts ≤ t0 + h`.
- Một ví chỉ được tính ở mốc `h` khi `t0 + h` ≤ t\* của tập chứa nó. Báo số ví còn lại ở mỗi mốc, và giữ thêm một bảng trên tập ví chung cho cả bốn mốc.
- Với GNN, điều kiện `ts ≤ t0 + h` áp dụng cho **cả hai bước** lấy láng giềng.
- **Không dùng `f18_<tập>.parquet` làm đặc trưng láng giềng**, vì file đó tính tại t\* nên chứa thông tin sau `t0 + h`. Tính ảnh chụp đặc trưng cuối mỗi tháng và lấy ảnh của tháng liền trước `t0`.
- Riêng DaaS: báo tỉ lệ ví bị phát hiện **trước** giao dịch chia tiền đầu tiên của chúng, và khoảng thời gian sớm hơn.

**6.2. Đặc trưng dạng bảng.** Ngoài 18 đặc trưng cũ, tính theo từng loại cạnh × chiều: số lần, tổng ETH, số đối tác khác nhau. Không dùng `ntype` của láng giềng ở bản chính; để nó vào ablation theo `maps/feature_policy.csv`.

**6.3. Baseline: `scripts/24_baselines.py`.**

| Nhóm | Mô hình |
|---|---|
| Mốc tối thiểu | Chỉ bậc, chỉ tuổi |
| Dạng bảng | Logistic regression, LightGBM, LightGBM có thêm đặc trưng láng giềng, MLP |
| Đồ thị | GraphSAGE, R-GCN, HGT |
| Thời gian | TGAT hoặc TGN (chọn một) |

- Train trên **toàn bộ** tập train, mọi nguồn nhãn. Bỏ 12 seed không nhãn có trong danh sách DaaS.
- Mỗi mô hình cùng ngân sách: 20 cấu hình, chọn theo AUPRC trên val, rồi 5 lần chạy với seed ngẫu nhiên khác nhau.
- Đóng băng cấu hình vào `qc/24_frozen.json` và commit **trước** khi chấm test. Mỗi mô hình chỉ chấm test một lần.
- Báo: AUROC, AUROC khớp bậc, AUPRC ở 1:100, recall ở FPR 1% và 0,1%, precision@100, precision khi quy về tỉ lệ thật (trọng số 137,8 cho mỗi ví không nhãn), recall theo băng.
- Ablation bắt buộc: bỏ loại cạnh; bỏ từng nhóm cạnh; thêm cạnh rác; bỏ thời gian; LightGBM có và không có đặc trưng láng giềng.

**Ra:** `qc/23_early.*`, `qc/24_baselines.*`. **Cổng G2.** Nếu hết giờ, cắt theo thứ tự: mô hình thời gian, HGT, MLP. Không cắt ablation.

## 7. P3 — Cửa sổ 2024 trên BigQuery (18–27/12, song song với P2)

Mục đích: tập test ở thời kỳ khác, nhãn từ DaaS. Không dựng lại đồ thị 2023.

**7.1. Chọn cửa sổ (khoảng 0,15 TB).** Viết `sql/10a_daas_tx.sql`: nối mã giao dịch DaaS với `transactions` trong 03/2023–04/2025, chỉ đọc các cột `hash`, `block_timestamp`, `from_address`, `to_address`. Nạp danh sách DaaS vào bảng ở dataset mới `ethhg_shared_v2`.

Quy tắc chọn, chốt trước: cửa sổ **3 tháng liên tiếp** nằm trong 01/01/2024–31/12/2024, có nhiều EOA DaaS xuất hiện lần đầu nhất; bằng nhau thì lấy cửa sổ muộn hơn. Giới hạn 31/12/2024 để nhãn có ít nhất 3 tháng để chín. **Cổng G3.**

**7.2. Cấu hình.** Tạo `config_oot2024q.yaml` từ `config_oot2024.yaml`, chỉ đổi:

| Khóa | Giá trị |
|---|---|
| `dataset` | `ethhg_oot2024q` |
| `shared` | `ethhg_shared_v2` |
| `T0`, `T1` | Cửa sổ đã chọn |
| `COHORT_START` | `T0` − 12 tháng |
| `EXCLUDE_TABLE` | Giữ `…ethhg_main.seeds` |
| `N_NEG` | Điền sau `05a` = 100 × số seed dương |

Sao chép sang `ethhg_shared_v2` các bảng `token_whitelist`, `entity_labels`, `method_groups`, `contract_clusters`, và tạo bảng `labels` mới gồm nhãn cũ cộng DaaS. `fake_tokens` phải **tính lại** cho cửa sổ mới, không sao chép. Nhờ dataset riêng, các bảng đã đóng băng không bị ghi đè.

Lưu ý: `05a` và `09f` xếp mọi chuỗi nguồn có chữ `scamsniffer` vào nhóm `scamsniffer`. Sau khi tải về, tính lại nhóm nguồn để tách DaaS, ScamSniffer và cả hai.

**7.3. Thứ tự chạy.** Dry-run cả nhóm trước; gửi tổng cho USER rồi mới chạy. Chạy từng file, kiểm tra mã thoát, không dùng chuỗi chạy nền.

| Nhóm | File |
|---|---|
| a | `00_schema`, `03a_fake_candidates`, `03a_fake_tokens`, `03b_token_events`, `03c_ev_window`, `03d_junk_tx`, `03e_ev_clean` |
| b | `04a_contract_addrs`, `04b_addr_activity`, `04d_first_active` |
| c | `05a_count_pos`, điền `N_NEG`, `05b_seeds`, `06a_hop1`, `06b_hop2`, `06c_scale_qc` |
| d | `07a_e_tx`, `07b_e_internal`, `07c_e_token`, `07d_e_poison`, `07e_e_junk`, `07g_deg_junk` |
| e | `08a_contract_info`, `08e_impl_info`, `08b_first_seen`, `09c_token_meta`, `09d_nodes`, `09e_edges`, `09f_labels`, `09q_qc` |
| f | `09g_export_*`, rồi tải về |

- Trước khi chạy, đọc `FROM`/`JOIN` của từng file để xác nhận đủ bảng phụ thuộc.
- Mọi lệnh thêm `--config config_oot2024q.yaml --max-gb 2000`. Điền `N_NEG` bằng `scripts/set_n_neg.py --config config_oot2024q.yaml`.
- `04c` không cần, vì tuổi ví lấy từ `04d`.
- `04d` đọc toàn bộ lịch sử nên là file đắt nhất (1,4 TB ở lần trước, lần này sẽ hơn).
- Ước tính cả P3: **3–4 TB, khoảng 18–23 USD** trước khi trừ phần miễn phí (tính từ `manifest.json`, các file theo cửa sổ nhân 3/12). Con số chính thức là dry-run.
- Phương pháp và ngưỡng lọc rác giữ nguyên như 2023. Báo tỉ lệ rác và kiểm tay 50 cạnh rác để xem quy tắc còn đúng không.
- Nhãn poisoning chỉ phủ tới 30/06/2024; ghi vào phần giới hạn nếu cửa sổ nằm sau mốc đó.

**7.4. Ở server.** Đặt tại `graph/oot24/` (đã nằm trong `.gitignore`) theo đúng cấu trúc cũ để dùng lại script 13 và 14:

```
graph/oot24/graph/v1/main/{nodes,edges_clean,edges_junk,labels,split,features}
graph/oot24/{qc,maps,scripts}
```

Tải bằng `gcloud storage rsync`, thư mục đích phải có sẵn. Kiểm tra số dòng so với `09q_qc`, khóa trùng = 0, không có cạnh ngoài cửa sổ, 0 seed trùng với seed 2023.

Hai script cũ gắn cứng với cửa sổ 2023, cần bản sao có chỉnh sửa trong `graph/oot24/scripts/`:

- `09h_verify_parquet.py` đọc `config_main.yaml`: đổi sang `config_oot2024q.yaml`.
- `12_split.py` gắn cứng mốc 09/2023: thay bằng bản chỉ có một tập `test`, gồm mọi seed, với t\* = `T1` − 1 giây.

**7.5. Chấm điểm.** Áp các mô hình đã đóng băng ở P2, **không train lại, không chỉnh**. Thêm một mô hình train trên nửa đầu 2024 làm mốc trên. Báo mức giảm từ 2023 sang 2024 theo từng nguồn nhãn và theo băng.

**Ra:** `config_oot2024q.yaml`, `qc/*_ethhg_oot2024q.json`, `qc/25_oot24.*`.

## 8. P4 — Soát nhãn bằng người (18/12–04/01, USER làm)

Hướng dẫn cho người soát là tài liệu *Hướng dẫn gán nhãn địa chỉ Ethereum cho người mới*. Claude chỉ chuẩn bị và tổng hợp.

1. **Lấy mẫu** bằng `scripts/26_audit_sample.py`, hạt giống cố định:

| Nhóm | Số ví | Cách lấy |
|---|---:|---|
| Phish ScamSniffer, tập test | 70 | Phân tầng theo băng, tối đa 5 ví mỗi băng |
| DaaS | 30 | Ngẫu nhiên trong số dùng ở P1 |
| Không nhãn, ngẫu nhiên | 100 | Tập test |
| Không nhãn, điểm cao nhất | 50 | Theo mô hình tốt nhất trên val; báo riêng |

2. Trộn ngẫu nhiên và chia thành lô 25 ví: `audit/batch_XX.csv`, chỉ có địa chỉ và các cột trống. Đáp án lưu **ngoài repo**, commit mã SHA-256 của nó.
3. USER tập với 3 ví dụ trong hướng dẫn, rồi soát mỗi ngày 1 lô (khoảng 5 giờ).
4. **Người thứ hai** soát độc lập 50–100 ví. Không có ai thì USER soát lại 50 ví sau ít nhất 7 ngày, không xem kết quả cũ, và bài phải ghi đây là mức nhất quán của một người.
5. Claude tính: tỉ lệ đúng kèm khoảng Clopper–Pearson, Cohen's kappa, danh sách ca lệch. Claude có thể gán nhãn trong một phiên riêng không thấy đáp án; kết quả này báo riêng, không gọi là người gán nhãn.
6. Báo tỉ lệ KHÔNG RÕ. Không loại nhóm này một cách im lặng.

**Ra:** `qc/26_audit.json`. **Cổng G4.**

## 9. P5 — Phát hành dữ liệu (28/12–05/01)

1. Gói **Lite**: seed, láng giềng một bước, cạnh đã khử trùng, đặc trưng tại t\*, chia tập, băng, mã nạp dữ liệu. Phải chạy được trên một máy 32 GB RAM.
2. Gói đầy đủ: Zenodo mặc định cho 50 GB và 100 file mỗi bản ghi, có thể xin tăng. Bản 129 GB cần gộp file và xin hạn mức; chưa được thì công bố Lite cùng script tái tạo.
3. **Giấy phép.** Lập bảng nguồn → giấy phép → được phát hành lại hay không. Mặc định:
   - Danh sách poisoning: không phát hành.
   - DaaS: chỉ phát hành script nối, cho tới khi tác giả đồng ý bằng văn bản.
   - ScamSniffer: GPL-3.0, ghi nguồn và commit `9b076e5`; USER hỏi bộ phận pháp lý của trường.
4. Viết datasheet, metadata Croissant, `README`, `LICENSE`, và một lệnh chạy lại bảng chính.
5. **Thử trên thư mục sạch:** tải gói Lite, chạy lệnh đó, so với `qc/24_baselines.json`, lệch không quá 0,005.
6. Claude tạo **bản nháp** và đặt trước DOI. USER kiểm tra rồi tự bấm Publish, vì file của bản ghi đã công bố gần như không đổi được.

## 10. P6 — Viết bài (02–17/01) và nộp (18–22/01)

1. Claude dựng trước: dàn ý, mọi bảng và hình sinh từ `qc/`, và `paper/claims.csv` với các cột *tuyên bố, file nguồn, khóa, giá trị*. Câu nào không có dòng trong file này thì không được vào bài.
2. USER viết phần chữ. Claude góp ý, kiểm tra số liệu, kiểm tra trích dẫn có thật bằng cách mở từng bài.
3. Bắt buộc so sánh với: PhishEye, DaaS (IMC 2025), PTXPhish, TxPhishScope, BERT4ETH, MulDiGraph và các bài phát hiện phishing giai đoạn sớm. Không viết "đầu tiên" nếu chưa rà tài liệu có ghi lại truy vấn.
4. Phần giới hạn phải có: nhãn PU, ScamSniffer chiếm đa số, số người soát nhãn, DaaS không độc lập hoàn toàn với ScamSniffer, chỉ Ethereum, và vai trò của AI trong thu thập và phân tích.
5. Trước khi nộp, USER đọc hướng dẫn tác giả của tạp chí: ẩn danh, khai báo AI, yêu cầu dữ liệu, độ dài. Nếu phản biện kín hai chiều thì bỏ tên, link GitHub và DOI lộ danh tính khỏi bản thảo.
6. Cho một phiên Claude mới, chưa đọc gì, phản biện bản thảo như reviewer khó tính. Sửa rồi mới nộp.
7. Chỉ nộp **một nơi** tại một thời điểm.

**Mốc 08/01:** nếu P1–P5 đã xong và dữ liệu đã công khai, USER có thể cân nhắc track Datasets & Benchmarks của KDD 2027 (tóm tắt 18/01, bài 25/01). Bài bị từ chối ở đó không được nộp lại kỳ kế tiếp của track.

## 11. Bảng tiến độ (Claude cập nhật)

| Bước | Hạn | Ai làm | Trạng thái | Kết quả chính |
|---|---|---|---|---|
| P0 Chuẩn bị, chốt ngưỡng | 17/12 | Claude + USER | ◐ | 22/12: `qc/22_prereg.json` bản CHỐT đã commit (USER trả lời 6 mục). Còn chờ mentor: khoảng tham số câu 10, ngưỡng G3 câu 15. Chưa có bản sao lưu ngoài server |
| P1 Tách DaaS, nhóm 107 ví → G1 | 18/12 | Claude | ☑ | 22/12: G1 = 0,356 (sage_SS, 101 DaaS ở L2, nền U2) → **đi tiếp** theo ngưỡng chốt trước; CI theo băng [0,073; 0,447], theo operator [0,233; 0,429]; recall TB theo băng 0,158. Phân tích sau: 61/101 ví nằm trong một băng có 770 phish train (recall 0,49), ngoài băng đó 6/40 = 0,15 (chưa kết luận). `qc/22_disjoint.*` |
| P2a Phát hiện sớm → G2 | 22/12 | Claude | ☑ | 23/12: G2 **đi tiếp**: mốc 1 ngày GraphSAGE − chỉ-bậc = 0,392 AUROC, CI theo băng [0,349; 0,485] (val). DaaS: 30/132 ví bị phát hiện trước giao dịch chia tiền đầu tiên. `qc/23_early.*` |
| P2b Baseline và ablation | 24/12 | Claude | ◐ | Bậc và tuổi trên split chính thức: `qc/24a_baselines_min.*` (bậc: AUROC test 0,718) |
| P3a Chọn cửa sổ 2024 → G3 | 19/12 | Claude | ◐ | Thử Routescan trên 100 địa chỉ DaaS: 100/100 thành công, 0 lần thử lại, ước 13,8 giờ cho 6.143 địa chỉ; 11/11 khớp `first_seen_global` tới phút (`qc/25a_routescan_probe.json`). Chưa chạy BigQuery |
| P3b Dựng và tải cửa sổ 2024 | 27/12 | Claude, USER duyệt chi phí | ☐ | |
| P3c Chấm điểm trên 2024 | 30/12 | Claude | ☐ | |
| P4 Soát nhãn → G4 | 04/01 | **USER**, người thứ hai | ◐ | 23/12: đợt 1 sẵn sàng, 211 ví / 9 lô trong `audit/`; đợt 2 (50 ví điểm cao) chờ P2b |
| P5 Phát hành, DOI | 05/01 | Claude chuẩn bị, USER công bố | ☐ | |
| P6 Viết bài | 17/01 | **USER**, Claude hỗ trợ | ☐ | |
| Nộp | 18–22/01 | **USER** | ☐ | |

**Nếu chậm:** cắt theo thứ tự (1) mô hình thời gian và HGT, (2) bản phát hành đầy đủ, giữ Lite, (3) cửa sổ 2024 rút còn 2 tháng. Không cắt P1, P4, ablation và kiểm tra chạy lại ở P5.

## 12. Câu lệnh mở đầu

Dán vào Claude Code, mở tại `Dataset/EthHG/`:

```
Đọc toàn bộ RUNBOOK_paper.md rồi thực hiện ngay từ P0.
Làm liên tục theo thứ tự trong bảng Mục 11, chạy P2 và P3 song song.
Chỉ dừng hỏi tôi ở các trường hợp ghi trong Mục 2. Khi một luồng phải chờ tôi, chuyển sang luồng khác.
Sau mỗi bước: cập nhật bảng tiến độ, ghi nhật ký, commit vào nhánh paper-v1, báo tôi tối đa 5 dòng.
Bắt đầu bằng: kiểm tra phần cứng, kiểm tra bản sao lưu, và đưa bảng ngưỡng Mục 3 cho tôi xác nhận.
```

Mở lại ở phiên mới:

```
Đọc RUNBOOK_paper.md và 15 dòng cuối PROCESS_LOG_EthHG.md. Tiếp tục từ bước đầu tiên chưa xong trong bảng Mục 11.
```
