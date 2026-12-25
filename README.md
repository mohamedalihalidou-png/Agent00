# Agent00

A skill library that turns a coding agent (Claude Code, Codex, or any agent that reads `SKILL.md` files) into a careful trading researcher. It scrapes market data, tests whether an idea has any edge, backtests it with costs, tries to break the result, sizes the risk and keeps a journal.

It is a research tool. **Agent00 never places an order and holds no broker keys.** Nothing here is financial advice. See [GUARDRAILS.md](skills/agent00/GUARDRAILS.md).

## The skills

| Skill | What it does | Scripts |
|---|---|---|
| [`agent00`](skills/agent00/SKILL.md) | The entry point. Routes a request to the right skill and holds the rules every other skill follows. | none |
| [`agent00-data`](skills/agent00-data/SKILL.md) | Fetches prices (Yahoo, Binance), macro series (FRED), company filings (SEC EDGAR) and headlines (RSS), then checks the data. | `fetch_prices.py` `fetch_macro.py` `fetch_edgar.py` `fetch_news.py` `validate_data.py` |
| [`agent00-alpha`](skills/agent00-alpha/SKILL.md) | States an idea as a testable claim, builds the signal and measures whether it predicts anything. | `signals.py` `signal_test.py` |
| [`agent00-backtest`](skills/agent00-backtest/SKILL.md) | Backtests a signal with costs and next-bar fills, then attacks the result: costs, years, bootstrap, deflated Sharpe. | `backtest.py` `robustness.py` |
| [`agent00-risk`](skills/agent00-risk/SKILL.md) | Position size from a stop, volatility targeting, Kelly, and the odds of a ruinous drawdown. | `position_size.py` |
| [`agent00-execution`](skills/agent00-execution/SKILL.md) | What trading really costs and how to estimate it before a backtest lies about it. | none |
| [`agent00-journal`](skills/agent00-journal/SKILL.md) | Logs trades (paper by default) and reports expectancy in R. | `journal.py` |

Every script is plain Python 3.9+ with no packages to install. Scripts talk to each other through CSV files, so each skill works on its own.

## Install

```bash
git clone https://github.com/mohamedalihalidou-png/Agent00.git
```

```bash
cd Agent00 && sh install.sh
```

`install.sh` links each folder in `skills/` into `~/.claude/skills` (and `~/.codex/skills` if you have one). Then ask your agent something like "test whether 6-month momentum works on SPY" and it will load `agent00`.

## The pipeline by hand

```bash
S=skills
python3 $S/agent00-data/scripts/fetch_prices.py --source yahoo --symbol SPY --start 2005-01-01 --out data/SPY.csv
python3 $S/agent00-data/scripts/validate_data.py data/SPY.csv
python3 $S/agent00-alpha/scripts/signals.py --in data/SPY.csv --out work/SPY_ma.csv --signal ma_cross --fast 50 --slow 200
python3 $S/agent00-alpha/scripts/signal_test.py work/SPY_ma.csv --horizons 1,5,20
python3 $S/agent00-backtest/scripts/backtest.py work/SPY_ma.csv --mode long_flat --cost-bps 5 --split 0.7 --log research/trials.csv --label "ma 50/200"
python3 $S/agent00-backtest/scripts/robustness.py work/SPY_ma.csv --mode long_flat --cost-bps 5 --trials-log research/trials.csv
python3 $S/agent00-risk/scripts/position_size.py fixed --account 10000 --risk-pct 1 --entry 100 --stop 96
```

## What keeps it honest

- **No lookahead.** A signal is computed from a bar's close and filled at the next bar's open. A test proves a signal that "knows" today's move cannot earn it.
- **Costs are always on.** The default is 5 basis points per unit traded; `robustness.py` shows where the edge dies as costs rise.
- **Unseen data stays unseen.** `--split` reports in-sample and out-of-sample apart.
- **Every try is counted.** `--log` records each backtest; the deflated Sharpe ratio uses that count to discount a result found by trying many variants.
- **Numbers come from runs.** The agent quotes a figure only if a script printed it in the session.

## Tests

```bash
python3 -m unittest discover tests -v
```

The tests run offline on generated data.

## Limits

- One instrument at a time. No portfolios, no cross-sectional ranking yet.
- Bar data only: no order book, no tick data, no intrabar stops.
- Shorts pay no borrow fee and there is no funding cost, so short-heavy and leveraged results look better than they would be.
- Yahoo's endpoint is unofficial and can change. FRED shows revised figures, not what was known on the day.
- A backtest that survives every check here can still lose money.

## Licence

MIT. See [LICENSE](LICENSE).
