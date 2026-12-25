# Signal families

What each family claims, the usual explanation, and how it fails. These are starting points for a spec, not findings; test each on your own data.

## Built into `signals.py`

**Time-series momentum** (`momentum`, `vol_mom`, `ma_cross`, `breakout`)
- Claim: an asset that has risen over the past 1 to 12 months tends to keep rising for a while.
- Usual explanation: information spreads slowly; investors herd; hedgers pay for protection.
- Fails by: sharp reversals after a crash ("momentum crashes"); whipsaw in sideways markets; high turnover at short lookbacks.
- Notes: skipping the latest few bars (`--skip`) avoids short-term reversal. Dividing by volatility (`vol_mom`) makes signals comparable across assets.

**Mean reversion** (`zscore`, `rsi`)
- Claim: a price stretched far from its recent average tends to come back over a few bars.
- Usual explanation: liquidity providers are paid to absorb forced or impatient flow.
- Fails by: catching a falling knife in a trend; small frequent wins and rare large losses, so the drawdown arrives late in the sample; very sensitive to costs and to bad price prints.

## To build yourself (add a column, test with `--col`)

| Family | Claim | Data | Main trap |
|---|---|---|---|
| Carry | Assets that pay you to hold them (rate differential, futures roll yield, funding) out-earn those that charge you | rates, futures curves, funding rates | earns steadily then loses sharply in a crisis |
| Value | Cheap relative to fundamentals beats expensive, over years | prices plus filings | point-in-time data is hard; long stretches of failure |
| Seasonality | Returns differ by time of day, day of week, turn of month | bars with timestamps | easy to mine, hard to justify; many are gone after costs |
| Volatility | High volatility now predicts high volatility next; implied tends to exceed realised | returns, option data | selling volatility has ruinous tails |
| Cross-asset lead-lag | One market moves first (rates before equities, BTC before altcoins) | two aligned series | time-zone and timestamp errors fake this easily |
| Event drift | Prices keep drifting after earnings surprises or large filings | EDGAR dates, headlines | needs exact publication times |
| Sentiment and positioning | Extreme crowding precedes reversals | COT reports, headline counts | reporting lags; noisy |
| Pairs and spreads | Two linked assets diverge then converge | two price series | the link can break for good |

## Combining signals

Combine only signals that each showed something on their own, with weights set in-sample (equal weights are hard to beat). A combination chosen from many tried is one more trial to count.
