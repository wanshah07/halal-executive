// Runs in CI (check.yml): the event rule is the same in Code.gs, the page and the pipeline, and Code.gs tells an AI
// that answers from one that only lists its models. node scripts/test-rules.mjs
import fs from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
import { eventLastDay, eventPast, fmtEventDates } from '../src/lib/util.js'
import { icsText } from '../src/lib/ics.js'

const cases = JSON.parse(fs.readFileSync(new URL('../pipeline/event_day_cases.json', import.meta.url)))
const store = {}, mails = []
let reply = {}
const res = (code, body) => ({ getResponseCode: () => code, getContentText: () => (typeof body === 'string' ? body : JSON.stringify(body)) })
const asked = []
const ctx = {
  console, URL, Logger: { log() {} }, ScriptApp: {}, DriveApp: {}, SpreadsheetApp: {}, ContentService: {},
  Utilities: { formatDate: (d) => new Date(d.getTime() + 8 * 36e5).toISOString().slice(0, 10) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => store[k] ?? null, setProperty: (k, v) => { store[k] = v }, getProperties: () => store, deleteProperty: (k) => { delete store[k] } }) },
  CacheService: { getScriptCache: () => ({ get: () => null, put() {}, remove() {} }) },
  MailApp: { sendEmail: (m) => mails.push(m) }, Session: { getEffectiveUser: () => ({ getEmail: () => 'a@b.c' }) },
  UrlFetchApp: { fetch: (url) => {
    const n = /mireld/.test(url) ? 'MIRELD' : /kios/.test(url) ? 'KIOS' : 'AFIQ'
    if (/\/models$/.test(url)) return res(200, { data: [{ id: 'glm-5.3' }, { id: 'glm-5.3-flash' }, { id: 'gpt-5-vision' }] })
    asked.push(n); return res(...reply[n])
  } },
}
vm.createContext(ctx)
vm.runInContext(fs.readFileSync(new URL('../apps-script/Code.gs', import.meta.url), 'utf8'), ctx)
ctx.readSettings = () => ({}); ctx.readTab = () => []; ctx.githubRuns = () => ({ runs: [] }); ctx.adminEmails = () => ['admin@example.com']; ctx.sightVerdict = () => null
Object.assign(store, { MIRELD_API_KEY: 'x', AFIQ_API_KEY: 'x', KIOS_API_KEY: 'x', hb_whatsapp: JSON.stringify({ ts: new Date().toISOString(), state: 'CONNECTED' }) })

for (const c of cases) {
  assert.equal(ctx.eventLastDay(c.e), c.last, `Code.gs: ${c.name}`)
  assert.equal(eventLastDay(c.e), c.last, `page: ${c.name}`)
  if (!c.last) continue
  const over = Date.parse(`${c.last}T00:00:00+08:00`) + 864e5
  for (const f of [ctx.eventPast, eventPast]) { assert.equal(f(c.e, over - 1000), false, `${c.name}: still on, last evening`); assert.equal(f(c.e, over), true, `${c.name}: gone at midnight`) }
}
assert.match(fmtEventDates(cases[1].e), /14 Dec 2026 – 16 Dec 2026/)
assert.match(icsText({ ...cases[1].e, id: 'E' }), /DTSTART;VALUE=DATE:20261214\r\nDTEND;VALUE=DATE:20261217/)
assert.match(icsText({ ...cases[0].e, id: 'E' }), /DTSTART;VALUE=DATE:20261219\r\nDTEND;VALUE=DATE:20261220/)

// ---- the AI check ----
const ok = [200, { choices: [{ message: { content: '' } }] }]
const quota = [429, '{"error":{"type":"insufficient_quota","message":"Token quota exhausted."}}'], busy = [429, '{"error":{"message":"Service temporarily unavailable","type":"rate_limit_error"}}']
const ageAll = (min) => Object.keys(store).filter((k) => k.startsWith('talk_')).forEach((k) => { const s = JSON.parse(store[k]); s.at = new Date(Date.now() - min * 6e4).toISOString(); store[k] = JSON.stringify(s) })
const tick = (r) => { reply = r; ageAll(400); ctx.tickWatch() }
tick({ MIRELD: ok, AFIQ: ok, KIOS: ok })
assert.equal(mails.length, 0, 'all answer: no mail')
assert.equal(ctx.aiStatus().providers.MIRELD.answers, true, 'an empty but accepted reply counts as an answer')
const n0 = asked.length; ctx.tickWatch(); assert.equal(asked.length, n0, 'an AI that answers is not asked again within the hour')
tick({ MIRELD: quota, AFIQ: ok, KIOS: ok })
const st = ctx.aiStatus().providers.MIRELD
assert.deepEqual([st.reachable, st.answers, st.problem], [true, false, 'quota'], 'lists its models, refuses questions')
assert.equal(mails.length, 0, 'one failed check is not mailed')
tick({ MIRELD: quota, AFIQ: busy, KIOS: ok })
assert.equal(mails.length, 1); assert.match(mails[0].body, /Wanshah 2 \(MIRELD\) has no quota left/); assert.match(mails[0].body, /NEITHER text AI answers/)
tick({ MIRELD: quota, AFIQ: busy, KIOS: ok }); assert.equal(mails.length, 1, 'mailed once; a busy gateway waits for a third check')
tick({ MIRELD: quota, AFIQ: busy, KIOS: ok }); assert.equal(mails.length, 2); assert.match(mails[1].body, /Wanshah 1 \(AFIQ\) answers "too many requests"/)
tick({ MIRELD: ok, AFIQ: ok, KIOS: ok }); assert.equal(mails.length, 3); assert.match(mails[2].body, /FIXED: Wanshah 1 \(AFIQ\)[\s\S]*FIXED: Wanshah 2 \(MIRELD\)/)
console.log(`rules ok: ${cases.length} event cases in Code.gs and the page, AI check and its mails`)
