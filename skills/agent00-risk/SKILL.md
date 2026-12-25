---
name: agent00-risk
description: Position sizing and risk arithmetic for trading. Use for "how big should this position be", "position size", "risk per trade", "lot size from my stop", "Kelly", "volatility targeting", "leverage", "risk of ruin", "how bad can the drawdown get". A calculator, it places nothing and does not say whether to take a trade.
---

# Agent00 risk

Size decides whether a trader survives long enough for an edge to show. This skill does the arithmetic. It does not decide for the person, and it does not say whether a trade is a good one.

All commands: `python3 scripts/position_size.py <command> -h`.

## Size from a stop

```bash
python3 scripts/position_size.py fixed --account 10000 --risk-pct 1 --entry 100 --stop 96
```

Gives the units where a stop-out loses `--risk-pct` of the account, plus notional and leverage. Use `--multiplier` for contract size or point value (100 for a gold future per $1, 100000 for a standard FX lot in quote currency), `--whole` for whole shares.

A stop is not a guarantee. A gap through it loses more than planned, so read the `leverage` line as well as the risk line.

## Size from volatility

```bash
python3 scripts/position_size.py vol-target --csv data/SPY.csv --account 10000 --target-vol 0.10
```

Scales the position so recent volatility matches a yearly target. `--max-leverage` caps it (default 1, no leverage). Use `--ppy 365` for crypto.

## Kelly

```bash
python3 scripts/position_size.py kelly --win-rate 0.45 --payoff 2.0
```

The growth-optimal fraction of the account to risk. Treat full Kelly as a ceiling: the win rate and payoff are estimates, and overestimating them makes full Kelly ruinous. A negative result means no edge and a size of zero. Take the inputs from `agent00-journal` stats with at least 30 trades, not from a backtest's best case.

## Odds of a ruinous drawdown

```bash
python3 scripts/position_size.py ruin --win-rate 0.45 --payoff 2.0 --risk-pct 1 --ruin-dd 0.30 --trades 500
```

Simulates 5,000 paths and reports the share that hit the drawdown. Run it at the planned risk and at double it; the difference is usually the argument for the smaller size. It assumes independent trades with fixed odds, which real trading does not give you, so the true figure is worse.

## Things to say alongside any size

- Losing streaks are normal: at a 45% win rate, 8 losses in a row will happen within a few hundred trades.
- Positions that move together are one position. Add their risk.
- Leverage shortens the distance to ruin faster than it raises return.
- The numbers assume the stop is honoured and the inputs are true.

Never tell a person a size is "safe". Give the figure, the loss if it goes wrong, and the assumptions.
