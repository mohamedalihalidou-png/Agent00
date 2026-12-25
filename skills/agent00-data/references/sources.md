# Data sources and their traps

Checked against the live endpoints on 25 December 2026. Free endpoints change; when one fails, read the error before assuming the script is wrong.

## Covered by the scripts

| Source | Covers | Key | Traps |
|---|---|---|---|
| Yahoo Finance chart endpoint | Stocks, ETFs, indices, futures, FX, some crypto. Daily back decades; hourly about two years. | none | Unofficial, can rate-limit (HTTP 429) or change. Delisted companies are missing, so any stock-picking test on it has survivorship bias. Continuous futures (`GC=F`) are stitched front months, with roll jumps. |
| Binance public market data (`data-api.binance.vision`) | Spot crypto bars from 1 minute to 1 day. | none | Spot only. Coins that were delisted are missing. Trades 24/7, so use `--ppy 365`. |
| FRED (`fredgraph.csv`) | US and global macro: rates, CPI, jobs, spreads. | none | Shows revised values. Drops connections from clients that pretend to be a browser or have "agent" in their name, which is why the scripts call themselves `a00-fetch`. Can be slow. |
| SEC EDGAR | Every US filing and the XBRL figures in them. | none, but a contact in the User-Agent is required | 10 requests a second at most. A concept tag changes between companies and years (`Revenues` vs `RevenueFromContractWithCustomerExcludingAssessedTax`). |
| RSS / Atom, Google News RSS search | Headlines with timestamps. | none | Headlines only. Search results are today's ranking of past news, not what was visible then. |

## Not covered, worth knowing

| Source | Covers | Note |
|---|---|---|
| Stooq | Daily prices for many markets | Served a browser check to scripts when tested, so it was left out. Its manual CSV download still works in a browser. |
| Alpha Vantage, Twelve Data, Polygon, Tiingo | Prices, fundamentals | Free tiers need a key and have daily limits. Ask the person for their key; never commit it. |
| CoinGecko | Crypto prices and market caps, including dead coins | Free tier is rate limited. |
| ALFRED | Macro series as first published | The fix for FRED's revision problem. |
| CFTC Commitments of Traders | Weekly futures positioning | Published Friday for the Tuesday before: lag it three days. |
| Exchange sites (CME, ICE, Deribit) | Settlements, open interest, options | Terms vary; read them. |

## Biases that come from the data, not the strategy

- **Survivorship**: the list of today's stocks leaves out the ones that died. Results on it are too good.
- **Lookahead**: restated fundamentals, revised macro, index membership as of today.
- **Adjusted prices**: correct for returns, wrong for price-level rules and for share counts.
- **Time zones**: a US close and an Asian close on the same date are 16 hours apart. Do not let one "predict" the other backwards.
- **Bad prints**: a single wrong tick makes a mean-reversion strategy look brilliant. `validate_data.py` flags moves over 50%; look at smaller spikes by eye.
