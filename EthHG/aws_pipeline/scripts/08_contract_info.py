#!/usr/bin/env python3
"""Bước 8a: dựng contract_info từ bytecode, vì bảng contracts trên AWS không có các cột này.

Selector lấy từ lệnh PUSH4 khi duyệt bytecode, nên có thể lẫn hằng số 4 byte không phải selector.
Đây là suy luận từ bytecode: proxy không lộ hàm của implementation (xem quy tắc 6, Bước 9b).
"""
import argparse
import hashlib
import pathlib

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from run_sql import HERE, load_config

ERC20 = {"18160ddd", "70a08231", "a9059cbb", "23b872dd", "095ea7b3", "dd62ed3e"}
ERC721 = {"70a08231", "6352211e", "23b872dd", "095ea7b3"}
MINIMAL_PROXY = "363d3d373d3d3d363d73"


def push4_selectors(bytecode):
    """Duyệt opcode và bỏ qua dữ liệu của PUSH để không đọc nhầm dữ liệu thành lệnh."""
    code = bytes.fromhex(bytecode[2:] if bytecode.startswith("0x") else bytecode)
    found = set()
    i = 0
    while i < len(code):
        op = code[i]
        if 0x60 <= op <= 0x7f:
            size = op - 0x5f
            if op == 0x63 and i + 4 < len(code):
                found.add(code[i + 1:i + 5].hex())
            i += size
        i += 1
    found.discard("ffffffff")
    return sorted(found)


def describe(bytecode):
    try:
        selectors = push4_selectors(bytecode)
    except ValueError:
        selectors = []
    body = bytecode[2:] if bytecode.startswith("0x") else bytecode
    names = set(selectors)
    return {
        "function_sighashes": selectors,
        "sighash_set_hash": hashlib.sha256(",".join(selectors).encode()).hexdigest(),
        "is_erc20": ERC20 <= names,
        "is_erc721": ERC721 <= names,
        "is_7702_delegation": body.startswith("ef0100"),
        "proxy_implementation": "0x" + body[20:60] if body.startswith(MINIMAL_PROXY) else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "config.yaml"))
    args = ap.parse_args()
    _, params, work = load_config(args.config)

    con = duckdb.connect(str(work / "work" / "ethhg.duckdb"), read_only=True)
    reader = con.execute(f"""
        SELECT c.address, c.bytecode, c.created_at
        FROM read_parquet('{work}/raw/contracts/*.parquet') c
        SEMI JOIN node_set n USING (address)
        WHERE c.created_at < epoch(TIMESTAMP '{params["T1"]}')
        QUALIFY row_number() OVER (PARTITION BY c.address ORDER BY c.block_number DESC) = 1
    """).to_arrow_reader(100_000)

    out = work / "work" / "contract_info.parquet"
    tmp = out.with_suffix(".tmp")
    writer = None
    total = 0
    for batch in reader:
        rows = batch.to_pylist()
        described = [describe(r["bytecode"] or "") for r in rows]
        table = pa.table({
            "address": [r["address"] for r in rows],
            "created_at": pa.array([r["created_at"] for r in rows], pa.int64()),
            **{key: pa.array([d[key] for d in described],
                             pa.list_(pa.string()) if key == "function_sighashes"
                             else pa.string() if key in ("sighash_set_hash", "proxy_implementation")
                             else pa.bool_())
               for key in described[0]},
        })
        writer = writer or pq.ParquetWriter(tmp, table.schema, compression="zstd")
        writer.write_table(table)
        total += len(rows)
    if writer is None:
        raise SystemExit("Không có contract nào thuộc node_set.")
    writer.close()
    tmp.replace(out)
    print(f"contract_info: {total} contract -> {out}")


if __name__ == "__main__":
    main()
