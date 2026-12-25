---
name: agent00-alpha
description: Find out whether a trading idea has any edge before building a strategy on it. Use to turn a hunch into a testable signal, build momentum, mean-reversion or breakout signals, and measure whether a signal predicts forward returns (information coefficient, buckets, stability). Triggers "find alpha", "does X predict Y", "test this signal", "is there an edge in", "trading idea", "what signals work on".
---

# Agent00 alpha

Alpha is return that is left after the market's own move and after costs. Almost every idea has none. This skill is built to find that out cheaply, before a backtest dresses the idea up.

## 1. Write the claim first

Fill in `templates/strategy-spec.md` from the `agent00` skill before running anything: the claim in one sentence, why it should exist, and the numbers that would kill it. An idea with no reason behind it is a pattern found by looking, and patterns found by looking mostly vanish. `references/pitfalls.md` lists the ways a false edge gets made.

Decide now which dates are in-sample. Everything in this skill runs on those dates only (`--end`).

## 2. Build the signal

```bash
python3 scripts/signals.py --in data/SPY.csv --out work/SPY_mom.csv --signal momentum --lookback 120 --skip 5
```

| `--signal` | Idea | Main options |
|---|---|---|
| `momentum` | What went up keeps going | `--lookback`, `--skip` |
| `vol_mom` | Momentum per unit of volatility | `--lookback`, `--skip` |
| `ma_cross` | Fast average above slow average | `--fast`, `--slow` |
| `zscore` | Stretched prices snap back | `--lookback` |
| `rsi` | Oversold bounces, overbought fades | `--lookback` |
| `breakout` | A new high or low starts a move | `--lookback` |

Positive means "expect up". The script adds a `signal` column and uses nothing after each bar's close.

For an idea not on the list, write the signal yourself as a new column in the same file shape and test it with `--col`. The one rule: the value on a row may use that row's close and earlier, never later. Check it the way the tests do: compute on the full file and on a shortened file, and the overlapping rows must match.

`references/signal-catalog.md` describes each family, where it has tended to work and how it fails.

## 3. Measure it

```bash
python3 scripts/signal_test.py work/SPY_mom.csv --horizons 1,5,20 --end 2019-12-31
```

Read the output in this order:

1. **`t`** for each horizon. Below about 2 in absolute value, there is nothing to see. Above 3 on the first idea tried is a reason to look for a bug.
2. **`buckets`**. Mean forward return should rise (or fall) steadily from the lowest-signal bucket to the highest. An edge that lives in one bucket is usually a few outliers.
3. **`halves`**. The IC should keep its sign in both halves of the sample.
4. **`n_independent`**. Twenty-day returns overlap, so 5,000 bars give only 250 independent looks. Small numbers here mean weak evidence whatever `t` says.

A typical real IC for a single daily signal is small, 0.02 to 0.05. Anything near 0.2 deserves suspicion, not celebration.

## 4. Decide

- Nothing significant: report "no edge found" and stop. Do not go looking for the parameter that makes it work.
- Something there: note every variant tried, then hand to `agent00-backtest`.

Each extra signal, lookback or horizon tried is another lottery ticket. Count them; the backtest skill uses the count.
