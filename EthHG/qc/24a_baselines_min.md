# Baseline chỉ-tuổi và chỉ-bậc trên tập chia chính thức (việc 3.2)

Sinh bởi `scripts/24a_baselines_min.py`. Không sửa tay.

Hướng điểm chọn trên train: chỉ-bậc **giữ**, chỉ-tuổi **đảo** ("đảo" nghĩa là ví càng trẻ càng bị xếp nghi ngờ hơn). Không có tham số nào khác.

Nền là seed không nhãn của cùng tập. AUPRC quy về tỉ lệ 1:100. Precision thật quy về tỉ lệ 1:13.800 ở ngưỡng FPR 1%. Khoảng tin cậy 95% kiểu DeLong; bootstrap theo băng sẽ bổ sung khi chốt định nghĩa băng.

Seed chưa có cạnh sạch nào tới t\* (giữ lại với bậc 0; tuổi tính từ `seeds.parquet`): train 42 phish, 14,664 không nhãn; val 0 phish, 1 không nhãn; test 0 phish, 5 không nhãn; test_late 0 phish, 0 không nhãn.

## Mọi phish (ScamSniffer và MulDiGraph/B4E)

| Tập | Baseline | Số phish | Số nền | AUROC [95%] | AUROC dấu gốc | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% | Recall FPR 0,1% | Precision@100 | Precision thật (FPR 1%) |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| train | Chỉ bậc | 1,795 | 127,293 | 0.793 [0.780; 0.806] | 0.793 | 0.523 | 0.098 | 0.221 | 0.032 | 0.241 | 0.16% |
| train | Chỉ tuổi | 1,795 | 127,293 | 0.551 [0.539; 0.563] | 0.449 | 0.612 | 0.011 | 0.008 | 0.001 | 0.000 | 0.01% |
| val | Chỉ bậc | 169 | 18,272 | 0.790 [0.748; 0.833] | 0.790 | 0.512 | 0.112 | 0.219 | 0.030 | 0.225 | 0.16% |
| val | Chỉ tuổi | 169 | 18,272 | 0.489 [0.443; 0.535] | 0.511 | 0.541 | 0.010 | 0.006 | 0.000 | 0.011 | 0.00% |
| test | Chỉ bậc | 359 | 36,524 | 0.718 [0.688; 0.749] | 0.718 | 0.540 | 0.073 | 0.189 | 0.031 | 0.193 | 0.14% |
| test | Chỉ tuổi | 359 | 36,524 | 0.551 [0.523; 0.580] | 0.449 | 0.569 | 0.011 | 0.000 | 0.000 | 0.000 | 0.00% |
| test_late | Chỉ bậc | 201 | 70,109 | 0.834 [0.801; 0.867] | 0.834 | 0.513 | 0.129 | 0.264 | 0.060 | 0.342 | 0.19% |
| test_late | Chỉ tuổi | 201 | 70,109 | 0.226 [0.204; 0.248] | 0.774 | 0.252 | 0.006 | 0.000 | 0.000 | 0.000 | 0.00% |

## Chỉ phish ScamSniffer

| Tập | Baseline | Số phish | Số nền | AUROC [95%] | AUROC dấu gốc | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% | Recall FPR 0,1% | Precision@100 | Precision thật (FPR 1%) |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| train | Chỉ bậc | 1,763 | 127,293 | 0.801 [0.788; 0.814] | 0.801 | 0.524 | 0.101 | 0.225 | 0.032 | 0.244 | 0.16% |
| train | Chỉ tuổi | 1,763 | 127,293 | 0.560 [0.548; 0.572] | 0.440 | 0.622 | 0.011 | 0.009 | 0.001 | 0.000 | 0.01% |
| val | Chỉ bậc | 169 | 18,272 | 0.790 [0.748; 0.833] | 0.790 | 0.512 | 0.112 | 0.219 | 0.030 | 0.225 | 0.16% |
| val | Chỉ tuổi | 169 | 18,272 | 0.489 [0.443; 0.535] | 0.511 | 0.541 | 0.010 | 0.006 | 0.000 | 0.011 | 0.00% |
| test | Chỉ bậc | 359 | 36,524 | 0.718 [0.688; 0.749] | 0.718 | 0.540 | 0.073 | 0.189 | 0.031 | 0.193 | 0.14% |
| test | Chỉ tuổi | 359 | 36,524 | 0.551 [0.523; 0.580] | 0.449 | 0.569 | 0.011 | 0.000 | 0.000 | 0.000 | 0.00% |
| test_late | Chỉ bậc | 200 | 70,109 | 0.837 [0.805; 0.870] | 0.837 | 0.514 | 0.130 | 0.265 | 0.060 | 0.343 | 0.19% |
| test_late | Chỉ tuổi | 200 | 70,109 | 0.227 [0.204; 0.249] | 0.773 | 0.253 | 0.006 | 0.000 | 0.000 | 0.000 | 0.00% |

AUROC khớp bậc của baseline chỉ-bậc gần 0,5 là đúng kỳ vọng: khi đã khớp bậc thì điểm bậc không còn thông tin.
test_late: nhãn ScamSniffer chưa chín (ĐX v2 §6.2), chỉ tham khảo.
