"""Offline tests: no network. Run from the repo root with  python3 -m unittest discover tests -v"""
import csv
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skills")
for d in ("agent00-alpha", "agent00-backtest"):
    sys.path.insert(0, os.path.join(SK, d, "scripts"))
import backtest  # noqa: E402
import robustness  # noqa: E402
import signal_test  # noqa: E402
import signals  # noqa: E402


def make_bars(n=600, drift=0.0004, seed=1):
    rng, price, rows = random.Random(seed), 100.0, []
    for i in range(n):
        o = price * (1 + rng.gauss(0, 0.002))
        c = o * (1 + rng.gauss(drift, 0.01))
        rows.append({"date": "%04d-%02d-%02d" % (2000 + i // 336, i % 336 // 28 + 1, i % 28 + 1),
                     "open": o, "high": max(o, c) * 1.002, "low": min(o, c) * 0.998, "close": c, "volume": 1000.0})
        price = c
    return rows


def save(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def cli(skill, script, *args):
    p = subprocess.run([sys.executable, os.path.join(SK, skill, "scripts", script)] + [str(x) for x in args],
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


class Backtest(unittest.TestCase):
    def test_always_long_without_cost_equals_buy_and_hold(self):
        rows = make_bars()
        for r in rows:
            r["signal"] = 1.0
        out, _, _ = backtest.run(rows, cost_bps=0)
        self.assertAlmostEqual(out["strategy"]["total_return"], out["buy_and_hold"]["total_return"], places=4)

    def test_no_signal_means_no_trades(self):
        rows = make_bars()
        for r in rows:
            r["signal"] = None
        out, rets, _ = backtest.run(rows)
        self.assertEqual(out["trades"]["count"], 0)
        self.assertTrue(all(x == 0 for x in rets))

    def test_cost_lowers_return(self):
        rows = make_bars()
        for i, r in enumerate(rows):
            r["signal"] = 1.0 if i % 2 else -1.0
        free = backtest.run(rows, mode="long_short", cost_bps=0)[0]["strategy"]["total_return"]
        paid = backtest.run(rows, mode="long_short", cost_bps=10)[0]["strategy"]["total_return"]
        self.assertLess(paid, free)

    def test_signal_is_filled_on_the_next_bar_not_the_same_one(self):
        # A signal that knows today's close-to-close move must not be able to earn it.
        rows = make_bars(drift=0.0)
        for i in range(1, len(rows)):
            rows[i]["signal"] = 1.0 if rows[i]["close"] > rows[i - 1]["close"] else -1.0
        rows[0]["signal"] = None
        out, _, held = backtest.run(rows, mode="long_short", cost_bps=0)
        self.assertEqual(held[1], 0.0)                      # nothing known before bar 1 opens
        self.assertEqual(held[2], rows[1]["signal"])        # bar 2 holds what bar 1's close decided
        self.assertLess(abs(out["strategy"]["sharpe"]), 3)  # a same-bar fill would score far above this

    def test_trade_count(self):
        rets = [0.01, 0.01, 0.0, -0.02, -0.02, 0.01]
        held = [1, 1, 0, -1, -1, 1]
        self.assertEqual(len(backtest.trades(rets, held)), 3)


class Signals(unittest.TestCase):
    def test_signal_ignores_later_bars(self):
        rows = make_bars(300)
        full = signals.momentum(rows, 20, 0)
        cut = signals.momentum(rows[:200], 20, 0)
        self.assertEqual(full[:200], cut)
        self.assertEqual(signals.breakout(rows, 20)[:200], signals.breakout(rows[:200], 20))
        self.assertEqual(signals.zscore(rows, 20)[:200], signals.zscore(rows[:200], 20))

    def test_spearman(self):
        self.assertAlmostEqual(signal_test.spearman([1, 2, 3, 4], [10, 20, 35, 80]), 1.0)
        self.assertAlmostEqual(signal_test.spearman([1, 2, 3, 4], [9, 7, 5, 1]), -1.0)
        self.assertEqual(signal_test.ranks([5, 1, 5]), [2.5, 1.0, 2.5])

    def test_random_signal_has_no_edge(self):
        rows, rng = make_bars(2000, drift=0.0), random.Random(3)
        for r in rows:
            r["signal"] = rng.gauss(0, 1)
        pts = signal_test.pairs(rows, "signal", 1)
        self.assertLess(abs(signal_test.spearman([p[0] for p in pts], [p[1] for p in pts])), 0.08)


class Robustness(unittest.TestCase):
    def test_more_trials_lower_the_deflated_probability(self):
        rng = random.Random(5)
        rets = [rng.gauss(0.0005, 0.01) for _ in range(1500)]
        one = robustness.deflated(rets, 1)["probability"]
        many = robustness.deflated(rets, 200)["probability"]
        self.assertGreater(one, many)

    def test_bootstrap_is_repeatable(self):
        rng = random.Random(5)
        rets = [rng.gauss(0.0005, 0.01) for _ in range(500)]
        self.assertEqual(robustness.bootstrap(rets, 252), robustness.bootstrap(rets, 252))


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bars = os.path.join(self.tmp, "bars.csv")
        save(make_bars(), self.bars)

    def test_pipeline(self):
        sig = os.path.join(self.tmp, "sig.csv")
        log = os.path.join(self.tmp, "trials.csv")
        self.assertEqual(cli("agent00-data", "validate_data.py", self.bars)[0], 0)
        self.assertEqual(cli("agent00-alpha", "signals.py", "--in", self.bars, "--out", sig, "--signal", "ma_cross",
                             "--fast", 10, "--slow", 50)[0], 0)
        code, out, err = cli("agent00-alpha", "signal_test.py", sig)
        self.assertEqual(code, 0, err)
        self.assertIn("ic", json.loads(out)["horizons"]["5"])
        code, out, err = cli("agent00-backtest", "backtest.py", sig, "--split", 0.7, "--log", log, "--label", "t")
        self.assertEqual(code, 0, err)
        self.assertIn("out_of_sample", json.loads(out))
        code, out, err = cli("agent00-backtest", "robustness.py", sig, "--trials-log", log)
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["deflated_sharpe"]["trials"], 1)

    def test_validate_catches_bad_bars(self):
        rows = make_bars(300)
        rows[10]["date"] = rows[9]["date"]
        rows[20]["low"] = -1
        bad = os.path.join(self.tmp, "bad.csv")
        save(rows, bad)
        code, out, _ = cli("agent00-data", "validate_data.py", bad)
        self.assertEqual(code, 1)
        text = " ".join(json.loads(out)["errors"])
        self.assertIn("duplicate", text)
        self.assertIn("zero", text)

    def test_position_size(self):
        code, out, _ = cli("agent00-risk", "position_size.py", "fixed", "--account", 10000, "--risk-pct", 1,
                           "--entry", 100, "--stop", 96)
        got = json.loads(out)
        self.assertEqual((got["units"], got["risk_amount"], got["notional"]), (25.0, 100.0, 2500.0))
        got = json.loads(cli("agent00-risk", "position_size.py", "kelly", "--win-rate", 0.5, "--payoff", 2)[1])
        self.assertEqual(got["full_kelly"], 0.25)
        got = json.loads(cli("agent00-risk", "position_size.py", "kelly", "--win-rate", 0.3, "--payoff", 1)[1])
        self.assertLess(got["full_kelly"], 0)

    def test_journal(self):
        j = os.path.join(self.tmp, "j.csv")
        base = ["--file", j, "add", "--date", "2026-01-05", "--symbol", "X", "--stop", 95, "--entry", 100]
        self.assertEqual(json.loads(cli("agent00-journal", "journal.py", *(base + ["--side", "long", "--exit", 110]))[1])["r"], 2.0)
        self.assertEqual(cli("agent00-journal", "journal.py", *(base + ["--side", "short", "--exit", 90]))[0], 1)
        cli("agent00-journal", "journal.py", *(base + ["--side", "long", "--exit", 95]))
        got = json.loads(cli("agent00-journal", "journal.py", "--file", j, "stats")[1])["all"]
        self.assertEqual((got["trades"], got["win_rate"], got["expectancy_r"]), (2, 0.5, 0.5))

    def test_bar_readers_are_identical_copies(self):
        copies = []
        for skill in ("agent00-alpha", "agent00-backtest"):
            with open(os.path.join(SK, skill, "scripts", "_bars.py")) as f:
                copies.append(f.read())
        self.assertEqual(copies[0], copies[1])


if __name__ == "__main__":
    unittest.main()
