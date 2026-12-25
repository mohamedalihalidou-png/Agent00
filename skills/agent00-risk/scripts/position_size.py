#!/usr/bin/env python3
"""Position sizing and survival arithmetic. A calculator: it places nothing.

  position_size.py fixed --account 10000 --risk-pct 1 --entry 100 --stop 96
  position_size.py vol-target --csv data/SPY.csv --account 10000 --target-vol 0.10
  position_size.py kelly --win-rate 0.45 --payoff 2.0
  position_size.py ruin --win-rate 0.45 --payoff 2.0 --risk-pct 1 --ruin-dd 0.30 --trades 500

  fixed        units so that a stop-out loses --risk-pct of the account
  vol-target   notional that brings recent volatility to --target-vol a year
  kelly        growth-optimal fraction for a win rate and a payoff ratio; full Kelly is a ceiling, not a plan
  ruin         share of simulated paths that hit a --ruin-dd drawdown within --trades trades
"""
import argparse
import csv
import json
import random


def fixed(a):
    per_unit = abs(a.entry - a.stop) * a.multiplier
    if per_unit == 0:
        raise SystemExit("entry and stop are the same price")
    risk = a.account * a.risk_pct / 100
    units = risk / per_unit
    if a.whole:
        units = float(int(units))
    notional = units * a.entry * a.multiplier
    return {"side": "long" if a.stop < a.entry else "short", "units": round(units, 6),
            "risk_amount": round(units * per_unit, 2), "notional": round(notional, 2),
            "leverage": round(notional / a.account, 3), "stop_distance_pct": round(abs(a.entry - a.stop) / a.entry * 100, 3)}


def vol_target(a):
    with open(a.csv, newline="") as f:
        closes = [float(r["close"]) for r in csv.DictReader(f)][-(a.lookback + 1):]
    if len(closes) < 21:
        raise SystemExit("need at least 21 closes")
    rets = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
    m = sum(rets) / len(rets)
    vol = (sum((r - m) ** 2 for r in rets) / (len(rets) - 1)) ** 0.5 * a.ppy ** 0.5
    weight = min(a.max_leverage, a.target_vol / vol) if vol > 0 else 0.0
    return {"realised_vol": round(vol, 4), "weight": round(weight, 4), "notional": round(weight * a.account, 2),
            "units": round(weight * a.account / closes[-1], 6), "last_close": closes[-1], "bars_used": len(rets)}


def kelly(a):
    p, b = a.win_rate, a.payoff
    f = p - (1 - p) / b
    return {"edge_per_unit_risked": round(p * b - (1 - p), 4), "full_kelly": round(f, 4),
            "half_kelly": round(f / 2, 4), "quarter_kelly": round(f / 4, 4),
            "note": "no edge: the right size is zero" if f <= 0 else
            "the inputs are estimates; an overstated win rate makes full Kelly ruinous, so stay at half or less"}


def ruin(a):
    rng, hit, ends = random.Random(a.seed), 0, []
    risk = a.risk_pct / 100
    for _ in range(a.sims):
        eq = peak = 1.0
        dead = False
        for _ in range(a.trades):
            eq *= 1 + risk * a.payoff if rng.random() < a.win_rate else 1 - risk
            peak = max(peak, eq)
            if eq / peak - 1 <= -a.ruin_dd:
                dead = True
                break
        hit += dead
        ends.append(eq)
    ends.sort()
    return {"probability_of_ruin": round(hit / a.sims, 4), "ruin_means": "a drawdown of %.0f%%" % (a.ruin_dd * 100),
            "median_final_equity": round(ends[len(ends) // 2], 3), "p05_final_equity": round(ends[int(0.05 * len(ends))], 3),
            "sims": a.sims, "trades": a.trades}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fixed")
    p.add_argument("--account", type=float, required=True)
    p.add_argument("--risk-pct", type=float, default=1.0)
    p.add_argument("--entry", type=float, required=True)
    p.add_argument("--stop", type=float, required=True)
    p.add_argument("--multiplier", type=float, default=1.0, help="contract size or point value")
    p.add_argument("--whole", action="store_true", help="round down to whole units")
    p = sub.add_parser("vol-target")
    p.add_argument("--csv", required=True)
    p.add_argument("--account", type=float, required=True)
    p.add_argument("--target-vol", type=float, default=0.10)
    p.add_argument("--lookback", type=int, default=60)
    p.add_argument("--ppy", type=int, default=252)
    p.add_argument("--max-leverage", type=float, default=1.0)
    p = sub.add_parser("kelly")
    p.add_argument("--win-rate", type=float, required=True)
    p.add_argument("--payoff", type=float, required=True, help="average win divided by average loss")
    p = sub.add_parser("ruin")
    p.add_argument("--win-rate", type=float, required=True)
    p.add_argument("--payoff", type=float, required=True)
    p.add_argument("--risk-pct", type=float, default=1.0)
    p.add_argument("--ruin-dd", type=float, default=0.30)
    p.add_argument("--trades", type=int, default=500)
    p.add_argument("--sims", type=int, default=5000)
    p.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    print(json.dumps({"fixed": fixed, "vol-target": vol_target, "kelly": kelly, "ruin": ruin}[a.cmd](a), indent=2))


if __name__ == "__main__":
    main()
