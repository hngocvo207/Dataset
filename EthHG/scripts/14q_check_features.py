"""Đối chiếu 14_features18.py với hàm gốc trong select_add_features.py trên 300 seed ngẫu nhiên (tập test)."""
import ast, datetime, json, pathlib
import duckdb, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; G = ROOT / "graph/v1/main"
src = (ROOT.parents[1] / "Dynamic_Feature/Dataset/select_add_features.py").read_text()
ns = {"np": np, "datetime": datetime.datetime, "timedelta": datetime.timedelta}
for f in ast.parse(src).body:      # chỉ nạp hai hàm gốc, không cần networkx/pandas
    if isinstance(f, ast.FunctionDef) and f.name in ("extract_basic_features", "extract_temporal_features"):
        f.args.args = [a for a in f.args.args]
        for a in f.args.args: a.annotation = None
        exec(compile(ast.Module([f], []), "ref", "exec"), ns)
c = duckdb.connect(str(ROOT / "graph/v1/g0/ends.duckdb"), read_only=True)
t = json.load(open(ROOT / "qc/12_split_summary.json"))["t_star"]["test"]["unix"]
F = f"'{G}/features/f18_test.parquet'"
cur = c.execute(f"""WITH q AS (SELECT n.i, s.label, f.*, row_number() OVER (PARTITION BY s.label ORDER BY hash(f.address)) r
  FROM {F} f JOIN '{G}/split/seeds.parquet' s USING(address) JOIN n USING(address)
  WHERE s.split IN ('train','val','test') AND all_out_degree+all_in_degree<20000) SELECT * FROM q WHERE r<=150""")
names = [d[0] for d in cur.description]; rows = [dict(zip(names, r)) for r in cur.fetchall()]
idl = ",".join(str(r["i"]) for r in rows)
E = c.execute(f"SELECT s,d,ts,tx,amt FROM e WHERE ts<={t} AND (s IN ({idl}) OR d IN ({idl}))").fetchall()
U = lambda x: datetime.datetime.fromtimestamp(x, datetime.timezone.utc).replace(tzinfo=None)
bad, n = {}, 0
for r in rows:
    for sc in ("tx", "all"):
        o = [dict(amount=a, timestamp=U(ts)) for s, d, ts, tx, a in E if s == r["i"] and (tx or sc == "all")]
        i = [dict(amount=a, timestamp=U(ts)) for s, d, ts, tx, a in E if d == r["i"] and (tx or sc == "all")]
        if sc == "all":            # hàm gốc không biết cạnh token không có ETH -> chỉ so đếm và thời gian
            for x in o + i: x["amount"] = x["amount"] or 0.0
        ns["get_node_transactions"] = lambda G_, n_: (o, i)
        ref = {**ns["extract_basic_features"](None, 0), **ns["extract_temporal_features"](None, 0)}
        for k, v in ref.items():
            if sc == "all" and "amount" in k and k[:3] in ("min", "avg"): continue
            n += 1
            g = float(r[f"{sc}_{k}"])
            if abs(g - v) > 2e-6 + 1e-6 * abs(v): bad.setdefault(f"{sc}_{k}", []).append((g, v))
print("seed:", len(rows), "giá trị so:", n, "lệch:", sum(map(len, bad.values())))
for k, v in bad.items(): print(k, len(v), v[:3])
