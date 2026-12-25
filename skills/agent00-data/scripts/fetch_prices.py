#!/usr/bin/env python3
"""Fetch OHLCV bars into the Agent00 bar file: date,open,high,low,close,volume.

  fetch_prices.py --source yahoo   --symbol SPY     --start 2015-01-01 --out data/SPY.csv
  fetch_prices.py --source binance --symbol BTCUSDT --interval 1d      --out data/BTCUSDT.csv

Both are public endpoints that need no key. Yahoo's is unofficial and can change or
rate-limit without notice: check a second source before trusting a result that matters.
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _http  # noqa: E402

DAILY = {"1d", "1wk", "1mo", "1w", "1M", "d", "w", "m"}


def epoch(day):
    return int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())


def stamp(ts, intraday):
    d = datetime.fromtimestamp(ts, tz=timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if intraday else d.strftime("%Y-%m-%d")


def yahoo(symbol, start, end, interval, adjust):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=%d&period2=%d&interval=%s"
           "&events=div%%2Csplits" % (quote(symbol), epoch(start), epoch(end) + 86400, interval))
    res = json.loads(_http.get(url))["chart"]["result"][0]
    intraday = interval not in DAILY
    # Daily bars are stamped at the exchange open in UTC; shift by the exchange offset so
    # markets east of Greenwich do not land on the previous day.
    shift = 0 if intraday else res.get("meta", {}).get("gmtoffset", 0)
    q = res["indicators"]["quote"][0]
    adj = (res["indicators"].get("adjclose") or [{}])[0].get("adjclose")
    rows = []
    for i, ts in enumerate(res.get("timestamp") or []):
        o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
        if None in (o, h, l, c):
            continue
        if adjust and adj and adj[i] and c:
            f = adj[i] / c  # one factor for the whole bar keeps the bar's shape
            o, h, l, c = o * f, h * f, l * f, c * f
        rows.append([stamp(ts + shift, intraday), o, h, l, c, v or 0])
    return rows


def binance(symbol, start, end, interval):
    rows, cursor, stop = [], epoch(start) * 1000, (epoch(end) + 86400) * 1000
    intraday = interval not in DAILY
    while cursor < stop:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=%s&interval=%s&startTime=%d&limit=1000"
               % (quote(symbol.upper()), interval, cursor))
        batch = json.loads(_http.get(url))
        if not batch:
            break
        for k in batch:
            if k[0] >= stop:
                break
            rows.append([stamp(k[0] // 1000, intraday)] + [float(x) for x in k[1:6]])
        if len(batch) < 1000:
            break
        cursor = batch[-1][0] + 1
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["yahoo", "binance"], required=True)
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    ap.add_argument("--interval", default="1d", help="1d, 1wk, 1mo; yahoo and binance also take 1h and smaller")
    ap.add_argument("--no-adjust", action="store_true", help="yahoo only: keep raw prices, no split or dividend adjustment")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    if a.source == "yahoo":
        rows = yahoo(a.symbol, a.start, a.end, a.interval, not a.no_adjust)
    else:
        rows = binance(a.symbol, a.start, a.end, a.interval)
    if not rows:
        raise SystemExit("no bars returned for %s from %s" % (a.symbol, a.source))
    rows.sort(key=lambda r: r[0])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume"])
        w.writerows(rows)
    print(json.dumps({"source": a.source, "symbol": a.symbol, "interval": a.interval, "rows": len(rows),
                      "first": rows[0][0], "last": rows[-1][0],
                      "adjusted": a.source == "yahoo" and not a.no_adjust, "out": a.out}))


if __name__ == "__main__":
    main()
