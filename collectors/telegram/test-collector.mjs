// Runs the real collector against a fake Telegram and a fake Apps Script:  node test-collector.mjs
import assert from 'node:assert'
import http from 'node:http'
import fs from 'node:fs'
import { spawn } from 'node:child_process'
const state = new URL('./state-uji.json', import.meta.url), env = new URL('../.env.uji', import.meta.url)
for (const f of [state, env]) if (fs.existsSync(f)) throw new Error(`${f.pathname} exists: this test would overwrite it`)
const rows = [], beats = [], sent = [], offsets = []; let asked = 0
const body = async (q) => { let s = ''; for await (const c of q) s += c; return s ? JSON.parse(s) : {} }
const group = { id: -100, type: 'supergroup', title: 'Group' }, me = { id: 7, type: 'private' }, date = 1767000000
const updates = [
  { update_id: 1, message: { message_id: 1, chat: group, from: { id: 5 }, date, text: 'hello' } },
  { update_id: 2, message: { message_id: 2, chat: group, from: { id: 5 }, date, caption: 'poster', photo: [{ file_id: 's' }, { file_id: 'big', file_unique_id: 'u', file_size: 4 }] } },
  { update_id: 3, message: { message_id: 3, chat: { id: -999, type: 'group', title: 'Other' }, from: { id: 5 }, date, text: 'other group' } },
  { update_id: 4, message: { message_id: 4, chat: { id: 8, type: 'private' }, from: { id: 8 }, date, text: 'stranger' } },
  { update_id: 5, message: { message_id: 5, chat: me, from: { id: 7 }, date: date + 50, forward_origin: { date, chat: { title: 'Halal news' } }, text: 'forwarded' } },
]
const srv = http.createServer(async (q, r) => {
  const say = (o, code = 200) => { r.writeHead(code, { 'Content-Type': 'application/json' }); r.end(JSON.stringify(o)) }
  const b = await body(q)
  if (q.url === '/sheet') {
    if (b.action === 'heartbeat') { beats.push(b); return say({ ok: true }) }
    assert.equal(b.token, 'collector-key'); rows.push(...b.rows); return say({ ok: true })
  }
  if (q.url.startsWith('/file/')) { assert.equal(q.url, '/file/bot1:abc/photos/p.jpg'); return r.end('JPEG') }
  const m = q.url.split('/').pop()
  if (m === 'getMe') return say({ ok: true, result: { username: 'uji' } })
  if (m === 'getChat') return say({ ok: true, result: group })
  if (m === 'getFile') { assert.equal(b.file_id, 'big'); return say({ ok: true, result: { file_path: 'photos/p.jpg' } }) }
  if (m === 'sendMessage') { sent.push(b); return say({ ok: true, result: {} }) }
  if (m === 'getUpdates') {
    offsets.push(b.offset); asked++
    if (asked === 1) return say({ ok: false, error_code: 429, description: 'slow down', parameters: { retry_after: 1 } }, 429)
    const u = updates.filter((x) => x.update_id >= b.offset)
    if (u.length) return say({ ok: true, result: u })
    return setTimeout(() => say({ ok: true, result: [] }), 300)
  }
  return say({ ok: true, result: true })
}).listen(0, async () => {
  const at = `http://127.0.0.1:${srv.address().port}`
  fs.writeFileSync(env, `TELEGRAM_BOT_TOKEN=1:abc\nTELEGRAM_CHAT_ID=-100\nTELEGRAM_ALLOWED_USERS=7\nHE_API_URL=${at}/sheet\nHE_INGEST_TOKEN=collector-key\n`)
  let out = ''
  const p = spawn('node', ['collect.js'], { cwd: new URL('.', import.meta.url), env: { ...process.env, HE_BOT: 'uji', HE_SALT: 'a-test-salt', TELEGRAM_API_BASE: at, HE_API_URL: `${at}/sheet`, HE_INGEST_TOKEN: 'collector-key', NO_PROXY: '127.0.0.1' } })
  p.stdout.on('data', (d) => { out += d }); p.stderr.on('data', (d) => { out += d })
  const ended = new Promise((res) => p.on('exit', res))
  try {
    for (let i = 0; i < 80 && !(rows.length >= 3 && offsets.at(-1) === 6); i++) await new Promise((res) => setTimeout(res, 100))
    assert.deepEqual(rows.map((x) => x.msg_id), ['-100:1', '-100:2', '7:5'], out)
    assert.equal(Buffer.from(rows[1].attachments[0].b64, 'base64').toString(), 'JPEG')
    assert.equal(rows[2].group, 'Halal news'); assert.equal(rows[2].ts, new Date(date * 1000).toISOString())
    assert.ok(sent.some((x) => x.chat_id === 8 && /only takes files from its owner/.test(x.text)) && sent.some((x) => x.chat_id === 7 && /Received/.test(x.text)))
    assert.equal(offsets.at(-1), 6); assert.equal(beats[0].state, 'CONNECTED'); assert.equal(beats[0].source, 'telegramuji')
    assert.ok(!out.includes('1:abc'), 'the bot token must never be printed')
    p.kill('SIGTERM'); assert.equal(await ended, 0)
    console.log('telegram ok: group text and picture, forwarded message, strangers refused, retry after 429, check-in, clean stop')
  } finally { p.kill('SIGKILL'); fs.rmSync(state, { force: true }); fs.rmSync(env, { force: true }); srv.close(); srv.closeAllConnections() }
})
