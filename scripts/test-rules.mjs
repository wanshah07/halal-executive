// Runs in CI (check.yml): the event rule is the same in Code.gs, the page and the pipeline, and Code.gs tells an AI
// that answers from one that only lists its models. node scripts/test-rules.mjs
import fs from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
import { eventLastDay, eventPast, fmtEventDates } from '../src/lib/util.js'
import { icsText } from '../src/lib/ics.js'

const cases = JSON.parse(fs.readFileSync(new URL('../pipeline/event_day_cases.json', import.meta.url)))
const store = {}, mails = []
let reply = {}, cache = {}, cacheOn = false, models = [{ id: 'glm-5.3' }, { id: 'glm-5.3-flash' }, { id: 'gpt-5-vision' }], sent = null
const res = (code, body) => ({ getResponseCode: () => code, getContentText: () => (typeof body === 'string' ? body : JSON.stringify(body)) })
const asked = []
const ctx = {
  console, URL, Logger: { log() {} }, ScriptApp: {}, DriveApp: {}, SpreadsheetApp: {}, ContentService: {},
  Utilities: { DigestAlgorithm: {}, newBlob: (x) => ({ getBytes: () => [...String(x)].map((c) => c.charCodeAt(0)) }), computeDigest: (a, b) => { const o = Array(32).fill(7); b.forEach((x, i) => { o[i % 32] = (o[i % 32] * 31 + x) & 255 }); return o }, formatDate: (d) => new Date(d.getTime() + 8 * 36e5).toISOString().slice(0, 10) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: (k) => store[k] ?? null, setProperty: (k, v) => { store[k] = v }, getProperties: () => store, deleteProperty: (k) => { delete store[k] } }) },
  CacheService: { getScriptCache: () => ({ get: (k) => (cacheOn && cache[k]) || null, put(k, v) { cache[k] = v }, remove() {}, removeAll() {} }) },
  MailApp: { sendEmail: (m) => mails.push(m) }, Session: { getEffectiveUser: () => ({ getEmail: () => 'a@b.c' }) },
  UrlFetchApp: { fetch: (url, o) => {
    const n = /mireld/.test(url) ? 'MIRELD' : /kios/.test(url) ? 'KIOS' : 'AFIQ'
    if (/\/models$/.test(url)) return res(200, { data: models })
    sent = JSON.parse(o.payload); asked.push(n); return res(...reply[n])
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

// ---- Wanshah 3 as the text backup ----
const said = (x) => [200, { choices: [{ message: { content: x }, finish_reason: 'stop' }] }], ask = [{ role: 'user', content: 'soalan' }]
const count = (f) => { asked.length = 0; const r = f(); return [r, asked.join(',')] }
reply = { MIRELD: quota, AFIQ: said('from AFIQ'), KIOS: said('from KIOS') }
assert.equal(ctx.complete(ask).text, 'from AFIQ', 'one text AI is enough')
let [r, who] = count(() => ctx.complete(ask)); assert.ok(!who.includes('KIOS'), 'Wanshah 3 is not asked while a text AI answers')
reply = { MIRELD: quota, AFIQ: busy, KIOS: said('{"a":1}') }
r = ctx.complete(ask, { json: true }); assert.deepEqual([r.provider, r.json.a], ['KIOS', 1])
assert.equal(ctx.backupState().n, 1)
ctx.readSettings = () => ({ llm_backup: 'false' }); assert.throws(() => ctx.complete(ask), /backup is off/)
ctx.readSettings = () => ({ llm_mode: 'AFIQ', llm_strict: 'true' }); assert.throws(() => ctx.complete(ask), /both providers failed: AFIQ[^|]*$/, '"only this one" means nobody else')
ctx.readSettings = () => ({})
store.KIOS_TEXT_DAILY = '4'
ctx.PUBLIC_CALL = true; ctx.complete(ask); assert.throws(() => ctx.complete(ask), /daily limit/, 'visitors get half'); ctx.PUBLIC_CALL = false
ctx.complete(ask); assert.equal(ctx.llmBackup({ messages: ask, opts: { max_tokens: 16, exact: true } }).provider, 'KIOS'); assert.throws(() => ctx.complete(ask), /daily limit/)
assert.deepEqual([ctx.llmConfigGet().backup, ctx.llmConfigGet().backup_used, ctx.llmConfigGet().backup_max], [true, 4, 4])
store.kios_text_day = JSON.stringify({ day: '2026-01-01', n: 99 }); assert.equal(ctx.backupState().n, 0, 'a new day starts from zero')
mails.length = 0
for (let i = 0; i < 3; i++) tick({ MIRELD: quota, AFIQ: busy, KIOS: ok })
assert.match(mails.map((m) => m.body).join('\n'), /Wanshah 3 answers text as the backup, at most 4 times/)

// ---- Another KIOS key: other models, nothing remembered from the old one (22 Dec 2026) ----
cacheOn = true; cache = {}
models = [{ id: 'gpt-6-sol' }, { id: 'gpt-image-2' }]; ctx.VISION_OK = /sol|qwen/
assert.equal(ctx.kiosModel('vision'), 'gpt-6-sol')
models = [{ id: 'agnes-3.0-flash' }, { id: 'qwen4-35b' }]
assert.equal(ctx.kiosModel('vision'), 'gpt-6-sol', 'same key: remembered')
store.KIOS_API_KEY = 'another'; assert.equal(ctx.kiosModel('vision'), 'qwen4-35b', 'another key: asked again')
const kc = ctx.kiosConfig(true)
assert.deepEqual([[...kc.vision_models], [...kc.image_models]], [['qwen4-35b', 'agnes-3.0-flash'], []], 'every chat model can be chosen for reading; no chat model for making pictures')
cacheOn = false
// a verdict given to the old key is asked again at once
store.talk_KIOS = JSON.stringify({ ok: true, at: new Date().toISOString(), since: 'x', tag: 'old|' }); reply.KIOS = [404, 'model_not_found']
assert.equal(ctx.talkCheck('KIOS').ok, false)
// ---- The tests in Admin: reads the picture, keeps to its instructions ----
reply.KIOS = said('SIJIL 7391'); assert.equal(ctx.kiosTest({ kind: 'vision', model: 'agnes-3.0-flash' }).works, true)
reply.KIOS = said('Red'); assert.equal(ctx.kiosTest({ kind: 'vision' }).why, 'novision'); delete store.vision_ok_KIOS; assert.equal(ctx.kiosSees(), false)
reply.KIOS = said('SIJIL 7391'); assert.equal(ctx.kiosSees(), false, 'the no is remembered'); store.vision_ok_KIOS = JSON.stringify({ ok: false, t: Date.now(), m: 'other-model' }); assert.equal(ctx.kiosSees(), true, 'but only for that model')
reply.KIOS = said('{"fruit":"MANGGIS"}'); assert.equal(ctx.kiosTest({ kind: 'text' }).works, true); assert.equal(sent.messages[0].role, 'system')
reply.KIOS = said('Kuala Lumpur'); assert.equal(ctx.kiosTest({ kind: 'text' }).why, 'norules')
reply.AFIQ = said('Kuala Lumpur'); assert.equal(ctx.llmTest({ provider: 'AFIQ', model: 'glm-5.3' }).why, 'norules')
reply.AFIQ = said('{"fruit":"MANGGIS"}'); assert.equal(ctx.llmTest({ provider: 'AFIQ', model: 'glm-5.3' }).works, true)
assert.equal(ctx.llmFail(new Error('KIOS HTTP 400: Model agnes-3.0-flash is a chat model. Use /v1/chat/completions')).why, 'nomodel')

// ---- A gateway that throws the system message away: the rules go into the question ----
let lose = true
const hear = (m) => m.filter((x) => !lose || x.role !== 'system').map((x) => (typeof x.content === 'string' ? x.content : JSON.stringify(x.content))).join('\n')
reply = new Proxy({}, { get: () => { const h = hear(sent.messages); return said(/MANGGIS/.test(h) ? '{"fruit":"MANGGIS"}' : /RULES HERE/.test(h) ? 'by the rules' : 'as I like') } })
store.rules_seen = '{}'
const job = [{ role: 'system', content: 'RULES HERE' }, { role: 'user', content: 'soalan' }]
assert.equal(ctx.complete(job).text, 'by the rules'); assert.deepEqual(sent.messages.map((m) => m.role), ['user'])
asked.length = 0; ctx.callProvider('AFIQ', job, {}); ctx.callProvider('AFIQ', job, {}); assert.ok(asked.length <= 4, 'the verdict is remembered')
assert.equal(ctx.kiosBackup(job, {}).text, 'by the rules')
assert.equal(ctx.kiosVision({ system: 'RULES HERE', prompt: 'p', url: 'data:x' }).text, 'by the rules'); assert.equal(sent.messages[0].content.length, 3)
assert.equal(ctx.kiosTest({ kind: 'text' }).works, true); assert.equal(ctx.llmTest({ provider: 'AFIQ', model: 'glm-5.3' }).works, true)
lose = false; store.rules_seen = '{}'
assert.equal(ctx.complete(job).text, 'by the rules'); asked.length = 0; ctx.complete(job); assert.equal(sent.messages[0].role, 'system', 'a model that sees its rules is sent nothing different')

// ---- The quick model is down, the main one works: no handover to another AI ----
ctx.readSettings = () => ({ llm_model_AFIQ: 'main-m', llm_fast_AFIQ: 'quick-m' }); ctx.nextProvider = () => 'AFIQ'
reply = new Proxy({}, { get: (_, n) => (n === 'AFIQ' && sent.model === 'main-m' ? said('main answered') : busy) })
r = ctx.complete(ask, { fast: true }); assert.deepEqual([r.provider, r.model, r.text], ['AFIQ', 'main-m', 'main answered'])
assert.deepEqual(Object.keys(ctx.noModel({ ok: true, provider: 'AFIQ', model: 'main-m' })), ['ok', 'provider'])

// ---- All the room went on thinking: the same AI is asked again with twice as much; a reader never sees a gateway's words ----
const room = []
reply = new Proxy({}, { get: (_, n) => { if (n !== 'AFIQ' || sent.model !== 'main-m') return busy; room.push(sent.max_tokens); return room.length === 1 ? [200, { choices: [{ message: { content: '' }, finish_reason: 'length' }] }] : said('second try') } })
r = ctx.complete(ask, { fast: true, whole: true, max_tokens: 1500 }); assert.deepEqual([r.text, ...room], ['second try', 1500, 3000])
assert.ok(!/MIRELD|AFIQ|KIOS|HTTP/.test(ctx.aiSorry('bm') + ctx.aiSorry('en')))
// ---- The public feed carries named columns only, and Code.gs and the snapshot name the same ones (26 Dec 2026) ----
const py = fs.readFileSync(new URL('../.github/scrub_feed.py', import.meta.url), 'utf8')
const stamps = /^STAMPS = "(.*)"/m.exec(py)[1]
const pyFields = Object.fromEntries([...py.matchAll(/^ {4}"(\w+)": "([^"]*)"( \+ STAMPS)?,$/gm)].map((m) => [m[1], (m[2] + (m[3] ? stamps : '')).trim().split(/\s+/).sort()]))
assert.deepEqual(pyFields, Object.fromEntries(Object.entries(ctx.PUBLIC_FIELDS).map(([k, v]) => [k, [...v].sort()])))
const secret = { notes: 'from:admin someone@example.com', source: 'telegram--100123:9', source_msg_id: 'telegram-1:2', sender_hash: 'h', source_refs: 'x', verify_notes: '["p"]', added_by: 'someone@example.com', error: 'SECRET', drive_file_id: 'SECRET' }
const tabs = { Documents: { id: 'DOC-1', title: 'Pekeliling', kind: 'circular', status: 'current' }, Events: { id: 'EV-1', title: 'Kursus', status: 'published', date_start: '2099-01-01' }, Vacancies: { id: 'VAC-1', title: 'Eksekutif Halal', status: 'published', created_at: new Date().toISOString() },
  FAQ: { id: 'FAQ-1', question_en: 'Q', status: 'published' }, References: { id: 'REF-1', title: 'MPPHM', status: 'indexed' }, Runs: { ts: new Date().toISOString(), job: 'news', ok: true } }
ctx.readTab = (n) => (tabs[n] ? [{ ...secret, ...tabs[n] }] : n === 'News' ? [{ id: 'N-1', title: 'T', source: 'Bernama' }] : []); ctx.rawStats = () => ({}); ctx.vacancyOver = () => false; ctx.readSettings = () => ({})
const feed = ctx.publicData(), flat = JSON.stringify(feed)
assert.ok(!/someone@example|telegram-|SECRET/.test(flat), 'no internal column in the public feed')
assert.deepEqual([feed.documents[0].title, feed.events[0].title, feed.vacancies[0].title, feed.faq[0].id, feed.references[0].id, feed.news[0].source], ['Pekeliling', 'Kursus', 'Eksekutif Halal', 'FAQ-1', 'REF-1', 'Bernama'])

// ---- Signing in: wrong codes are counted under the lock, over every address ----
const box = {}, locks = { held: false, seen: 0 }
ctx.CacheService = { getScriptCache: () => ({ get: (k) => { if (/^otp_wrong/.test(k)) { assert.ok(locks.held, 'the counter is read under the lock'); locks.seen++ } return box[k] ?? null }, put: (k, v) => { box[k] = v }, remove: (k) => { delete box[k] } }) }
ctx.LockService = { getScriptLock: () => ({ tryLock: () => { assert.equal(locks.held, false); locks.held = true; return true }, releaseLock: () => { locks.held = false } }) }
let uid = 0; ctx.Utilities.getUuid = () => String(++uid).padStart(32, '0')
box['otp_a@b.c'] = '123456|0'
assert.equal(ctx.loginVerify('a@b.c', '000000').error, ctx.loginVerify('nobody@b.c', '000000').error, 'the answer does not tell which e-mail is registered')
assert.equal(box['otp_a@b.c'], '123456|1'); assert.ok(locks.seen > 0 && !locks.held)
assert.equal(ctx.loginVerify('A@b.c ', ' 123456').ok, true); assert.equal(ctx.loginVerify('a@b.c', '123456').ok, false, 'a code works once')
box['otp_a@b.c'] = '123456|0'; for (let i = 0; i < 5; i++) ctx.loginVerify('a@b.c', '1'); assert.equal(box['otp_a@b.c'], undefined, 'five wrong codes end it')
for (let i = 0; i < 40; i++) { box['otp_a@b.c'] = '123456|0'; ctx.loginVerify('a@b.c', '1') }
box['otp_a@b.c'] = '123456|0'; assert.equal(ctx.loginVerify('a@b.c', '123456').ok, false, 'after 30 wrong codes in an hour nothing is accepted')

// ---- Only a file of this app may be copied to a public poster ----
ctx.DriveApp = { getFileById: () => ({ getMimeType: () => 'image/png', getParents: () => ({ hasNext: () => false }) }) }
assert.throws(() => ctx.posterFromDrive('someone-elses-file'), /outside the Halal Executive/)

// ---- The timer starts only the lanes that have work, and both every 6 hours ----
assert.deepEqual([...ctx.lanesToRun({ new: 0, files_waiting: 0 }, false)], [])
assert.deepEqual([...ctx.lanesToRun({ new: 3, files_waiting: 3 }, false)], ['uploads'])
assert.deepEqual([...ctx.lanesToRun({ new: 3, files_waiting: 0 }, false)], ['process_whatsapp'])
assert.deepEqual([...ctx.lanesToRun({ new: 0 }, true)], ['process_whatsapp', 'uploads'])

// ---- A reader's status says whether a robot works, never which model or gateway ----
{
  const real = ctx.aiStatus
  ctx.aiStatus = () => ({ ok: true, checked_at: 'now', mode: 'auto', providers: { AFIQ: { name: 'Wanshah 1', provider: 'AFIQ', host: 'gate.example', key: true, reachable: true, answers: false, problem: 'HTTP 401', model: 'glm', fast_model: 'glm-q', last_model: 'glm', sees: true }, KIOS: { name: 'Wanshah 3', role: 'image', key: true, reachable: true, fast_model: 'img-2' } } })
  const pub = JSON.parse(JSON.stringify(ctx.publicStatus()))
  assert.ok(!/gate\.example|glm|img-2|401/.test(JSON.stringify(pub)))
  assert.equal(pub.providers.AFIQ.answers, false); assert.equal(pub.providers.KIOS.makes, true); assert.equal(pub.providers.AFIQ.makes, false)
  ctx.aiStatus = real
}
console.log(`rules ok: ${cases.length} event cases in Code.gs and the page, AI check and its mails, Wanshah 3 backup, new key and model tests, lost rules, quick model down, public columns, sign-in`)
