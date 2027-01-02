"""Exit 0 when the public content differs from what the site last published, 1 when it is the same (2 Jan 2027).

Compares the live feed with the site's own data.json, leaving out what changes on every run (run log, counters,
collector check-ins, the time stamp). When either cannot be read the answer is "changed": a needless rebuild is
cheaper than a page left behind. Used by pipeline.yml to decide whether to start deploy.yml."""
import datetime as dt
import json
import os
import sys
import time

import requests

from scrub_feed import scrub

SITE = "https://halalexecutive.kkmhalalconsultant.com/data.json"
OLD_H = 5.5   # the page trusts a snapshot for 6.5 hours (SNAPSHOT_FRESH_MS in api.js), the pipeline runs at least every 6
VOLATILE = {"runs", "raw_stats", "collectors", "generated_at", "ok"}


def content(feed):
    return json.dumps({k: v for k, v in feed.items() if k not in VOLATILE}, sort_keys=True, ensure_ascii=False)


def get(url, **params):
    r = requests.get(url, params={**params, "t": int(time.time())}, timeout=60)
    r.raise_for_status()
    return r.json()


def main():
    try:
        new, site = content(scrub(get(os.environ["HE_API_URL"], action="data"))), get(SITE)
        old, made = content(site), dt.datetime.fromisoformat(str(site["generated_at"]).replace("Z", "+00:00"))
        age = (dt.datetime.now(dt.timezone.utc) - made).total_seconds() / 3600
    except Exception as e:  # noqa: BLE001
        print(f"could not compare the feed ({type(e).__name__}): the site is rebuilt")
        return 0
    if new == old and age < OLD_H:
        print(f"public content is the same ({age:.1f} h old): no rebuild")
        return 1
    print("public content changed: the site is rebuilt" if new != old else f"the snapshot is {age:.1f} h old: the site is rebuilt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
