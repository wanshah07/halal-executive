"""Which links a group message may put on the public site by itself.

Group items publish at once (Wan, 20 and 23 Oct 2026) and that stays. An item whose link is on a site
nobody has vouched for waits in Admin -> Drafts for one click; everything else publishes as before (26 Dec 2026).

Vouched for: government and university addresses, the websites in the Directory and FHCB tabs (an admin keeps those), and
the hosts in the repository variable LINK_ALLOW (comma separated). A form, short-link or social site is never vouched for
through the Directory: anyone can open a page there, so facebook.com/<a provider> says nothing about the next one.
"""
import os
import re
from urllib.parse import urlsplit

import he_api

BASE = {"gov.my", "edu.my", "hdcglobal.com", "sirim.my", "iso.org", "codexalimentarius.org", "who.int"}
SHARED = {"facebook.com", "fb.com", "fb.me", "instagram.com", "tiktok.com", "youtube.com", "youtu.be", "linkedin.com", "twitter.com", "x.com",
          "threads.net", "t.me", "telegram.me", "wa.me", "whatsapp.com", "linktr.ee", "google.com", "goo.gl", "forms.gle", "g.page", "bit.ly", "tinyurl.com",
          "cutt.ly", "rebrand.ly", "s.id", "wixsite.com", "blogspot.com", "wordpress.com", "weebly.com", "canva.site", "canva.com", "notion.site", "github.io",
          "netlify.app", "vercel.app", "web.app", "carrd.co", "jotform.com", "typeform.com", "eventbrite.com", "office.com", "sharepoint.com", "business.site"}
URL = re.compile(r"(?:https?://|www\.)[^\s<>\"'\])]+|\b(?:[a-z0-9-]+\.)+[a-z]{2,}/[^\s<>\"'\])]+", re.I)


def host_of(url):
    """The host a browser would open, or "" when the address is written to look like another one."""
    u = str(url or "").strip().rstrip(".,;:!?")
    if not re.match(r"^https?://", u, re.I):
        u = "http://" + u
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    if "\\" in u or "@" in p.netloc or not re.fullmatch(r"[a-z0-9.-]+\.[a-z0-9-]{2,}", host):
        return ""
    return host.removeprefix("www.")


def under(host, parents):
    parts = host.split(".")
    return any(".".join(parts[i:]) in parents for i in range(len(parts) - 1))


def known_hosts():
    known = set(BASE)
    for h in os.environ.get("LINK_ALLOW", "").split(","):
        h = host_of(h)
        if h:
            known.add(h)
    for tab in ("Directory", "FHCB"):
        try:
            rows = he_api.read(tab)
        except he_api.ApiError:
            continue
        for r in rows:
            if r.get("status") in ("hidden", "draft"):
                continue
            for k in ("website", "website2"):
                for w in str(r.get(k) or "").split(";"):
                    h = host_of(w) if w.strip() else ""
                    if h and not under(h, SHARED):
                        known.add(h)
    return known


def unknown_links(known, *texts):
    """Every link in the texts whose site is not vouched for, in order, once each."""
    out = []
    for t in texts:
        for u in URL.findall(str(t or "")):
            h = host_of(u)
            if (not h or not under(h, known)) and u not in out:
                out.append(u)
    return out
