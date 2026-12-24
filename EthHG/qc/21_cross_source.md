# Thí nghiệm chéo nguồn nhãn: ScamSniffer → DaaS

Sinh bởi `scripts/21_cross_source.py`. Không sửa tay.

## Kết luận tự động

- **LightGBM: KHÔNG GIẢM ĐÁNG KỂ.** Nhưng DaaS trong đồ thị là các ví gần seed (dễ nhất), nên chưa suy ra được cho mọi ví DaaS.
- **GraphSAGE: KHÔNG GIẢM ĐÁNG KỂ.** Nhưng DaaS trong đồ thị là các ví gần seed (dễ nhất), nên chưa suy ra được cho mọi ví DaaS.

Ngưỡng chốt trước: giảm AUROC có cận dưới 95% > 0.05, đúng ở cả hai nhóm nền, mỗi nhóm ít nhất 50 ví.

## DaaS trong đồ thị

- Có trong đồ thị: 1,307 / 8,051 địa chỉ DaaS.
- Seed “không nhãn” thực ra là DaaS: 12 (đã loại khỏi nhóm nền).
- EOA DaaS mới, dùng được: train 180, test 377, late 411.

## Kết quả chính (first_seen từ t* train tới hết 08/2023)

| Mô hình | Train | Test | Nền | Số phish | AUROC [95%] | AUROC khớp bậc | AUPRC ở 1:100 | Recall ở FPR 1% |
|---|---|---|---|---:|---|---:|---:|---:|
| LightGBM | ScamSniffer | ScamSniffer | U1 | 498 | 0.809 [0.784; 0.833] | 0.770 | 0.357 | 0.430 |
| LightGBM | ScamSniffer | ScamSniffer, không chung hạ tầng với train | U1 | 115 | 0.885 [0.857; 0.914] | 0.864 | 0.168 | 0.261 |
| LightGBM | ScamSniffer | DaaS | U2 | 373 | 0.853 [0.831; 0.875] | 0.819 | 0.220 | 0.359 |
| LightGBM | ScamSniffer | DaaS | U1 | 373 | 0.929 [0.915; 0.944] | 0.847 | 0.547 | 0.638 |
| LightGBM | ScamSniffer | DaaS đã chia tiền trước t* | U2 | 348 | 0.863 [0.841; 0.885] | 0.824 | 0.230 | 0.365 |
| LightGBM | DaaS | DaaS | U2 | 373 | 0.909 [0.892; 0.925] | 0.895 | 0.294 | 0.402 |
| GraphSAGE | ScamSniffer | ScamSniffer | U1 | 498 | 0.889 [0.869; 0.908] | 0.883 | 0.629 | 0.683 |
| GraphSAGE | ScamSniffer | ScamSniffer, không chung hạ tầng với train | U1 | 115 | 0.968 [0.955; 0.982] | 0.966 | 0.494 | 0.591 |
| GraphSAGE | ScamSniffer | DaaS | U2 | 373 | 0.971 [0.965; 0.977] | 0.966 | 0.453 | 0.617 |
| GraphSAGE | ScamSniffer | DaaS | U1 | 373 | 0.992 [0.990; 0.994] | 0.981 | 0.773 | 0.858 |
| GraphSAGE | ScamSniffer | DaaS đã chia tiền trước t* | U2 | 348 | 0.974 [0.968; 0.980] | 0.968 | 0.471 | 0.632 |
| GraphSAGE | DaaS | DaaS | U2 | 373 | 0.938 [0.927; 0.948] | 0.926 | 0.250 | 0.399 |
| Chỉ bậc | không huấn luyện | ScamSniffer | U1 | 498 | 0.756 [0.731; 0.781] | 0.578 | 0.094 | 0.237 |
| Chỉ bậc | không huấn luyện | DaaS | U2 | 373 | 0.777 [0.754; 0.800] | 0.486 | 0.028 | 0.016 |
| Chỉ tuổi | không huấn luyện | ScamSniffer | U1 | 498 | 0.471 [0.444; 0.497] | 0.451 | 0.010 | 0.022 |
| Chỉ tuổi | không huấn luyện | DaaS | U2 | 373 | 0.503 [0.472; 0.533] | 0.480 | 0.010 | 0.005 |

Mức giảm AUROC = điểm trên ScamSniffer trừ điểm trên DaaS, cùng mô hình train trên ScamSniffer. Mọi cặp còn lại nằm trong file JSON.

| Mô hình | Giảm, nền riêng | Giảm, cùng nền U1 | Giảm, DaaS đã hoạt động | Lợi khi train trên DaaS |
|---|---|---|---|---|
| LightGBM | -0.045 [-0.078; -0.012] | -0.121 [-0.149; -0.092] | -0.055 [-0.088; -0.022] | +0.055 [+0.035; +0.076] |
| GraphSAGE | -0.082 [-0.103; -0.062] | -0.103 [-0.123; -0.084] | -0.085 [-0.105; -0.065] | -0.033 [-0.044; -0.023] |
| Chỉ bậc | -0.021 [-0.054; +0.013] | -0.165 [-0.196; -0.134] | -0.034 [-0.067; -0.000] | – |
| Chỉ tuổi | -0.032 [-0.072; +0.009] | -0.023 [-0.064; +0.018] | -0.043 [-0.084; -0.002] | – |

## Tham khảo: 09–12/2023, nhãn ScamSniffer chưa chín

| Mô hình | Train | Test | Nền | Số phish | AUROC [95%] | AUROC khớp bậc | AUPRC ở 1:100 | Recall ở FPR 1% |
|---|---|---|---|---:|---|---:|---:|---:|
| LightGBM | ScamSniffer | ScamSniffer | U1 | 184 | 0.887 [0.863; 0.910] | 0.834 | 0.317 | 0.386 |
| LightGBM | ScamSniffer | ScamSniffer, không chung hạ tầng với train | U1 | 89 | 0.868 [0.836; 0.899] | 0.848 | 0.224 | 0.270 |
| LightGBM | ScamSniffer | DaaS | U2 | 411 | 0.904 [0.889; 0.919] | 0.816 | 0.183 | 0.331 |
| LightGBM | ScamSniffer | DaaS | U1 | 411 | 0.959 [0.948; 0.969] | 0.831 | 0.541 | 0.664 |
| LightGBM | ScamSniffer | DaaS đã chia tiền trước t* | U2 | 355 | 0.915 [0.900; 0.930] | 0.824 | 0.206 | 0.358 |
| LightGBM | DaaS | DaaS | U2 | 411 | 0.877 [0.857; 0.896] | 0.851 | 0.262 | 0.372 |
| GraphSAGE | ScamSniffer | ScamSniffer | U1 | 184 | 0.980 [0.972; 0.988] | 0.975 | 0.661 | 0.728 |
| GraphSAGE | ScamSniffer | ScamSniffer, không chung hạ tầng với train | U1 | 89 | 0.968 [0.956; 0.980] | 0.962 | 0.451 | 0.528 |
| GraphSAGE | ScamSniffer | DaaS | U2 | 411 | 0.971 [0.965; 0.977] | 0.957 | 0.356 | 0.501 |
| GraphSAGE | ScamSniffer | DaaS | U1 | 411 | 0.992 [0.990; 0.995] | 0.972 | 0.741 | 0.852 |
| GraphSAGE | ScamSniffer | DaaS đã chia tiền trước t* | U2 | 355 | 0.975 [0.970; 0.979] | 0.960 | 0.371 | 0.510 |
| GraphSAGE | DaaS | DaaS | U2 | 411 | 0.923 [0.911; 0.935] | 0.893 | 0.240 | 0.355 |
| Chỉ bậc | không huấn luyện | ScamSniffer | U1 | 184 | 0.797 [0.756; 0.837] | 0.548 | 0.129 | 0.272 |
| Chỉ bậc | không huấn luyện | DaaS | U2 | 411 | 0.851 [0.838; 0.865] | 0.527 | 0.038 | 0.036 |
| Chỉ tuổi | không huấn luyện | ScamSniffer | U1 | 184 | 0.769 [0.746; 0.793] | 0.744 | 0.024 | 0.022 |
| Chỉ tuổi | không huấn luyện | DaaS | U2 | 411 | 0.507 [0.479; 0.535] | 0.449 | 0.010 | 0.007 |

Mức giảm AUROC = điểm trên ScamSniffer trừ điểm trên DaaS, cùng mô hình train trên ScamSniffer. Mọi cặp còn lại nằm trong file JSON.

| Mô hình | Giảm, nền riêng | Giảm, cùng nền U1 | Giảm, DaaS đã hoạt động | Lợi khi train trên DaaS |
|---|---|---|---|---|
| LightGBM | -0.017 [-0.045; +0.011] | -0.072 [-0.098; -0.046] | -0.028 [-0.057; -0.000] | -0.027 [-0.045; -0.009] |
| GraphSAGE | +0.009 [-0.000; +0.019] | -0.012 [-0.020; -0.004] | +0.006 [-0.004; +0.015] | -0.048 [-0.058; -0.038] |
| Chỉ bậc | -0.055 [-0.097; -0.012] | -0.171 [-0.212; -0.130] | -0.073 [-0.115; -0.031] | – |
| Chỉ tuổi | +0.262 [+0.226; +0.299] | +0.232 [+0.196; +0.268] | +0.238 [+0.200; +0.275] | – |

Tham chiếu: LightGBM khi quan sát đầy đủ (không che) đạt AUROC 0.816 trên ScamSniffer.

## So thẳng và so công bằng (LightGBM, cùng nền U1, khoảng test)

| Cách so | ScamSniffer | DaaS | Mức giảm [95%] |
|---|---:|---:|---|
| So thẳng (ScamSniffer đủ cạnh, DaaS thiếu cạnh) | 0.816 | 0.942 | -0.126 [-0.152; -0.099] |
| So công bằng (hai nhóm quan sát như nhau) | 0.809 | 0.929 | -0.121 [-0.149; -0.092] |

Chỉ dùng dòng “so công bằng” để kết luận. Chênh lệch giữa hai dòng cho biết việc thiếu cạnh ảnh hưởng tới đâu.

## Cách đọc và giới hạn

- “Che” = chỉ giữ cạnh mà một ví ngoài seed cũng sẽ có trong đồ thị. Nhờ vậy ScamSniffer và DaaS được quan sát như nhau.
- U1 = seed không nhãn. U2 = EOA ngoài seed rút ngẫu nhiên. Cả hai vẫn có thể lẫn phisher chưa biết.
- DaaS trong đồ thị là các ví gần seed. Nếu điểm vẫn giảm thì kết luận mạnh; nếu không giảm thì kết luận yếu.
- DaaS dùng ScamSniffer làm một phần danh sách gốc, nên hai nguồn không độc lập hoàn toàn.
- Các ví cùng băng drainer không độc lập với nhau, nên khoảng tin cậy hẹp hơn thực tế.
- “DaaS đã chia tiền trước t*” là cận dưới: chỉ đếm giao dịch có mặt trong đồ thị.
