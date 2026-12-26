"""Check and clean the public feed snapshot before it is published as data.json.

Keeps only the columns named in PUBLIC_FIELDS (the same lists as Code.gs), so a
new or internal column never reaches the site. A list this file does not know is left
out, and any value that still looks like a WhatsApp id is blanked. Exits 1 when the
file is not a feed, so the deploy publishes no snapshot rather than a bad one.
"""
import json
import re
import sys

STAMPS = "status created_at updated_at published_at"
PUBLIC_FIELDS = {k: v.split() for k, v in {
    "faq": "id category subcategory question_en question_bm answer_formal_en answer_layman_en answer_formal_bm answer_layman_bm confidence " + STAMPS,
    "guidelines": "id category title title_bm summary_en summary_bm link issuer effective_date " + STAMPS,
    "documents": "id title kind category drive_url version supersedes_id received_at " + STAMPS,
    "certificates": "id company cert_no scheme category state valid_from valid_to products drive_url doc_id issuer legal_authority reg_no issue_date office_address factory_address scope " + STAMPS,
    "events": "id title title_bm date_start date_end venue poster_url poster_file link description kind " + STAMPS,
    "news": "id title url source published_at fetched_at expires_at summary_en summary_bm category",
    "fhcb": "id no country name kind address persons tel fax email website logo_url note source_ref source_page effective_date " + STAMPS,
    "vacancies": "id title title_bm employer location state job_type salary requirements description apply_link apply_email apply_phone closing_date category poster_url poster_file " + STAMPS,
    "directory": "id type subtype name coverage state country address pic phone email website website2 accreditation description trainers logo_url source_ref " + STAMPS,
    "references": "id title issuer edition category pages summary_en summary_bm key_points indexed_at",
    "runs": "ts job provider processed ok",
}.items()}
WA = re.compile(r"@(g|c)\.us|@lid\b")


def scrub(d):
    out = {}
    for key, rows in d.items():
        if not isinstance(rows, list):
            out[key] = rows
        elif key in PUBLIC_FIELDS:
            out[key] = [{f: "" if isinstance(r[f], str) and WA.search(r[f]) else r[f] for f in PUBLIC_FIELDS[key] if f in r}
                        for r in rows if isinstance(r, dict)]
        else:
            print(f"scrub: list {key!r} is not known and is left out", file=sys.stderr)
    return out


def main(path):
    with open(path) as f:
        d = json.load(f)
    if not isinstance(d.get("faq"), list):
        return 1
    d = scrub(d)
    with open(path, "w") as f:
        json.dump(d, f, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
