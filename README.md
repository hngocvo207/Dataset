# Dataset — điểm truy cập chung cho dữ liệu Ethereum

Cập nhật: 03/11/2026. Danh sách đầy đủ kèm SHA-256 nằm trong `MANIFEST.csv`.

## Cấu trúc

```
Dataset/
├── MANIFEST.csv            # 24 file đã gom: nguồn, kích thước, SHA-256, các bản trùng đã đối chiếu
├── EthHG/
│   ├── SOP_crawl_EthHG_v0.4-bq.md   # SOP hiện hành, chạy trên BigQuery
│   ├── PROCESS_LOG_EthHG.md         # nhật ký thực hiện và trạng thái hiện tại
│   ├── config_main.yaml, config_oot2024.yaml, sql/, scripts/, maps/, qc/
│   ├── labels/             # raw/ là nhãn gốc; labels.csv là nhãn đã chuẩn hoá
│   └── aws_pipeline/       # pipeline AWS + DuckDB dự phòng
├── raw/
│   ├── MulDiGraph/         # đồ thị gốc: chỉ có amount, timestamp, isp
│   ├── B4E/                # giao dịch thường của phisher và mẫu 1 triệu EOA, không có header
│   └── FraudGT_ETH/        # 12,98 triệu giao dịch, địa chỉ đã ẩn danh thành số
├── derived/                # đặc trưng, chuỗi và split do pipeline tạo ra, không phải dữ liệu gốc
├── heterogenous/           # đồ thị đã xử lý của FFD-Bench (giữ nguyên)
├── stats_out/, compute_stats.py, IEEE_CIS/, venv/   # giữ nguyên
```

## Liên kết cứng

File trong `raw/`, `derived/` và `EthHG/labels/raw/` là **liên kết cứng** tới file trong các repo, nên không tốn thêm dung lượng và script cũ vẫn chạy.

- Xoá ở một nơi không làm mất dữ liệu ở nơi còn lại.
- Sửa trực tiếp nội dung file sẽ thay đổi ở **cả hai nơi**. Hãy coi các file này là chỉ đọc và ghi kết quả ra file mới.

## Cột của B4E CSV

File không có header. Có 15 cột, tên cột dưới đây suy từ giá trị dữ liệu và schema ethereum-etl:

`hash, nonce, block_hash, block_number, transaction_index, from_address, to_address, value, gas, gas_price, input, block_timestamp, max_fee_per_gas, max_priority_fee_per_gas, transaction_type`

## Lưu ý về nhãn

| File | Số dòng | Địa chỉ ETH hợp lệ, không trùng | Ghi chú |
|---|---:|---:|---|
| `phisher_account_muldi.txt` | 1.165 | 1.165 | Khớp đúng với `isp` của MulDiGraph |
| `phisher_account_b4e.txt` | 7.067 | 5.651 | Có CRLF, chữ hoa/thường lẫn lộn, và 10 địa chỉ không phải Ethereum |
| Hợp hai nguồn | | 5.670 | Trùng nhau 1.146 địa chỉ |
| `phisher_accounts_DO_NOT_USE.txt` | 5.480 | 5.480 | Không rõ nguồn, chỉ trùng 963 với MulDiGraph; `select_add_features.py` đã cảnh báo không dùng |

- **Chưa có nhãn SPN.** `TLmGNN/gen_spn_seq/phisher_account.txt` có MD5 trùng với danh sách B4E, nên không phải nhãn SPN.

## Mức đáp ứng so với SOP ETHHG-DATA-01

| SOP cần | Trạng thái | Hiện có |
|---|---|---|
| Nhãn MulDiGraph, B4E, ScamSniffer, poisoning | Có | `EthHG/labels/labels.csv`: 10.262 `phish`, 6.492.214 `poisoning` |
| Nhãn SPN | **Thiếu** | Chờ tác giả cấp quyền |
| `transactions` trong cửa sổ, đồ thị con cảm sinh | **Một phần** | B4E chỉ có giao dịch của phisher và mẫu EOA |
| `receipt_status`, `receipt_gas_used`, `receipt_contract_address` | **Thiếu** | |
| `traces` (internal tx) | **Thiếu** | |
| `logs`, `token_transfers` | **Thiếu** | |
| `contracts` (bytecode, sighash, is_erc20/721) | **Thiếu** | |
| `first_seen_global` trên toàn lịch sử | **Thiếu** | `node_time` chỉ tính trong từng dataset |
| `maps/` (method_groups, entity_labels, contract_clusters) | **Thiếu** | `EthereumExt/types.npz` có 8 loại nhưng chưa có tên |
| `config_*.yaml`, `run_sql.py`, `sql/` | Có | Đã chạy thử 1 ngày trên BigQuery; chưa có script Bước 9 |
| `graph/v1/*`, `manifest.json`, `qc_report.md` | **Thiếu** | |

Kết luận: dữ liệu giao dịch của EthHG chưa được thu. Phần thiếu sẽ lấy từ BigQuery theo `EthHG/SOP_crawl_EthHG_v0.4-bq.md`, sau khi mentor duyệt cửa sổ chính và vai trò của OOT 2024.

## Không gom vào đây

Các nhóm này vẫn nằm trong repo:

- Checkpoint mô hình (`*.pt` trong `output/`, `runs/`).
- File trung gian của pipeline: `Dynamic_Feature/data/preprocessed/`, `Dynamic_Fusion/data/preprocessed/`, `Dynamic_Fusion/Dataset/fullscale_features/`, `Dynamic_Fusion/Dataset/inductive_model/`, `LMAE4Eth/repro/artifacts/`.
- Bản sao của repo: `~/Dynamic_Fusion/`, `publish_temporal_split_811/`.
