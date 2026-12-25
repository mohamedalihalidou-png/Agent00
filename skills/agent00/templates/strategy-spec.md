# Strategy spec: <name>

Written before any test is run. Date: <YYYY-MM-DD>

## The claim
One sentence. "When X happens, Y tends to follow over the next N bars."

## Why it should exist
Who loses money to this, and why do they keep doing it? (Forced sellers, slow information, a risk others will not carry, a behavioural habit.) "The chart shows it" is not a reason.

## Market and data
- Instrument(s):
- Bar size and history:
- Source, and a second source to cross-check:

## The rule
- Signal (exact formula and parameters):
- Entry:
- Exit:
- Position mode: long_flat / long_short / continuous
- Cost assumed per trade (bps), and where that figure comes from:

## In-sample and out-of-sample
- In-sample ends:
- Out-of-sample starts (not looked at until the rule is frozen):

## What would kill it
Set these numbers now, not after seeing results.
- Signal IC t-statistic below:
- Out-of-sample Sharpe below:
- Edge gone at a cost of:
- Deflated Sharpe probability below:

## Trials
Every variant tried, logged with `backtest.py --log research/trials.csv`. Count so far:

## Result
Filled in after the run: verdict, flags, numbers with the commands that produced them, and what was not tested.
