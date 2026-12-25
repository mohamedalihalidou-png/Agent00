#!/usr/bin/env python3
"""Fetch SEC EDGAR filings and reported figures for a US-listed company.

  fetch_edgar.py filings --ticker AAPL --form 10-K --out data/AAPL_filings.csv
  fetch_edgar.py facts   --ticker AAPL --concept Revenues --out data/AAPL_revenue.csv

The SEC asks every automated client to identify itself. Pass --contact you@example.com
or set AGENT00_CONTACT; the script will not run without one. Limit: 10 requests a second.

Use the `filed` column, not `end`, as the date a figure became known. Joining on `end`
gives a backtest numbers nobody had yet.
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _http  # noqa: E402


def cik_for(ticker, hdr):
    table = json.loads(_http.get("https://www.sec.gov/files/company_tickers.json", hdr, max_age=86400))
    for v in table.values():
        if v["ticker"].upper() == ticker.upper():
            return "%010d" % v["cik_str"]
    raise SystemExit("ticker %s is not in the SEC ticker table" % ticker)


def save(path, header, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["filings", "facts"])
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--form", help="filings: keep one form type, e.g. 10-K, 10-Q, 8-K, 4")
    ap.add_argument("--concept", default="Revenues", help="facts: us-gaap tag, e.g. Revenues, NetIncomeLoss, Assets")
    ap.add_argument("--contact", default=os.environ.get("AGENT00_CONTACT"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not a.contact:
        raise SystemExit("the SEC requires a contact in the User-Agent: pass --contact or set AGENT00_CONTACT")
    hdr = {"User-Agent": "agent00-research %s" % a.contact}
    cik = cik_for(a.ticker, hdr)

    if a.mode == "filings":
        recent = json.loads(_http.get("https://data.sec.gov/submissions/CIK%s.json" % cik, hdr))["filings"]["recent"]
        rows = []
        for form, filed, acc, doc in zip(recent["form"], recent["filingDate"], recent["accessionNumber"],
                                         recent["primaryDocument"]):
            if a.form and form != a.form:
                continue
            rows.append([filed, form, acc, "https://www.sec.gov/Archives/edgar/data/%d/%s/%s"
                         % (int(cik), acc.replace("-", ""), doc)])
        save(a.out, ["filed", "form", "accession", "url"], rows)
    else:
        url = "https://data.sec.gov/api/xbrl/companyconcept/CIK%s/us-gaap/%s.json" % (cik, a.concept)
        units = json.loads(_http.get(url, hdr))["units"]
        unit = "USD" if "USD" in units else sorted(units)[0]
        rows = [[x.get("filed"), x.get("end"), x.get("form"), x.get("fy"), x.get("fp"), x.get("val")]
                for x in units[unit]]
        rows.sort(key=lambda r: (r[0] or "", r[1] or ""))
        save(a.out, ["filed", "end", "form", "fy", "fp", "value"], rows)
    print(json.dumps({"ticker": a.ticker, "cik": cik, "mode": a.mode, "rows": len(rows), "out": a.out}))


if __name__ == "__main__":
    main()
