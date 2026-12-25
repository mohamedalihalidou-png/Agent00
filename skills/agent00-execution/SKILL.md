---
name: agent00-execution
description: What trading really costs and how orders work, for setting realistic assumptions in research. Use for "what cost should I assume", "slippage", "spread", "market vs limit order", "liquidity", "how much size can this take", "why does live differ from backtest", "funding rate", "borrow cost". Reference only, it does not place or route orders.
---

# Agent00 execution

A backtest's cost number is the assumption most likely to be wrong, and it is always wrong in the flattering direction. Use this skill to set `--cost-bps` before a backtest and to explain a gap between paper and live results.

Agent00 does not send orders. This is knowledge for research.

## What one trade costs

Cost per side, in basis points (1 bp = 0.01%), is roughly:

**commission + half the bid-ask spread + slippage + market impact**

- **Commission**: from the broker's or exchange's fee page. Ask the person for theirs.
- **Half-spread**: a market order buys at the ask and sells at the bid. Spread in bps = (ask − bid) / mid × 10,000.
- **Slippage**: the price moves between decision and fill. Worse at the open, around news, and in fast markets.
- **Impact**: your own order moves the price. Negligible for small size in liquid markets; it grows roughly with the square root of your share of the volume.

`backtest.py --cost-bps` takes the total per side. A round trip costs twice that.

## How to get the number

1. Look up the live spread for the instrument at the time of day the strategy trades, and the person's commission. Do not guess a figure and present it as fact; if you cannot look it up, say the cost is an assumption.
2. Add a slippage allowance at least as large as the half-spread for market orders.
3. Run `robustness.py` and read `edge_gone_at_bps`. If the edge dies within twice your estimate, it is not robust to being wrong about costs.

As a rule of thumb for ordering only: large index ETFs and major FX pairs are the cheapest; large-cap stocks and the largest crypto pairs next; small caps, minor pairs and small coins can cost ten times as much, and more in stress.

## Costs a bar backtest does not see

- **Financing**: margin interest, overnight swap on FX and CFDs, funding rates on perpetual futures (paid every few hours, can exceed the edge of a slow strategy).
- **Borrow**: shorting a stock costs a fee and the shares can be recalled.
- **Futures roll**: a continuous series hides the cost of moving to the next contract.
- **Gaps**: a stop at 96 fills at 93 if the market opens there.
- **Capacity**: keep orders to a small share of the bar's volume (a few percent at most) or the fill assumption is fiction.

## Order types, briefly

| Order | Gets | Gives up |
|---|---|---|
| Market | A fill now | Price: pays the spread and slippage |
| Limit | The price or better | Certainty: may not fill, and fills most often when the market is about to move against it |
| Stop | An exit trigger | Price: becomes a market order, can fill far past the level |
| Stop-limit | A bounded exit price | The exit itself: may not fill in a fast move |
| Market-on-open / on-close | The auction price | Control over the price; needs the order in before the cutoff |

A backtest that assumes limit orders always fill at the limit is overstated. `backtest.py` assumes a fill at the next bar's open, which a market-on-open order approximates.

## Why live results fall short of the backtest

In rough order of how often it is the cause: overfitting, costs set too low, fills assumed at prices not available, data errors, lookahead, the regime changed, and the person not following the rule. Check them in that order.
