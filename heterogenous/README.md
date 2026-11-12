---
license: other
tags: [fraud-detection, blockchain, graph]
---

# FFD-Bench processed graphs

The seven transaction graphs FFD-Bench runs on, in the benchmark's own format. Each `graph.npz`
holds `src`, `dst`, `edge_time`, `y`, `node_time` and, where the dataset has them, `edge_features`
and `node_features`. Splits, protocol views and feature tables are all rebuilt from these, so
nothing else is needed to reproduce a result.

`EthereumExt` has no graph of its own: it is MulDiGraph's graph and labels plus eight account
types, so it needs `MulDiGraph/graph.npz`, `MulDiGraph/addresses.txt.gz` and
`EthereumExt/types.npz` together.

These are processed copies. The original releases and their licences are listed in the benchmark's
`data/README.md`; this repository is a convenience, not a re-licensing.
