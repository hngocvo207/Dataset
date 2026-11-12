**Statistics of datasets. #C is the number of classes, with imbalance ratios for binary classification. * all nodes labeled: unlabeled nodes were set to the negative class in the source (PU benign bound). ⚠ val or test split has fewer positives than --min-pos.**

| Dataset | #Nodes (types) | #Edges (types) | #Feat (node/edge) | % Labeled | #C (ratio) | Multi-edge | Self-loop % | Time span | Split (inductive) | Leak: % test seen in train |
|---|---|---|---|---|---|---|---|---|---|---|
| B4E | 2,750,290 (1) | 11,596,794 (1) | –/3 | 100.00* | 2 (679:1) | 2.68 | 0.54 | 2017-06-23 → 2022-02-28 | 70/10/20 | val/test pos 137/410 | 13.36 |
| BitcoinL | 20,085,231 (1) | 203,419,765 (1) | –/7 | 8.14 | 2 (3.5:1) | 1.38 | 4.86 | 2015-06-01 → 2015-09-30 | 70/10/20 | val/test pos 36290/59640 | 11.14 |
| BitcoinM | 2,527,649 (1) | 19,187,400 (1) | 56/4 | 10.28 | 2 (4.5:1) | 1.30 | 4.95 | 2015-05-31 → 2015-06-13 | 70/10/20 | val/test pos 3558/8433 | 24.34 |
| EthereumExt | 2,973,489 (8) | 13,551,303 (41) | –/1 | 100.00* | 2 (2,551:1) | 2.53 | 0.04 | 2015-08-07 → 2019-01-19 | 70/10/20 | val/test pos 211/309 | 17.36 |
| EthereumS | 1,329,729 (1) | 6,794,521 (1) | 48/1 | 0.25 | 2 (1.0:1) | 3.14 | 0.06 | 0 → 2.23227e+06 | 70/10/20 | val/test pos 257/78 | 17.74 |
| MulDiGraph | 2,973,489 (1) | 13,551,303 (1) | –/1 | 100.00* | 2 (2,551:1) | 2.53 | 0.04 | 2015-08-07 → 2019-01-19 | 70/10/20 | val/test pos 211/309 | 17.36 |
