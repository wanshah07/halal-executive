# Collectors

Each collector reads one source and POSTs rows to the Apps Script `ingest`
action. The Sheet is the only thing they write to; everything downstream
(classification, FAQ, Drive filing) runs in `pipeline/`.

Order of work, as agreed: **WhatsApp first**, then Facebook and Telegram.

| Source | Mechanism | Where it runs | Cadence |
|---|---|---|---|
| WhatsApp group "Halal Executive" | `whatsapp-web.js` (WhatsApp Web session, QR once) | a machine that stays on: Wan's PC, a Render background worker with a persistent disk, or a small VPS | continuous; `--backfill` on first run reads the whole history |
| Telegram group "Halal Executive" | Telegram Bot API, long polling | same machine, or any runner | continuous |
| Facebook group "Halal Executive" | Playwright with Wan's own logged-in browser profile | Wan's PC only | once a day (24 h), runs until the feed is exhausted |

Settings for all three go in one file, `collectors/.env`. Copy
`collectors/.env.example` to `collectors/.env` and fill in:

```
HE_API_URL=https://script.google.com/macros/s/…/exec
HE_INGEST_TOKEN=…               # COLLECTOR_INGEST_TOKEN from showSecrets() in Apps Script
HE_GROUP_NAME=Halal Executive   # exact group title; `npm run groups` lists yours
```

WhatsApp uses Chrome or Edge already installed on the machine, so npm's
"install-scripts" warning about puppeteer can be ignored.

## Telegram

The collector is a bot (Telegram Bot API, long polling), so it needs no phone
session and no QR code, only a token. Setup is four steps in Telegram and one
script on the server:

1. Chat with **@BotFather**: `/newbot`, copy the token.
2. BotFather: `/setprivacy` -> your bot -> **Disable** (otherwise it only sees
   commands, not the group's messages).
3. Add the bot to the "Halal Executive" group, then send any message there.
4. On the server that runs the WhatsApp collector, in its SSH window:

       curl -fsSL https://raw.githubusercontent.com/wanshah07/halal-executive/main/collectors/cloud/add-telegram.sh | bash

   It asks for the token, lists the groups the bot can see (`npm run chats`),
   asks which one, and leaves the collector running under pm2 as `he-telegram`.

It reads text, photos and documents (up to 10 MB; a bigger file is noted, not
sent), checks in every 5 minutes (Overview -> Collectors shows **Live**; the
watchdog emails the admins if it stops after its first check-in), and keeps
any message the Sheet could not take in `collectors/telegram/state.json` and
sends it again. Sender ids are hashed, like WhatsApp. The pipeline already
reads `telegram` rows with the group's (`process_raw.py --source
whatsapp,telegram`). The Bot API only delivers messages from the moment the bot
joins: export the chat from Telegram Desktop (JSON) and run
`node collect.js --import result.json` for the history.

## Older WhatsApp messages: import the chat export

The live collector is a linked device, and a linked device only holds what
the phone has synced, often a few dozen recent messages. The full history
comes from WhatsApp's own export:

1. Phone: open the group → ⋮ (Android) or the group name (iPhone) → More →
   **Export chat** → **Include media**. Save or send the `.zip` to the PC.
2. PC: `cd collectors\whatsapp` then
   `npm run import -- "C:\Users\Muham\Downloads\WhatsApp Chat with HE Malaysia.zip"`

It reads the `.zip`, the unzipped folder, or the bare `.txt`. Photos, PDFs
and office files go to Drive with their message; voice notes and videos are
skipped. Running the same export twice adds nothing twice. WhatsApp caps an
export with media at about 10,000 recent messages (40,000 without media).
`HE_IMPORT_SINCE=2025-01-01` in `.env` limits the import to newer messages.

## Is the collector live?

While it runs, the WhatsApp collector checks in every 5 minutes. The site's
Overview → Collectors shows **Live** while check-ins arrive and **Offline · N
min** when they stop. If it says Offline, on the PC run `pm2 logs he-whatsapp`.
If WhatsApp logged the device out, the collector exits and pm2 restarts it;
when a QR code shows in the log, run `npm run groups` once in a window to scan
again.

## Dependency warnings

`npm install` reports high-severity warnings in `extract-zip`, pulled in by
puppeteer's browser downloader. No fixed version exists yet. The collector
never uses that downloader (it drives the Chrome or Edge already installed,
and npm blocks puppeteer's download step), so the vulnerable code does not run.
`basic-ftp` is pinned to a fixed version and `adm-zip` is on 0.6.

## Privacy

Sender identity is hashed (`sender_hash` = SHA-256 of the sender id with a
local salt) before it leaves the machine. Phone numbers are never stored.
Nothing in `Raw` is published: the page only shows `FAQ`, `Guidelines`,
`Documents`, `Events`, `News`, and the pipeline prompt strips names, company
names and private cases before an FAQ entry is written.

## Facebook: read this before running

Meta's Groups API no longer exposes group feeds to third-party apps, so the
only way to read the group programmatically is a browser session logged in
as a member. Automated browsing is against Facebook's Terms of Service and
the account used can be restricted. Run it only from Wan's own machine, with
Wan's own profile, once a day, and stop if Facebook shows a checkpoint. The
alternative that carries no account risk: a member downloads the group's
posts manually (Facebook → Your information → Download) and drops the
export into `collectors/facebook/exports/`; `collect.js --import <file>`
ingests it the same way.

## Run WhatsApp in the cloud (no PC left on)

The collector is a WhatsApp Web session, so it needs a machine that stays on.
A small Debian 12 server does the job (Google Cloud e2-micro or similar).
Open the server's SSH window and run:

    curl -fsSL https://raw.githubusercontent.com/wanshah07/halal-executive/main/collectors/cloud/setup-debian.sh | bash

It installs Node.js 22, Chromium and pm2, adds 2 GB of swap, asks for the
Apps Script URL, COLLECTOR_INGEST_TOKEN and group id, shows the QR code to scan, and
leaves the collector running under pm2 (restarts on crash and on reboot).
Stop the PC copy afterwards (`pm2 delete he-whatsapp` on the PC): two linked
sessions send every message twice (the Sheet de-duplicates by message id, but
there is no reason to run both).

Once it runs, it looks after itself (`collector-4`, 16 Nov 2026): it restarts when stuck, and when WhatsApp ends the
linked session the new QR code appears in **Admin → Progress → WhatsApp → Link WhatsApp**, to be scanned with the phone.
The same panel has Restart, Update and restart (pulls this repo on the server) and New QR. The server's SSH window is
only needed when the server itself is off, or to move from an older collector:

    cd ~/halal-executive && git pull && cd collectors/whatsapp && npm install --omit=dev && pm2 restart he-whatsapp

The official WhatsApp Cloud API cannot do this job: it works for a business
number's own conversations, not for a community group joined by a personal
number.
