"""A second watcher that does not depend on Apps Script (Wan, 12 Dec 2026).

`tickWatch` in Code.gs mails the admins when a collector goes quiet, but it runs inside the same Google project
it watches: if Apps Script is down, over quota or its triggers were removed, nobody is told (the collector was
silent for 108 hours in November). This runs on GitHub's clock, once an hour, reads the public feed and prints
what is wrong; the workflow opens ONE GitHub issue for it (GitHub e-mails the repository owner) and closes it
when everything is back.

  python second_watch.py     prints one line per problem; exit code 0 = healthy, 3 = problems
"""
import datetime as dt
import sys

import he_api

STALE_MIN = 60          # a collector checks in every 5 minutes; an hour of silence is a real stop
FEED_MIN = 450          # with nothing waiting the pipeline runs every 6 hours (rule 75)
QUIET_H = 72            # a busy group silent for 3 days: more likely the link than the group


def problems(feed, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)

    def mins(ts):
        try:
            return (now - dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))).total_seconds() / 60
        except ValueError:
            return None

    out = []
    cols = feed.get("collectors") or {}
    if not cols:
        out.append("The feed lists no collector at all.")
    for name, hb in sorted(cols.items()):
        age = mins(hb.get("ts"))
        if age is None or age > STALE_MIN:
            out.append(f"{name}: no check-in for {'an unknown time' if age is None else str(round(age)) + ' minutes'} (the server or the collector on it is down).")
        elif hb.get("state") and hb.get("state") != "CONNECTED":
            # QR = WhatsApp ended the link and only a person can restore it. The collector restarts itself every half hour
            # while it waits, so its state is never an hour old: from 24 Dec 2026 nobody was told for 9 days.
            since = mins(hb.get("state_since"))
            # Between restarts it says STARTING for a minute: then the last message decides.
            silent = mins(hb.get("last_msg"))
            if name == "whatsapp" and (hb.get("state") == "QR" or (silent is not None and silent > 180)):
                out.append(f"{name}: not connected (state {hb.get('state')}), last message {str(hb.get('last_msg') or 'unknown')[:16]} UTC (Admin, Progress, Link WhatsApp: type the code on the phone).")
            elif since is None or since > STALE_MIN:
                out.append(f"{name}: state {hb.get('state')} for {'a long time' if since is None else str(round(since)) + ' minutes'} (open Admin, Progress, Link WhatsApp).")
    wa = cols.get("whatsapp") or {}
    quiet = mins(wa.get("last_msg"))
    if wa.get("state") == "CONNECTED" and quiet is not None and quiet > QUIET_H * 60:
        out.append(f"whatsapp: connected, but no group message for {round(quiet / 60)} hours.")
    runs = feed.get("runs") or []
    newest = min((m for m in (mins(r.get("ts")) for r in runs) if m is not None), default=None)
    if newest is None or newest > FEED_MIN:
        out.append(f"The pipeline has logged nothing for {'an unknown time' if newest is None else str(round(newest)) + ' minutes'}: Apps Script's 30-minute timer or GitHub Actions has stopped.")
    last = runs[:6]
    if len(last) >= 6 and not any(r.get("ok") in (True, "true", "TRUE") for r in last):
        out.append("The last 6 pipeline phases all failed.")
    return out


def main():
    try:
        feed = he_api.get_data()
    except Exception as e:  # noqa: BLE001
        try:
            feed = he_api.get_data()
        except Exception as e2:  # noqa: BLE001
            print(f"The site's data feed (Apps Script) did not answer twice: {type(e2).__name__} {str(e2)[:120]}")
            return 3
    bad = problems(feed)
    for line in bad:
        print(line)
    return 3 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
