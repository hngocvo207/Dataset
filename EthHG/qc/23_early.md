# P2a: phát hiện sớm và cổng G2

Tạo bởi `scripts/23_early.py`; chỉ tập val. Số liệu đầy đủ trong `qc/23_early.json`.

## Cổng G2

- Mốc 1 ngày: mô hình tốt nhất `sage`, chênh AUROC so với chỉ-bậc 0.392, CI theo băng [0.349; 0.485].
- Mốc 7 ngày: `sage`, chênh 0.230, CI [0.168; 0.379].
- Nhánh: **di_tiep** (đi tiếp: cận dưới > 0,05 ở mốc 1 ngày; thu hẹp: chỉ đạt ở mốc 7 ngày; dừng: không đạt cả ở 7 ngày). Mô hình tốt nhất chọn theo AUROC val, rồi đo trên cùng tập val (định nghĩa của cổng).

## Theo mốc (val)

| Mốc | Mô hình | n phish | n nền | AUROC | CI băng | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% |
|---|---|---:|---:|---:|---|---:|---:|---:|
| 1h | chi_bac | 169 | 18239 | 0.452 | [0.358; 0.493] | 0.432 | 0.012 | 0.030 |
| 1h | lgbm | 169 | 18239 | 0.782 | [0.760; 0.823] | 0.787 | 0.061 | 0.083 |
| 1h | lgbm_lang_gieng | 169 | 18239 | 0.901 | [0.875; 0.915] | 0.895 | 0.155 | 0.243 |
| 1h | tham_chieu_lgbm_canh_day_du | 169 | 18239 | 0.728 | [0.701; 0.770] | 0.735 | 0.019 | 0.012 |
| 1h | sage | 169 | 18239 | 0.913 | [0.885; 0.927] | 0.906 | 0.182 | 0.284 |
| 1d | chi_bac | 163 | 17635 | 0.567 | [0.467; 0.613] | 0.426 | 0.037 | 0.098 |
| 1d | lgbm | 163 | 17635 | 0.862 | [0.835; 0.883] | 0.837 | 0.128 | 0.239 |
| 1d | lgbm_lang_gieng | 163 | 17635 | 0.929 | [0.912; 0.940] | 0.916 | 0.269 | 0.301 |
| 1d | tham_chieu_lgbm_canh_day_du | 163 | 17635 | 0.816 | [0.772; 0.837] | 0.797 | 0.059 | 0.092 |
| 1d | sage | 163 | 17635 | 0.959 | [0.940; 0.969] | 0.953 | 0.403 | 0.503 |
| 7d | chi_bac | 125 | 13874 | 0.744 | [0.584; 0.814] | 0.496 | 0.094 | 0.200 |
| 7d | lgbm | 125 | 13874 | 0.907 | [0.840; 0.936] | 0.859 | 0.321 | 0.448 |
| 7d | lgbm_lang_gieng | 125 | 13874 | 0.952 | [0.913; 0.968] | 0.937 | 0.493 | 0.528 |
| 7d | tham_chieu_lgbm_canh_day_du | 125 | 13874 | 0.888 | [0.810; 0.921] | 0.838 | 0.257 | 0.408 |
| 7d | sage | 125 | 13874 | 0.974 | [0.945; 0.986] | 0.968 | 0.633 | 0.712 |
| 30d | chi_bac | 12 | 597 | 0.834 | [0.679; 0.953] | 0.327 | 0.096 | 0.083 |
| 30d | lgbm | 12 | 597 | 0.872 | [0.749; 0.962] | 0.688 | 0.531 | 0.583 |
| 30d | lgbm_lang_gieng | 12 | 597 | 0.947 | [0.876; 0.995] | 0.909 | 0.646 | 0.667 |
| 30d | tham_chieu_lgbm_canh_day_du | 12 | 597 | 0.834 | [0.669; 0.965] | 0.642 | 0.530 | 0.583 |
| 30d | sage | 12 | 597 | 0.942 | [0.868; 0.999] | 0.909 | 0.727 | 0.750 |

## Tập ví chung cho cả bốn mốc (12 phish, 597 nền): AUROC

| Mốc | chi_bac | lgbm | lgbm_lang_gieng | tham_chieu_lgbm_canh_day_du | sage |
|---|---:|---:|---:|---:|---:|
| 1h | 0.475 | 0.770 | 0.912 | 0.736 | 0.931 |
| 1d | 0.657 | 0.781 | 0.933 | 0.699 | 0.950 |
| 7d | 0.824 | 0.871 | 0.943 | 0.809 | 0.954 |
| 30d | 0.834 | 0.872 | 0.947 | 0.834 | 0.942 |

## DaaS: phát hiện trước giao dịch chia tiền đầu tiên

```
{
 "mo_hinh": "sage",
 "so_DaaS_val_co_giao_dich_chia_tien": 132,
 "phat_hien_truoc_giao_dich_dau": 30,
 "ti_le": 0.22727272727272727,
 "som_hon_trung_vi_ngay": 3.8765972222222222,
 "ghi_chu": "Chỉ xét các mốc h có t0 + h <= t*(val); ví phát hiện ở mốc đầu tiên vượt ngưỡng."
}
```

## Phân tích sau: phish val không chung hạ tầng với train (không thuộc ngưỡng G2)

```
{
 "ghi_chu": "Mô tả sau khi thấy kết quả; không thuộc ngưỡng G2. infra_shared_with_train tính trên cả năm (09q).",
 "moc": {
  "1h": {
   "n_phish": 44,
   "chua_ket_luan": true,
   "auroc": {
    "chi_bac": 0.44851566822343736,
    "lgbm": 0.7884908213668012,
    "lgbm_lang_gieng": 0.8750797491888012,
    "tham_chieu_lgbm_canh_day_du": 0.7124368859935504,
    "sage": 0.8873368256832261
   },
   "chenh_sage_tru_bac": {
    "gia_tri": 0.4388211574597888,
    "ci_bang": [
     0.35302207370320327,
     0.5279400674413852
    ]
   }
  },
  "1d": {
   "n_phish": 44,
   "chua_ket_luan": true,
   "auroc": {
    "chi_bac": 0.545616929144006,
    "lgbm": 0.8446271618939608,
    "lgbm_lang_gieng": 0.9051840348480553,
    "tham_chieu_lgbm_canh_day_du": 0.7625473619094261,
    "sage": 0.9529241951697297
   },
   "chenh_sage_tru_bac": {
    "gia_tri": 0.40730726602572376,
    "ci_bang": [
     0.31654364061654267,
     0.4977613326911515
    ]
   }
  },
  "7d": {
   "n_phish": 32,
   "chua_ket_luan": true,
   "auroc": {
    "chi_bac": 0.5821838510883668,
    "lgbm": 0.913472367377829,
    "lgbm_lang_gieng": 0.9280533732160876,
    "tham_chieu_lgbm_canh_day_du": 0.8646490287588295,
    "sage": 0.9478498450338764
   },
   "chenh_sage_tru_bac": {
    "gia_tri": 0.3656659939455096,
    "ci_bang": [
     0.25516120549374094,
     0.4897325933400606
    ]
   }
  }
 }
}
```

Đối tượng: {'train': {'phish': 1304, 'khong_nhan': 78851}, 'val': {'phish': 169, 'khong_nhan': 18270}, 'daas_val': {'phish': 133, 'khong_nhan': 0}}; không có cạnh: {'train': 0, 'val': 0, 'daas_val': 0}.
