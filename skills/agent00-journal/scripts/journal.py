#!/usr/bin/env python3
"""A trade journal in one CSV, and the numbers that come out of it. Works for paper and real trades alike.

  journal.py add --date 2026-01-05 --symbol XAUUSD --side long --entry 2650 --exit 2671 --stop 2640 \
                 --size 1 --setup "london breakout" --notes "took it late"
  journal.py stats
  journal.py stats --by setup

R is the result measured in units of the risk taken: (exit - entry) / (entry - stop) for a long.
Expectancy in R is the average R per trade; it is the one figure that says whether the process pays.
"""
import argparse
import csv
import json
import os

FIELDS = ["date", "symbol", "side", "entry", "exit", "stop", "size", "fees", "setup", "paper", "notes", "pnl", "r"]


def add(a):
    sign = 1 if a.side == "long" else -1
    risk = (a.entry - a.stop) * sign
    if risk <= 0:
        raise SystemExit("the stop is on the wrong side of the entry for a %s" % a.side)
    pnl = (a.exit - a.entry) * sign * a.size - a.fees
    r = (a.exit - a.entry) * sign / risk
    new = not os.path.exists(a.file)
    os.makedirs(os.path.dirname(os.path.abspath(a.file)), exist_ok=True)
    with open(a.file, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(FIELDS)
        w.writerow([a.date, a.symbol, a.side, a.entry, a.exit, a.stop, a.size, a.fees, a.setup,
                    "no" if a.real else "yes", a.notes, round(pnl, 2), round(r, 3)])
    return {"logged": a.symbol, "pnl": round(pnl, 2), "r": round(r, 3), "file": a.file}


def summary(rs, pnls):
    n = len(rs)
    wins, losses = [x for x in rs if x > 0], [x for x in rs if x <= 0]
    streak = worst = 0
    eq = peak = dd = 0.0
    for x in rs:
        streak = streak + 1 if x <= 0 else 0
        worst = max(worst, streak)
        eq += x
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return {"trades": n, "win_rate": round(len(wins) / n, 4),
            "avg_win_r": round(sum(wins) / len(wins), 3) if wins else None,
            "avg_loss_r": round(sum(losses) / len(losses), 3) if losses else None,
            "expectancy_r": round(sum(rs) / n, 3), "total_r": round(sum(rs), 2),
            "profit_factor": round(sum(wins) / -sum(losses), 3) if losses and sum(losses) < 0 else None,
            "max_losing_streak": worst, "max_drawdown_r": round(dd, 2), "total_pnl": round(sum(pnls), 2),
            "note": "fewer than 30 trades: treat every figure here as noise" if n < 30 else ""}


def stats(a):
    if not os.path.exists(a.file):
        raise SystemExit("no journal at %s yet" % a.file)
    with open(a.file, newline="") as f:
        rows = [r for r in csv.DictReader(f) if a.paper == "all" or r["paper"] == a.paper]
    if not rows:
        raise SystemExit("no trades match")
    rows.sort(key=lambda r: r["date"])
    out = {"all": summary([float(r["r"]) for r in rows], [float(r["pnl"]) for r in rows])}
    if a.by:
        groups = {}
        for r in rows:
            groups.setdefault(r[a.by] or "(none)", []).append(r)
        out["by_" + a.by] = {k: summary([float(r["r"]) for r in v], [float(r["pnl"]) for r in v])
                             for k, v in sorted(groups.items())}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", default="journal/trades.csv")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("--date", required=True)
    p.add_argument("--symbol", required=True)
    p.add_argument("--side", required=True, choices=["long", "short"])
    p.add_argument("--entry", type=float, required=True)
    p.add_argument("--exit", type=float, required=True)
    p.add_argument("--stop", type=float, required=True, help="the stop planned BEFORE entry, not where it ended up")
    p.add_argument("--size", type=float, default=1.0)
    p.add_argument("--fees", type=float, default=0.0)
    p.add_argument("--setup", default="")
    p.add_argument("--notes", default="")
    p.add_argument("--real", action="store_true", help="a real-money trade; the default is paper")
    p = sub.add_parser("stats")
    p.add_argument("--by", choices=["setup", "symbol", "side"])
    p.add_argument("--paper", default="all", choices=["all", "yes", "no"])
    a = ap.parse_args()
    print(json.dumps(add(a) if a.cmd == "add" else stats(a), indent=2))


if __name__ == "__main__":
    main()
