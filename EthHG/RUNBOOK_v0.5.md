# RUNBOOK v0.5 — chạy nốt SOP EthHG trên server

| Mục | Nội dung |
|---|---|
| Ngày | 27/11/2026 |
| Branch | `sop-v0.5-fixes` |
| Người chạy | data owner (trên server, tài khoản BigQuery của project) |
| Mentor | Claude (vai mentor theo yêu cầu người dùng, 27/11). Quyết định D1–D10 ở `PROCESS_LOG_EthHG.md` #53 |
| Ước tính | Giai đoạn B ≈ **3,7 TB** (~$21), giai đoạn C ≈ **0,9 TB** (~$5). Tổng ≈ 4,6 TB (~$26), trừ vào tín dụng dùng thử |
| Hạn | Xong giai đoạn C và tải về **chậm nhất 15/01/2027** |

Ước tính GB lấy từ `runs_ethhg_main.jsonl` (lần chạy 12/11) với các file không đổi, và ước lượng cho file mới. Con số chính thức là dry-run của `run_sql.py`.

## 0. Chuẩn bị

```bash
cd Dataset && git fetch origin && git checkout sop-v0.5-fixes && cd EthHG
R=".venv/bin/python scripts/run_sql.py"
.venv/bin/pip install duckdb          # chỉ cần cho bước 9h
```

**Chặn chi phí.** Trước mỗi nhóm lệnh, chạy dry-run cả nhóm để xem tổng:

```bash
$R --dry-run sql/03d_junk_tx.sql sql/03q_junk_share.sql sql/04b_addr_activity.sql sql/04d_first_active.sql
```

- Dừng và báo lại nếu một file vượt **1,5 TB**. Ngoại lệ là `04d`, được phép tới 1,6 TB.
- Dừng và báo lại nếu tổng đã quét trong v0.5 vượt **8 TB**.
- Không chạy lại file nào ngoài danh sách dưới đây. Đặc biệt **không chạy lại `04c`, `03c`, `03b`, `05q_cohort_reconcile`, `05q_pos_sample100`**: bảng của chúng giữ nguyên để so sánh.

## Giai đoạn A — nhãn có `first_listed` (0 GB)

```bash
git clone https://github.com/scamsniffer/scam-database.git /tmp/scam-database
.venv/bin/python scripts/01c_scamsniffer_first_listed.py /tmp/scam-database   # phải ra 808 địa chỉ, 718 trong all.json
.venv/bin/python scripts/01_build_labels.py                                  # 10.262 phish; 718 có first_listed
bq load --location=US --replace --source_format=CSV --skip_leading_rows=1 ethhg_shared.labels labels/labels.csv \
  address:STRING,label_type:STRING,sources:STRING,first_listed:DATE
```

File `labels/raw/scamsniffer/archive_first_listed_9b076e5….csv` đã có trong branch. Bước `01c` tạo lại file này; nếu sha256 khác giá trị trong `qc/01c_scamsniffer_first_listed.json`, dừng lại và báo.

## Giai đoạn B — vòng 3 của 7f cùng các sửa D1, D2, D6, D3 (≈ 3,7 TB)

Chạy theo đúng thứ tự. Mỗi dòng là một lệnh `$R --yes <file>`, trừ các dòng ghi khác.

| # | File | GB ước tính | Ghi chú / cổng |
|---|---|---:|---|
| B1 | `sql/03d_junk_tx.sql` | 102 | `mass_airdrop` v3 (đã duyệt ở #52, Claude vai mentor) |
| B2 | `sql/03q_junk_share.sql` | 93 | |
| B3 | `sql/04b_addr_activity.sql` | 188 | |
| B4 | `sql/04d_first_active.sql` | ~1.200 (**dry-run trước**) | **Mới, D1**: tuổi tài khoản theo một định nghĩa tới T1 |
| B5 | `sql/05q_age_def_compare.sql` | ~10 | So tuổi cũ và mới. Chỉ báo cáo, không dừng |
| B6 | `sql/05a_count_pos.sql` | 7 | |
| B7 | `.venv/bin/python scripts/set_n_neg.py` | 0 | Điền `N_NEG` = 100 × số seed dương mới |
| B8 | `sql/05b_seeds.sql` | 7 | |
| B9 | `sql/05q_degree_match_pool.sql` `sql/05q_first_listed_seeds.sql` `sql/05q_label_maturity.sql` | ~16 | Mới (D6, D3). Chỉ báo cáo |
| B10 | `sql/06a_hop1.sql` `sql/06b_hop2.sql` `sql/06c_scale_qc.sql` | ~375 | **D2**: seed hub được mở rộng có trần |
| | **Cổng quy mô (tự áp dụng)** | | Nếu `nodes_total` > 3.000.000: đặt `HUB_SEED_CAP: 300`, chạy lại B10. Nếu vẫn vượt: dừng và báo |
| B11 | `sql/07a_e_tx.sql` `sql/07b_e_internal.sql` `sql/07c_e_token.sql` | 1.289 | |
| B12 | `sql/07d_e_poison.sql` `sql/07e_e_junk.sql` `sql/07g_deg_junk.sql` `sql/07h_poison_coverage.sql` | 334 | |
| B13 | `sql/07f_class_compare.sql` `sql/07f_sample_r3.sql` | ~99 | Mẫu vòng 3, **D5** |

**Dừng sau B13.** Commit, push lên branch, rồi nhắn tôi. Các file cần có trong `qc/`:

`03q_junk_share_*.json`, `05q_age_def_compare_*.json`, `05a_count_pos_*.json`, `config_main.yaml` (N_NEG), `05q_degree_match_pool_*.json`, `05q_first_listed_seeds_*.json`, `05q_label_maturity_*.json`, `06c_scale_qc_*.json`, `07h_poison_coverage_*.json`, `07f_class_compare_*.json`, `07f_sample_r3_*.json`, và `runs_ethhg_main.jsonl`.

Sau đó tôi soát tay mẫu 7f vòng 3 (Etherscan web). Nếu bạn muốn tự soát, điền cột `verdict` theo cách của `qc/07f_sample_r2_1112.csv`.

**Quy tắc đạt của 7f vòng 3** (đăng ký trước khi xem mẫu; đã ghi cả trong `sql/07f_sample_r3.sql`):

- Mỗi lý do đạt khi tỉ lệ đúng ≥ 0,90 (có trọng số theo tầng với `mass_airdrop`), **và** cận dưới Clopper–Pearson 95% ≥ 0,80.
  - Tầng đuôi của `mass_airdrop` (n = 80) cần ít nhất 72 cạnh đúng.
  - `impersonation_token` gộp vòng 2 và vòng 3 (n = 100) cần ít nhất 90 cạnh đúng.
- **Không đạt:** không chạy lại Bước 3–7. Lý do đó được đưa vào `CLEAN_KEEP_REASONS` (ví dụ `"'mass_airdrop'"`) trước giai đoạn C: cạnh vẫn giữ `junk_reason` để làm ablation, nhưng nằm trong `edges_clean`. Ghi vào phần giới hạn.
- Sau 7f vòng 3: **đóng băng ngưỡng** (ghi hash `config_main.yaml` và `maps/` vào manifest).

## Trạng thái (27/11/2026)

- Giai đoạn A, B: **xong** (#54; giai đoạn B tính phí 4,33 TB).
- 7f vòng 3: **ĐẠT** (#55). `CLEAN_KEEP_REASONS` giữ `''`. Ngưỡng đóng băng ở `qc/freeze_v1_hashes.txt`: **không sửa `config_main.yaml` và các file `maps/` đã có** trước khi xong giai đoạn C. Hai file `maps/method_groups.csv` và `maps/contract_clusters.csv` là file mới của giai đoạn C, không thuộc diện đóng băng này.
- Kiểm tra nhanh trước C: `sha256sum -c <(grep -v '^#' qc/freeze_v1_hashes.txt)` phải in `OK` cho mọi dòng.
- **Được phép chạy giai đoạn C.**

## Giai đoạn C — Bước 8 và 9 (≈ 0,9 TB)

| # | File | GB ước tính | Ghi chú |
|---|---|---:|---|
| C1 | `sql/08a_contract_info.sql` | ~100 | Không lưu bytecode; thêm `eip1167_impl`, `sighash_cluster` |
| C2 | `sql/08e_impl_info.sql` `sql/08b_first_seen.sql` | ~23 | |
| C3 | `sql/09a_method_rank.sql` | ~5 | |
| C4 | `.venv/bin/python scripts/09a_method_groups.py` | 0 | Cần Internet (openchain, 4byte). Ra `maps/method_groups.csv` |
| C5 | `bq load … ethhg_shared.method_groups maps/method_groups.csv …` | 0 | Lệnh đầy đủ ở docstring của script |
| C6 | `sql/09b_contract_clusters.sql` | ~1 | |
| C7 | `.venv/bin/python scripts/09b_name_clusters.py` | 0 | Ra `maps/contract_clusters.csv` |
| C8 | `bq load … ethhg_shared.contract_clusters maps/contract_clusters.csv …` | 0 | Lệnh đầy đủ ở docstring |
| C9 | `sql/09c_token_meta.sql` | ~130 | |
| C10 | `sql/09d_nodes.sql` `sql/09e_edges.sql` `sql/09f_labels.sql` | ~140 | |
| C11 | `sql/09q_qc.sql` `sql/09q_manual_sample.sql` `sql/09q_pos_shared_nb.sql` | ~250 | |
| C12 | `.venv/bin/python scripts/10_infra_groups.py` | 0 | |
| C13 | `sql/09g_export_nodes.sql` `sql/09g_export_edges_clean.sql` `sql/09g_export_edges_junk.sql` `sql/09g_export_labels.sql` | ~270 | |
| C14 | `for f in sql/08d_export_shared_*.sql; do $R --yes "$f"; done` | ~2 | |
| C15 | `gcloud storage cp -r gs://project-f616f6ea-ee60-4853-ab8-ethhg/ethhg/v1/graph/ethhg_main ./graph/v1/main` | 0 | Tải về; phí egress khoảng $0,12/GB |
| C16 | `.venv/bin/python scripts/09h_verify_parquet.py graph/v1/main` | 0 | Phải in `"ok": true` |

Bỏ các file `08c_export_*` thô: đồ thị cuối đã được dựng trên BigQuery, nên không cần tải bảng trung gian về.

**Không cần dừng giữa giai đoạn C.** Bảng methodId và tên cụm sinh tự động. Các dòng `needs_review` tôi sẽ soát sau. Nếu phải sửa, chỉ cần chạy lại C5/C8 rồi C10–C13 (khoảng 0,7 TB).

**Dừng sau C16.** Commit và push:

`maps/method_groups.csv`, `maps/contract_clusters.csv`, `qc/09a_*`, `qc/09b_*`, `qc/09q_*`, `qc/10_infra_groups*`, `qc/09h_verify_parquet_*.json`, `runs_ethhg_main.jsonl`.

Sau đó tôi viết `qc_report.md` và `manifest.json`, chốt bảng nhóm methodId và tên cụm, đối chiếu tay QC #8, và cập nhật SOP sang trạng thái "đã xong".

## Sao lưu

Server chỉ có một ổ đĩa. Sau C16, chép `graph/v1/main/`, `labels/labels.csv`, `maps/` và `qc/` ra một nơi ngoài server.
