#!/usr/bin/env python3
"""Collect headlines from RSS or Atom feeds into published,source,title,link.

  fetch_news.py --query "gold price" --out data/gold_news.csv
  fetch_news.py --feed https://www.federalreserve.gov/feeds/press_all.xml --out data/fed.csv

--query uses the Google News RSS search. Headlines only: follow the link to read an
article, and respect each site's terms. A headline's timestamp is when it was published,
which is the earliest a backtest may act on it.
"""
import argparse
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _http  # noqa: E402


def local(tag):
    return tag.rsplit("}", 1)[-1]


def when(text):
    text = (text or "").strip()
    try:
        return parsedate_to_datetime(text).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return text  # Atom dates are already ISO


def parse(body, feed_url):
    rows = []
    for node in ET.fromstring(body).iter():
        if local(node.tag) not in ("item", "entry"):
            continue
        f = {}
        for child in node:
            name = local(child.tag)
            if name == "link" and not (child.text or "").strip():
                f.setdefault("link", child.attrib.get("href", ""))
            else:
                f.setdefault(name, (child.text or "").strip())
        rows.append([when(f.get("pubDate") or f.get("published") or f.get("updated")),
                     f.get("source") or feed_url.split("/")[2], f.get("title", ""), f.get("link", "")])
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--feed", action="append", default=[], help="RSS or Atom url; repeat for several")
    ap.add_argument("--query", help="search phrase for the Google News RSS search")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    feeds = list(a.feed)
    if a.query:
        feeds.append("https://news.google.com/rss/search?q=%s&hl=en-US&gl=US&ceid=US:en" % quote_plus(a.query))
    if not feeds:
        raise SystemExit("give --feed or --query")
    rows = []
    for url in feeds:
        rows += parse(_http.get(url, max_age=600), url)
    rows.sort(key=lambda r: r[0], reverse=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["published", "source", "title", "link"])
        w.writerows(rows)
    print(json.dumps({"feeds": len(feeds), "rows": len(rows), "out": a.out}))


if __name__ == "__main__":
    main()
