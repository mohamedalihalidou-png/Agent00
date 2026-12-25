---
name: agent00-backtest
description: Backtest a trading signal with costs and no lookahead, then test whether the result can be trusted. Use for "backtest this", "how would this strategy have done", "is this backtest real", "walk-forward", "out of sample", "Sharpe", "max drawdown", "overfit", "deflated Sharpe". Needs a bar file with a signal column, as agent00-alpha produces.
---

# Agent00 backtest

A backtest answers one question: had this exact rule been followed, with costs, what would have happened? It does not say what will happen. The second script exists to stop a lucky answer being mistaken for a real one.

## 1. Run it

```bash
python3 scripts/backtest.py work/SPY_mom.csv --mode long_flat --cost-bps 5 --split 0.7 \
  --log research/trials.csv --label "mom 120/5"
```

- **Fills**: the position is decided at a bar's close and filled at the next bar's open. Never change this.
- **`--mode`**: `long_flat` (in or out), `long_short`, or `continuous` (signal clipped to -1..1).
- **`--cost-bps`**: paid per unit of position traded, each way. Get the figure from `agent00-execution`; do not leave it at 5 for an illiquid market. Never report a run at 0.
- **`--ppy`**: bars per year. 252 daily stocks and futures, 365 daily crypto, 52 weekly.
- **`--split 0.7`**: reports the first 70% and last 30% apart. Choose every parameter on the first part.
- **`--log`**: always. Each run is one trial, including the ones that failed.
- **`--equity-out`**: writes the equity curve if someone wants a chart.

## 2. Read it

| Field | Meaning | Be wary when |
|---|---|---|
| `sharpe` | Return per unit of volatility, annualised | Above 2 on daily bars: look for a bug first |
| `max_drawdown` | Worst peak-to-trough fall | It is the number a person actually lives through; real ones run deeper than backtests |
| `buy_and_hold` | Same instrument, no rule | The strategy does not beat it on Sharpe or drawdown |
| `trades.count` | Completed runs on one side | Under 30 |
| `exposure` | Share of bars in the market | Near 1.0 for a long-only rule: it is the market |
| `turnover_per_year` | Position traded per year | High turnover with a thin edge: costs decide everything |
| `in_sample` / `out_of_sample` | The two parts of `--split` | Out-of-sample far below in-sample |

## 3. Attack it

```bash
python3 scripts/robustness.py work/SPY_mom.csv --mode long_flat --cost-bps 5 --trials-log research/trials.csv
```

- **`costs`**: the result at 0, 2, 5, 10, 20 and 50 bps. `edge_gone_at_bps` is where the CAGR turns negative.
- **`years`**: each calendar year. One great year carrying the rest is not a strategy.
- **`bootstrap_sharpe`**: a 90% range from reshuffled 20-bar blocks. If `p05` is at or below zero, zero skill is a plausible explanation.
- **`deflated_sharpe.probability`**: the chance the Sharpe beats what the best of N skill-less tries would show. N comes from the trials log. Below 0.95 means not distinguishable from luck given how many things were tried.
- **`flags`**: read every one, and put them at the top of the report. No flags is the absence of known problems, not proof of an edge.

## 4. Walk forward, when parameters were chosen

1. Pick the parameter on years 1 to N with `--end`.
2. Run the frozen rule on year N+1 with `--start` and `--end`. Log it.
3. Move the window forward a year and repeat.
4. Judge the strategy on the stitched N+1 years only.

Build signals on the full file and slice at backtest time, so each window has its warm-up history.

## What this backtest leaves out

One instrument at a time. No borrow fee on shorts, no funding or financing cost, no intrabar stops, no market impact that grows with size, no taxes. Each one makes the real result worse than the number printed. Say so in the report.

## Reporting

Verdict first, then flags, then the table, each number with its command. State the in-sample and out-of-sample dates, the cost assumed and the number of trials. If the idea survives, the next step is paper trading through `agent00-journal`, sized by `agent00-risk`. It is never "go live".
