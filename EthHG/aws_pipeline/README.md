# Pipeline AWS + DuckDB (dự phòng)

Lộ trình miễn phí, không cần tài khoản, tải từ `s3://aws-public-blockchain/v1.0/eth/`.
Đã chạy thử 2 ngày dữ liệu năm 2018. Nhóm hiện dùng BigQuery theo `../SOP_crawl_EthHG_v0.4-bq.md`.

- `config.yaml` để cửa sổ 2018 và chỉ dùng nhãn MulDiGraph, B4E. Phải cập nhật trước khi dùng cho cửa sổ khác.
- Dữ liệu AWS khác BigQuery: giá trị rỗng là chuỗi `'None'`, địa chỉ trong `token_transfers` dài 66 ký tự,
  `value` là `double`, và `contracts` thiếu `function_sighashes`, `is_erc20`, `is_erc721`.
  Vì vậy SQL trong `sql/` ở đây không dùng được trên BigQuery, và ngược lại.
- Cài đặt: `pip install -r requirements.txt`. Lệnh chạy từ thư mục này: `python scripts/run_sql.py sql/<file>.sql`.
