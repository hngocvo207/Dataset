# Tín hiệu cho cổng G0 (giả thuyết H1)

Tiêu chí (Mục 5): H1 bị bác bỏ nếu h_class và LI gần như bằng nhau trên mọi meta-relation, ổn định qua hai cận PU. 'Gom phisher' = lift₊ theo node có CI dưới > 1, lớn hơn null hoán vị, và p < 0.05. Metapath có `rev_` đi ngược chiều cạnh (vd account → sàn ← account: các tài khoản cùng gửi tiền vào một sàn). Cột chi tiết ở `<dataset>/step0_measures.csv`.


## B4E

- **benign***: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- Ổn định qua mọi cận PU: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`

## BitcoinL

- **benign**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- **labeled**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- Ổn định qua mọi cận PU: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`

## BitcoinM

- **benign**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- **labeled**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- Ổn định qua mọi cận PU: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`

## EthereumExt

- **benign***: 30 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `type_0 -[type_0-type_0]-> type_0 -[rev_type_0-type_0]-> type_0`, `type_0 -[type_0-type_1]-> type_1 -[rev_type_0-type_1]-> type_0`, `type_0 -[rev_type_0-type_0]-> type_0 -[type_0-type_0]-> type_0`, `type_0 -[rev_type_2-type_0]-> type_2 -[type_2-type_0]-> type_0`, `type_0 -[rev_type_0-type_0]-> type_0 -[rev_type_0-type_0]-> type_0`, `type_0 -[type_0-type_0]-> type_0 -[type_0-type_0]-> type_0`, `type_0 -[type_0-type_2]-> type_2 -[rev_type_0-type_2]-> type_0`, `type_0 -[rev_type_2-type_0]-> type_2 -[rev_type_0-type_2]-> type_0`, `type_0 -[type_0-type_2]-> type_2 -[type_2-type_0]-> type_0`, `type_0 -[type_0-type_6]-> type_6 -[rev_type_0-type_6]-> type_0`, `type_0 -[type_0-type_4]-> type_4 -[rev_type_0-type_4]-> type_0`, `type_0 -[type_0-type_5]-> type_5 -[rev_type_0-type_5]-> type_0`, `type_0 -[rev_type_6-type_0]-> type_6 -[type_6-type_0]-> type_0`
- Ổn định qua mọi cận PU: `type_0 -[type_0-type_0]-> type_0 -[rev_type_0-type_0]-> type_0`, `type_0 -[rev_type_0-type_0]-> type_0 -[rev_type_0-type_0]-> type_0`, `type_0 -[type_0-type_5]-> type_5 -[rev_type_0-type_5]-> type_0`, `type_0 -[rev_type_0-type_0]-> type_0 -[type_0-type_0]-> type_0`, `type_0 -[type_0-type_6]-> type_6 -[rev_type_0-type_6]-> type_0`, `type_0 -[type_0-type_4]-> type_4 -[rev_type_0-type_4]-> type_0`, `type_0 -[type_0-type_1]-> type_1 -[rev_type_0-type_1]-> type_0`, `type_0 -[type_0-type_2]-> type_2 -[type_2-type_0]-> type_0`, `type_0 -[rev_type_6-type_0]-> type_6 -[type_6-type_0]-> type_0`, `type_0 -[type_0-type_2]-> type_2 -[rev_type_0-type_2]-> type_0`, `type_0 -[rev_type_2-type_0]-> type_2 -[rev_type_0-type_2]-> type_0`, `type_0 -[type_0-type_0]-> type_0 -[type_0-type_0]-> type_0`, `type_0 -[rev_type_2-type_0]-> type_2 -[type_2-type_0]-> type_0`

## EthereumS

- **benign**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- **labeled**: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
- Ổn định qua mọi cận PU: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`

## MulDiGraph

- **benign***: 4 metapath; khác biệt rõ giữa các meta-relation: có; metapath gom phisher: `node -[edge]-> node -[rev_edge]-> node`, `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[edge]-> node`
- Ổn định qua mọi cận PU: `node -[rev_edge]-> node -[edge]-> node`, `node -[edge]-> node -[rev_edge]-> node`, `node -[edge]-> node -[edge]-> node`
