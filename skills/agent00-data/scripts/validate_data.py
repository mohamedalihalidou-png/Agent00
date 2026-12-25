#!/usr/bin/env python3
"""Check a bar file before anything is tested on it. Exits 1 when an error is found.

  validate_data.py data/SPY.csv
  validate_data.py data/BTCUSDT.csv --max-gap-days 2

Errors make a file unusable (unsorted dates, duplicates, impossible bars).
Warnings need a human look (a 50% one-bar move is often an unadjusted split).
"""
import argparse
import csv
import json
import sys
from datetime import datetime

NEED = ["date", "open", "high", "low", "close"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--max-ret", type=float, default=0.5, help="warn on a one-bar move above this fraction")
    ap.add_argument("--max-gap-days", type=int, default=5, help="warn on a calendar gap longer than this")
    a = ap.parse_args()

    errors, warnings = [], []
    with open(a.path, newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in NEED if c not in (reader.fieldnames or [])]
        if missing:
            print(json.dumps({"ok": False, "errors": ["missing columns: %s" % ", ".join(missing)]}))
            sys.exit(1)
        raw = list(reader)

    prev_date, prev_close, same, zero_vol, seen = None, None, 1, 0, set()
    for n, r in enumerate(raw, start=2):  # line numbers as a spreadsheet shows them
        d = r["date"]
        try:
            o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
        except (TypeError, ValueError):
            errors.append("line %d (%s): a price is not a number" % (n, d))
            continue
        if d in seen:
            errors.append("line %d: duplicate date %s" % (n, d))
        seen.add(d)
        if prev_date and d < prev_date:
            errors.append("line %d: %s comes after %s" % (n, d, prev_date))
        if min(o, h, l, c) <= 0:
            errors.append("line %d (%s): price at or below zero" % (n, d))
        elif h < max(o, c) * (1 - 1e-9) or l > min(o, c) * (1 + 1e-9) or h < l:
            errors.append("line %d (%s): high/low do not contain open/close" % (n, d))
        if prev_close and prev_close > 0 and abs(c / prev_close - 1) > a.max_ret:
            warnings.append("%s: one-bar move of %.0f%%, check for an unadjusted split" % (d, (c / prev_close - 1) * 100))
        if prev_date and len(d) == 10 and len(prev_date) == 10:
            try:
                gap = (datetime.strptime(d, "%Y-%m-%d") - datetime.strptime(prev_date, "%Y-%m-%d")).days
                if gap > a.max_gap_days:
                    warnings.append("%s: %d calendar days since the previous bar" % (d, gap))
            except ValueError:
                errors.append("line %d: date %s is not YYYY-MM-DD" % (n, d))
        same = same + 1 if prev_close is not None and c == prev_close else 1
        if same == 5:
            warnings.append("%s: close unchanged for 5 bars, possibly a stale feed or a halt" % d)
        try:
            if float(r.get("volume") or 0) == 0:
                zero_vol += 1
        except ValueError:
            pass
        prev_date, prev_close = d, c

    if raw and "volume" in raw[0] and zero_vol / len(raw) > 0.05:
        warnings.append("%d of %d bars have zero volume" % (zero_vol, len(raw)))
    if len(raw) < 250:
        warnings.append("only %d bars: too few for a result to mean much" % len(raw))
    out = {"ok": not errors, "rows": len(raw), "first": raw[0]["date"] if raw else None,
           "last": raw[-1]["date"] if raw else None, "errors": errors[:50], "warnings": warnings[:50]}
    print(json.dumps(out, indent=2))
    sys.exit(0 if out["ok"] else 1)


if __name__ == "__main__":
    main()
