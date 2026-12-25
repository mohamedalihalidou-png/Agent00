#!/usr/bin/env python3
"""Try to break a backtest before believing it. Takes the same inputs as backtest.py.

  robustness.py work/SPY_mom.csv --mode long_flat --cost-bps 5 --trials-log research/trials.csv
  robustness.py work/SPY_mom.csv --mode long_flat --trials 40

  costs       Sharpe and CAGR as the cost per trade rises; where the edge dies
  years       return and Sharpe for each calendar year
  bootstrap   a 90% range for the Sharpe from resampling 20-bar blocks of returns
  deflated    the chance the Sharpe beats what the best of N lucky tries would show
              (Bailey and Lopez de Prado's deflated Sharpe ratio). N is --trials, or the
              number of rows in --trials-log. Be honest about N: every variant looked at counts.
  flags       plain-language reasons to distrust the result; an empty list is not proof of an edge
"""
import argparse
import csv
import json
import os
import random
import sys
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bars  # noqa: E402
import backtest as bt  # noqa: E402

N01 = NormalDist()


def sharpe(rets):
    n = len(rets)
    if n < 2:
        return None
    m = sum(rets) / n
    sd = (sum((r - m) ** 2 for r in rets) / (n - 1)) ** 0.5
    return m / sd if sd > 0 else None


def bootstrap(rets, ppy, block=20, sims=1000, seed=7):
    rng, n, out = random.Random(seed), len(rets), []
    for _ in range(sims):
        sample = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(rets[start:start + block])
        s = sharpe(sample[:n])
        if s is not None:
            out.append(s * ppy ** 0.5)
    out.sort()
    if not out:
        return None
    pick = lambda q: round(out[min(len(out) - 1, int(q * len(out)))], 3)  # noqa: E731
    return {"p05": pick(0.05), "median": pick(0.5), "p95": pick(0.95),
            "share_at_or_below_zero": round(sum(1 for s in out if s <= 0) / len(out), 4)}


def deflated(rets, trials, trial_sd=None):
    """Probability that the true per-bar Sharpe exceeds the best one expected from `trials` skill-less tries."""
    n, sr = len(rets), sharpe(rets)
    if sr is None or n < 30:
        return None
    m = sum(rets) / n
    sd = (sum((r - m) ** 2 for r in rets) / n) ** 0.5
    skew = sum((r - m) ** 3 for r in rets) / n / sd ** 3
    kurt = sum((r - m) ** 4 for r in rets) / n / sd ** 4
    sd_trials = trial_sd if trial_sd else (1 / (n - 1)) ** 0.5  # spread of a zero-skill Sharpe estimate
    if trials > 1:
        gamma = 0.5772156649
        bar = sd_trials * ((1 - gamma) * N01.inv_cdf(1 - 1 / trials) + gamma * N01.inv_cdf(1 - 1 / (trials * 2.718281828)))
    else:
        bar = 0.0
    denom = (1 - skew * sr + (kurt - 1) / 4 * sr * sr) ** 0.5
    return {"trials": trials, "sharpe_per_bar": round(sr, 5), "bar_to_beat_per_bar": round(bar, 5),
            "probability": round(N01.cdf((sr - bar) * (n - 1) ** 0.5 / denom), 4),
            "skew": round(skew, 3), "kurtosis": round(kurt, 3)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    ap.add_argument("--col", default="signal")
    ap.add_argument("--mode", default="long_flat", choices=["long_flat", "long_short", "continuous"])
    ap.add_argument("--threshold", type=float, default=0.0)
    ap.add_argument("--cost-bps", type=float, default=5.0)
    ap.add_argument("--ppy", type=int, default=252)
    ap.add_argument("--split", type=float, default=0.7)
    ap.add_argument("--trials", type=int, help="how many variants were tried to get here")
    ap.add_argument("--trials-log", help="count trials from the file backtest.py --log writes")
    ap.add_argument("--start")
    ap.add_argument("--end")
    a = ap.parse_args()

    rows = _bars.read(a.path, a.start, a.end)
    base, rets, _ = bt.run(rows, a.col, a.mode, a.threshold, a.cost_bps, a.ppy, a.split)
    live = rets[1:]

    costs = []
    for c in (0, 2, 5, 10, 20, 50):
        m = bt.run(rows, a.col, a.mode, a.threshold, c, a.ppy)[0]["strategy"]
        costs.append({"cost_bps": c, "sharpe": m.get("sharpe"), "cagr": m.get("cagr")})
    dies = next((c["cost_bps"] for c in costs if (c["cagr"] or 0) <= 0), None)

    by_year = {}
    for r, x in zip(rows[1:], live):
        by_year.setdefault(r["date"][:4], []).append(x)
    years = []
    for y in sorted(by_year):
        m = bt.metrics(by_year[y], a.ppy)
        years.append({"year": y, "return": m.get("total_return"), "sharpe": m.get("sharpe")})

    trials = a.trials
    if a.trials_log and os.path.exists(a.trials_log):
        with open(a.trials_log, newline="") as f:
            trials = max(trials or 0, sum(1 for _ in csv.DictReader(f)))
    boot = bootstrap(live, a.ppy)
    dsr = deflated(live, trials or 1)

    flags = []
    s, ins, oos = base["strategy"], base.get("in_sample", {}), base.get("out_of_sample", {})
    if not trials:
        flags.append("number of trials not given: the deflated figure assumes this was the only thing tried")
    if (ins.get("sharpe") or 0) > 0 and (oos.get("sharpe") or 0) < 0.5 * ins["sharpe"]:
        flags.append("out-of-sample Sharpe is less than half the in-sample Sharpe")
    if dies is not None and dies <= 2 * max(a.cost_bps, 1):
        flags.append("the edge is gone by %s bps a trade" % dies)
    if boot and boot["p05"] <= 0:
        flags.append("the bootstrap range for the Sharpe includes zero")
    if dsr and dsr["probability"] < 0.95:
        flags.append("deflated Sharpe probability is %.2f, below 0.95" % dsr["probability"])
    if base["trades"]["count"] < 30:
        flags.append("only %d trades: too few to tell skill from luck" % base["trades"]["count"])
    bh = base["buy_and_hold"]
    if (s.get("sharpe") or 0) <= (bh.get("sharpe") or 0):
        flags.append("Sharpe does not beat buy and hold")
    good = [y for y in years if (y["return"] or 0) > 0]
    if years and len(good) / len(years) < 0.5:
        flags.append("fewer than half the calendar years are positive")

    print(json.dumps({"file": a.path, "base": base, "costs": costs, "edge_gone_at_bps": dies, "years": years,
                      "bootstrap_sharpe": boot, "deflated_sharpe": dsr, "flags": flags}, indent=2))


if __name__ == "__main__":
    main()
