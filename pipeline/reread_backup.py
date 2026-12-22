"""One repair, run by hand (job reread_backup): queue again the messages Wanshah 3 read without its rules.

On 22 Dec 2026, 16:31 to about 17:00 UTC, the backup's model never saw the system message (CLAUDE.md rule 69), so its
"nothing useful here" cannot be trusted. Rows it marked before --before go back to `new`; a repeated question is merged
by the pipeline as usual. Rows read later, with the rules in the question, are left alone.
"""
import argparse
import he_api


def picked(rows, before):
    return [r["id"] for r in rows if str(r.get("model") or "").startswith("KIOS:") and r.get("status") in ("skipped", "processed")
            and "2026-12-22T15:16" <= str(r.get("processed_at") or "") < before]


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--before", required=True)
    before = a.parse_args().before
    ids = picked(he_api.read("Raw"), before)
    if ids:
        he_api.raw_update(ids, status="new", notes="")
    print(f"{len(ids)} messages the backup read without its rules are queued again")
