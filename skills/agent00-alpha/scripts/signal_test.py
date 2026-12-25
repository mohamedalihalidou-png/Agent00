#!/usr/bin/env python3
"""Does a signal say anything about what happens next? Measured before any trading rule is added.

  signal_test.py work/SPY_mom.csv --horizons 1,5,20
  signal_test.py work/SPY_mom.csv --col signal --end 2021-12-31     # keep later data unseen

For each horizon h the forward return runs from the NEXT bar's open to the open h bars
after that, so the signal is never paid with a price it could not have traded at.

  ic         Spearman rank correlation of signal and forward return
  t          t-statistic of ic, with the sample shrunk to n/h because h-bar returns overlap
  buckets    mean forward return per signal bucket, lowest signal first; an edge should rise across them
  halves     ic in the first and second half of the sample; a real effect keeps its sign
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bars  # noqa: E402


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    out, i = [0.0] * len(xs), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1  # tied values share the average rank
        i = j + 1
    return out


def pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    syy = sum((v - my) ** 2 for v in y)
    if sxx == 0 or syy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sxx * syy) ** 0.5


def spearman(x, y):
    return pearson(ranks(x), ranks(y))


def pairs(rows, col, h):
    out = []
    for t in range(len(rows) - h - 1):
        s = rows[t].get(col)
        if s is None:
            continue
        out.append((s, rows[t + 1 + h]["open"] / rows[t + 1]["open"] - 1))
    return out


def buckets(pts, k=5):
    values = sorted(set(s for s, _ in pts))
    if len(values) <= k:  # a signal with few levels is grouped by level
        return [{"signal": v, "n": sum(1 for s, _ in pts if s == v),
                 "mean_fwd": sum(f for s, f in pts if s == v) / sum(1 for s, _ in pts if s == v)} for v in values]
    pts = sorted(pts)
    size = len(pts) / k
    out = []
    for b in range(k):
        chunk = pts[int(b * size):int((b + 1) * size)]
        out.append({"bucket": b + 1, "n": len(chunk), "mean_fwd": sum(f for _, f in chunk) / len(chunk)})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--col", default="signal")
    ap.add_argument("--horizons", default="1,5,20")
    ap.add_argument("--start")
    ap.add_argument("--end")
    a = ap.parse_args()

    rows = _bars.read(a.path, a.start, a.end)
    report = {"file": a.path, "col": a.col, "bars": len(rows),
              "first": rows[0]["date"] if rows else None, "last": rows[-1]["date"] if rows else None, "horizons": {}}
    for h in [int(x) for x in a.horizons.split(",")]:
        pts = pairs(rows, a.col, h)
        if len(pts) < 30:
            report["horizons"][str(h)] = {"n": len(pts), "note": "fewer than 30 observations, not tested"}
            continue
        sig, fwd = [p[0] for p in pts], [p[1] for p in pts]
        ic = spearman(sig, fwd)
        n_eff = len(pts) / h
        t = None
        if ic is not None and n_eff > 3 and abs(ic) < 1:
            t = ic * ((n_eff - 2) / (1 - ic * ic)) ** 0.5
        half = len(pts) // 2
        bk = buckets(pts)
        report["horizons"][str(h)] = {
            "n": len(pts), "n_independent": round(n_eff, 1),
            "ic": None if ic is None else round(ic, 4), "t": None if t is None else round(t, 2),
            "hit_rate": round(sum(1 for s, f in pts if s != 0 and (s > 0) == (f > 0)) / max(1, sum(1 for s, _ in pts if s != 0)), 4),
            "halves": [None if v is None else round(v, 4) for v in (spearman(sig[:half], fwd[:half]), spearman(sig[half:], fwd[half:]))],
            "buckets": [dict(b, mean_fwd=round(b["mean_fwd"], 6)) for b in bk],
            "top_minus_bottom": round(bk[-1]["mean_fwd"] - bk[0]["mean_fwd"], 6),
        }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
