// "Add to calendar" for one event: a small .ics file made in the browser (Wan, 12 Dec 2026).
// An event whose start is midnight in Malaysia is an all-day entry; any other start is a timed one that
// lasts until date_end, or two hours when no end is given. An event over several days is an all-day entry too.
import { eventLastDay } from './util.js'

const MYT_MS = 8 * 3600 * 1000
const pad = (n) => String(n).padStart(2, '0')
const esc = (s) => String(s || '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/([,;])/g, '\\$1')
const utc = (ms) => { const d = new Date(ms); return `${d.getUTCFullYear()}${pad(d.getUTCMonth() + 1)}${pad(d.getUTCDate())}T${pad(d.getUTCHours())}${pad(d.getUTCMinutes())}00Z` }
const day = (ms) => { const d = new Date(ms + MYT_MS); return `${d.getUTCFullYear()}${pad(d.getUTCMonth() + 1)}${pad(d.getUTCDate())}` }
// Lines longer than 75 octets are folded (RFC 5545); cut on characters, 60 at a time, which stays inside it.
const fold = (l) => l.match(/.{1,60}/gu).join('\r\n ')

export function icsText(e) {
  const start = Date.parse(e.date_start)
  if (!start) return ''
  // The same last day the page shows: a year calendar with no end printed runs to 31 December.
  const last = eventLastDay(e), end = Date.parse(e.date_end) || (last ? Date.parse(`${last}T00:00:00+08:00`) : NaN)
  const m = new Date(start + MYT_MS), allDay = (m.getUTCHours() === 0 && m.getUTCMinutes() === 0) || end - start > 24 * 3600 * 1000
  const when = allDay
    ? [`DTSTART;VALUE=DATE:${day(start)}`, `DTEND;VALUE=DATE:${day((end > start ? end : start) + 24 * 3600 * 1000)}`]
    : [`DTSTART:${utc(start)}`, `DTEND:${utc(end > start ? end : start + 2 * 3600 * 1000)}`]
  const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Malaysian Halal Practitioners Hub//EN', 'CALSCALE:GREGORIAN', 'BEGIN:VEVENT',
    `UID:${esc(e.id || start)}@halalexecutive.kkmhalalconsultant.com`, `DTSTAMP:${utc(Date.now())}`, ...when,
    `SUMMARY:${esc(e.title)}`, e.venue && `LOCATION:${esc(e.venue)}`,
    `DESCRIPTION:${esc([e.description, e.link].filter(Boolean).join('\n\n').slice(0, 900))}`, e.link && `URL:${esc(e.link).replace(/\\([,;])/g, '$1')}`,
    'END:VEVENT', 'END:VCALENDAR']
  return lines.filter(Boolean).map(fold).join('\r\n') + '\r\n'
}

export function downloadIcs(e) {
  const text = icsText(e)
  if (!text) return false
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/calendar;charset=utf-8' }))
  a.download = `${String(e.title || 'event').replace(/[^\w\- ]+/g, '').trim().slice(0, 60) || 'event'}.ics`
  document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 4000)
  return true
}
