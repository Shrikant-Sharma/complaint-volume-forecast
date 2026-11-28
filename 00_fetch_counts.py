"""Step 0. Weekly complaint counts by product from the CFPB's public complaint database (CC0).

One small request a week: the count of complaints received Monday to Sunday, by product.
No complaint text and no personal data is read: only counts.

    python 00_fetch_counts.py            every week from January 2018 (about 460 requests, a few minutes)
    python 00_fetch_counts.py --weeks 12 only the last 12 weeks, replacing what is stored for them
"""
import argparse
import csv
import datetime as dt
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from common import API, DATA, FIRST_WEEK, RAW, monday


def fetch_week(week):
    url = f"{API}?size=0&date_received_min={week}&date_received_max={week + dt.timedelta(days=6)}"
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=90) as reply:
                body = json.load(reply)
            buckets = body["aggregations"]["product"]["product"]["buckets"]
            return week, [(b["key"], b["doc_count"]) for b in buckets], body["hits"]["total"]["value"]
        except Exception as error:  # a slow or refused request is tried again, more slowly
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
            print("retry", week, type(error).__name__)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weeks", type=int, default=0)
    parser.add_argument("--today", default="")
    args = parser.parse_args()
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    last_complete = monday(today) - dt.timedelta(days=7)        # the last week that has fully ended
    first = last_complete - dt.timedelta(days=7 * (args.weeks - 1)) if args.weeks else FIRST_WEEK
    weeks = [first + dt.timedelta(days=7 * i) for i in range((last_complete - first).days // 7 + 1)]

    kept = []
    if args.weeks and os.path.exists(RAW):
        with open(RAW, encoding="utf-8") as f:
            kept = [r for r in csv.DictReader(f) if dt.date.fromisoformat(r["week"]) < first]

    with ThreadPoolExecutor(max_workers=3) as pool:
        got = list(pool.map(fetch_week, weeks))
    rows = list(kept)
    for week, buckets, total in sorted(got):
        if sum(count for _, count in buckets) != total:
            raise SystemExit(f"{week}: products add to {sum(c for _, c in buckets)}, total is {total}")
        rows += [{"week": week.isoformat(), "product": name, "count": count, "fetched": today.isoformat()}
                 for name, count in sorted(buckets)]
    os.makedirs(DATA, exist_ok=True)
    with open(RAW, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["week", "product", "count", "fetched"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"weeks fetched {len(weeks)}: {weeks[0]} to {weeks[-1]}; rows stored {len(rows)}")


if __name__ == "__main__":
    main()
