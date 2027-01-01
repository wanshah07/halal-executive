"""One correction, run by hand (job faq_wording): an answer sends the reader to the office for its current address.

Only the fields listed here are written, and only while the stored text still quotes an e-mail address, so a second run
changes nothing and an answer an admin has edited since is left alone. Everything else in the row stays as it was read.
"""
import datetime
import re

import he_api

ADDRESS = re.compile(r"[^\s@]+@[^\s@]+\.[a-z]{2,}", re.I)

WORDING = {
    "FAQ-0259": {
        "answer_formal_en": "For matters concerning proof of payment of halal certification fees to the JAKIM Halal Management Division, the payment evidence may be emailed to the Division's finance unit. Obtain the current official email address of the finance unit from the Division before sending.",
        "answer_layman_en": "If you need to send proof that you paid your halal fee, you can email it to the JAKIM halal finance unit. Ask JAKIM for the current official email address first, then send it.",
        "answer_formal_bm": "Bagi urusan bukti pembayaran caj pensijilan halal kepada Bahagian Pengurusan Halal JAKIM, bukti pembayaran boleh dihantar melalui e-mel kepada unit kewangan Bahagian tersebut. Dapatkan alamat e-mel rasmi unit kewangan yang terkini daripada Bahagian tersebut sebelum menghantar.",
        "answer_layman_bm": "Kalau nak hantar bukti bayaran caj halal, anda boleh e-mel kepada unit kewangan halal JAKIM. Minta alamat e-mel rasmi yang terkini daripada JAKIM dahulu, kemudian baru hantar.",
    },
}


def corrected(rows, now):
    """The rows to write back, whole. A row with no address left in any listed field is not touched."""
    out = []
    for r in rows:
        new = WORDING.get(str(r.get("id")))
        if new and any(ADDRESS.search(str(r.get(f) or "")) for f in new):
            out.append(dict(r, **new, updated_at=now))
    return out


if __name__ == "__main__":
    up = corrected(he_api.read("FAQ"), datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    if up:
        he_api.upsert("FAQ", up)
    print(f"{len(up)} answers corrected")
