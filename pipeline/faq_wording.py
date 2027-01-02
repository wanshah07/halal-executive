"""Contact wording, run by hand (job faq_wording): an answer quotes an office's own address, or sends the reader to it.

Only the fields listed here are written, and only while the stored text still quotes an address outside gov.my, so a
second run changes nothing and an answer already put right is left alone. Everything else in the row stays as it was read.
"""
import datetime
import re

import he_api

ADDRESS = re.compile(r"[^\s@]+@[^\s@]+\.[a-z]{2,}", re.I)


def unofficial(text):
    return any(not a.lower().endswith(".gov.my") for a in ADDRESS.findall(text))


WORDING = {
    "FAQ-0259": {
        "answer_formal_en": "For matters concerning proof of payment of halal certification fees to the JAKIM Halal Management Division, the payment evidence may be emailed to the Division's finance unit. Obtain the current official email address of the finance unit from the Division before sending.",
        "answer_layman_en": "If you need to send proof that you paid your halal fee, you can email it to the JAKIM halal finance unit. Ask JAKIM for the current official email address first, then send it.",
        "answer_formal_bm": "Bagi urusan bukti pembayaran caj pensijilan halal kepada Bahagian Pengurusan Halal JAKIM, bukti pembayaran boleh dihantar melalui e-mel kepada unit kewangan Bahagian tersebut. Dapatkan alamat e-mel rasmi unit kewangan yang terkini daripada Bahagian tersebut sebelum menghantar.",
        "answer_layman_bm": "Kalau nak hantar bukti bayaran caj halal, anda boleh e-mel kepada unit kewangan halal JAKIM. Minta alamat e-mel rasmi yang terkini daripada JAKIM dahulu, kemudian baru hantar.",
    },
    "FAQ-0769": {
        "answer_formal_en": "If the MYeHALAL system experiences technical issues, applicants affected are advised to email the details of the issue together with a screenshot to icthalal@islam.gov.my for action by JAKIM. This contact was shared by JAKIM personnel in the halal executives' community group on 23 April 2024 during a temporary outage of the system. To confirm: the current official JAKIM technical support email and its hours of operation. Find the specific guideline and page that state it, then check it with the Assistant.",
        "answer_layman_en": "If MYeHALAL (the online halal certification application system) is not working, do not panic. Just email a screenshot of the problem to icthalal@islam.gov.my, and the JAKIM team will help you. This was announced during a temporary system outage.",
        "answer_formal_bm": "Sekiranya sistem MYeHALAL menghadapi masalah teknikal, pemohon yang terjejas dinasihatkan untuk mengemelkan butiran masalah bersama tangkapan skrin ke icthalal@islam.gov.my untuk tindakan JAKIM. Maklumat ini dikongsi oleh pihak JAKIM dalam kumpulan komuniti eksekutif halal pada 23 April 2024 semasa gangguan sementara sistem. Perlu disahkan: emel sokongan teknikal rasmi JAKIM yang terkini dan waktu operasinya. Cari garis panduan dan muka surat khusus yang menyatakannya, kemudian semak dengan Pembantu.",
        "answer_layman_bm": "Kalau sistem MYeHALAL (sistem online untuk mohon sijil halal) tak boleh guna, jangan risau. Hantar emel gambar tangkapan skrin masalah anda ke icthalal@islam.gov.my, dan pihak JAKIM akan bantu. Ini diumumkan semasa sistem mengalami gangguan sementara.",
    },
}


def corrected(rows, now):
    """The rows to write back, whole. A row whose listed fields quote only official addresses, or none, is not touched."""
    out = []
    for r in rows:
        new = WORDING.get(str(r.get("id")))
        if new and any(unofficial(str(r.get(f) or "")) for f in new):
            out.append(dict(r, **new, updated_at=now))
    return out


if __name__ == "__main__":
    up = corrected(he_api.read("FAQ"), datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    if up:
        he_api.upsert("FAQ", up)
    print(f"{len(up)} answers corrected")
