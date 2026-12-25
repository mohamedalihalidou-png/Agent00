#!/usr/bin/env python3
"""Backtest one signal column on one instrument, with costs, and no lookahead.

  backtest.py work/SPY_mom.csv --mode long_flat --cost-bps 5 --split 0.7
  backtest.py work/BTC_ma.csv  --mode long_short --cost-bps 10 --ppy 365 --log research/trials.csv --label "ma 50/200"

The position is decided from the signal at a bar's close and filled at the NEXT bar's
open. Every change of position pays --cost-bps per unit traded (commission, half the
spread and slippage together). Shorts pay no borrow fee here, so a short-heavy result
is flattered.

  long_flat    long when signal > threshold, otherwise out
  long_short   long above +threshold, short below -threshold, otherwise out
  continuous   position = signal clipped to [-1, 1]

--split 0.7 reports the first 70% and the last 30% of bars apart. Choose parameters on
the first part only. --log appends the run to a trials file so the number of things
tried is on record for robustness.py.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bars  # noqa: E402


def targets(rows, col, mode, threshold):
    out = []
    for r in rows:
        s = r.get(col)
        if s is None:
            p = 0.0
        elif mode == "continuous":
            p = max(-1.0, min(1.0, s))
        else:
            p = 1.0 if s > threshold else (-1.0 if s < -threshold else 0.0)
            if mode == "long_flat" and p < 0:
                p = 0.0
        out.append(p)
    return out


def simulate(rows, target, cost):
    """Per-bar returns and the position held in each bar. Bar 0 is never traded."""
    n = len(rows)
    rets, held, turnover, prev = [0.0] * n, [0.0] * n, 0.0, 0.0
    for i in range(1, n):
        o, c, pc = rows[i]["open"], rows[i]["close"], rows[i - 1]["close"]
        new = target[i - 1]                 # decided at the previous close
        g = 1 + prev * (o / pc - 1)         # the old position carries the overnight gap
        g *= 1 - cost * abs(new - prev)     # pay to change it at the open
        g *= 1 + new * (c / o - 1)          # the new position earns open to close
        rets[i], held[i] = g - 1, new
        turnover += abs(new - prev)
        prev = new
    return rets, held, turnover


def benchmark(rows):
    out = [0.0] * len(rows)
    for i in range(1, len(rows)):
        base = rows[i]["open"] if i == 1 else rows[i - 1]["close"]
        out[i] = rows[i]["close"] / base - 1
    return out


def metrics(rets, ppy):
    n = len(rets)
    if n < 2:
        return {"bars": n}
    eq, peak, dd = 1.0, 1.0, 0.0
    for r in rets:
        eq *= 1 + r
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    mean = sum(rets) / n
    sd = (sum((r - mean) ** 2 for r in rets) / (n - 1)) ** 0.5
    down = (sum(min(r, 0.0) ** 2 for r in rets) / n) ** 0.5
    cagr = eq ** (ppy / n) - 1 if eq > 0 else -1.0
    return {"bars": n, "total_return": round(eq - 1, 4), "cagr": round(cagr, 4),
            "vol": round(sd * ppy ** 0.5, 4),
            "sharpe": round(mean / sd * ppy ** 0.5, 3) if sd > 0 else None,
            "sortino": round(mean / down * ppy ** 0.5, 3) if down > 0 else None,
            "max_drawdown": round(dd, 4), "calmar": round(cagr / -dd, 3) if dd < 0 else None}


def trades(rets, held):
    """One trade is a run of bars on the same side. Returns the compounded return of each."""
    out, cur, side = [], None, 0
    for r, p in zip(rets, held):
        s = (p > 0) - (p < 0)
        if s != side:
            if cur is not None:
                out.append(cur - 1)
            cur, side = (1.0 if s else None), s
        if cur is not None:
            cur *= 1 + r
    if cur is not None:
        out.append(cur - 1)
    return out


def trade_stats(ts):
    if not ts:
        return {"count": 0}
    wins, losses = [t for t in ts if t > 0], [t for t in ts if t <= 0]
    return {"count": len(ts), "win_rate": round(len(wins) / len(ts), 4),
            "avg_win": round(sum(wins) / len(wins), 4) if wins else None,
            "avg_loss": round(sum(losses) / len(losses), 4) if losses else None,
            "profit_factor": round(sum(wins) / -sum(losses), 3) if losses and sum(losses) < 0 else None,
            "expectancy": round(sum(ts) / len(ts), 5)}


def run(rows, col="signal", mode="long_flat", threshold=0.0, cost_bps=5.0, ppy=252, split=None):
    target = targets(rows, col, mode, threshold)
    rets, held, turnover = simulate(rows, target, cost_bps / 1e4)
    live = rets[1:]
    out = {"strategy": metrics(live, ppy), "buy_and_hold": metrics(benchmark(rows)[1:], ppy),
           "trades": trade_stats(trades(live, held[1:])),
           "exposure": round(sum(1 for p in held[1:] if p != 0) / max(1, len(live)), 4),
           "turnover_per_year": round(turnover / max(1, len(live)) * ppy, 2)}
    if split:
        cut = int(len(live) * split)
        out["in_sample"] = dict(metrics(live[:cut], ppy), last=rows[cut]["date"])
        out["out_of_sample"] = dict(metrics(live[cut:], ppy), first=rows[cut + 1]["date"] if cut + 1 < len(rows) else None)
    return out, rets, held


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--col", default="signal")
    ap.add_argument("--mode", default="long_flat", choices=["long_flat", "long_short", "continuous"])
    ap.add_argument("--threshold", type=float, default=0.0)
    ap.add_argument("--cost-bps", type=float, default=5.0, help="cost per unit of position traded, in basis points")
    ap.add_argument("--ppy", type=int, default=252, help="bars per year: 252 daily stocks, 365 daily crypto, 52 weekly")
    ap.add_argument("--split", type=float, help="fraction of bars used as in-sample, e.g. 0.7")
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--equity-out", help="write date,ret,position,equity here")
    ap.add_argument("--log", help="append this run to a trials file")
    ap.add_argument("--label", default="")
    a = ap.parse_args()

    rows = _bars.read(a.path, a.start, a.end)
    if len(rows) < 30:
        raise SystemExit("only %d bars in range: not enough to test" % len(rows))
    out, rets, held = run(rows, a.col, a.mode, a.threshold, a.cost_bps, a.ppy, a.split)
    out = dict({"file": a.path, "first": rows[0]["date"], "last": rows[-1]["date"], "mode": a.mode,
                "cost_bps": a.cost_bps, "label": a.label}, **out)

    if a.equity_out:
        os.makedirs(os.path.dirname(os.path.abspath(a.equity_out)), exist_ok=True)
        eq = 1.0
        with open(a.equity_out, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "ret", "position", "equity"])
            for r, x, p in zip(rows, rets, held):
                eq *= 1 + x
                w.writerow([r["date"], x, p, eq])
    if a.log:
        os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
        new = not os.path.exists(a.log)
        s = out["strategy"]
        with open(a.log, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["run_at", "file", "label", "mode", "cost_bps", "first", "last", "sharpe", "cagr", "max_drawdown"])
            w.writerow([datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), a.path, a.label, a.mode,
                        a.cost_bps, rows[0]["date"], rows[-1]["date"], s.get("sharpe"), s.get("cagr"), s.get("max_drawdown")])
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
