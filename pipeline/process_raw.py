"""Raw → FAQ / Documents / Events / Guidelines.

Runs until the Raw queue for the chosen sources is empty (that is the "every
2 hours, after all messages finish" rule): each loop takes a batch of `new`
rows, asks the router (MIRELD / AFIQ alternating) for structured output,
upserts the results, marks the rows processed, and goes again. A batch whose
LLM call fails on BOTH providers is left `new` for the next run and the run
is logged as failed; nothing is marked processed on a guess.

  python process_raw.py --source whatsapp,telegram,manual   (2-hourly job)
  python process_raw.py --source facebook               (daily job)
  python process_raw.py --max-batches 2 --dry-run       (try it)
"""
import argparse
import base64
import datetime as dt
import json
import re
import sys

import time

import he_api
import links
import llm_router
import qr_links
from prompts import SYSTEM, VACANCY_READ

# Group messages can be wrong or planted. An item with a link on a site nobody has vouched for waits as a draft
# (links.py), and a group message never changes the words of an answer that is already published.
# FAQ answers publish by themselves (Wan, 23 Oct 2026: "auto publish without any
# [SAHKAN] or blocker, you must find the sources accurately"). A phone number or
# WhatsApp link is taken out of the answer rather than holding it back (rule 3);
# an answer with a [SAHKAN] marker waits only until resolve_sahkan.py, the next
# phase of the same run, fills it from the references or takes it out, and then
# publishes it.
PHONE = re.compile(r"(\+?6?01\d[\s-]?\d{3,4}[\s-]?\d{4}|https?://wa\.me/\S+|wa\.me/\S+)", re.I)
MARKER = re.compile(r"\[SAHKAN", re.I)

BATCH = 12               # 25 took over 2 minutes and often failed on the one model that works (22 Dec 2026)
CHAR_BUDGET = 40000      # per model call; rows with long attachments make smaller batches
ATTACH_CHARS = 6000      # text kept from one attachment


def dicts(x):
    """Only the dict entries of a list the model returned (it sometimes puts
    a bare string or number in one)."""
    return [e for e in (x if isinstance(x, list) else []) if isinstance(e, dict)]


def shape(j):
    """The model is asked for an object {items, documents, events, guidelines}.
    It sometimes answers with the items list alone (run 18 on 14 Oct 2026
    crashed on exactly that and stopped every run after it)."""
    if isinstance(j, list):
        j = {"items": j}
    if not isinstance(j, dict):
        j = {}
    return {k: dicts(j.get(k)) for k in ("items", "documents", "events", "guidelines", "vacancies")}


ADMIN_CERT = "Admin upload: this is a halal certificate"
ADMIN_EVENT = "Admin upload: this is an event"
ADMIN_VACANCY = "Admin upload: this is a job vacancy"
VAC_TEXT = re.compile(r"\b(vacanc(y|ies)|jawatan kosong|kekosongan jawatan|we.?re hiring|hiring|now hiring|job opening|career opportunit|apply now|mohon segera|send (your )?(cv|resume)|hantar (cv|resume)|position available)\b", re.I)
ANSWER_KEYS = ("answer_formal_en", "answer_formal_bm", "answer_layman_en", "answer_layman_bm")
VAC_KEYS = ("title", "title_bm", "employer", "location", "state", "job_type", "salary", "requirements", "description", "apply_link", "apply_email", "apply_phone", "closing_date", "category")
VISION_FILE = re.compile(r"^image/|application/pdf", re.I)


def _jobs(j):
    j = j if isinstance(j, dict) else {}
    if j.get("is_vacancy") is False:
        return []
    jobs = j.get("jobs") if isinstance(j.get("jobs"), list) else ([j] if j.get("title") else [])
    return [x for x in jobs if isinstance(x, dict) and str(x.get("title") or "").strip()]


def _thin(v):
    """A reading that missed the job title or every way to apply."""
    return not v or not str(v.get("title") or "").strip() or not any(str(v.get(k) or "").strip() for k in ("apply_link", "apply_email", "apply_phone"))


def read_vacancy(m, rows):
    """Every job in one vacancy ad, read on its own so no detail is lost (Wan,
    20 Oct 2026: "AI can read all details without fail"). Two passes: the words
    (message text plus the OCR of its attachments) through the text AI, then,
    when that left the job title or the way to apply empty, the poster itself
    through a picture-reading AI (vision_read). The second pass fills only the
    fields the first left empty, so a detail read from the words is never
    overwritten by a guess from the picture."""
    sys_p = VACANCY_READ.replace("TODAY", dt.date.today().isoformat())
    text = "\n\n".join([m.get("text") or ""] + [a.get("content") or "" for a in m.get("attachments", [])]).strip()
    jobs = []
    if text:
        try:
            out = llm_router.complete_json([{"role": "system", "content": sys_p}, {"role": "user", "content": text[:9000]}], max_tokens=1800, temperature=0)
            jobs = _jobs(out["json"])
        except llm_router.LLMError as e:
            print("vacancy not read from text:", e, file=sys.stderr)
    if jobs and not any(_thin(v) for v in jobs):
        return jobs
    r = next((x for x in rows if str(x["id"]) == str(m["id"])), None)
    for a in json.loads((r or {}).get("attachments") or "[]"):
        if not a.get("drive_file_id") or not VISION_FILE.search(str(a.get("mime") or "")):
            continue
        try:
            got = he_api.post("vision_read", id=a["drive_file_id"], system=sys_p, prompt="Read every job in this vacancy advert.", json=True)
        except he_api.ApiError as e:
            print("vacancy picture not read:", str(e)[:120], file=sys.stderr)
            continue
        seen = _jobs(got.get("json")) if got.get("ok") and got.get("read") else []
        if not seen:
            continue
        if not jobs:
            return seen
        for i, v in enumerate(jobs):  # fill only what the words left empty
            p = seen[i] if i < len(seen) else seen[0]
            for k in VAC_KEYS:
                if not str(v.get(k) or "").strip() and str(p.get(k) or "").strip():
                    v[k] = p[k]
        return jobs
    return jobs

EVENT_READ = """You read a poster or announcement for an event in Malaysia (seminar, course, training, talk, expo) for halal executives. Return JSON {"is_event":true|false,"title":"","title_bm":"","date_start":"YYYY-MM-DDTHH:MM","date_end":"YYYY-MM-DD or empty","venue":"","link":"","description":""}. Dates in Malaysia time as printed; if the year is not printed use the next date on or after TODAY. Time 09:00 if none is printed. date_end: the last day when it runs over more than one day; for a training calendar or schedule of a whole year, 31 December of that year; else empty. title in English, title_bm in Bahasa Malaysia (Malaysian, never Indonesian). description: 2-4 short sentences (organiser, audience, fee and contact as printed). Never invent a date, fee or link."""


def read_event(m):
    """The event on one Admin-uploaded poster, read on its own."""
    text = "\n\n".join([m.get("text") or ""] + [a.get("content") or "" for a in m.get("attachments", [])]).strip()
    if not text:
        return None
    try:
        out = llm_router.complete_json([{"role": "system", "content": EVENT_READ.replace("TODAY", dt.date.today().isoformat())}, {"role": "user", "content": text[:8000]}], max_tokens=900, temperature=0)
    except llm_router.LLMError as e:
        print("event not read:", e, file=sys.stderr)
        return None
    j = out["json"] if isinstance(out["json"], dict) else {}
    return j if j.get("is_event") is not False and j.get("title") else None


def poster_for(mid, rows, dry):
    """The poster of an event announced with a picture or PDF in the group:
    copied to Drive "30 Posters" and shared view-only by Apps Script, exactly
    like a poster uploaded in Admin, so the draft event shows it."""
    r = next((x for x in rows if str(x["id"]) == str(mid)), None)
    if not r or dry:
        return "", ""
    for a in json.loads(r.get("attachments") or "[]"):
        if a.get("drive_file_id") and re.match(r"image/|application/pdf", str(a.get("mime") or "")):
            try:
                p = he_api.post("poster_from_drive", id=a["drive_file_id"])
                return p.get("url", ""), p.get("file", "")
            except he_api.ApiError as e:
                print("poster not copied:", e, file=sys.stderr)
    return "", ""


QR_FILE = re.compile(r"(^image/|application/pdf|presentationml|wordprocessingml)|\.(png|jpe?g|webp|gif|bmp|tiff?|heic|pdf|pptx|docx)$", re.I)
_qr_seen = {}


def _file_qr(a):
    """The links in the QR codes of one attachment, read once per run. The log is public, so the file is not named."""
    fid = a.get("drive_file_id")
    if not fid or not QR_FILE.search(str(a.get("mime") or "") + " " + str(a.get("name") or "")):
        return []
    if fid not in _qr_seen:
        urls = []
        try:
            got = he_api.drive_get(fid, text=False, bytes_=True)
            if got.get("b64") and int(got.get("size") or 0) <= 25_000_000:
                urls = qr_links.links_from_bytes(base64.b64decode(got["b64"]), a.get("name", ""))
        except (he_api.ApiError, ValueError) as e:
            print(f"QR: a file was not read: {e}", file=sys.stderr)
        _qr_seen[fid] = urls
        if urls:
            print(f"QR: a file holds {len(urls)} link(s)")
    return _qr_seen[fid]


def qr_links_of(mid, rows):
    """Every QR link on the files of message `mid`: a poster can carry a second code beside the one that is used."""
    r = next((x for x in rows if str(x["id"]) == str(mid)), None)
    return [u for a in json.loads((r or {}).get("attachments") or "[]") for u in _file_qr(a)]


def qr_link_for(mid, rows):
    """The registration link printed as a QR code on the poster of event
    message `mid`, or "". A model reading the poster's text never sees a QR
    code, so it is decoded from the file itself (qr_links.py): pictures, PDF
    pages and the pictures inside PowerPoint and Word files (Wan, 18 Oct 2026).
    Admin uploads and group posters both come through here."""
    return next(iter(qr_links_of(mid, rows)), "")



def _day(v):
    try:
        return dt.date.fromisoformat(str(v)[:10])
    except ValueError:
        return None


def event_past(e, msg_ts):
    """An event that has ended, or one taken from a message more than 120 days
    old (the chat-export backlog: the model fills a missing year with the
    current one, so an old seminar would look upcoming)."""
    today = dt.datetime.now(MYT).date()
    end = _day(event_last_day(e))
    if end and end < today:
        return True
    sent = _day(msg_ts)
    return bool(sent and (today - sent).days > 120)


def msg_ids(it):
    x = it.get("source_msg_ids")
    return [str(v) for v in (x if isinstance(x, list) else [x] if x else [])]


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


class Ids:
    def __init__(self, prefix, existing):
        self.prefix, self.n = prefix, 0
        for r in existing:
            i = str(r.get("id", ""))
            if i.startswith(prefix + "-"):
                try:
                    self.n = max(self.n, int(i.split("-")[1]))
                except ValueError:
                    pass

    def __call__(self):
        self.n += 1
        return f"{self.prefix}-{self.n:04d}"


def safe_url(u):
    u = str(u or "").strip()
    return u[:500] if re.match(r"^https?://", u, re.I) else ""


# Pictures from WhatsApp and Telegram are read by a picture-reading AI when OCR
# gets little or nothing from them (Wan, 20 Oct 2026: "make sure the whatsapp and
# telegram can read image from the sources, read by AI"): a poster, a screenshot of
# a circular or a photo of a certificate then reaches the model as words. Capped
# per run so a backlog of photos cannot use up the gateway (30 a minute on Wanshah 1).
PIC_FILE = re.compile(r"^image/|application/pdf", re.I)
PIC_READ = """Read this picture from a halal industry group chat in Malaysia. First copy out EVERY word printed in it exactly as printed, line by line (titles, names, dates, numbers, links, emails, phone numbers, prices). Then, after a line '---', say in one or two sentences what the picture is (poster for an event, job vacancy ad, halal certificate, circular, screenshot of a chat, product photo, other). Never invent text that is not in the picture."""
PIC_MAX = 30
_pic = {"n": 0, "ready": None}


def picture_text(file_id):
    """Words read from one picture by Wanshah 1, 3 or 2 (Code.gs vision_read picks)."""
    if _pic["ready"] is None:
        try:
            _pic["ready"] = bool(he_api.post("vision_read", ping=True).get("ready"))
        except he_api.ApiError:
            _pic["ready"] = False
    if not _pic["ready"] or _pic["n"] >= PIC_MAX:
        return ""
    _pic["n"] += 1
    try:
        r = he_api.post("vision_read", id=file_id, system=PIC_READ, prompt="Read this picture.")
    except he_api.ApiError as e:
        print("picture not read:", str(e)[:120], file=sys.stderr)
        return ""
    return str(r.get("text") or "").strip() if r.get("ok") and r.get("read") else ""


def message_for_model(r):
    """One Raw row as the model sees it: the text, plus the text read out of
    each attachment (screenshot OCR, PDF, Word, Excel, PowerPoint) so a
    certificate or a screenshot of a chat can become an FAQ or a certificate."""
    atts = []
    for a in json.loads(r.get("attachments") or "[]"):
        if not a.get("name"):
            continue
        item = {"name": a["name"], "type": a.get("mime", "")}
        if a.get("drive_file_id"):
            try:
                item["content"] = (he_api.drive_get(a["drive_file_id"], text=True).get("text") or "")[:ATTACH_CHARS]
            except he_api.ApiError as e:
                item["content"] = f"[could not read: {e}]"
            # Too little from OCR: the AI looks at the picture itself.
            if PIC_FILE.search(str(a.get("mime") or "")) and len(re.sub(r"\s+", "", item.get("content") or "")) < 120:
                seen = picture_text(a["drive_file_id"])
                if seen:
                    item["content"] = ((item.get("content") or "") + "\n[read by AI from the picture]\n" + seen)[:ATTACH_CHARS]
        atts.append(item)
    return {"id": r["id"], "source": r.get("source", ""), "ts": r["ts"], "text": (r.get("text") or "")[:3000], "attachments": atts}


# ---- Duplicate guards ----------------------------------------------------
# The model is told to reuse an existing FAQ id for the same question, but it
# does not always; these checks make sure the same question, event, guideline
# or document never lands twice, whatever the model returns.
STOPW = set("the a an of to in is are for and or on do does can i we our my it this that be with what how if any yang dan di ke untuk adalah ini itu apa bagaimana boleh perlu ada kah tak tidak saya kami kita dengan atau jika".split())


CERT_TEXT = re.compile(r"sijil\s+pengesahan\s+halal|halal\s+certificat|certificate\s+of\s+halal|perakuan\s+halal|pengesahan\s+halal\s+malaysia", re.I)


def toks(s):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", str(s or "").lower()).split() if len(w) > 1 and w not in STOPW}


def same_question(a, b):
    ta, tb = toks(a), toks(b)
    if len(ta) < 3 or len(tb) < 3:
        return False
    return len(ta & tb) / len(ta | tb) >= 0.75


def match_faq(it, faq):
    for f in faq:
        if f.get("status") == "hidden":
            continue
        if same_question(it.get("question_en"), f.get("question_en")) or same_question(it.get("question_bm"), f.get("question_bm")):
            return f["id"]
    return None


def norm_title(s):
    return " ".join(sorted(toks(s)))


# ---- One event, one row (12 Dec 2026: seven rows for one UNITI course, two for one Muzakarah) -------------
# The old key was (title words, first 10 characters of date_start). The Sheet hands a date back as a UTC
# instant ("2026-12-13T16:00:00.000Z" is 14 Dec in Malaysia) while the model writes "2026-12-14", so the day
# never matched; and every poster words its title differently ("December 2026 Intake", "Year End Promo").
MYT = dt.timezone(dt.timedelta(hours=8))


def event_day(v):
    """The event's day in Malaysia, YYYY-MM-DD, from a plain date or any ISO instant."""
    v = str(v or "").strip()
    if len(v) > 10 and "T" in v:
        try:
            d = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
            return (d.astimezone(MYT) if d.tzinfo else d).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return v[:10]


GENERIC = set("halal training course programme program kursus latihan seminar online intake promo sale year end new tahun sesi session siri series "
              "jan feb mar apr may mei jun jul aug ogos sep oct okt nov dec dis january february march april june july august september october november december "
              "januari februari mac julai disember centre center pusat hrd corp claimable certificate sijil physical fizikal".split())


def event_words(title):
    """The words that say WHICH event it is: no promo words, months or years ("Year End Promo", "December 2026 Intake")."""
    return {w for w in toks(title) if w not in GENERIC and not w.isdigit()}


CALENDAR = re.compile(r"\b(calendar|schedule|kalendar|jadual|takwim)\b", re.I)
MONTH = re.compile(r"\b(jan(uary|uari)?|feb(ruary|ruari)?|mar(ch)?|mac|apr(il)?|may|mei|june?|jun|july?|julai|aug(ust)?|ogos|sept?(ember)?|oct(ober)?|okt(ober)?|nov(ember)?|dec(ember)?|dis(ember)?)\b", re.I)


def event_last_day(e):
    """The last day an event is on, YYYY-MM-DD in Malaysia (mirrors eventLastDay in Code.gs and util.js):
    date_end when it is after the start and within 400 days of it; 31 December for a whole-year calendar with no
    end printed ("HDC Halal Training Calendar 2027"); else the start day."""
    s, end = event_day(e.get("date_start")), event_day(e.get("date_end"))
    a, b = _day(s), _day(end)
    if a and b and a < b and (b - a).days <= 400:
        return end
    title = f"{e.get('title') or ''} {e.get('title_bm') or ''}"
    if a and CALENDAR.search(title) and not MONTH.search(title) and re.search(rf"\b{a.year}\b", title):
        return f"{a.year}-12-31"
    return s or end


def same_event(a, b):
    """Same day in Malaysia and the same thing: identical title words, or the telling words of one title all inside
    the other's (at least two of them). A different day is always a different event (a course that runs twice), and
    two courses of one provider on one day stay two (CHEP for executives, CHAP for auditors)."""
    da, db = event_day(a.get("date_start")), event_day(b.get("date_start"))
    if da != db:
        return False
    if toks(a.get("title")) == toks(b.get("title")):
        return True
    wa, wb = event_words(a.get("title")), event_words(b.get("title"))
    small, big = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    return bool(da) and len(small) >= 2 and small <= big


def duplicate_events(events):
    """Rows to hide among events already on file: of each group that is the same event, the row
    with a link and a poster stays (the oldest on a tie). Never a hidden row, a draft, or one typed in Admin."""
    live = [e for e in events if e.get("status") not in ("hidden", "draft") and e.get("title")]
    live.sort(key=lambda e: (not e.get("link"), not (e.get("poster_url") or e.get("poster_file")), str(e.get("id"))))
    kept, dups = [], []
    for e in live:
        if any(same_event(e, k) for k in kept) and not str(e.get("id", "")).startswith("EV-M"):
            dups.append(e)
        else:
            kept.append(e)
    return dups


def existing_faq_digest(faq):
    # Short list so the model can merge duplicates instead of creating twins.
    return [{"id": f["id"], "category": f["category"], "question_en": f["question_en"][:160]} for f in faq if f.get("status") != "hidden"][:400]


def run(sources, max_batches, dry, minutes=20, attachments=None):
    """One phase: reads batches until the queue is empty or `minutes` have
    passed, then stops cleanly so the next 30-minute run carries on (the KKM
    complaints routine works the same way). Nothing is lost when it stops:
    a row is only marked once its batch is filed."""
    start = time.time()
    job = "process_raw:" + ",".join(sources)
    # Rows a failed batch left as error get their remaining tries (up to 3 in all). A row marked "model unavailable"
    # never had a fair try: until 22 Dec 2026 an AI outage used up the tries of every message that arrived in it
    # (94 rows), so those start again from zero. An outage no longer costs a try (llm_router.diagnose).
    if not dry:
        try:
            for s in sources:
                rows_ = he_api.raw_list(status="error", source=s, limit=500)
                lost = [r["id"] for r in rows_ if "model unavailable" in str(r.get("notes") or "")]
                bad = [r["id"] for r in rows_ if r["id"] not in lost and "try 3" not in str(r.get("notes") or "")]
                if lost:
                    he_api.raw_update(lost, status="new", notes="")
                    print(f"{len(lost)} {s} rows lost to an AI outage queued again with fresh tries")
                if bad:
                    he_api.raw_update(bad, status="new")
                    print(f"{len(bad)} {s} rows from failed batches queued again")
        except he_api.ApiError as e:
            print("error rows not requeued:", e, file=sys.stderr)
    try:
        left0 = int(he_api.post("raw_stats").get("new", 0))
    except Exception:
        left0 = 0

    def note(text, state="running"):
        print(text, flush=True)
        if not dry:
            try:
                he_api.progress(job, text, state=state, done=total, left=max(left0 - total, 0))
            except Exception as e:  # progress is a nicety; never stop the run for it
                print("progress not saved:", e, file=sys.stderr)

    faq = he_api.read("FAQ")
    docs = he_api.read("Documents")
    events = he_api.read("Events")
    gls = he_api.read("Guidelines")
    try:
        vacs = he_api.read("Vacancies")
    except he_api.ApiError:  # Code.gs older than the Vacancies tab
        vacs = None
    ids = {"FAQ": Ids("FAQ", faq), "DOC": Ids("DOC", docs), "EV": Ids("EV", events), "GL": Ids("GL", gls), "VAC": Ids("VAC", vacs or [])}
    seen_files = {str(d.get("drive_file_id")) for d in docs if d.get("drive_file_id")}
    seen_hashes = {str(d.get("content_hash")) for d in docs if d.get("content_hash")}
    known = links.known_hosts()
    held = 0
    seen_events = list(events)   # hidden rows too: an event an admin hid, or a repeat hidden below, is not made again
    if not dry:
        try:
            # Hidden once only: an event an admin shows again is not hidden a second time.
            import pathlib, os as _os
            mem = pathlib.Path(_os.environ.get("STATE_DIR", pathlib.Path(__file__).parent / ".state")) / "events_hidden.json"
            try:
                once = set(json.loads(mem.read_text("utf8")))
            except (OSError, ValueError):
                once = set()
            dups = [e for e in duplicate_events(events) if str(e.get("id")) not in once]
            if dups:
                try:
                    mem.parent.mkdir(parents=True, exist_ok=True)
                    mem.write_text(json.dumps(sorted(once | {str(e.get("id")) for e in dups})), "utf8")
                except OSError:
                    pass
                he_api.upsert("Events", [dict(e, status="hidden") for e in dups])   # hidden, not deleted (rule 6): Admin can show one again
                print(f"{len(dups)} repeated events hidden: " + ", ".join(str(e.get('id')) for e in dups)[:200])
        except Exception as ex:  # noqa: BLE001  tidying never stops the reading
            print("event tidy skipped:", str(ex)[:120], file=sys.stderr)
    seen_guidelines = {norm_title(g.get("title")) for g in gls}
    seen_vacancies = {(norm_title(v.get("title")), norm_title(v.get("employer"))) for v in (vacs or [])}
    def certificate_docs(msgs, rows, ts, att_index, src_of):
        """Documents rows (kind certificate, waiting for the organiser) for every halal certificate
        in these messages. It needs no model: an Admin upload marked as a certificate always is
        one, and a group file is one when the text read from its picture or PDF says so."""
        def origin(mid):
            # Admin uploads are published by the organiser; group files wait as drafts.
            return "from:admin; " if src_of.get(str(mid)) == "manual" else "from:group; "
        out = []
        force_admin_certificate = {}
        for m in msgs:
            force_admin_certificate[str(m["id"])] = src_of.get(str(m["id"])) == "manual" and (m.get("text") or "").startswith(ADMIN_CERT)
        for m in msgs:
            if not force_admin_certificate.get(str(m["id"])):
                continue
            for att in m.get("attachments", []):
                a = att_index.get((m["id"], att.get("name")))
                if not a or a["drive_file_id"] in seen_files or (a.get("sha256") and a["sha256"] in seen_hashes):
                    continue
                seen_files.add(a["drive_file_id"]); seen_hashes.add(a.get("sha256") or a["drive_file_id"])
                out.append({"id": ids["DOC"](), "title": "Halal certificate", "kind": "certificate", "category": "halal",
                            "drive_file_id": a["drive_file_id"], "drive_url": a.get("drive_url", ""), "content_hash": a.get("sha256", ""), "version": "",
                            "supersedes_id": "", "source_msg_id": m["id"], "received_at": m.get("ts") or ts,
                            "updated_at": ts, "status": "inbox", "notes": "from:admin; explicit certificate upload; awaiting organiser"})
        for m in msgs:
            for att in m.get("attachments", []):
                if not (CERT_TEXT.search(att.get("content") or "") or (m.get("text") or "").startswith(ADMIN_CERT)):
                    continue
                a = att_index.get((m["id"], att.get("name")))
                # The same certificate picture re-sent (a catch-up after a relink, a forward) is the same bytes under a new
                # file id: this loop checked only the file id, so every re-send made another Documents row and, from it,
                # another card (440 cards on 20 Nov 2026). Same bytes = already filed.
                if not a or a["drive_file_id"] in seen_files or (a.get("sha256") and a["sha256"] in seen_hashes):
                    continue
                seen_files.add(a["drive_file_id"]); seen_hashes.add(a.get("sha256") or a["drive_file_id"])
                out.append({"id": ids["DOC"](), "title": "Halal certificate", "kind": "certificate", "category": "halal",
                            "drive_file_id": a["drive_file_id"], "drive_url": a.get("drive_url", ""), "content_hash": a.get("sha256", ""), "version": "",
                            "supersedes_id": "", "source_msg_id": m["id"], "received_at": m.get("ts") or ts,
                            "updated_at": ts, "status": "inbox", "notes": origin(m["id"]) + "certificate text found; awaiting organiser"})
        return out

    def certificates_without_model(msgs, rows):
        """Both models failed on this batch. A halal certificate does not wait for them (Wan,
        31 Oct 2026: "make sure all halal certificate will appear ... without fail"): its document
        row is made here, the organiser gives it a card, and the details are read when a model
        answers again. Only those messages are marked; the rest stay for the next try."""
        if dry:
            return 0
        ts = now()
        src_of = {str(r["id"]): r.get("source", "") for r in rows}
        att_index = {}
        for r in rows:
            for a in json.loads(r.get("attachments") or "[]"):
                if a.get("drive_file_id"):
                    att_index[(r["id"], a.get("name"))] = a
        docs_ = certificate_docs(msgs, rows, ts, att_index, src_of)
        if docs_:
            he_api.upsert("Documents", docs_)
            he_api.raw_update(sorted({str(d["source_msg_id"]) for d in docs_}), status="processed", processed_at=ts, model="no model: certificate filed without it")
            print(f"{len(docs_)} certificate files filed without the model")
        return len(docs_)

    total, batches, provider, model, err = 0, 0, "", "", ""
    stopped = ""
    # The files lane sends long texts read out of pictures and PDFs: 25 of them in one call
    # (40,000 characters) timed Wanshah 1 out at 120 s and left Wanshah 2 answering 503 on 31 Oct
    # 2026, so the same batch failed every run and 60 files waited. Smaller calls, and a failed one
    # is halved and tried again, one message at a time at the end, so one heavy message never
    # holds the rest back.
    files_lane = attachments is True
    cap, budget = (10 if files_lane else BATCH), (16000 if files_lane else CHAR_BUDGET)
    skip_ids, fails, last_err, busy = set(), 0, "", 0
    note(f"started: {left0} messages waiting")

    while batches < max_batches:
        if time.time() - start > minutes * 60:
            stopped = f"time box of {minutes} min reached; the next run carries on"
            break
        rows = []
        for s in sources:
            rows += he_api.raw_list(status="new", source=s, limit=BATCH + len(skip_ids), attachments=None if s == "manual" else attachments)
        if attachments is not None:  # also here, in case Apps Script is an older version that ignores the filter
            rows = [r for r in rows if r.get("source") == "manual" or ('"name"' in str(r.get("attachments") or "")) == attachments]
        rows = [r for r in rows if r["id"] not in skip_ids][:cap]
        if not rows:
            break
        batches += 1
        msgs, used, take = [], 0, []
        for r in rows:
            m = message_for_model(r)
            size = len(json.dumps(m, ensure_ascii=False))
            if take and used + size > budget:
                break  # the rest go in the next loop
            msgs.append(m); take.append(r); used += size
        rows = take
        # The files lane does not send the digest of 400 existing questions (about 75,000 characters,
        # most of the call): a file is a certificate, poster or document far more often than a new
        # question, and match_faq below still stops a repeated question from becoming a twin.
        user = json.dumps({"existing": [] if files_lane else existing_faq_digest(faq), "messages": msgs}, ensure_ascii=False)
        try:
            out = llm_router.complete_json([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], max_tokens=3500 if files_lane else 6000, fast=files_lane,
                                           need=("items",))
        except llm_router.LLMError as e:
            last_err = str(e)
            print("LLM failed on both providers:", last_err, file=sys.stderr)
            why = llm_router.diagnose(e)
            if why == "busy" and busy < 3:   # refused for a moment: the same messages again, nothing counted
                busy += 1
                print(f"the AIs were busy and answer again; same messages once more ({busy} of 3)")
                continue
            try:
                certificates_without_model(msgs, rows)
            except Exception as ce:  # filing them is best effort here; the organiser sweep covers the rest
                print("certificates not filed without the model:", ce, file=sys.stderr)
            if why != "message":
                # No AI answers. The messages stay `new`, exactly as they were, however long it lasts.
                err = "AI unavailable, messages wait and lose no try: " + last_err
                print("no AI answers; the messages wait for the next run", file=sys.stderr)
                break
            fails += 1
            if fails >= 8:   # 25 messages need five halvings to reach the one that fails; four never got there
                err = last_err
                print("eight calls in a row failed; leaving the rest for the next run", file=sys.stderr)
                break
            if len(rows) > 1:
                cap = max(1, len(rows) // 2)  # try again with half as many messages
                continue
            r0 = rows[0]  # one message on its own failed: set it aside this run, count the try
            skip_ids.add(r0["id"])
            if not dry:
                tries = int((re.search(r"try (\d)", str(r0.get("notes") or "")) or [0, 0])[1]) + 1
                try:
                    he_api.raw_update([r0["id"]], status="new" if tries < 3 else "error", processed_at=now(), notes=f"try {tries}: the AIs answer, but not on this message")
                except he_api.ApiError as ue:
                    print("try not counted:", ue, file=sys.stderr)
            continue
        fails = busy = 0
        # Back towards full size after a failure made the calls smaller: one message per call is slow, and a question
        # read without the replies that follow it gets a poorer answer.
        cap = min(cap * 2, 10 if files_lane else BATCH)
        provider, model = out["provider"], out["model"]
        j = shape(out["json"])
        if out.get("fallback_from"):
            print(f"fallback: {out['fallback_from']} failed ({out['first_error'][:120]}), {provider} answered")

        def handle():
            nonlocal faq, total, held
            ts = now()
            faq_rows, doc_rows, ev_rows, gl_rows, vac_rows = [], [], [], [], []
            by_id = {f["id"]: f for f in faq}
            only_admin = all(r.get("source") == "manual" for r in rows)
            by_mid = {str(m["id"]): m for m in msgs}

            def must_wait(mid, *texts):
                """The unknown links that keep an item in Drafts. A link the admin uploaded is the admin's; it must really
                be in that upload, because it is the model that says which message an item came from."""
                bad = links.unknown_links(known, *texts)
                m = by_mid.get(str(mid))
                if bad and m and m.get("source") == "manual":
                    own = " ".join([m.get("text") or ""] + [a.get("content") or "" for a in m.get("attachments", [])] + qr_links_of(mid, rows))
                    bad = [u for u in bad if u not in own]
                return bad

            for it in j["items"]:
                if not it.get("relevant") or it.get("category") not in ("halal", "food", "cosmetic") or not it.get("question_en"):
                    continue
                if not any(str(it.get(k) or "").strip() for k in ("answer_formal_en", "answer_formal_bm", "answer_layman_en", "answer_layman_bm")):
                    continue  # a question with no answer text is not an FAQ entry (FAQ-0800 was published blank, 11 Nov 2026)
                rid = it.get("id") if it.get("id") in by_id else (match_faq(it, list(by_id.values())) or ids["FAQ"]())
                old = by_id.get(rid, {})
                row = {
                    "id": rid, "category": it["category"], "subcategory": it.get("subcategory", ""),
                    "question_en": it.get("question_en", ""), "question_bm": it.get("question_bm", ""),
                    "answer_formal_en": it.get("answer_formal_en", ""), "answer_layman_en": it.get("answer_layman_en", ""),
                    "answer_formal_bm": it.get("answer_formal_bm", ""), "answer_layman_bm": it.get("answer_layman_bm", ""),
                    "source_refs": ";".join(sorted(set((old.get("source_refs", "").split(";") if old.get("source_refs") else []) + msg_ids(it))))[:500],
                    "confidence": it.get("confidence", "medium"),
                    "status": "hidden" if old.get("status") == "hidden" else ("draft" if (not only_admin and links.unknown_links(known, *(it.get(k) for k in ANSWER_KEYS))) or MARKER.search(" ".join(str(it.get(k, "")) for k in ("answer_formal_en", "answer_formal_bm", "answer_layman_en", "answer_layman_bm"))) else "published"),
                    "created_at": old.get("created_at") or ts, "updated_at": ts, "model": f"{provider}:{model}",
                }
                if old.get("approved_at") or (old.get("status") == "published" and not only_admin):
                    # An admin approved or edited this answer (Wan, 31 Oct 2026: "I need to publish the
                    # same FAQ I approve"): it is theirs. A new message only adds its id to the sources;
                    # the words, the status and the dates stay exactly as they were approved.
                    # The same holds for any published answer when the message came from a group (26 Dec 2026).
                    row = dict(old, source_refs=row["source_refs"])
                    faq_rows.append(row); by_id[rid] = row
                    continue
                for k in ("answer_formal_en", "answer_layman_en", "answer_formal_bm", "answer_layman_bm"):
                    row[k] = PHONE.sub("", row[k]).strip()
                faq_rows.append(row); by_id[rid] = row
            faq = list(by_id.values())

            att_index = {}
            for r in rows:
                for a in json.loads(r.get("attachments") or "[]"):
                    if a.get("drive_file_id"):
                        att_index[(r["id"], a.get("name"))] = a
            src_of = {str(r["id"]): r.get("source", "") for r in rows}

            def origin(mid):
                # Admin uploads are published by the organiser; group files wait as drafts.
                return "from:admin; " if src_of.get(str(mid)) == "manual" else "from:group; "

            POSTERISH = re.compile(r"\b(poster|flyer|brochure|pamphlet|leaflet)\b", re.I)
            event_msgs = {str(e.get("source_msg_id")) for e in j["events"]}
            for d in j["documents"]:
                a = att_index.get((d.get("source_msg_id"), d.get("attachment_name")))
                if not a:
                    continue
                # A poster is an event's picture, not a document (Wan, 23 Oct 2026).
                if d.get("kind") == "poster" or POSTERISH.search(str(d.get("title") or "")) or (str(d.get("source_msg_id")) in event_msgs and d.get("kind") in ("other", None, "")):
                    continue
                if a["drive_file_id"] in seen_files or (a.get("sha256") and a["sha256"] in seen_hashes):
                    continue  # this file is already a Documents row
                seen_files.add(a["drive_file_id"]); seen_hashes.add(a.get("sha256") or a["drive_file_id"])
                doc_rows.append({"id": ids["DOC"](), "title": d.get("title") or a["name"], "kind": d.get("kind", "other"), "category": d.get("category", "halal"),
                                 "drive_file_id": a["drive_file_id"], "drive_url": a.get("drive_url", ""), "content_hash": a.get("sha256", ""), "version": "",
                                 "supersedes_id": "", "source_msg_id": d.get("source_msg_id"), "received_at": next((r["ts"] for r in rows if r["id"] == d.get("source_msg_id")), ts),
                                 "updated_at": ts, "status": "inbox", "notes": origin(d.get("source_msg_id")) + "awaiting organiser"})
            # The Admin upload type is authoritative: every explicitly selected
            # certificate file enters the certificate organiser, even if the
            # batch model misses it or OCR returns no text. It is not left as
            # a skipped Raw row. Existing files are deduplicated below.
            doc_rows += certificate_docs(msgs, rows, ts, att_index, src_of)
            msg_ts = {str(r["id"]): str(r.get("ts") or "") for r in rows}
            # An Admin upload marked "Event" always becomes an event, like a
            # certificate upload: when the batch reply did not list it, the
            # poster is read again on its own (Wan, 15 Oct 2026).
            listed = {str(e.get("source_msg_id")) for e in j["events"]}
            for m in msgs:
                if (m.get("text") or "").startswith(ADMIN_EVENT) and str(m["id"]) not in listed:
                    ev = read_event(m)
                    if ev:
                        j["events"].append(dict(ev, source_msg_id=m["id"]))
            for e in j["events"]:
                if event_past(e, msg_ts.get(str(e.get("source_msg_id")), "")):
                    continue  # over already, or announced in an old message: never a draft (Wan, 15 Oct 2026)
                if e.get("title") and any(same_event(e, k) for k in seen_events):
                    continue  # same event (same day in Malaysia, same title words or link) already on file
                seen_events.append(e)
                if e.get("title"):
                    poster, poster_file = poster_for(e.get("source_msg_id"), rows, dry)
                    # The QR code on the poster is the registration link; it wins
                    # over a link the model guessed from the text.
                    qr = qr_link_for(e.get("source_msg_id"), rows)
                    if qr and safe_url(e.get("link")) not in ("", qr):
                        print(f"event {str(e.get('title'))[:60]!r}: QR link replaces the text link {safe_url(e.get('link'))}")
                    wait = must_wait(e.get("source_msg_id"), qr or safe_url(e.get("link")), e.get("title"), e.get("title_bm"), e.get("venue"), e.get("description"),
                                     *qr_links_of(e.get("source_msg_id"), rows))
                    held += bool(wait)
                    ev_rows.append({"id": ids["EV"](), "title": e["title"], "title_bm": e.get("title_bm", ""), "date_start": e.get("date_start", ""), "date_end": e.get("date_end", ""), "venue": e.get("venue", ""),
                                    "poster_url": poster, "link": qr or safe_url(e.get("link")), "description": e.get("description", ""),
                                    # Group posters publish at once too (Wan, 20 Oct 2026: "all poster ...
                                    # from telegram and whatsapp is always automatic appear in the website").
                                    # A link on an unknown site waits for one click in Admin (links.py).
                                    "status": "draft" if wait else "published",
                                    "source": e.get("source_msg_id", ""), "poster_file": poster_file,
                                    "kind": e.get("kind") if e.get("kind") in ("competency", "awareness", "executive", "auditor") else "other"})
            # Vacancies: every ad is read again on its own (words, then the
            # picture), so the batch reply's short version never decides what
            # a reader sees. An Admin upload marked Vacancy always is one; a
            # group message is one when the batch listed it or its words say so.
            if vacs is not None:
                by_msg = {}
                for v in j["vacancies"]:
                    by_msg.setdefault(str(v.get("source_msg_id")), []).append(v)
                for m in msgs:
                    words = " ".join([m.get("text") or ""] + [a.get("content") or "" for a in m.get("attachments", [])])
                    admin = (m.get("text") or "").startswith(ADMIN_VACANCY)
                    if not (admin or str(m["id"]) in by_msg or VAC_TEXT.search(words)):
                        continue
                    jobs = read_vacancy(m, rows) or by_msg.get(str(m["id"]), [])
                    for v in jobs:
                        vk = (norm_title(v.get("title")), norm_title(v.get("employer")))
                        if not v.get("title") or vk in seen_vacancies:
                            continue  # same job at the same employer already on file
                        cd = str(v.get("closing_date") or "")[:10]
                        if _day(cd) and _day(cd) < dt.date.today():
                            continue  # closed already: never listed
                        seen_vacancies.add(vk)
                        poster, poster_file = poster_for(m["id"], rows, dry)
                        row = {k: ("\n".join(str(x) for x in v[k]) if isinstance(v.get(k), list) else str(v.get(k) or ""))[:4000 if k in ("description", "requirements") else 300] for k in VAC_KEYS}
                        row.update({"id": ids["VAC"](), "closing_date": cd if _day(cd) else "", "apply_link": safe_url(v.get("apply_link")),
                                    "category": v.get("category") if v.get("category") in ("halal", "food", "cosmetic") else "halal",
                                    "poster_url": poster, "poster_file": poster_file,
                                    # Vacancies from the groups publish at once too (Wan, 20 Oct 2026:
                                    # "make sure telegram can read and appear"); Admin can hide one. A link on an
                                    # unknown site waits for one click in Admin (links.py).
                                    "status": "published", "source": str(m["id"]), "updated_at": ts})
                        if must_wait(m["id"], *(row[k] for k in VAC_KEYS if k != "apply_email"), *qr_links_of(m["id"], rows)):
                            row["status"] = "draft"; held += 1
                        vac_rows.append(row)
                        j["vacancies"].append({"source_msg_id": m["id"]})
            for g in j["guidelines"]:
                gk = norm_title(g.get("title"))
                if g.get("title") and gk in seen_guidelines:
                    continue  # this guideline is already listed
                seen_guidelines.add(gk)
                if g.get("title"):
                    gl_rows.append({"id": ids["GL"](), "category": g.get("category", "halal"), "title": g["title"], "title_bm": g.get("title_bm", ""), "summary_en": g.get("summary_en", ""),
                                    "summary_bm": g.get("summary_bm", ""), "link": safe_url(g.get("link")), "issuer": g.get("issuer", ""), "effective_date": "", "updated_at": ts, "status": "draft", "source": g.get("source_msg_id", "")})

            if held:
                print(f"{held} event(s) or vacancies so far wait in Drafts: a link on a site nobody has vouched for (links.py)")
            print(f"batch {batches}: {len(rows)} msgs → faq {len(faq_rows)} docs {len(doc_rows)} events {len(ev_rows)} guidelines {len(gl_rows)} vacancies {len(vac_rows)} via {provider}/{model}")
            if dry:
                print(json.dumps({"faq": faq_rows, "documents": doc_rows, "events": ev_rows, "guidelines": gl_rows, "vacancies": vac_rows}, ensure_ascii=False, indent=1)[:4000])
                return "stop"
            if faq_rows: he_api.upsert("FAQ", faq_rows)
            if doc_rows: he_api.upsert("Documents", doc_rows)
            if ev_rows: he_api.upsert("Events", ev_rows)
            if vac_rows: he_api.upsert("Vacancies", vac_rows)
            # Guidelines mirror the references library only (index_references.py);
            # a guideline mentioned in a group message is not added on its own.
            relevant = {str(x) for it in j["items"] if it.get("relevant") for x in msg_ids(it)}
            # A message that became a document, event or guideline was used too.
            relevant |= {str(x.get("source_msg_id")) for key in ("documents", "events", "guidelines", "vacancies") for x in j[key] if x.get("source_msg_id")}
            relevant |= {str(d["source_msg_id"]) for d in doc_rows if d.get("source_msg_id")}
            done = [r["id"] for r in rows if r["id"] in relevant]
            skipped = [r["id"] for r in rows if r["id"] not in relevant]
            if done: he_api.raw_update(done, status="processed", processed_at=ts, model=f"{provider}:{model}")
            if skipped: he_api.raw_update(skipped, status="skipped", processed_at=ts, model=f"{provider}:{model}")
            total += len(rows)
        try:
            if handle() == "stop":
                break
        except Exception as e:  # one bad batch never stops the queue
            print(f"batch {batches} could not be filed ({type(e).__name__}: {e}); its rows are marked error and the run goes on", file=sys.stderr)
            # handle() may have already committed some of faq/doc/event/
            # guideline/vacancy rows via he_api.upsert before the part that
            # threw; re-sync the dedupe state from the API (not just this
            # run's in-memory sets) so a retry of the same raw messages -
            # whether later in this run or in a fresh process after a crash -
            # never re-creates rows that were already written.
            try:
                faq2 = he_api.read("FAQ")
                docs2 = he_api.read("Documents")
                events2 = he_api.read("Events")
                gls2 = he_api.read("Guidelines")
                faq[:] = faq2
                seen_files.update(str(d.get("drive_file_id")) for d in docs2 if d.get("drive_file_id"))
                seen_hashes.update(str(d.get("content_hash")) for d in docs2 if d.get("content_hash"))
                seen_events.extend(e2 for e2 in events2 if not any(e2.get("id") == k.get("id") for k in seen_events))
                seen_guidelines.update(norm_title(g.get("title")) for g in gls2)
                if vacs is not None:
                    seen_vacancies.update((norm_title(v.get("title")), norm_title(v.get("employer"))) for v in he_api.read("Vacancies"))
            except Exception as re_err:  # best effort resync; this run's in-memory sets still apply
                print(f"dedupe resync after batch failure did not complete: {re_err}", file=sys.stderr)
            if not dry:
                # Tried again on the next runs, up to 3 times, before it is left as an
                # error (Wan, 20 Oct 2026: "the 3 robots must fix all immediately").
                for r in rows:
                    tries = int((re.search(r"try (\d)", str(r.get("notes") or "")) or [0, 0])[1]) + 1
                    he_api.raw_update([r["id"]], status="new" if tries < 3 else "error", processed_at=now(), notes=f"try {tries}: {type(e).__name__}: {e}"[:200])
            total += len(rows)
        note(f"batch {batches}: {total} messages read this run")

    if not dry:
        he_api.run_log(job, provider, model, total, not err, err)
        try:  # the workflow starts the next run at once when this one ran out of time
            import os, pathlib
            d = pathlib.Path(os.environ.get("STATE_DIR", "."))
            d.mkdir(parents=True, exist_ok=True)
            (d / "more_waiting").write_text("1" if (stopped and total and not err) else "0")
        except OSError:
            pass
    note(f"finished: {total} messages in {batches} batches" + (f"; {stopped}" if stopped else "") + (f"; FAILED: {err}" if err else ""), state="failed" if err else "done")
    return 0 if not err else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    # Admin uploads first: a certificate dropped in Admin is read in the next
    # run, not after the whole chat-export backlog.
    ap.add_argument("--source", default="manual,whatsapp,telegram")
    ap.add_argument("--minutes", type=int, default=20)
    ap.add_argument("--attachments", choices=["only", "none", "all"], default="all",
                    help="only = group messages with a file (files lane), none = text only (backlog lane)")
    ap.add_argument("--max-batches", type=int, default=200)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    sys.exit(run([s.strip() for s in a.source.split(",") if s.strip()], a.max_batches, a.dry_run, a.minutes, {"only": True, "none": False}.get(a.attachments)))
