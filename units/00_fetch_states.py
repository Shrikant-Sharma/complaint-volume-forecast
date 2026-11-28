"""Step 0. Weekly complaint counts for every state, from the CFPB's public service.

    python units/00_fetch_states.py              every week from January 2018 (about 470 requests, 10 to 15 minutes)
    python units/00_fetch_states.py --weeks 6    only the newest weeks, added to the stored file

One request a week, four at a time. Each asks for no complaints at all, only the counts by state, so nothing
personal is fetched. A request takes several seconds, because the service counts the whole week on its side.
The stored file data/state_weekly_raw.csv ships with the add-on, so this step is only needed to refresh it.
"""
import argparse
import concurrent.futures
import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

from unitlib import DATA, RAW

API = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"
FIRST_WEEK = dt.date(2018, 1, 1)     # a Monday


def week_counts(monday, tries=4):
    """Counts by state for Monday to Sunday. The service counts both end dates, so the upper date is the Sunday."""
    query = urllib.parse.urlencode({"date_received_min": monday.isoformat(),
                                    "date_received_max": (monday + dt.timedelta(days=6)).isoformat(),
                                    "size": 0, "no_aggs": "false"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(API + "?" + query, timeout=90) as reply:   # the default client name: a custom one is refused
                body = json.loads(reply.read())
            buckets = body["aggregations"]["state"]["state"]["buckets"]
            return {b["key"]: int(b["doc_count"]) for b in buckets}
        except Exception as error:      # the service is busy now and then: wait and ask again
            if attempt == tries - 1:
                raise
            print("  retry", monday, repr(error)[:80])
            time.sleep(3 * (attempt + 1))


def last_complete_monday(today=None):
    today = today or dt.date.today()
    this_monday = today - dt.timedelta(days=today.weekday())
    return this_monday - dt.timedelta(days=7)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--weeks", type=int, default=0, help="fetch only this many newest weeks")
    parser.add_argument("--workers", type=int, default=4, help="requests at a time")
    args = parser.parse_args()
    last = last_complete_monday()
    first = FIRST_WEEK if not args.weeks else last - dt.timedelta(days=7 * (args.weeks - 1))
    mondays = [first + dt.timedelta(days=7 * i) for i in range((last - first).days // 7 + 1)]
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i, (monday, counts) in enumerate(zip(mondays, pool.map(week_counts, mondays))):
            rows.extend((monday.isoformat(), state, count) for state, count in counts.items())
            if (i + 1) % 50 == 0 or i + 1 == len(mondays):
                print(f"  {i + 1} of {len(mondays)} weeks", flush=True)
    new = pd.DataFrame(rows, columns=["week", "state", "count"])
    os.makedirs(DATA, exist_ok=True)
    if args.weeks and os.path.exists(RAW):
        old = pd.read_csv(RAW)
        new = pd.concat([old[~old["week"].isin(new["week"].unique())], new])
    new = new.sort_values(["week", "state"])
    new.to_csv(RAW, index=False)
    print(f"{new['week'].nunique()} weeks, {new['state'].nunique()} state codes, {int(new['count'].sum()):,} complaints -> data/state_weekly_raw.csv")


if __name__ == "__main__":
    main()
