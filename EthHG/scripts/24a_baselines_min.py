#!/usr/bin/env python3
"""Việc 3.2 (Kế hoạch Bài 1; RUNBOOK_paper P2b, mốc tối thiểu; ĐX v2 §6.2, mục chưa tick đầu tiên): baseline chỉ-tuổi và chỉ-bậc trên tập chia CHÍNH THỨC.

Khác bản thử 16/12 (scripts/21_cross_source.py) ở chỗ: dùng đúng train/val/test/test_late của 12_split.py
(phish là seed label=1, nền là seed không nhãn; bỏ 909 seed 'excluded'), không dùng khoảng theo first_seen.
Mọi seed có đủ cạnh trong cửa sổ nên KHÔNG cần quy tắc che.

Điểm số (không huấn luyện):
  - chỉ-bậc: all_out_degree + all_in_degree của 14_features18.py tại t* của tập (số cạnh, tính cả cạnh lặp), như 21.
  - chỉ-tuổi: age_days = t* - first_seen_global (14_features18.py, QC #23), như 21.
Hướng điểm: chọn trên TRAIN (giữ dấu nếu AUROC train >= 0,5, ngược lại đảo), rồi cố định cho val/test/test_late.
Đây là tham số duy nhất được "chọn", và chỉ chọn trên train. AUROC theo dấu gốc vẫn ghi để so với bản 16/12.

Khoảng tin cậy: kiểu DeLong (như 21). Bootstrap theo băng sẽ bổ sung khi định nghĩa băng được chốt.
RA: qc/24a_baselines_min.json, qc/24a_baselines_min.md
CHẠY (từ EthHG/): .venv_exp/bin/python scripts/24a_baselines_min.py
"""
import importlib.util
import json
import pathlib

import duckdb
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
G = ROOT / "graph/v1/main"
_s = importlib.util.spec_from_file_location("ev", ROOT / "scripts/eval_lib.py")
ev = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ev)

SPLITS = ("train", "val", "test", "test_late")
GROUPS = {"tat_ca": "true", "scamsniffer": "s.source_group = 'scamsniffer'"}


def load(c, sp):
    # Seed chưa có cạnh sạch nào tới t* thì không có dòng trong f18 (train: 14.664 không nhãn + 42 phish).
    # Giá trị thật của chúng là bậc 0; tuổi tính lại từ seeds.parquet theo đúng công thức của 14_features18.py.
    q = c.execute(f"""SELECT coalesce(s.label,0)::INT y, s.source_group sg, f.address IS NULL thieu_dt,
          coalesce(f.all_out_degree + f.all_in_degree, 0)::DOUBLE deg,
          ((s.t_star - s.first_seen) / 86400.0)::DOUBLE age, f.age_days::DOUBLE age_f18
        FROM '{G}/split/seeds.parquet' s LEFT JOIN '{G}/features/f18_{sp}.parquet' f USING(address)
        WHERE s.split = '{sp}'""").fetchnumpy()
    q = {k: np.asarray(v) for k, v in q.items()}
    ok = ~q["thieu_dt"]
    if not np.allclose(q["age"][ok], q["age_f18"][ok].astype(float), atol=1e-6):
        raise SystemExit(f"DỪNG: tuổi tính lại khác age_days của f18 ở tập {sp}.")
    return q


def main():
    c = duckdb.connect()
    D = {sp: load(c, sp) for sp in SPLITS}
    tr = D["train"]
    sign = {}
    for m in ("deg", "age"):
        a = ev.auroc(tr[m][tr["y"] == 1], tr[m][tr["y"] == 0])
        sign[m] = 1.0 if a >= 0.5 else -1.0
    R = {"huong_chon_tren_train": {m: ("giữ" if s > 0 else "đảo") for m, s in sign.items()},
         "seed_chua_co_canh_toi_t_star": {sp: {"phish": int((d["thieu_dt"] & (d["y"] == 1)).sum()),
                                               "khong_nhan": int((d["thieu_dt"] & (d["y"] == 0)).sum())} for sp, d in D.items()},
         "ket_qua": {}}
    for sp, d in D.items():
        R["ket_qua"][sp] = {}
        for gname in GROUPS:
            pos = (d["y"] == 1) & ((d["sg"] == "scamsniffer") if gname == "scamsniffer" else True)
            neg = d["y"] == 0
            R["ket_qua"][sp][gname] = {}
            for m, nm in (("deg", "chi_bac"), ("age", "chi_tuoi")):
                s = sign[m] * d[m]
                r = ev.measure(s[pos], s[neg], d["deg"][pos], d["deg"][neg])
                r["auroc_dau_goc"] = ev.auroc(d[m][pos], d[m][neg])
                R["ket_qua"][sp][gname][nm] = r
    (ROOT / "qc/24a_baselines_min.json").write_text(json.dumps(R, ensure_ascii=False, indent=1) + "\n")
    (ROOT / "qc/24a_baselines_min.md").write_text(report(R))
    print(report(R))


def report(R):
    f = lambda x: "–" if x is None else f"{x:.3f}"
    pct = lambda x: "–" if x is None else f"{100 * x:.2f}%"
    L = ["# Baseline chỉ-tuổi và chỉ-bậc trên tập chia chính thức (việc 3.2)", "",
         "Sinh bởi `scripts/24a_baselines_min.py`. Không sửa tay.", "",
         f"Hướng điểm chọn trên train: chỉ-bậc **{R['huong_chon_tren_train']['deg']}**, chỉ-tuổi **{R['huong_chon_tren_train']['age']}** "
         "(\"đảo\" nghĩa là ví càng trẻ càng bị xếp nghi ngờ hơn). Không có tham số nào khác.", "",
         "Nền là seed không nhãn của cùng tập. AUPRC quy về tỉ lệ 1:100. Precision thật quy về tỉ lệ 1:13.800 ở ngưỡng FPR 1%. "
         "Khoảng tin cậy 95% kiểu DeLong; bootstrap theo băng sẽ bổ sung khi chốt định nghĩa băng.", "",
         "Seed chưa có cạnh sạch nào tới t\\* (giữ lại với bậc 0; tuổi tính từ `seeds.parquet`): " +
         "; ".join(f"{sp} {v['phish']} phish, {v['khong_nhan']:,} không nhãn" for sp, v in R["seed_chua_co_canh_toi_t_star"].items()) + ".", ""]
    for g, gt in (("tat_ca", "Mọi phish (ScamSniffer và MulDiGraph/B4E)"), ("scamsniffer", "Chỉ phish ScamSniffer")):
        L += [f"## {gt}", "",
              "| Tập | Baseline | Số phish | Số nền | AUROC [95%] | AUROC dấu gốc | AUROC khớp bậc | AUPRC 1:100 | Recall FPR 1% | Recall FPR 0,1% | Precision@100 | Precision thật (FPR 1%) |",
              "|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
        for sp, d in R["ket_qua"].items():
            for nm, t in (("chi_bac", "Chỉ bậc"), ("chi_tuoi", "Chỉ tuổi")):
                r = d[g][nm]
                L.append(f"| {sp} | {t} | {r['n_pos']:,} | {r['n_nen']:,} | {f(r['auroc'])} [{f(r['auroc_ci'][0])}; {f(r['auroc_ci'][1])}] | "
                         f"{f(r['auroc_dau_goc'])} | {f(r['auroc_khop_bac'])} | {f(r['auprc_1_100'])} | {f(r['recall_fpr1'])} | "
                         f"{f(r['recall_fpr01'])} | {f(r['precision_at_100'])} | {pct(r['precision_thuc_fpr1'])} |")
        L.append("")
    L += ["AUROC khớp bậc của baseline chỉ-bậc gần 0,5 là đúng kỳ vọng: khi đã khớp bậc thì điểm bậc không còn thông tin.",
          "test_late: nhãn ScamSniffer chưa chín (ĐX v2 §6.2), chỉ tham khảo.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
