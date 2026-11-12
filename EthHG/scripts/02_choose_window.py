#!/usr/bin/env python3
"""Bước 2: tính mật độ nhãn và so các cửa sổ chính, từ label_month_activity và label_contracts.

Đầu ra: qc/label_density.csv, qc/window_candidates.csv.
Với mỗi cửa sổ chính, tính luôn số phisher còn dùng được ở OOT 2024 sau khi loại các địa chỉ
đã hoạt động trong cửa sổ đó (xấp xỉ EXCLUDE_TABLE, vì seed dương là phisher EOA hoạt động).
"""
import collections
import csv
import datetime as dt
import pathlib

import yaml
from google.cloud import bigquery

ROOT = pathlib.Path(__file__).resolve().parents[1]
WINDOW = 12
LAST_START = dt.date(2023, 1, 1)


def add_months(day, n):
    index = day.year * 12 + day.month - 1 + n
    return dt.date(index // 12, index % 12 + 1, 1)


def main():
    cfg = yaml.safe_load(open(ROOT / "config_main.yaml"))
    client = bigquery.Client(project=cfg["project"], location="US")
    shared = f"{cfg['project']}.{cfg['shared']}"
    rows = client.query(f"""
        SELECT a.address, a.month, a.label_type, a.sources, c.created_at
        FROM `{shared}.label_month_activity` a
        LEFT JOIN `{shared}.label_contracts` c USING (address)
        WHERE a.label_type = 'phish'
    """).result()

    # Một địa chỉ chỉ là EOA trong cửa sổ nếu chưa có contract tại đó trước T1.
    active = collections.defaultdict(set)
    created = {}
    old_source = {}
    for r in rows:
        active[r.month].add(r.address)
        if r.created_at:
            created[r.address] = r.created_at.date()
        old_source[r.address] = "scamsniffer" not in r.sources

    months = [add_months(dt.date(2021, 1, 1), i) for i in range(48)]
    (ROOT / "qc").mkdir(exist_ok=True)
    with open(ROOT / "qc" / "label_density.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["month", "phish_active", "from_old_lists", "from_scamsniffer", "eoa_at_month"])
        for m in months:
            members = active[m]
            eoa = [a for a in members if not (a in created and created[a] <= add_months(m, 1))]
            writer.writerow([m.isoformat()[:7], len(members), sum(old_source[a] for a in members),
                             sum(not old_source[a] for a in members), len(eoa)])

    def eoa_set(start, end):
        found = set()
        day = start
        while day < end:
            found |= active[day]
            day = add_months(day, 1)
        return {a for a in found if not (a in created and created[a] < end)}

    oot = eoa_set(dt.date(2024, 1, 1), dt.date(2025, 1, 1))
    results = []
    start = dt.date(2021, 1, 1)
    while start <= LAST_START:
        end = add_months(start, WINDOW)
        main_set = eoa_set(start, end)
        monthly_sum = sum(len(active[add_months(start, i)]) for i in range(WINDOW))
        results.append([start.isoformat()[:7], add_months(end, -1).isoformat()[:7], monthly_sum, len(main_set),
                        len(oot), len(oot - main_set), 101 * len(main_set)])
        start = add_months(start, 1)
    with open(ROOT / "qc" / "window_candidates.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["start", "end", "sum_monthly_active", "phish_eoa", "oot_phish_eoa",
                         "oot_after_exclusion", "seeds_if_ratio_100"])
        writer.writerows(results)

    for row in sorted(results, key=lambda r: (-r[2], r[0]))[:8]:
        print(row)
    print("OOT 2024 phish EOA:", len(oot))
    print("Có hoạt động ít nhất một tháng 2021-2024:", len({a for s in active.values() for a in s}))


if __name__ == "__main__":
    main()
