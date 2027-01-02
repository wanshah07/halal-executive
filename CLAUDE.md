# Standing rules for halal-executive (site name: Malaysian Halal Practitioners Hub)

1. **The Sheet is the database.** Every write goes through
   `apps-script/Code.gs`. Do not add a second writer (no gspread, no direct
   Drive API) and do not change `TABS` column order; append columns only.
2. **Two providers, auto-selected by speed.** MIRELD and AFIQ cover each
   other on any failure (`pipeline/llm_router.py`, `complete()` in Code.gs).
   Each call's time is recorded per provider; once both have 3 timed calls
   the faster one leads 4 calls in 5 and the other keeps 1 in 5 so the lead
   can change by itself (Wan, 14 Oct 2026). Automatic stays the default and
   nothing in code hard-codes one. **Admin → AI model** (Wan, 18 Oct 2026) may
   pin one provider, set the main and the quick model for each, and switch the
   handover to the other off ("use only this one"). The choice is Settings keys
   `llm_mode`, `llm_strict`, `llm_model_<NAME>`, `llm_fast_<NAME>`, written only
   by `llmConfigSave` (the generic `settings` route and every public output
   strip `llm_*`), read by `complete()` in Code.gs and by `llm_router.py`
   through the `llm_config` action. It beats the `*_MODEL` variables, which
   stay as the fallback; a withdrawn model falls back to auto rather than
   breaking the site. Never add another provider without Wan (Wan added Wanshah 3,
   KIOS, as the image expert on 19 Oct 2026: rule 37; it is not part of this
   rotation and answers text only as the last resort, rule 66), never mark a Raw row processed when every allowed provider failed.
3. **Nothing private is published.** `Raw` never reaches the page. Names,
   phone numbers, member company names and case details stay out of FAQ,
   Documents titles, Events and News. A fact the messages left unstated is
   written `[SAHKAN: <the exact missing fact>]`, a working note only:
   `pipeline/resolve_sahkan.py` fills it from the references library with
   the page cited (quote checked word for word, no new numbers) or takes it
   out and keeps it in `FAQ.verify_notes` for the admin. The page and
   `publicData()` never show a marker.
   **An open marker reaches the reader as a request, never as the marker**
   (Wan, 19 Oct 2026): in a long text field (answer, summary, description,
   details, scope, note) `noMarks` in Code.gs and `markText` in api.js take the
   marker out and add one sentence at the end, "Find the specific guideline and
   page that state this, then check it with the Assistant" (BM: "Cari garis
   panduan dan muka surat khusus ..."), with the marker's own words when they
   name the fact; in any other field the marker is just removed. The Assistant
   and References Q&A say what is missing and ask for the guideline and page;
   when the question names one ("MPPHM 2020 page 14", `pagePassages`) they check
   the statement against that page only, quoting at most 25 words, or say the
   guideline is not in the library.
4. **Language.** Bahasa Malaysia, never Bahasa Indonesia: boleh not bisa,
   ubat not obat, syarikat not perusahaan, kualiti not kualitas,
   pembungkusan not kemasan. Regulatory terms stay original.
5. **News lives 72 hours.** `expires_at` is set once at fetch and never
   extended.
6. **Group files wait for an admin; expired ones never show.** A poster,
   certificate or document from the WhatsApp group is copied into Drive and
   lands in Admin → Drafts (`from:group`); Admin uploads publish at once.
   An Admin upload marked Event is always read into an event with its poster
   (`read_event`), like a certificate upload, and a poster chosen in the
   Events form is read by the AI to fill the form (`eventFromPoster`). An
   expired certificate or document goes to `90 Archive` with status `expired`
   and is never a draft; nor is a finished event (Wan, 15 Oct 2026).
   **Nothing is deleted automatically except finished events, expired
   certificates (rule 18) and closed vacancies (rule 38).** Superseded
   document versions move to `90 Archive`; duplicates are marked, not removed.
   Deleting for good (row + its Drive file) happens only through Admin's
   Delete button, which asks first (`adminDelete` in Code.gs). Finished
   events (a day after they end) and their uploaded posters are removed by
   `purgePastEvents` on the 30-minute timer (Wan, 14 Oct 2026; since 25 Oct 2026 an
   event goes the moment its last day is over (rule 65), Malaysia time: `eventPast` in
   Code.gs, `eventPast` in util.js for a page saved earlier), and so are AI
   draft events taken from a message more than 120 days old (Wan, 15 Oct 2026).
   "Removed" means deleted for good (Wan, 20 Oct 2026: "permanently deleted"):
   an uploaded poster goes through `removeDriveFile` (`Drive.Files.remove`,
   past the Drive bin), never `setTrashed`.
7. **One repository publishes this site**, this one, to
   `halalexecutive.kkmhalalconsultant.com`. Never connect it to a host that
   serves the repo root (the 05 Sep 2026 Cloudflare Pages exposure in
   malaysian-regulatory-affairs is why).
8. **Logo.** The JAKIM Halal Malaysia mark is a certification mark under the
   Trade Descriptions (Certification and Marking of Halal) Order 2011. Wan
   supplied the artwork and chose to use it (14 Oct 2026); the files are in
   `public/brand/`. Clearance with JAKIM is Wan's to settle.
9. `kkm-targets`, Hermes, ws.regulab Studio and the KKM Complaints system are
   other repos. Do not recreate any of them here.
10. **Admin is locked to registered emails.** Sign-in is a 6-digit code
    mailed by Apps Script to an address in `ADMIN_EMAILS`. Never add a
    shared password or put a token in the page.
11. **Current references** (checked 14 Oct 2026): MPPHM (Domestik) 2020,
    MHMS 2020, MS 1500:2019, MS 2634:2019. MS 2200-1:2008 is withdrawn;
    never cite it as current.
12. **References stay private.** Uploaded standards (MS documents are
    copyrighted by Standards Malaysia) live in Drive and the `RefChunks` tab.
    The public page may receive answers and short quotes (25 words), never
    whole passages or files.
13. **Every link from the Sheet goes through `safeUrl`** (src/lib/safe.js) and
    links from the model through `safe_url` in the pipeline. Sheet text can
    come from a WhatsApp message.
14. **Pipeline cadence is 30 minutes for now** (Wan, 14 Oct 2026), going back
    to 2 hours once the collectors are stable. The clock is Apps Script, not
    GitHub cron (it fired twice in ten hours on this repo): `installTriggers()`
    in Code.gs dispatches `pipeline.yml` with GITHUB_TOKEN (30 min messages;
    3 h reference review, `index_references.py --audit`, re-reads a reference
    until it is whole, at most 5 times; 6 h news). Change the times
    there and run `installTriggers()` again; do not add a cron back to
    pipeline.yml, or runs double.
15. **Runs go phase by phase** (Wan, 14 Oct 2026, "like the KKM complaints
    routine"). Each phase in `pipeline.yml` has its own time box, a failed or
    timed-out phase never stops the next, and `process_raw.py` stops itself
    after `--minutes 20`, so a backlog is worked through over several runs
    and never times out. Every phase and every batch writes a line to
    Admin → Progress (`phase.py`, `he_api.progress`, `saveProgress` in
    Code.gs). One bad model reply marks only its own batch `error`; it never
    stops the queue. `tickWatch` (every 10 min) emails the admins once when
    the WhatsApp heartbeat is older than 15 minutes or not CONNECTED, or the
    last 3 runs failed, and once when it is fixed.
16. **FHCB and Directory are Sheet tabs edited in Admin** (Wan, 15 Oct 2026).
    `src/data/fhcb.json` (96 bodies, JAKIM list effective 21 Aug 2026) and
    `src/data/directory.json` (42 JAKIM training providers, Jun 2026, plus
    sample service rows) are seeds: Admin → "Load" copies the rows the Sheet
    does not have yet, and the page shows the seed only while the tab is empty.
    After that every update is one row added, edited or deleted in Admin, and
    each row keeps `source_ref` (document and page). Logos the seed ships are
    in `public/fhcb/` and `public/directory/`; a logo uploaded in Admin goes to
    Drive `50 Logos`, the FHCB list PDF and circulars to `40 FHCB` (Documents,
    category `fhcb`, embedded on the page with Drive's viewer).
17. **Maps are MapLibre GL on Carto Positron** (`src/components/MapView.jsx`);
    the CSP in `index.html` allows `basemaps.cartocdn.com`. Country centroids
    live in `COUNTRY_COORDS` (config.js); add a country there when a new one
    appears in the FHCB list, or its marker is silently skipped.
18. **Expired certificates are deleted for good a day after `valid_to`**
    (`purgeExpiredCerts`, every 30 min with the events purge, under the script
    lock), with their document row and Drive file. An expired document that is
    not a certificate (a circular, a form) is archived, never deleted. Dates are
    read day-first (DD/MM/YYYY) before anything else (`eventOver`). Nothing
    else deletes by itself.
19. **Disclaimer.** The footer, the FAQ page and the popup notice say the hub
    is AI-drafted, reviewed, not a ruling, can be wrong, and is used at the
    reader's own responsibility. Keep that wording on every public page.
20. **Sheet cells: `cellSafe` on every write.** A value starting with + = - @
    is stored with a leading apostrophe, and so is a number with a leading
    zero, or Sheets turns "+61 8 ..." into #ERROR! and drops the 0 of a phone
    number (15 Oct 2026). Admin's FHCB/Directory "Load" also repairs cells an
    earlier load damaged; it never overwrites a value Wan edited.
21. **Popup notice is the card-8 AlertCard** (`src/components/ui/alert-card.tsx`),
    colour from `notice_color`, posters from `notice_posters` sliding under
    the message, each shown whole. It shows only while `notice_enabled` is
    ticked, only on the Overview page, every time it is opened or refreshed
    (nothing remembered), and closes itself after 7 seconds (paused while
    held) as well as on a click (Wan, 15 Oct 2026).
22. **Navigation.** Tablet and desktop header: `ui/nav-header.tsx`, text only,
    no icons; phones: the icon bar. Admin is only the black button at the top
    right, never in the header tabs or the sidebar (`MENU` in Sidebar.jsx).
    Directory has three sections (#directory/training, /sertu, /lab); the
    categories inside Training & Consultancy live in Settings `dir_categories`
    and are edited in Admin → Directory. Deleted FHCB/Directory rows are kept
    in Settings `seed_deleted` so "Load" never brings them back.
23. **Header and page share one column**: both are `max-w-7xl mx-auto` inside
    `xl:pl-[232px]`; the sidebar shows from 1280 px (below that it is the menu
    drawer), so the ten header tabs always fit and the edges line up.
25. **Popup freshness.** A browser with a saved copy always asks the Sheet on
    load (the saved copy shows meanwhile). **A first visit shows the deploy's
    snapshot (`data.json`) and asks the Sheet only when that snapshot is missing
    or older than 45 minutes** (`snapshotFresh` in api.js, 29 Oct 2026: both are
    the same ~2 MB feed, 745 FAQ answers in four variants, and fetching both made
    every first visit download it twice; the snapshot is saved like a live copy,
    so the second visit goes live; since 6 Nov 2026 the snapshot is split, rule 55).
    The popup reads `?action=settings` (a few KB)
    first, waiting up to 8 s for fresh settings before falling back to the
    saved copy. Its text colour is picked by contrast ratio (dark on amber or
    gold, white on green, red or navy); posters are capped so the whole card
    fits a phone screen.
24. **Popup posters** slide every 3 s and each adds 3 s to the 7 s the popup
    stays open. Admin → Event posters is a different thing: posters for the
    Events page and the Overview's upcoming-events row.
26. **A halal certificate is never listed as a document** (Wan, 18 Oct 2026).
    Each certificate keeps a Documents row (`kind: certificate`) only to hold
    its Drive file. Readers meet it on Halal Certificates. Every document
    list leaves it out through `filedDocs()` (src/lib/certs.js): the Documents
    page, the counts, Overview, search, export, Admin → Drafts and Manage;
    `reviewList` skips it server-side. Document kinds are shown by name
    (`dk_*` in i18n), never as the raw kind.
27. **The QR code on an event poster is its registration link** (Wan, 18 Oct 2026).
    A model reading a poster only gets its words, so QR codes are decoded from
    the file itself, and only http(s) addresses count (`qr_links.py`; `qr.js`
    in the page). Pipeline: every event made from an Admin upload or a group
    poster goes through `qr_link_for` in `process_raw.py` (pictures, PDF pages,
    pictures inside .pptx/.docx); the QR link beats a link the model guessed.
    Events form: a picture is read in the browser (jsQR); a PDF or Office
    poster is read from the first-page preview `eventFromPoster` returns as
    `qr_image`. A link typed in the form is never replaced. Job `event_qr`
    (Admin → Run now) fills the empty `link` of upcoming events that already
    have a poster; it never replaces a link and never touches finished or
    hidden events.
28. **The hero globe is a real Earth** (`ui/globe.tsx`, `public/brand/earth.jpg`,
    NASA Blue Marble): one WebGL shader, no 3D library, turns by itself, pins
    on the FHCB countries, no glow, no shadow and no text on the card (Wan,
    18 Oct 2026), CSS fallback without WebGL. cobe was tried first
    and dropped: it is a monochrome dot map and its shader rendered black on
    software GL. The picture is NASA imagery (generally free to use with
    credit); Wan to confirm the credit line he wants.
29. **Uploaded and published are NOT shown on public pages any more** (Wan,
    19 Oct 2026: "remove published & uploaded"); Updated stays, News keeps
    Fetched, Admin lists keep the stamps. The stamping below still runs.
    Original rule (18 Oct 2026): every item shows when it was uploaded and when it was published,
    Malaysia time. Code.gs stamps `created_at` once, when a
    row first appears, and `published_at` once, the first time its status is
    published, current or indexed (`stampLine` in `upsert`, and `updateByIds`
    for a status change); a whole-row upsert keeps both, and hiding then
    re-publishing keeps the first moment. Columns were appended to Guidelines,
    Certificates, Events, FHCB and Directory (created_at, published_at) and to
    FAQ and Documents (published_at). Rows from before the stamps fall back, in
    the page only (`uploadedAt`/`publishedAt` in util.js): the received, added
    or fetched time, the time inside a hand-made id (EV-M261016011450), then the
    last update. News shows Fetched and the source's own date; References show
    added and indexed. Nothing was back-filled in the Sheet.
30. **The hero title stays on one line at every width** (checked 360 to 1536 px,
    English and Malay; the Malay line is longer, so it is set smaller on phones).
    It is "Welcome to Halal Executive Hub" / "Selamat Datang ke
    Halal Executive Hub"** unless Admin types a title (`hero_title`, and
    `hero_title_bm` for Bahasa Malaysia); the old plain "Halal Executive" counts
    as not typed.
31. **Every card has a thumbnail** (Wan, 18 Oct 2026). `FileThumb` shows the Drive
    preview of a certificate (id CERT-) or a document (id DOC-) through the
    `thumb` route (`thumbFor` in Code.gs, read with the owner's Drive rights,
    no file made public) and, with no preview, a designed tile with the name
    and what it is, never a blank. A certificate tries its own file, then the
    file of its document row. A file Drive reports as not found comes back
    `missing` and is not asked for again for 10 minutes. Events always show a
    poster tile (the title on the brand gradient when there is no poster).
    Admin → Halal certificates (`CertAdmin`, `certFilesCheck`) lists every
    certificate, hidden ones too, with its file state (in Drive; in Drive trash:
    restore it; not found or not linked: upload it again), and can Hide, show or
    Delete one. An older Code.gs answers `unknown action cert_files`: the box then
    lists the public certificates and says to deploy the newest Code.gs. A file
    that belongs to a certificate cannot be deleted from Documents: delete the
    certificate, which removes its file with it. On 18 Oct 2026 14 of 17
    certificates had lost their Drive file (`Drive.Files.remove` deletes for
    good, it does not trash).
32. **Telegram is a live collector** (Wan, 18 Oct 2026): `collectors/telegram`
    (bot, long polling), started on the WhatsApp VM by
    `collectors/cloud/add-telegram.sh` as pm2 `he-telegram`. It needs a bot
    token and the group id in `collectors/.env` (Wan creates the bot; never put
    the token in the repo). It checks in every 5 minutes as source `telegram`,
    `tickWatch` watches it once it has checked in once, and a message the Sheet
    refuses is kept in `state.json` and sent again. Rows are source `telegram`;
    the pipeline already reads them with WhatsApp.
    **No group admin needed** (Wan, 18 Oct 2026): the bot also takes private
    messages and forwards from the ids in `TELEGRAM_ALLOWED_USERS` (Wan's own
    Telegram id; `npm run chats` prints it). A forward keeps its original group
    name and time; any other sender is told their id once and nothing is
    ingested. The third route is Telegram Desktop's export:
    `node collect.js --import <export folder>` sends the text and the photos and
    files (10 MB cap, batches under ~8 MB). Asking an admin to add the bot is
    still the only way to read the group live. Reading the group from a user
    account (MTProto) is not built: members would not see a bot, which is a
    consent question for Wan first.
34. **A halal certificate is never hidden** (Wan, 20 Oct 2026: "do not make halal
    cert hidden make sure all see on the site, unless it expired then delete it
    permanently"). `publicData` shows every certificate whose `valid_to` has not
    passed, whatever its status; `purgeExpiredCerts` puts any hidden or draft row
    back to `current` and deletes expired ones for good; `reviewSet` refuses to hide
    one; Admin has no Hide for certificates. A title-only row made for a document
    that is not a certificate is deleted, not hidden.
    **Halal certificates publish at once, from the group too** (Wan, 19 Oct 2026:
    certificates uploaded the day before did not show in Halal Certificates).
    `live_status` in `drive_organiser.py` returns `current` for any certificate
    (other group files still wait in Drafts); the sweep publishes certificate
    drafts left from before (an expired one stays out), and a certificate whose
    scan cannot be read gets a title-only row (holder from the title, notes
    "title-only") so it shows on its card instead of nowhere.
35. **Phones get a bottom tab bar** (Wan, 19 Oct 2026, like KKM Complaints):
    `BottomNav.jsx`, Overview, FAQ, Certificates, Events and More (the menu
    drawer), under 768 px only; the top icon bar and the hamburger are gone on
    phones (the hamburger stays for tablets). The Assistant button sits above
    the bar. Long unbroken text (file names, references) wraps with
    `[overflow-wrap:anywhere]` on cards; a Playwright sweep at 360/390/430 px
    with long tokens injected into every title must report no horizontal overflow.
36. **The globe never stops, and the filter buttons are organised** (Wan, 19 Oct 2026).
    `Globe` restarts only when the pins or the facing really change (keyed by
    content; a new array each render used to restart it, and the cleanup lost the
    GL context, so after a language switch or refresh, and on phones, it stood
    still), keeps its turn angle across restarts, rebuilds after
    `webglcontextrestored`, restarts a stalled frame loop and turns at a quarter
    speed (not frozen) under reduced motion. Filter rows use `.toolbar` and
    `.seg` (index.css): full-width, equal rows on phones. FHCB countries are one
    sideways-scrolling row (All plus the ten largest and the chosen one) with
    "All countries (n)" opening the full A to Z list. The organiser also files a
    document called a certificate whose title says otherwise (announcement,
    booklet) under its real kind and hides any title-only row made for it.
37. **Wanshah 3 (KIOS, https://kiosapi.com/v1) is the image expert, not a text provider**
    (Wan, 19 Oct 2026). Key: Script Property `KIOS_API_KEY` only (no GitHub secret:
    the pipeline reaches it through Code.gs `vision_read`). It is a separate table
    (`IMAGE_AI` in Code.gs), never in `PROVIDERS`, never in the automatic rotation
    or the handover, and cannot be pinned for answers. It does two jobs: reads a
    picture (`vision_read`: the organiser sends a certificate whose OCR text is
    unusable, a scanned PDF through its 1600 px preview; `read_cert_image`; one
    `ping` per run, so nothing else is asked while there is no key; a title-only
    row is tried once more and marked `vision-tried` when it still fails) and
    makes a test picture (Admin -> Wanshah 3 -> Test; the studio is gone, see below). Models come from
    its `/models` (image ids vs the rest); Admin's choice is Settings
    `llm_vision_KIOS` / `llm_image_KIOS`. Admin actions: `img_config`,
    `img_config_save`, `img_test`. Its robot card (W3, purple)
    shows Reads / Makes and is hidden when Code.gs is too old to report it.
    **Image studio removed** (Wan, 19 Oct 2026): no prompt box, no reference picture, no
    `image_generate` route, nothing saved to Drive `60 Generated`. What stays is the
    Admin card (models, tests) and `kiosGenerate`, used only by the image test.
    **Video studio removed too** (Wan, 20 Oct 2026: "remove video studio in
    admin"): no `video_generate` / `video_status` routes, no `kiosVideo*`, no
    panel. Admin makes nothing any more; Wanshah 3 reads pictures and makes one
    test picture.
    **The AI team card is split** (Wan, 19 Oct 2026): the public Overview shows each
    robot with its name and status only (`AiTeam compact`); Admin shows the full card
    (models, last work, response, average, answer rate, base URL) above the AI model
    pickers. **In Admin the three robots and both settings panels are ONE box**
    (Wan, 20 Oct 2026: "put 3 robot into 1 box, read, write, read image"): `AiTeam`,
    `AiModelAdmin` and `ImageAiAdmin` take `embedded` and sit in one card. Every robot
    card, Overview included, carries its jobs as chips (`Caps`): Wanshah 1 and 2
    Read · Write · Read image (the last from the picture test: ✓, ✗ or ?), Wanshah 3
    Read image · Make image.
    **Every Wanshah is a CSS 3D robot** (`Robot3D.jsx`, `.r3-*` in index.css: boxes
    in `preserve-3d`, no library; see "All three Wanshah are 3D robots" below —
    Wanshah 3 was the only box until 19 Oct 2026). **Response rate
    on every AI's base URL** (Wan, 19 Oct 2026): each status check pings the AI's
    own `/models`, `pingNote` keeps the last 48 results per AI in Script
    Properties (`ping_<NAME>`), the status carries `host`, `ms`, `avg_ms`,
    `best_ms`, `ok_rate`, `pings`, and the robot cards show them; `tickWatch`
    re-checks every 10 minutes so the history does not need visitors. The status
    cache key is versioned (`AI_STATUS_KEY`): bump it when the shape changes, or
    a fresh deploy serves the old shape for 5 minutes (Wanshah 3 was missing
    for that reason right after its first deploy). Admin has "Check read · write
    · text": a picture read, a picture made and a plain-text exchange, each with
    its HTTP code and time.
    **Measured on Wan's key (19 Oct 2026): making pictures works** (`gpt-image-2`,
    27 s, HTTP 200, a 1 MB png) **and the gateway lists no chat or vision model**, so
    reading pictures and text there answers `NO MODEL` (the card says so and lists
    what is offered; `visionRead` `ping` reports not ready, so the organiser does not
    call it). Image reading for certificates therefore stays with OCR until a model
    that reads pictures exists on some gateway. A reference picture (png, jpg, webp,
    up to 4 MB) goes to `/images/edits` as multipart: "change this picture as I
    describe". Do not assume a gateway has chat models: read `/models` first.
    **Live evidence (19 Oct 2026, 15:48 UTC): Wanshah 3 read a picture.** The TIPAROS
    certificate row became `KIOS:gpt-5.6-sol full-read` (holder, number, issuer, validity
    filled), so its gateway does list a reading model now: do not treat the earlier
    "image models only" answer as permanent (`kiosModel` reads `/models` each time).
    **A text AI is only asked to read a picture after it passed the picture test**
    (`canSee`, verdict in Script Property `vision_ok_<NAME>`, 7 days; only "answered
    without seeing it" is remembered as a no, an outage is not). A model that cannot
    see invents an answer, and an invented certificate must never reach the page. The
    status carries `sees` (true / false / null = not tested) per AI and Admin's full
    card shows it as "Reads pictures". Wanshah 2 could not be reached from a session
    (`api.mireld.my/v1/models` answers 401 without a key); its verdict comes from the
    first picture the pipeline reads or the Admin button.
    **Wanshah 1 and 2 read pictures** (tested 19 Oct 2026 through the rootsys.cloud
    connection: all 22 Wanshah 1 models read a fresh picture's words, number and
    shape back correctly; a control without a picture made `glm-5.3` say no image
    was attached, but `deepseek-v4-pro` invented a sign, so prefer `glm-5.3`, never
    trust a reading that was asked of a text model with no picture; the gateway
    limits to 30 requests a minute). `visionRead` therefore picks the reader:
    Wanshah 3 if its gateway lists a model that reads, else Wanshah 1 or 2 (the
    pinned or faster first, the other as handover; `visionOrder`, `textVision`).
    Each AI card in Admin has "Test picture reading": a small picture with
    "SIJIL 7391" in it, and the answer must contain 7391 (`llmTest` `vision`;
    an AI that answers without seeing it fails with `CANNOT READ`). Wanshah 2
    (api.mireld.my) could not be reached from a session: press its test in Admin.
    The generate path follows the OpenAI image shape (retries without
    `response_format`, follows a returned link); the vision and text paths were
    only run against a fake gateway.
    Untested against the real gateway until the key is in: the code follows the
    OpenAI image and vision shapes and was run against a fake one (retries
    without `response_format`, follows a returned link).
    **Poster generation was built and is HELD, because two sessions were given
    opposite instructions inside ten minutes** (19 Oct 2026). Wan asked this
    session to "connect it to all relevant segments such as kanvas", and named
    three: the Image studio, Canva, and the event/notice posters. `PosterGen.jsx`
    did the third — **Make one with Wanshah 3** beside all three poster uploads
    (Events edit form, popup `notice_posters` square, Admin's Event posters) —
    and **added no server action, which was its whole design**: `image_generate`
    already returned a data URI and `poster_upload` already took base64, so a
    generated poster reached Drive by exactly the route an uploaded one does and
    was the same kind of thing afterwards (same folder, url, `poster_file`,
    thumbnail, purge rules). That design is also what killed it: **another session
    removed the `image_generate` route seven minutes later**, on Wan's own
    instruction (the "Image studio removed" note above, `9cd4c40`, Sonnet 5.5
    `session_01NqPM77UEMoDz4gSMZcN2VK`), so all three buttons would have called a
    route that no longer exists.
    It was removed from the merge rather than re-added, and the rule is the one
    worth keeping: **a session does not resurrect what another session deleted on
    Wan's say-so, and does not ship a control wired to nothing either.** Those are
    the only two options once the route is gone, and both are wrong, so the work
    is parked in commit `e79ad1e` and comes back as a cherry-pick plus a
    three-line route the day Wan wants it. Picture-making itself still works on
    the gateway (`gpt-image-2`, 27 s, 1 MB png), so what is missing is the route
    and the buttons, not the capability. The failure this avoids is the one this
    file already catalogues four times over — a tickbox, a config field, a
    Background select and an `attach to LinkedIn` box, each wired to nothing.
    **Canva is NOT connected and cannot be with a key alone.** Pushing to Canva
    needs a registered Canva developer app and an OAuth round trip (Connect API
    `/v1/asset-uploads`), not a bearer token, so it is Wan's setup before it is
    anyone's code. The working path today needs no code at all: generated posters
    and clips land in Drive `60 Generated`, and Canva imports from Google Drive.
    **All three Wanshah are 3D robots now** (Wan, 19 Oct 2026, "I want add all 3D
    robot as wanshah"). `Robot3D.jsx` took a hard-coded purple, so Wanshah 3 was
    the only one that could be a box; it takes a `tone` now and the palette moved
    to `src/lib/robots.js`, where `shadeFor` derives the six box faces from the
    SAME three shell stops the SVG gradient already used. A tone is therefore
    defined once and the two renderers cannot disagree about what colour an AI is.
    The fractions in `shadeFor` were fitted to the shipped purple, which comes back
    within 1-4 points per channel, so Wanshah 3 did not change. `.r3-visor` and
    `.r3-badge` still carry purple in index.css: that is a default only, the
    component sets the tone's own glass inline. `Robot.jsx` (the flat SVG) is kept
    and still reads the same palette, but `AiTeam` no longer uses it.
33. **Google being busy must never reach the reader as an error** (Wan, 18 Oct
    2026: "Sheet feed 404", AI model "HTTP 404", Progress and Drafts stuck on
    Loading). Apps Script answers with Google's HTML "Page Not Found" (HTTP 404,
    or a 5xx page) when too many runs overlap, and the Admin page opens a dozen
    boxes at once. Page (`api.js`): at most 3 calls in flight (`gate`); a reply
    that is not JSON, or is 404/429/5xx, is asked again after 1.5 s and 4 s, for
    reads only (`READ_ACTIONS`, `GET` feed/status/settings/thumb): an action that
    writes is sent once and says "Google is busy (HTTP 404)". When the feed
    stays down the saved copy is shown with no banner and the page asks again
    every 30 s, 6 times. Code.gs: the public feed is built by one run at a time
    (`building` flag in the cache; the others wait up to 15 s for that copy);
    `cert_files` and `llm_models` are cached 5 minutes (`fresh` bypasses it;
    saving the AI choice or any Sheet write drops them). Do not add a box to
    Admin that loads something heavy without going through `post()`.
38. **Halal Vacancies** (Wan, 20 Oct 2026: "add halal vacancy segment, can be
    uploaded manually in admin or read via whatsapp and telegram, AI can read all
    details without fail, add disclaimer that we not belong to the job ads").
    Sheet tab `Vacancies` (columns in `TABS`), page `pages/Vacancies.jsx`,
    `#vacancies`. **The page always opens with the notice that the Hub is not the
    employer, not an agent and not connected to any listed company, and that no
    one should pay to apply.** Keep it.
    Three ways in: Admin → Halal vacancies (`VacanciesAdmin`; choosing the ad runs
    `vacancy_from_poster`, which fills the form; several jobs in one ad are added
    one at a time with Next job), Admin upload kind "Job vacancy", and the group
    messages (WhatsApp, Telegram). **Every ad is read twice if needed, never once**
    (`read_vacancy` in process_raw.py, `vacancyFromPoster` in Code.gs, one prompt,
    `VACANCY_READ` in prompts.py and Code.gs, keep them the same): the words first
    (message text plus the OCR of its attachments), then, when the job title or every
    way to apply is still empty, the picture itself through `visionRead`, which fills
    only the empty fields. A group ad is caught when the batch reply lists it OR its
    words match `VAC_TEXT` (vacancy, jawatan kosong, hiring, send CV ...), so a
    missed batch entry does not lose it. Group ads (WhatsApp, Telegram) publish at
    once like Admin rows (Wan, 20 Oct 2026: "make sure telegram can read and
    appear"); Admin can hide one. **Rule 3 has one exception here, and only here:** the employer and the
    apply link, email or phone ARE kept when the ad itself prints them as the way to
    apply; the number or name of whoever forwarded the ad never is.
    Same job at the same employer is skipped (`seen_vacancies`). An ad already past
    its closing date is never listed. **A vacancy is deleted for good 5 working days
    (Monday to Friday, Malaysia time) after it appeared** (`published_at`, which an
    Admin edit keeps), **or a day after `closing_date` if that comes first** (Wan,
    25 Oct 2026, replacing the 60-day rule; `vacancyExpiry` / `vacancyOver`,
    `purgeClosedVacancies` on the 30-minute timer, through `adminDelete`, so its
    poster goes too; util.js mirrors it so a saved page hides it at once). Public
    holidays and the Friday-Saturday weekend of some states are not subtracted;
    an ad that appears on a weekend starts counting on Monday. An older Code.gs (no `Vacancies` tab)
    makes the pipeline skip vacancies rather than fail.
39. **Sub-menus and boxes** (Wan, 20 Oct 2026). The sidebar's `SUBNAV`
    (Sidebar.jsx) gives FAQ, Certificates, Guidelines, Vacancies, Documents and
    News a sub-menu by category, Events one by training type and Directory its
    three sections. A sub-menu drops open by itself on the page you are on, and
    on click: the page you are on starts open, clicking its title (or any item's
    arrow) folds and unfolds it (Wan, 20 Oct 2026: hover-only could not be closed). Each opens
    `#page/<sub>`, which the page reads as its first filter (`sub` prop). The
    sidebar says "Certificates" (`nav_certs`) so the label fits beside its arrow.
    **Every card has a top box like an event's poster** ("all segments got their
    own box same like event"): pages with no picture of their own (FAQ,
    Guidelines, News, a vacancy without a poster) draw `Cover.jsx`, the
    segment's icon on the category colour with a short label.
40. **The thinking orb on References** (`components/ui/ai-thiking-orb-and-input.tsx`,
    Wan, 20 Oct 2026, a pasted shadcn component). The project already had the
    shadcn layout (`components.json`, `@/` alias, `src/components/ui`), Tailwind 4
    and TypeScript, so it went in as supplied with four marked changes: a `copy`
    prop (labels in the page language), the stage measures its own box instead of
    the window (it sits in a page, not full screen), a larger answer card, and
    `autoFocus={false}` so a phone does not open its keyboard on arrival. **Only its
    keyframes came with it**: the `.mo-*` styles at the end of `index.css` were
    written to the contract its runtime drives (CSS variables on `.mo-actor`,
    `.mo-status`, `.mo-root`; transforms set by the JS). `tw-animate-css` is not
    needed and not installed. The orb's card shows a short answer (38 words); the
    full answer, details and cited pages render in the card below it as before.
    **Second round, 20 Oct 2026** (Wan: "only dark answer ... full answer, not cut
    off, remove dark background but make the orb functioning and rotate motion in
    mobile, fold the references library"). There is ONE answer place: the orb's
    card. It grows to its whole content (`growToAnswer` measures `.mo-answer`
    and the stage grows with it), and `extra` puts the detail, the sources and who
    answered inside it; the old white answer card below is gone. The stage has no
    dark background; the dots are dark green. The orb waits above the pill turning
    slowly while idle (`--home` lifts it to the stage centre) and still turns, at a
    quarter speed, under reduced motion. Suggested questions go through the orb
    (`seed` prop). The library is folded (`<details>`).
41. **Priority Wanshah 1 > Wanshah 3 > Wanshah 2** (Wan, 20 Oct 2026). Robot cards
    are shown in that order, and `visionOrder` asks for a picture reading in that
    order (each text AI still only after it passed the picture test). Text answers
    keep the automatic speed choice (rule 2); pin Wanshah 1 in Admin → AI model to
    make it lead text too.
42. **Pictures from WhatsApp and Telegram are read by the AI** (Wan, 20 Oct 2026:
    "make sure the whatsapp and telegram can read image from the sources, read by
    AI and automation appear in website"). `message_for_model` sends a picture or
    PDF whose OCR gave under 120 characters to `vision_read` (`picture_text`,
    `PIC_READ`: copy every printed word, then say what the picture is), at most
    `PIC_MAX` (30) a run, and adds the words to the attachment's content, so a
    poster, a vacancy ad or a photographed circular reaches the model as text.
    The vacancy prompt now insists the title is the position, never a slogan like
    "We are hiring", takes the employer from the logo or email domain when no name
    is printed, and gives requirements as lines (a list is joined, not printed as
    `['...']`).
43. **Admin adds, edits and deletes by hand** (Wan, 20 Oct 2026). Admin →
    Manage: + Add (FAQ, Guidelines, Certificates, News; `content_add`, published
    at once), Edit (those four and Documents; `review_save` with `EDITABLE`) and
    Delete for good. Events and Vacancies have their own forms; FHCB and Directory
    their own boxes. A document needs a file, so it is added through the upload box.
44. **Group posters and certificates appear by themselves, and the robots retry**
    (Wan, 20 Oct 2026: "always automatic appear in the website without fail, the 3
    robots must fix all immediately, the faster rate robot will automatically
    function"). Events and vacancies from WhatsApp and Telegram publish at once
    (certificates already did). A batch that fails is put back as `new` and tried
    on the next runs, up to 3 times (`try N` in Raw notes), before it stays `error`.
    Picture reading goes to the FASTEST reader by measured response (`visionOrder`
    sorts by `avg_ms`, an AI under 80% answer rate goes last), with W1 > W3 > W2
    only as the tie-break; text answers were already chosen by speed (rule 2).
    Admin → AI model is one line (who answers, each AI's main and quick model,
    Only this one, Save); the tests fold underneath.
45. **FAQ answers publish themselves, never blocked by a marker** (Wan, 23 Oct
    2026: "auto publish without any [SAHKAN] or blocker, you must find the sources
    accurately"; this replaces the 15 Oct "back to Drafts" rule). process_raw
    publishes an answer at once unless it carries a `[SAHKAN]` marker; a phone
    number or WhatsApp link is cut out of the answer instead of holding it back.
    resolve_sahkan (the next phase of the same run) fills each marker from the
    references library with the page cited and the quote checked word for word,
    or takes the point out, and publishes. When the AI's completion fails the
    checks (a quote not in the passage, a new number, a marker left), none of it
    is used: `drop_marked` publishes the answer without the sentences that needed
    the missing fact. Unconfirmed points always stay in `verify_notes` for the
    admin, never in the answer. Drafts with no marker are published on every run; the `sahkan` job runs
    with `--limit 400 --minutes 25` so a backlog of marked drafts clears in one or
    two runs.
    Raw rows a failed batch left as `error` are queued again at the start of each
    run until they have had 3 tries.
    **A marker is only `[SAHKAN ...]` (or a bare upper-case `SAHKAN:`), never the
    letters** (25 Oct 2026). `sahkan`, `disahkan`, `mengesahkan` are ordinary Malay:
    `resolve_sahkan.py` matched them anywhere (`"SAHKAN" in text.upper()`, and a
    `TRACE` regex added in 1164f25), so every Malay answer using the verb failed
    its own check, no marker was ever filled (0 of 157), and the fallback then cut
    real sentences out of published answers (FAQ-0498 lost its last sentence).
    `has_marker()` / `drop_marked()` are the only tests now; never grep the bare word.
    **The fill is per marker** (`fill_gaps`): the model returns, for each gap, the few
    words that replace it plus the passage number and an exact quote; the code checks
    that gap alone (quote word for word in the passage, the quote shares the point's
    words (`related`), every number in the quote or the sentence, no Indonesian wording),
    adds the citation itself ("MPPHM (Domestik) 2020, ms. 23") and substitutes. A gap that
    fails loses only its own sentence and goes to `verify_notes`. An entry with no marker
    but open notes still uses the whole-answer rewrite when a new reference arrives.
    `reviewList()` in Code.gs no longer moves a published answer with open notes back to
    drafts (that 15 Oct behaviour fought this rule: every Admin visit pulled answers off the
    site until the next run republished them); the open notes are listed under `to_confirm`.
46. **More than one Telegram bot** (Wan, 23 Oct 2026). `add-telegram.sh <name>`
    (letters only, e.g. `dua`) sets up another bot beside the first: its token,
    group and allowed users in `collectors/.env.<name>`, pm2 `he-telegram-<name>`,
    `HE_BOT=<name>`, its own `state-<name>.json`, heartbeat `telegram<name>` (the
    Overview lists it). Its rows are source `telegram`, and a message both bots
    see in one group is stored once (same `chat:message` id).
47. **FHCB country PDFs from MyIHAB** (Wan, 23 Oct 2026: "scrape and make individual
    FHCB individual file and new banner for new FHCB countries"). JAKIM's
    `myehalal.halal.gov.my/myihab/v1/` lists 51 countries (101 bodies) in its
    "Recognized Foreign Halal Certification Bodies" modal; each row's PDF is
    `system/_cms/view_gambar.php?files=<id>.pdf` (the `search_cb_country.php`
    endpoint it names answers 404; the table is in the page itself). The 51 PDFs
    are in `public/fhcb/list/<Country>.pdf`, indexed by `src/data/fhcb_countries.json`
    (`new` = JAKIM's NEW badge: Belarus, Pakistan, Palestine, Philippines, Turkiye).
    The five "Newly Approved" bodies (one per NEW country, read from those PDFs) are
    FHCB-097..101 in the seed (`fhcb.json`, 101 rows now, `note` "Newly Approved");
    Admin → FHCB → Load adds them to the Sheet. The FHCB page shows a "Newly approved
    on MyIHAB" banner (`NewFhcb`, from the live rows or the seed until Load) and every
    country's PDF; the card and table mark a NEW row. Re-scrape when JAKIM changes
    the modal's counts. **The page tallies with MyIHAB without anyone pressing
    Load** (25 Oct 2026): `fhcbRows` (src/lib/fhcb.js) adds every seed row the
    Sheet lacks, skipping ids in Settings `seed_deleted`; the FHCB page, the count
    in the sidebar, the map, the globe and the export all use it, so they read 101
    bodies / 51 countries, which is also what the 51 PDFs add up to (checked page
    by page). **Admin tallies too** (25 Oct 2026): the Admin FHCB box shows the bundled
    rows the Sheet lacks and adds them to the Sheet the moment Admin opens it (`seed_rows`,
    once per visit), and `pipeline/seed_fhcb.py` does the same every 30-minute run
    (ids from the seed, rows only ADDED, never overwritten, never one in `seed_deleted`),
    so the Sheet, Admin and the page always read the same 101.
48. **An event poster is never a document** (Wan, 23 Oct 2026). `isEventDoc` in
    certs.js (kind poster/event/flyer, or a title with poster, flyer, brochure,
    pamphlet, leaflet) keeps them out of every document list through `filedDocs`;
    process_raw skips such a document row and the prompt says a poster goes in
    `events` only.
49. **The site is called Malaysian Halal Practitioners Hub** (Wan, 25 Oct 2026,
    replacing "Halal Executive Hub"): `SITE_NAME`, the page title, the header
    (two lines on phones), the hero welcome line, the footer, exports, e-mails and
    the Assistant prompt in Code.gs. Not renamed on purpose: the domain
    `halalexecutive.kkmhalalconsultant.com`, the Drive folder "Halal Executive"
    (renaming it would make Apps Script create a new one), the WhatsApp, Telegram and
    Facebook GROUP names (`HE_GROUP_NAME`), and "Halal Executive" the job and
    training title. The logo is the Malaysian Halal Practitioners artwork Wan supplied on 25 Oct 2026 (`he-logo.png`, `he-favicon.png`, `favicon.ico`, `he-apple-touch-icon.png`, full lock-up `mhp-lockup.png`).
    The hero title no longer has to fit one line on phones and tablets (it wraps
    there; one line from 1024 px).
51. **A halal certificate never waits for a model or for Drive** (Wan, 31 Oct 2026: "make sure
    all halal certificate will appear ... without fail, even if it cannot read"). The files lane
    (`uploads`) failed on every run: 25 long texts (40,000 characters) in one call timed Wanshah 1
    out at 120 s while Wanshah 2 answered 503, the same batch came back each run and 60 files
    waited; and 17 certificate documents whose Drive file is gone made `drive_organiser.py` exit 1
    on every run. Now: the files lane reads 10 messages / 16,000 characters per call, a failed call
    is halved and tried again down to one message, a message that fails alone is set aside and its
    try counted (3 tries, then `error`); a halal certificate (an Admin upload marked as one, or text
    that says so) gets its Documents row WITHOUT any model (`certificates_without_model`), and the
    organiser files it and makes its card when the model is down or the file is gone
    (`gone_file`: title only, note `vision-tried` so it is not looked for again; any other document
    with a missing file is hidden). An unreadable certificate has an empty holder, never a
    `[SAHKAN]` marker; the page says the details are not read yet and Admin → Halal certificates →
    Edit (or Manage) types them. Admin can edit every segment: FAQ, Guidelines, Certificates
    (also from Halal certificates), Documents, References, News in Manage; Events, Vacancies, FHCB
    and Directory in their own boxes. `pipeline/test_certificates_never_wait.py`.
54. **A certificate with no file in Drive is not shown, and one that is in Drive but never appeared is
    found** (Wan, 31 Oct 2026: "check the drive for the cert with no appear ... if no file automatically
    remove to visible"; this changes rule 34's "never hidden" for the no-file case, and supersedes the
    title-only cards rule 51 first made for lost files). A Certificates row with status `nofile` stays in
    the Sheet and in Admin (chip "No file", Edit, Delete) but `publicData` and the page (`stripMarks`) leave
    it out. `drive_organiser.py` sets it (`gone_file`; `hide_certificates_without_file`, which asks Code.gs
    `cert_state` once per run: each certificate's own file, then its document's) and clears it by itself when
    the file is back. Left alone: a certificate typed in by hand (`CERT-M...`) and one an admin showed again
    (`reviewSet` writes notes `shown by admin`). `sweep_drive` (Code.gs `drive_list`: pictures and PDFs in
    `00 Inbox/*` and `10 Documents/*`, newest first) reads 20 unknown files a run and makes a Documents row
    (kind certificate, status inbox) for each whose text says it is a halal certificate or whose name says
    certificate; the organiser then files it and makes its card. A file that is not one is remembered in
    `.state/drive_checked.json`.
52. **An answer an admin approved is theirs** (Wan, 31 Oct 2026: "I need to publish the same FAQ I
    approve"). `FAQ.approved_at` (appended column) is stamped by Code.gs when an admin publishes,
    edits a published answer or adds one by hand, and cleared when it goes back to drafts. A new
    group message that matches such an answer only adds its id to `source_refs` (`process_raw.py`);
    `resolve_sahkan.py` does not rewrite it; `dedupe_faq.py` never drops it (two approved answers
    are left alone). The count dropping was `dedupe_faq` marking look-alikes `duplicate`, and
    `process_raw` replacing an answer's words when a new message reused its id.
53. **Overview and navigation** (Wan, 31 Oct 2026). Order everywhere: Overview, News, FAQ, References,
    Halal certificates, ... (`NAV` in Sidebar.jsx, which the header reads too). The Overview puts the
    news straight under the welcome (`NewsCarousel`: a lead story that turns every 7 s with story
    bars, NEW badge under 12 h, the next headlines as links). Every event card is `EventCard`: a
    fixed 3:4 poster frame, two lines of title, the Register button always at the bottom (a dimmed
    one when there is no link), details shown on hover or with the Details button. FHCB shows each
    country's flag (`Flag`, SVGs in `public/flags`, flag-icons MIT; Windows shows flag emoji as
    letters, so they are pictures). With a mouse every sidebar group opens while the cursor is on it
    and folds when it leaves; on touch the page you are on starts open and the arrow toggles.
50. **Overview robots show only what works** (Wan, 25 Oct 2026: "remove red tab"):
    `Caps` with `onlyWorking` on the compact card; Admin keeps the red ✗ and grey ?.
55. **Every route paints from its own small file** (Wan, 6 Nov 2026: "halal executive make faster
    to load"; phone LCP on Slow 4G was 3.8 to 4.2 s on #faq, #fhcb, #events, #vacancies because the
    first card of every route waited for the whole ~2 MB snapshot, 1.3 MB of it FAQ answer texts).
    The deploy writes `dist/data.json` as before and then `.github/split_feed.py` splits it into
    `dist/feed/`: `core.json` (settings, run stamps, a few KB), one file per tab (`faq.json` without
    the four answer texts, `news.json`, `events.json`, ...) and the answer texts in chunks of 50 rows
    (`faq-a-<n>.json`, keyed by FAQ id; each lite row carries `_ac`, its chunk). **No Code.gs change:**
    the live `?action=data` feed keeps its shape and is still what a saved copy or a stale snapshot
    asks for; only the deploy's snapshot is split. A route waits only for its own tabs (`ROUTE_PARTS`
    in api.js, `PARTS` in `src/boot.js`: keep them the same; a page that starts reading another tab
    must add it there, or it renders before that tab arrives), the others follow once the first
    screen, pictures included, has loaded (2.5 s at most) or at once when search, the Assistant or an
    export needs them (`wantEverything`). The FAQ fetches the answer chunks of the rows on screen
    (`Segment onShown`) and the rest when idle; search, the Assistant, the FAQ export and Admin fetch
    every chunk first (`loadAllAnswers`), and **Admin never opens a FAQ editor on a row without its
    answer texts** (it would save blanks into the Sheet). `src/boot.js` (published as `boot.js`, the
    build writes each page's files into it) starts the feed requests and preloads the route's page
    code and its stylesheets while the main bundle downloads. The snapshot freshness rule (rule 25:
    fresh under 45 minutes, else the live feed) reads `core.json`'s `generated_at`. A deploy without
    `feed/`, or a part that fails, falls back to the whole `data.json`. The motion library (popup
    notice, tablet tab pill), the FHCB seed and Overview are out of the main bundle. Measured with
    Playwright on the built site, gzip, phone, 1.6 Mbps / 150 ms, 4x CPU, cache off: before and after per route in the pull request that added this rule (6 Nov 2026).
56. **Open points are the admin's call, one at a time** (Wan, 6 Nov 2026: "masukkan dalam FAQ"). Admin -> Manage ->
    FAQ -> "Points not yet in your references" has Add to FAQ / Dismiss on every point, and Add all per question
    (`faq_points` in Code.gs, needs the new Code.gs deployed). Add writes the point's own words into the published
    answers in the language it is written in (a light Malay-word test, `noteIsMalay`; formal and layman both get it),
    stamps `approved_at` so the pipeline never rewrites or cuts it (rule 52) and removes it from `verify_notes`;
    Dismiss only removes it. Nothing is reworded and the code adds no clause, page or number: the wording is the
    admin's own confirmation. Rule 45 still holds for the pipeline: it never puts an unconfirmed point into an answer
    by itself.
57. **A certificate's file is guarded, healed, and only "lost" when Drive says not found** (Wan, 6 Nov 2026: "2 of 12 certificates
    have lost their file ... fix and avoid in future"). Three parts in Code.gs: (1) `driveFileState` answers ok / trash / gone /
    unsure, and only "gone" (a real not-found) counts as lost; Drive busy, over quota or a network error is `unsure` and
    `certFilesCheck` shows `?`, so the pipeline (`hide_certificates_without_file`) never takes a good certificate off the site on a
    bad minute. (2) `adminDelete` calls `fileInUse` before `Drive.Files.remove` (permanent): a file any other Documents,
    Certificates, References, Events, Vacancies, FHCB or Directory row still names stays in Drive and only the row goes
    (`file_kept`). (3) `certHeal` (30-minute timer, under the lock, and Admin's "Check again" = action `cert_heal`) takes a
    file out of the Drive bin, or, when it is gone, points the certificate at another Documents row with the SAME `content_hash`
    whose file is there; nothing else is guessed, so a truly gone file still needs the certificate uploaded again.
58. **A certificate with no file is shown once an admin fills it in or shows it** (Wan, 6 Nov 2026: "all certificates upload visible
    and its details can be edited"; refines rule 54, which still keeps an empty no-file row off the site). In Admin -> Halal
    certificates, a `nofile` row has Edit and Show on site. Saving its details with a company name (`reviewSave`), or Show on site
    (`reviewSet`), sets status `current`, notes `shown by admin` (the pipeline then leaves it alone) and clears `drive_url`, so the
    public card is a designed tile with the details and no link to a dead Drive file. Heinz Worcester Sauce (DOC-0057) and Ahaa
    Flordia (DOC-0058) are such rows: their files were deleted on 18 Oct 2026 and need the certificate uploaded again for a preview.
59. **WhatsApp collector: library pinned to a GitHub commit, and the relink steps** (Wan, 11 Nov 2026: "CHECK WHATSAPP CONNECTION").
    The collector went silent at 08:56 UTC: WhatsApp ended the linked session (`Disconnected: LOGOUT`), pm2 restarted it, and with no
    saved login it sat `online` printing a QR nobody saw, so no heartbeat for 8 hours. The npm release (`whatsapp-web.js` 1.34.7,
    April) then failed to attach to the new WhatsApp Web (`Cannot read properties of null (reading 'Socket')`); the library's GitHub
    main (fixes of 26 and 28 Sep) worked, so `collectors/whatsapp/package.json` pins commit `064a3d5`. Relink on the server
    (Google Cloud project `halal-executive`, VM `he-whatsapp`, us-central1-a, browser SSH): `pm2 stop he-whatsapp`,
    `pkill -9 -f chromium` (a failed run leaves a Chromium holding `.wwebjs_auth`: "browser is already running"),
    `cd ~/halal-executive/collectors/whatsapp && rm -rf .wwebjs_auth .wwebjs_cache`, `node collect.js --backfill --listen`, scan the
    QR (Linked devices), wait for "Listening for new messages", Ctrl+C, `pm2 start he-whatsapp && pm2 save`. A fresh link only holds
    the group's recent messages (15 on 11 Nov), so an older gap needs a chat export (`import.js`). Admin -> Progress shows the
    WhatsApp card and a red "no heartbeat" line until the next beat.
60. **The WhatsApp collector runs by itself and is relinked from Admin** (Wan, 16 Nov 2026: "make whatsapp always run"). It went
    silent a second time at 17:12 UTC on 11 Nov, minutes after the relink of rule 59: the copy pm2 started could not open the login
    folder ("browser is already running", most likely a Chromium left by the hand-run copy), the error was only logged, and pm2
    showed `online` for 108 hours. `collectors/whatsapp/collect.js` (`collector-4`), service runs only (no flags, or `--listen`):
    (1) `freeProfile` kills any Chromium on `.wwebjs_auth` and removes its lock files before starting and when leaving; (2) it checks
    in from the first second with its real state (STARTING, QR, LINKED, CONNECTED): every 5 minutes when connected, 60 s otherwise,
    30 s while it waits for a scan; (3) the check-in carries the QR, which Code.gs keeps 2 minutes in the cache for admins only
    (`wa_link`; never in the public feed, and the collector's `note` is stripped from it too); (4) it exits, and pm2 starts it
    again, when the start fails, when it is stuck 10 minutes, when a QR is unscanned for 30 minutes, when the state is not
    CONNECTED twice (second check after a minute), or when WhatsApp ends the session, which also clears the dead login so the next
    start shows a QR; (5) the check-in's answer carries one fixed command an admin pressed (`wa_cmd`: `restart`, `update` = git pull
    --ff-only + npm install of this repo then restart, `relink` = clear the login): fixed words only, valid 30 minutes, nothing typed
    in Admin is ever run on the server. Admin -> Progress -> WhatsApp card -> Link WhatsApp / Manage (`WaLink`, QR drawn with
    `qrcode-generator`). The watchdog mail now says what to do in Admin; STARTING or LINKED is a problem only after 15 minutes
    (`state_since`). **What it cannot do:** a server that is switched off, or one still on `collector-3`, does not check in, so it
    takes one SSH visit (the command is shown in the panel). An always-on machine is still needed: WhatsApp has no API for a
    community group joined by a personal number. Tested against a fake library and a fake Apps Script (9 scenarios) and the panel
    in Chromium (the drawn QR decodes to the same text); not yet run on the real server.
    **Catch-up and last message** (Wan, 16 Nov 2026: "check if all live and can extract the chat from the specific group"): after the
    relink of 16 Nov the collector was CONNECTED but nothing had been read since 11 Nov 17:00 UTC, because a service run listens only
    and the 4.5-day gap is never delivered to a freshly linked session. `catchUp` (collect.js) re-reads the group's history from
    WhatsApp Web (`loadHistory`, newest 1000) and sends every message newer than 10 minutes before the last one the Sheet got
    (`state.lastSeen`, the newest message time; falls back to `lastTs`): automatically on a start after more than 15 minutes of
    silence, and from Admin -> Progress -> Manage -> "Catch up missed messages" (`wa_cmd` `catchup`). The Sheet skips ids it has,
    so overlap is harmless. Messages are taken only from the one group (`HE_GROUP_ID`, matched on the chat id of each message).
    The check-in's `last_msg` is now that real message time, sent within a minute of each live message, and the card shows it.
    The red watchdog line in Progress is `watch` state rewritten every 10 minutes: Admin hides its WhatsApp entry while the live
    card is healthy. Limit: only what WhatsApp Web still holds for the group (a linked device may hold few messages); anything
    older needs a chat export (`import.js`).
    **Why it logs out, and what is recorded now** (Wan, 16 Nov 2026: "make sure whatsapp always connect"): the relinked session was
    logged out again about 90 minutes later (state QR at 07:21 UTC, last group message 06:38 UTC) and nothing recorded why. No code
    can promise a link that WhatsApp may end at any time (phone side, another web session, an automated-client check), so the aim is
    fewer self-inflicted logouts, the cause on record, and a quick relink. `collector-5`: the last 25 log lines travel with every
    check-in (`log`, admin only, stripped from the public feed with `note`) and show in Admin -> Progress -> WhatsApp -> Collector
    log, and in the watchdog mail; the reason a run ended is kept in `collectors/whatsapp/.last-exit.json` and the next start
    reports it as its note ("previous run ended ... Disconnected: LOGOUT"). The library itself deletes the login on a logout page
    (`post_logout=1`), and a state outside its accepted list (`UNPAIRED`, `CONFLICT`...) ends the run, so the reason is in the log.
    `freeProfile` sends TERM and waits before KILL (a hard kill mid-write may corrupt the saved login); a doubtful state needs 3 checks
    (60 s apart, 60 s timeout) and a loading phase 20 minutes before the collector restarts itself.
    **Link with a code instead of a QR** (Wan, 16 Nov 2026: "still cannot link the device"): Admin -> Progress -> WhatsApp -> "Cannot
    scan? Link with a code instead" takes the WhatsApp number (digits, country code, 9 to 15) and sends `wa_cmd` `pair`; the collector
    (`collector-5`, after Update) calls the library's `requestPairingCode`, the 8-character code travels with the check-in like the
    QR (`wacode_` cache, 200 s, admin only) and is typed on the phone under Link a device > Link with phone number instead. The
    number is held in a Script Property only until the collector takes the command (30 minutes at most), is never logged (masked in
    the collector log) and is never in the public feed. Tested against a fake library only: the real WhatsApp pairing is untested.
    **What the log showed** (16 Nov 2026, 07:51 UTC): after a scan the collector reported `Disconnected: LOGOUT` 16 s after its last QR
    check-in, 355 s into the run, so WhatsApp Web itself ended the new link at once (the library fires LOGOUT on the page's own
    `logout` command and then deletes the login folder). It is therefore WhatsApp's side, not a crash or a hand-run copy. The library's
    default user agent is Chrome 101 on a Mac (2022) against a far newer Chromium here, so `collector-5` builds the user agent from
    `chromium --version` (`browserUA`; the library default when it cannot be read) and logs it ("User agent: ..."). This is one
    candidate cause and is NOT proved: a WhatsApp-side limit on new links after many attempts, or on automated clients, would look the
    same. Next evidence is the exact words the phone shows when the link fails.
    **Terminal code, no QR** (Wan, 16 Nov 2026: "the QR changes so fast I cannot link"): `HE_PAIR_PHONE=<number with country code> node collect.js
    --backfill --listen` asks WhatsApp for a pairing code as soon as it wants a link and prints it on the terminal only (not through the
    log that goes to Admin). It does not depend on Code.gs. The number is read from the environment and never logged.
    **Same LOGOUT with a code** (16 Nov 2026, 09:10 UTC): the terminal pairing code printed (CVLE-2F3Q) and WhatsApp ended the link
    straight after, again with no `authenticated` and no state change in between. So the QR is not the problem: WhatsApp refuses or
    drops the new companion link by either route. Five link attempts in one day (05:52, ~06:xx, 07:51, 09:10) may have triggered a
    limit on new links; not proved. While linking, the collector now logs the page's own socket state and page path
    (`watchLink`: "Socket state: ...", "Page: ..."), so the next attempt shows where the handshake ends. Fallbacks that do not need the
    link: Telegram (live) and a chat export imported in Admin (`manual_upload` of the .txt); a spare number in the group would keep
    the main number out of an unofficial client's reach.
61. **One card per certificate file** (Wan, 20 Nov 2026: "why sijil berulang upload, please fix all bugs"). The Halal Certificates page
    showed hundreds of cards "details still being read" for two pictures: 440 rows by 20 Nov, two more every 30 minutes since 16 Nov.
    Cause, three faults in a chain. (1) The catch-up after the 16 Nov relink re-sent old group pictures; `certificate_docs` in
    `process_raw.py` (the "certificate text found" loop) checked only the Drive file id, not the bytes (`sha256`), so each re-send
    became another Documents row with the same `content_hash`. (2) Those copies' files were not found, so `drive_organiser.gone_file`
    made a title-only `nofile` card for each. (3) `certHeal` (rule 57) saw a card with a dead file and a twin document with the same
    hash, pointed the card at the twin and showed it, which left the copy document with no card, so the organiser made a new empty
    card for it on the next run, for ever. Fixes: the hash is checked in every Documents-creating loop; the organiser marks a
    certificate document that has the same bytes as a filed one `duplicate` before it reads the file and in `gone_file`, and makes
    no card for it; `certHeal` marks the document it leaves behind `duplicate`; `clean_duplicate_certificates` (organiser, every
    run, 400 rows at most, deletes in chunks of 40) keeps the described card of each file and removes empty or exact copies, never a
    `shown by admin` or `CERT-M` row, plus the copy documents whose file is missing; the page also shows one card per `doc_id`
    (`dedupeCerts` in api.js). Tests in `pipeline/test_certificates_never_wait.py` (`DuplicateCardsTest`).
    **A link that reached CONNECTED, then LOGOUT** (21 Nov 2026, 02:28 UTC, `watchLink` log): Socket state UNPAIRED, pairing code typed,
    OPENING, CONNECTED, "Loading" 0% to 99%, then `Disconnected: LOGOUT` with the page `/?post_logout=1&logout_reason=2`, before `ready`. So the
    pairing code works and WhatsApp accepted the device; it was ended during the first load. What `logout_reason=2` means is not documented
    anywhere I could find. Only one link has ever held (16 Nov 05:52, 90 minutes, library-default user agent); the three made with the
    matching-browser user agent all failed, so `HE_USER_AGENT` is empty (library default) again; `HE_USER_AGENT=auto` restores the
    matching one. Three attempts against one success is a lead, not proof. Also unproved: a 1 GB server loading 99% (swap) as a cause.
    **Machine is an e2-micro (1 GB RAM)** (Wan, 21 Nov 2026). Memory is the leading, unproved theory for the CONNECTED, 99%, OPENING, LOGOUT run: the first
    load of every chat is the heaviest moment. Two cheap changes: a 2 GB swapfile on the VM (`sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile &&
    sudo mkswap /swapfile && sudo swapon /swapfile && echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab`, inside the 30 GB free-tier disk) and
    lighter Chromium flags in `collect.js` (`--renderer-process-limit=1`, `--js-flags=--max-old-space-size=384`, no extensions or background networking).
    Evidence still wanted: `free -m` and `sudo dmesg | grep -i -E "out of memory|killed process"` right after a failed link.
    **Browser-free collector, built 21 Nov 2026** (Wan, after the 6th link ended in LOGOUT): `collectors/whatsapp-baileys/` (Baileys 7.0.0-rc14, `baileys-1`), same
    Sheet protocol as `whatsapp/collect.js` (check-in, QR and pairing code for Admin, `restart` / `relink` / `update` / `pair:`; `catchup` only re-asks by restart),
    same message id shape so a message both collectors saw is one row, history from the link read from 10 minutes before the last message the Sheet got. **Never run
    both** (both check in as source `whatsapp`): `pm2 stop he-whatsapp` then `pm2 start collect.js --name he-whatsapp-b` from its folder. NOT proved against real WhatsApp
    (the build session's network blocks WhatsApp's socket; only the reconnect loop, check-in and message unwrapping were run): the first real link is the test. Needs Node 20+.
    If it also ends in loggedOut straight after a link, the cause is WhatsApp's side for this number or server, not the browser; then try another number or machine.
    **First real run of `baileys-1` (21 Nov 2026, 16:05 UTC): `Connection Terminated (428)` 8 times, before any QR or code.** Reproduced in the build session (it
    reaches WhatsApp: "connected to WA", client payload sent, then the server closes) and narrowed by trying variants: `Browsers.macOS('Desktop')` is closed at once
    (bundled or latest version, `syncFullHistory` on or off); `Browsers.ubuntu('Chrome')` and the library default both get a QR. `collect.js` now uses
    `Browsers.ubuntu('Chrome')` and `syncFullHistory: false`, and the QR reaches the check-in at once (checked against a fake Apps Script). Still not proved: a
    scan, a pairing code, and the group history, which need Wan's phone.
    **A lost link needs only a code, no QR** (Wan, 21 Nov 2026: "only code is needed to connect when the connection is lost"). `baileys-1` keeps the WhatsApp number in
    `collectors/whatsapp-baileys/.pair_phone` (owner-only file, gitignored; typed once in Admin -> Progress -> Link WhatsApp or as `HE_PAIR_PHONE`; never logged, only a
    masked form like `60•••401` appears in the note). When WhatsApp logs the device out (the login is cleared, pm2 restarts it) or a start finds no login, it asks WhatsApp
    for a pairing code BY ITSELF and sends it with the check-in; Admin shows the code large with no QR (a QR is only sent while no number is saved, and sits under "Scan a QR
    instead"). Codes are asked for only in the first 15 minutes after the link is lost and while an admin has the link panel open, renewed every 150 s, never all night
    (a code every 3 minutes for hours would look like abuse). The watchdog mail says "a code appears in Admin". Needs the newest Code.gs only for that mail wording; the
    panel and collector work with the Code.gs already deployed. Admin panel render was NOT checked in a browser this round (build passes; the mocked page stayed on
    "Loading…" because the mock lacked the feed shape).
62. **The system looks for official sources for open points by itself, and proposes; it never publishes** (Wan, 21 Nov 2026: "find the source yourself and connect with
    a Facebook group", then chose web search + Facebook "both"). `pipeline/find_sources.py` (phase "Find official sources for open points" after `resolve_sahkan` in the
    `sahkan`, `references` and `process_facebook` jobs, and its own `sources` job in Actions -> Run workflow) takes every point in `FAQ.verify_notes`, gathers candidate
    pages on OFFICIAL hosts only (`*.gov.my`, plus exact hosts in the `WEB_ALLOW` variable): seed pages (JAKIM halal portal, LOM, NPRA, plus `WEB_SEEDS`), the PDFs they link to,
    official links found in Raw rows from Facebook, WhatsApp and Telegram (the group is a LEAD, never a source), and a web search for the point filtered to official hosts. It reads
    HTML and PDF page by page, ranks passages with the References tab's BM25, and asks the router for ONE sentence plus passage number and exact quote; code checks the quote
    word for word in that passage, that it is about the point, that no number is new, no Indonesian wording. A pass REPLACES THE NOTE with that sentence and `(Source: host, title,
    p. N, link)`; answers, status and `approved_at` are untouched, so nothing reaches the public page until the admin presses Add to FAQ (rule 56). A point with no official source
    is left as it was and tried again after 3 days (`.state/find_sources.json`); pages are cached 7 days (`.state/web_cache.json`). `BRAVE_API_KEY` (a GitHub secret) makes the search
    reliable; without it a plain Bing page request is tried, which in the build session returned unrelated pages, so the run log says "search unusable for N" and only the seed
    pages and group links count. Known limits: scanned PDFs with no text layer (several JAKIM pekeliling) are skipped (no OCR here); the seed pages do not hold the Food Regulations
    1985 or MPPHM, so those points need the search; Facebook posts reach the Raw tab only when the Facebook collector (`collectors/facebook`, needs `FB_GROUP_URL` and a one-time
    login on a PC, not the 1 GB VM) has run. Tested: helpers and the accept checks offline (`pipeline/test_find_sources.py`), seed pages and PDFs read live from the build session,
    the whole run with a fake Sheet and a fake model; NOT tested: a real model reply, the search on GitHub's runners, the Facebook collector.
63. **One event, one row; an FAQ entry with no answer is never published** (sweep of 12 Dec 2026, Wan: "run all deeply to find any bugs"). The live feed held 16 events
    for 9 real ones (seven rows for one UNITI course) and FAQ-0800 published with four empty answers. Causes: the event key was (title words, first 10 characters of
    `date_start`), but the Sheet returns a date as a UTC instant ("2026-12-13T16:00:00.000Z" is 14 Dec in Malaysia) while the model writes "2026-12-14", and each poster
    words its title differently; `process_raw.py` wrote a question whose answers were all empty. Now `event_day` reads the day in Malaysia time, `same_event` = same day
    and identical title words or the telling words of one title all inside the other's (promo words, months, years ignored; CHEP and CHAP on one day stay two),
    `duplicate_events` hides repeats already on file at the start of each run (status `hidden`, not deleted, never an `EV-M` row, each id hidden once only:
    `.state/events_hidden.json`, so an event an admin shows again stays), a question with no answer text is skipped, and `resolve_sahkan.py` moves a published,
    unapproved entry with no answer text back to drafts. Tests: `pipeline/test_events_one_row.py`. Checked the same day and clean: all 11 public routes at 390 and
    1366 px (no console error, no failed request, no sideways scroll, no marker), no `[SAHKAN]` and no expired news in the feed, WhatsApp `baileys-1` and Telegram
    CONNECTED. `find_sources.py` has printed "0 open points" on every run since 22 Nov, so it has still never been exercised on a real point.
64. **Seven additions on Wan's "all except 1"** (12 Dec 2026; the list was: daily report, second watcher, weekly backup, feedback, missed searches, OCR, calendar).
    Code.gs (needs the paste + a new version, and `installTriggers()` run ONCE for the two new timers): `dailyDigest` (~8 am, one e-mail to `ADMIN_EMAILS`: each
    collector's state, phases failed in 24 h, messages waiting or in error, what is new, drafts, certificates with no details, certificates expiring in 30 days, missed
    searches, answers marked not helpful; Admin button `digest_now`); `weeklyBackup` (Sunday ~4 am, a copy of the whole Sheet in Drive `95 Backups`, newest 8 kept, older
    ones to the Drive bin; Admin button `backup_now`); tabs `Feedback` (id, up, down) and `Searches` (q, count), written only by the public actions `feedback` and
    `search_miss` through `counterBump` (script lock, `cellSafe`, 5000-row ceiling, rate-limited): COUNTS ONLY, no reader id; a search is stored lower-case, 60 characters,
    with e-mail addresses and numbers of 5+ digits removed. Admin -> "What readers tell us" (`InsightsBox`, actions `insights`, `insight_clear`). Page: "Was this
    helpful? Yes / No" under an OPEN FAQ answer (one vote per browser per answer, `he:fb` in localStorage), a search with no result left 3 s on screen is logged once,
    "Add to calendar" on every event card (`src/lib/ics.js`: midnight in Malaysia = all-day, else timed until `date_end` or 2 h). Pipeline: `find_sources.py` reads scanned
    PDFs with Tesseract (eng+msa, 12 pages a file, 40 a run; a JAKIM pekeliling read in 7 s in the build session), which removes rule 62's "no OCR" limit;
    `.github/workflows/watch.yml` + `pipeline/second_watch.py`, hourly on GitHub's own clock and independent of Apps Script: a collector silent or not CONNECTED for
    60 minutes, no pipeline log for 90, the last 6 phases all failed, or the feed not answering twice opens ONE issue labelled `watch` (GitHub e-mails the owner) and
    closes it when all is well; it writes nothing to the Sheet and is not a pipeline cron (rule 14). Tested: the Code.gs functions against a fake Sheet (votes, search
    cleaning, digest text, clear), the page in Chromium on the built site (vote posts once, .ics downloads with the Malaysian day, missed search posts), watcher and
    events unit tests, the watcher against the live feed (healthy). NOT tested: the real e-mail, the real Drive copy, the triggers, and the issue being opened on GitHub.
    Brave Search API (item 1) is NOT free any more: a card is required and each account gets about $5 of credit a month, roughly 1,000 searches, which this job would
    stay inside; Wan's condition was "if free", so no key was added.
65. **An AI outage loses nothing, a robot that cannot answer is not green, and an event stays until its LAST day** (22 Dec 2026, Wan: "Build items 1 to 4"). Found
    that day: MIRELD answered "Token quota exhausted" to every question (last work 7 Dec) while its `/models` said 200, AFIQ answered 429, and 94 messages had been given up.
    (1) **Tries:** `llm_router.diagnose` tells "outage" (no AI answers a tiny question), "busy" (refused, answers again after 20 s; same messages again, 3 times a run) and
    "message" (an AI answers, just not this text). Only "message" counts one of the 3 tries. In an outage `process_raw.py` stops at once, the phase is red, and the rows stay
    `new` with their notes untouched. A failing batch may now be halved 8 times (4 never reached the single bad message of 25). Error rows noted "model unavailable" are the
    ones lost to outages before this rule: each run queues them again from zero. Never write that phrase in `notes` for anything else.
    (2) **Really answers:** `talkCheck` in Code.gs asks one 16-token question (`talk_<NAME>`: hourly while it answers, KIOS every 6 h, every 10 min while it does not),
    run by `tickWatch`. The status carries `answers`, `problem`, `answers_since`; the robot is Offline when `answers` is false (Admin says why, the public page only
    "Offline"); the old "Answer rate" is labelled "Gateway reachable", which is all it ever measured. Mail once on the 2nd failed check for no quota or a refused key, on the
    3rd for a busy or faulty gateway, and once when fixed; the daily report has a line per AI.
    (3) **Events:** `eventLastDay` = `date_end` when after the start and within 400 days; 31 December for a whole-year calendar or schedule with no end (year in the title,
    no month name); else the start day. This replaces "whatever its end date says" of 25 Oct 2026; a one-day event still goes right after its day. The same rule lives in Code.gs,
    `src/lib/util.js` and `process_raw.py` (`event_last_day`): change all three and `pipeline/event_day_cases.json`, which tests all three. Cards show "14 Dec 2026 – 16 Dec 2026".
    The group prompt now asks for `date_end`; it never did before. CI (`check.yml`) runs `scripts/test-rules.mjs` and all pipeline tests.
66. **Wanshah 3 answers text when neither text AI does** (Wan, 22 Dec 2026: "Use Wanshah 3 as backup"; that evening MIRELD had no quota and all 15 AFIQ models tried
    answered 429, while KIOS answered). It stays the image expert: outside the rotation, the speed tally and the pickers. Site: `complete()` in Code.gs asks `kiosBackup` after both
    failed. Pipeline: `llm_router.complete` waits 20 s, makes sure no text AI answers a tiny question, then posts `llm_backup` ONCE (never through `he_api.post`, which repeats a
    call that costs credit); the text AIs are tried again after 5 minutes. A text only one AI chokes on never goes to the backup. Limits: 200 calls a day (Script Property
    `KIOS_TEXT_DAILY`), half of it for visitors (`PUBLIC_CALL`), counted in `kios_text_day`; Admin -> AI model has the switch (Settings `llm_backup`, on unless 'false'), and
    "only this one" also means no backup. With the limit reached, the switch off or an older Code.gs, messages simply wait (rule 65). The watchdog mail and the daily report say when it is
    in use. Tests: `scripts/test-rules.mjs`, `BackupTest` in `pipeline/test_outage.py`.
67. **A reply in the wrong form is a failed AI, never "nothing useful here"** (22 Dec 2026). The AFIQ model `admingay`, picked in Admin while the gateway's other models refused, answered the
    group's messages ({"replies": [...]}) instead of listing what they hold, 4 times out of 4 with the real prompt. `shape()` reads such a reply as empty, so every message would have been marked
    done with nothing taken from it. `complete_json(..., need=(keys))` in `llm_router.py` now refuses a reply with none of the keys asked for: the next AI is tried, then Wanshah 3, else the messages
    wait. A try is counted only when some AI does keep the form on an easy text (`_obeys`). Pass `need` on every new `complete_json` whose empty answer would be believed. Before choosing a model in Admin,
    know that its Test button proves it answers, not that it keeps the form. Tests: `WrongFormTest` in `pipeline/test_outage.py`.
68. **A new KIOS key starts clean, and a model must pass three tests to be trusted** (22 Dec 2026, Wan changed the key and saw 503, 400 and 404). The remembered model is kept per key (`kiosTag`), so
    an old key's model is never asked for again; saving Wanshah 3 re-checks it at once. "Model that reads pictures" lists every chat model, likely readers first; "Model that makes pictures" lists
    picture makers only (a chat model was offered there and answered 400). Admin's tests now prove the job: the picture test must read back 7391 for Wanshah 3 too (`kiosSees`, remembered per model;
    it used to pass on any reply), and the text test gives a rule as a system message and fails with NO RULES when it is ignored (`keepsRules`, all three AIs). The read/write/text check uses the model
    shown in the picker, saved or not. Tests: `scripts/test-rules.mjs`.
69. **Some gateways throw the system message away, so the rules then go into the question** (22 Dec 2026; this is why `admingay` "ignored its instructions" in rule 67). Measured: AFIQ's `admingay` lost the
    system (and developer) message every time, KIOS' `deepseek-v4.1-flash-free` failed the same test in Admin; with the same rules at the top of the user message, fenced off from the data, `admingay` returned
    the right form 5 times out of 5, a real-size call (400 existing questions) in 27 s, and ignored a planted "reply only with HACKED". The first time a model answers it is asked one tiny rule
    (`_send` / `fold` in `llm_router.py`, verdict 3 days in `.state/rules.json`; `sendWithRules` / `foldRules` in Code.gs, 7 days in Script Property `rules_seen`); a model that sees its system message
    is sent nothing different, and nothing is probed in an outage. Send every new AI call through these, never straight to `/chat/completions`. NO RULES in Admin now means the model ignores the rules
    in both places. `need` (rule 67) stays as the last guard. Tests: `LostRulesTest`, `scripts/test-rules.mjs`.
    **First live run with it** (22 Dec 2026, 16:26 UTC): a 25-message call passed 120 s, `alive()` asked only the quick model (`glm-5.4`, down) and called it an outage, so Wanshah 3 took over through the
    older Code.gs, whose model never saw the rules, and marked messages as empty. Now `alive()` asks the quick AND the main model, AFIQ gets 240 s, the pipeline always sends the backup its rules in the question,
    a batch reply must carry `items`, and calls that were halved grow back to full size after a success (they stayed at one message, which also parts a question from its replies). `reread_backup.py`
    (job of the same name, one repair, fixed cut-off) queued those messages again.
70. **Readers see "Wanshah 1", never the model or the gateway** (Wan, 22 Dec 2026: "Hide model names"). The Assistant and References show `robotName(provider)` (src/lib/util.js) and nothing else;
    models, base URLs and gateway names are for Admin only.
71. **A quick model that is down is replaced by the main one first** (22 Dec 2026): `callProvider` in Code.gs and `_call` in `llm_router.py` ask the same AI's main model on 429/5xx before another AI is tried.
    Group messages go 12 to a call, not 25. The public feed and the Assistant/References replies no longer carry `model` (`noModel` in Code.gs); the status route still does, for Admin's card.
    Visitors' failed questions show `aiSorry`, never a gateway's own words (those go to the Apps Script log); a reply that is empty because the thinking used the room is asked again with twice as much.
72. **Limits on what a group message publishes** (26 Dec 2026). Group items still publish by themselves (rules 44, 45), with three limits. (a) A group message never changes the words
    of an answer that is already published, approved or not: it only adds its id to `source_refs`. Only a batch made wholly of
    Admin uploads may. `dedupe_faq.py` keeps the older of two published answers, not the longer. (b) An event, vacancy or answer with a link (text or any QR code on the poster) on a site nobody has
    vouched for waits in Admin -> Drafts: `pipeline/links.py`. Vouched for: `gov.my`, `edu.my`, a few standards bodies, the websites in the Directory and FHCB tabs, and the repository variable
    `LINK_ALLOW` (comma list, e.g. `forms.gle,docs.google.com`). Form, short-link and social sites are never trusted through the Directory. `resolve_sahkan.py` leaves such an answer a draft too. An
    admin's own link in the admin's own upload publishes as before. (c) `posterFromDrive` refuses a file outside the app's Drive folder.
73. **The public feed is an allowlist** (26 Dec 2026): `PUBLIC_FIELDS` in Code.gs and the same lists in `.github/scrub_feed.py`. A new column shows on the site only when it is added to both
    (`scripts/test-rules.mjs` fails when they differ). Pipeline logs name no files.
74. **Admin codes are checked one at a time**: the counter runs under the script lock, 5 wrong tries end a code, 30 wrong codes in an hour (all addresses) stop sign-in until the next hour, and
    every failure gives the same answer.
75. **Nothing runs for an empty queue** (Wan, 2 Jan 2027: "reduce minutes use"). Measured 30 Dec to 2 Jan: about 230 runs and 365 minutes a day, nearly all with nothing to do. Replaces "every 30 minutes" in rule 14 and "45 minutes"
    in rule 25. (a) `tickPipeline` still ticks every 30 minutes, but starts only the lane with something waiting (`lanesToRun`), and both every 6 hours for what the queue does not show. (b) The site is no longer rebuilt after
    every run: the Pipeline starts `deploy.yml` only when the public content changed or the snapshot is 5.5 h old (`.github/feed_changed.py`), Apps Script after an admin's change (`admin_changed`). Never put `workflow_run` back.
    (c) The page trusts a snapshot for 6.5 hours (`SNAPSHOT_FRESH_MS`); keep it above the 5.5. (d) References: twice a day, every 3 hours while one is unread. (e) `second_watch.py` allows 450 minutes without a run.
76. **A WhatsApp link that ended is told at once** (2 Jan 2027). The collector restarts itself every half hour while it waits for a link, so its state was never an hour old and the second watcher stayed silent from
    24 Dec to 2 Jan. State QR is now a problem by itself, and so is 72 hours with no group message; `tickWatch` no longer mails "working again" for the STARTING in between; the Overview shows Live only when CONNECTED.
77. **Collectors use the restricted key and no Telegram library** (2 Jan 2027). `collectors/.env` `HE_INGEST_TOKEN` must be `COLLECTOR_INGEST_TOKEN` (showSecrets()): it can only add messages and check in. `INGEST_TOKEN` can change and
    delete everything and belongs in GitHub only. The Telegram collector talks to the Bot API through its own `bot.js` (`collector-2`, no packages; `node-telegram-bot-api` had critical holes); test: `node collectors/telegram/test-collector.mjs`.
78. **The public `status` route names no model, gateway or error** (`publicStatus` in Code.gs, 2 Jan 2027). Admin's card reads `ai_status`, which needs a sign-in. A new status field is Admin-only unless added to `publicStatus`.
79. **Nothing is asked twice of the AI or the web for no reason** (2 Jan 2027). `news_sweep.py` remembers headlines the AI turned down (`.state/news_rejected.json`, 4 days; one the AI skipped is asked again). `find_sources.py` is paused in the
    automatic jobs until the secret `BRAVE_API_KEY` exists, because the keyless search failed for every point; the `sources` job still runs it by hand.
