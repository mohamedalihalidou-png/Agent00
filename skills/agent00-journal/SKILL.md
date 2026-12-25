---
name: agent00-journal
description: Log trades and review trading performance. Use for "log this trade", "paper trade", "trade journal", "review my trades", "what's my win rate", "expectancy", "which setup works", "how am I doing". Records paper trades by default and reports results in R. It records what the person did, it does not place trades.
---

# Agent00 journal

One CSV, one row per closed trade. Paper trades are the default; a strategy that survived `agent00-backtest` trades here on paper first.

## Log a trade

```bash
python3 scripts/journal.py add --date 2026-01-05 --symbol XAUUSD --side long \
  --entry 2650 --exit 2671 --stop 2640 --size 1 --setup "london breakout" --notes "entered late"
```

- `--stop` is the stop planned **before** entry. If the person moved it, log the original and put the move in `--notes`.
- `--real` marks a real-money trade; without it the trade is paper.
- `--file` (before `add`) picks another journal; the default is `journal/trades.csv`.
- Only log what the person tells you happened. Never fill in a price they did not give.

**R** is the result in units of the risk taken. A long from 2650 with a stop at 2640 that exits at 2671 made +2.1R. R makes trades of different sizes comparable.

## Review

```bash
python3 scripts/journal.py stats --by setup
```

| Field | Reading it |
|---|---|
| `expectancy_r` | Average R per trade. Positive means the process paid over this sample. |
| `win_rate` with `avg_win_r` / `avg_loss_r` | A 35% win rate is fine with 3R winners; a 70% win rate loses with 0.3R winners. |
| `avg_loss_r` | Should sit near -1. Much worse means stops are not being honoured. |
| `max_losing_streak`, `max_drawdown_r` | What has to be survived at the current size. Feed into `agent00-risk`. |
| `by_setup` | Which setups carry the result and which cost money. |

Use `--paper yes` or `--paper no` to separate paper from real.

## What to say in a review

- Under 30 trades, every figure is noise. Say that first.
- Compare live expectancy with the backtest. A large gap points to costs, fills or discipline; see `agent00-execution`.
- Look in the notes for repeated words: "late", "moved stop", "revenge". Rule-breaking shows up there before it shows in the numbers.
- Report what the record shows. Do not tell the person to trade more, less or differently with their money; lay out the figures and the options.
