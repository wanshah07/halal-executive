// Every date on the site is Malaysia time, wherever the reader is.
const MYT = 'Asia/Kuala_Lumpur'
export const fmtDate = (iso, lang = 'en') => {
  if (!iso) return '—'
  // A bare year ("2020", or 2020 once the Sheet turns it into a number) is an
  // edition year, not a timestamp.
  if (/^\d{4}$/.test(String(iso).trim())) return String(iso).trim()
  const d = new Date(iso)
  if (isNaN(d)) return String(iso)
  return d.toLocaleDateString(lang === 'bm' ? 'ms-MY' : 'en-MY', { year: 'numeric', month: 'short', day: 'numeric', timeZone: MYT })
}
export const fmtDateTime = (iso, lang = 'en') => {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return String(iso)
  // A date with no time (midnight Malaysia time) reads "21 Oct 2026", not "12:00 am".
  if (((d.getTime() / 60000 + 480) % 1440 + 1440) % 1440 === 0) return fmtDate(iso, lang)
  return d.toLocaleString(lang === 'bm' ? 'ms-MY' : 'en-MY', { dateStyle: 'medium', timeStyle: 'short', timeZone: MYT })
}
export const hoursLeft = (iso) => Math.max(0, Math.round((Date.parse(iso) - Date.now()) / 36e5))
export const daysAgo = (iso) => (Date.now() - Date.parse(iso)) / 864e5
export const count = (arr, key) => arr.reduce((m, x) => { const k = x[key] || '—'; m[k] = (m[k] || 0) + 1; return m }, {})
export const toCSV = (rows) => {
  if (!rows.length) return ''
  const cols = Object.keys(rows[0])
  const esc = (v) => { let c = String(v ?? ''); if (/^[=+\-@\t\r]/.test(c)) c = "'" + c; return `"${c.replace(/"/g, '""')}"` }
  return [cols.join(','), ...rows.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n')
}
export const download = (name, text, type = 'text/csv') => {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([text], { type }))
  a.download = name
  a.click()
}

// When a row was uploaded and when it was published (Wan, 18 Oct 2026). The
// Sheet now stamps both (created_at, published_at); rows from before that fall
// back to the best moment they carry: the file's received/added/fetched time,
// the time inside a hand-made id (EV-M261016011450 is 16 Oct 2026 01:14:50 MYT),
// then the last update.
const LIVE = ['published', 'current', 'indexed']
const idStamp = (r) => { const m = /-M?(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})$/.exec(String((r && r.id) || '')); return m ? `20${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:${m[6]}+08:00` : '' }
export const uploadedAt = (r) => (r && (r.created_at || r.received_at || r.added_at || r.fetched_at || idStamp(r) || r.updated_at)) || ''
export const publishedAt = (r) => (r && (r.published_at || r.indexed_at || (LIVE.includes(r.status) ? r.updated_at || uploadedAt(r) : ''))) || ''

// ---- When an event or a vacancy is over (mirrors Code.gs, Malaysia time) ----
// Events go the moment their LAST day is over (Wan, 22 Dec 2026; a one-day event right after its day); vacancies 5
// working days (Mon-Fri) after they appeared, or a day after the closing date when
// that comes first. Code.gs deletes them for good on its 30-minute timer; these
// keep a copy the page saved earlier from showing them in the meantime.
const mytParts = (ms) => { const p = new Intl.DateTimeFormat('en-GB', { timeZone: MYT, year: 'numeric', month: '2-digit', day: '2-digit', weekday: 'short' }).formatToParts(new Date(ms)).reduce((a, x) => { a[x.type] = x.value; return a }, {}); return { ymd: `${p.year}-${p.month}-${p.day}`, dow: { Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[p.weekday] } }
const dayFirst = (v) => { const m = String(v || '').match(/^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})/); return m ? `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}` : '' }
const dayMyt = (v) => (!v ? '' : dayFirst(v) || (isNaN(Date.parse(v)) ? '' : mytParts(Date.parse(v)).ymd))
const CALENDAR = /\b(calendar|schedule|kalendar|jadual|takwim)\b/i
const MONTH = /\b(jan(uary|uari)?|feb(ruary|ruari)?|mar(ch)?|mac|apr(il)?|may|mei|june?|jun|july?|julai|aug(ust)?|ogos|sept?(ember)?|oct(ober)?|okt(ober)?|nov(ember)?|dec(ember)?|dis(ember)?)\b/i
export const eventLastDay = (e) => {
  const s = dayMyt(e && e.date_start), x = dayMyt(e && e.date_end)
  if (s && x && x > s && (Date.parse(x) - Date.parse(s)) / 864e5 <= 400) return x
  const title = `${(e && e.title) || ''} ${(e && e.title_bm) || ''}`
  if (s && CALENDAR.test(title) && !MONTH.test(title) && new RegExp(`\\b${s.slice(0, 4)}\\b`).test(title)) return `${s.slice(0, 4)}-12-31`
  return s
}
export const eventPast = (e, now = Date.now()) => {
  const last = eventLastDay(e)
  return !!last && now >= Date.parse(`${last}T00:00:00+08:00`) + 864e5
}
// "14 Dec 2026" for one day, "14 Dec 2026 – 16 Dec 2026" when it runs over several.
export const fmtEventDates = (e, lang = 'en') => {
  const last = eventLastDay(e), start = dayMyt(e.date_start)
  return last && start && last > start ? `${fmtDate(`${start}T00:00:00+08:00`, lang)} – ${fmtDate(`${last}T00:00:00+08:00`, lang)}` : fmtDateTime(e.date_start, lang)
}
export const vacancyExpiry = (v) => {
  let t = Date.parse(v.published_at || v.created_at || v.updated_at || '')
  if (isNaN(t)) return NaN
  while (mytParts(t).dow > 5) t = Date.parse(`${mytParts(t).ymd}T00:00:00+08:00`) + 864e5
  for (let n = 0; n < 5;) { t += 864e5; if (mytParts(t).dow <= 5) n++ }
  return t
}
export const vacancyOver = (v, now = Date.now()) => {
  const c = v.closing_date && (dayFirst(v.closing_date) || (isNaN(Date.parse(v.closing_date)) ? '' : mytParts(Date.parse(v.closing_date)).ymd))
  if (c && now >= Date.parse(`${c}T00:00:00+08:00`) + 864e5) return true
  const x = vacancyExpiry(v)
  return !isNaN(x) && now >= x
}

// Who answered, as a reader sees it: the robot's name, never the gateway or the model behind it (Wan, 22 Dec 2026).
// Admin shows the models.
const ROBOT = { AFIQ: 'Wanshah 1', MIRELD: 'Wanshah 2', KIOS: 'Wanshah 3' }
export const robotName = (provider) => ROBOT[provider] || ''
