#!/usr/bin/env python3
"""Add a `signal` column to a bar file. The value on a row uses that bar's close and earlier, nothing later.

  signals.py --in data/SPY.csv --out work/SPY_mom.csv --signal momentum --lookback 120 --skip 5
  signals.py --in data/SPY.csv --out work/SPY_ma.csv  --signal ma_cross --fast 50 --slow 200

Positive means "expect up", negative "expect down", blank means not enough history yet.

  momentum   return over --lookback bars, ending --skip bars ago
  vol_mom    the same return divided by the volatility of that window
  ma_cross   fast average over slow average, minus one
  zscore     minus the z-score of the close against its --lookback window (mean reversion)
  rsi        (50 - RSI) / 50 over --lookback bars (mean reversion)
  breakout   +1 after a close above the prior --lookback high, -1 below the prior low, held until the other side
"""
import argparse
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bars  # noqa: E402


def momentum(rows, L, skip, by_vol=False):
    c = [r["close"] for r in rows]
    out = [None] * len(c)
    for t in range(L + skip, len(c)):
        ret = c[t - skip] / c[t - skip - L] - 1
        if by_vol:
            window = [c[i] / c[i - 1] - 1 for i in range(t - skip - L + 1, t - skip + 1)]
            sd = statistics.pstdev(window)
            out[t] = ret / (sd * L ** 0.5) if sd > 0 else None
        else:
            out[t] = ret
    return out


def ma_cross(rows, fast, slow):
    c = [r["close"] for r in rows]
    out = [None] * len(c)
    for t in range(slow - 1, len(c)):
        out[t] = (sum(c[t - fast + 1:t + 1]) / fast) / (sum(c[t - slow + 1:t + 1]) / slow) - 1
    return out


def zscore(rows, L):
    c = [r["close"] for r in rows]
    out = [None] * len(c)
    for t in range(L - 1, len(c)):
        window = c[t - L + 1:t + 1]
        sd = statistics.pstdev(window)
        out[t] = -(c[t] - sum(window) / L) / sd if sd > 0 else None
    return out


def rsi(rows, L):
    c = [r["close"] for r in rows]
    out = [None] * len(c)
    for t in range(L, len(c)):
        moves = [c[i] - c[i - 1] for i in range(t - L + 1, t + 1)]
        up, down = sum(m for m in moves if m > 0), -sum(m for m in moves if m < 0)
        value = 100.0 if down == 0 else 100 - 100 / (1 + up / down)
        out[t] = (50 - value) / 50
    return out


def breakout(rows, L):
    out, state = [None] * len(rows), 0.0
    for t in range(L, len(rows)):
        top = max(r["high"] for r in rows[t - L:t])
        bottom = min(r["low"] for r in rows[t - L:t])
        if rows[t]["close"] > top:
            state = 1.0
        elif rows[t]["close"] < bottom:
            state = -1.0
        out[t] = state
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--signal", required=True, choices=["momentum", "vol_mom", "ma_cross", "zscore", "rsi", "breakout"])
    ap.add_argument("--lookback", type=int, default=60)
    ap.add_argument("--skip", type=int, default=0)
    ap.add_argument("--fast", type=int, default=50)
    ap.add_argument("--slow", type=int, default=200)
    a = ap.parse_args()

    rows = _bars.read(a.src)
    if a.signal in ("momentum", "vol_mom"):
        sig = momentum(rows, a.lookback, a.skip, by_vol=a.signal == "vol_mom")
    elif a.signal == "ma_cross":
        sig = ma_cross(rows, a.fast, a.slow)
    elif a.signal == "zscore":
        sig = zscore(rows, a.lookback)
    elif a.signal == "rsi":
        sig = rsi(rows, a.lookback)
    else:
        sig = breakout(rows, a.lookback)
    for r, s in zip(rows, sig):
        r["signal"] = s
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    fields = [k for k in rows[0] if k != "signal"] + ["signal"]
    _bars.write(a.out, rows, fields)
    print(json.dumps({"signal": a.signal, "rows": len(rows), "with_signal": sum(s is not None for s in sig), "out": a.out}))


if __name__ == "__main__":
    main()
