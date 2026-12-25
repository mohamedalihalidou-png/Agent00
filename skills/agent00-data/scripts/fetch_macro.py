#!/usr/bin/env python3
"""Fetch one FRED series (rates, CPI, unemployment, spreads) as date,value. No key needed.

  fetch_macro.py --series DGS10 --start 2000-01-01 --out data/DGS10.csv

FRED shows the latest revision of each figure, not what was known on the day. For a
backtest, lag the series by its release delay or use ALFRED vintages.
"""
import argparse
import csv
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _http  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--series", required=True, help="FRED series id, e.g. DGS10, CPIAUCSL, UNRATE, T10Y2Y")
    ap.add_argument("--start", default="1990-01-01")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=%s&cosd=%s" % (a.series, a.start)
    text = _http.get(url, retries=1, timeout=15).decode("utf-8", "replace")
    rows = []
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 2 or not r[0][:4].isdigit():
            continue
        try:
            rows.append([r[0], float(r[1])])
        except ValueError:
            continue  # FRED writes "." for a missing observation
    if not rows:
        raise SystemExit("no observations for %s: %s" % (a.series, text[:120].strip()))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "value"])
        w.writerows(rows)
    print(json.dumps({"series": a.series, "rows": len(rows), "first": rows[0][0], "last": rows[-1][0], "out": a.out}))


if __name__ == "__main__":
    main()
