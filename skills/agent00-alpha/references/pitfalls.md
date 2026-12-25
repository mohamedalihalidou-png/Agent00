# How a false edge gets made

Check an idea against each of these before believing it.

| Pitfall | What it looks like | The check |
|---|---|---|
| **Lookahead** | The signal uses a value not known at the time: today's close for a trade at today's close, a restated earnings figure, a revised CPI print. | Recompute the signal on a file cut short. Overlapping rows must be identical. Date fundamentals by `filed`. |
| **Overfitting** | Fifty parameter sets tried, the best one reported. | Log every try. Use the deflated Sharpe. Prefer a rule that works across a range of parameters over one sharp peak. |
| **Data snooping across people** | "Everyone knows" the 200-day average works because thousands tested thousands of averages. | Treat published and popular rules as already discounted; expect less out of sample. |
| **Survivorship** | Tested on companies that exist today. | Use an instrument that cannot die (an index, a future) or a source that keeps delisted names. |
| **Ignoring costs** | A high-turnover rule that earns 3 bps a trade and pays 5. | Costs on from the first backtest. Find the cost at which the edge is gone. |
| **Too few trades** | A Sharpe of 2 from 12 trades. | Under 30 trades, report "not enough trades to tell". |
| **One regime** | A long-only rule tested on 2010 to 2021. | Look at each calendar year. Compare with buy and hold. |
| **Outliers** | The whole return comes from three days. | Look at the buckets and the per-year table. |
| **Overlapping returns** | 20-day forward returns sampled daily, treated as independent. | Use `n_independent` and the adjusted `t`. |
| **Peeking at the test set** | Out-of-sample checked, rule tweaked, checked again. | The out-of-sample period is opened once. After a second look it is in-sample. |
| **Beta dressed as alpha** | A "strategy" that is just long the market with extra steps. | Compare Sharpe and drawdown with buy and hold; check exposure. |
| **Story after the fact** | A reason invented once the pattern was seen. | Write the reason in the spec before testing. |

## A rough scale for evidence

- Signal `t` under 2: nothing.
- `t` between 2 and 3 after several tries: probably luck.
- `t` above 3, a reason written beforehand, stable in both halves, survives costs and out-of-sample: worth paper trading.
- Nothing on this page makes a result certain.
