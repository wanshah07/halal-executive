import { useEffect, useState } from 'react'
import Segment from '../components/Segment'
import CategoryFilter, { catChip } from '../components/CategoryFilter'
import { t } from '../lib/i18n'
import { fmtDate } from '../lib/util'
import { loadAnswers, loadAllAnswers, sendFeedback, votedOn } from '../lib/api'
import Cover from '../components/Cover'
import { MessagesSquare } from '../components/Icon'

// "Was this helpful?" under an open answer: one vote per browser per answer, a count on the server.
function Helpful({ id, lang }) {
  const [v, setV] = useState(() => votedOn(id))
  const vote = (x) => { setV(x); sendFeedback(id, x) }
  if (v) return <div className="mt-2 text-xs text-ink-600" role="status">{t(lang, 'fb_thanks')}</div>
  return (
    <div className="mt-2 flex items-center gap-2 text-xs text-ink-600">
      <span>{t(lang, 'fb_ask')}</span>
      <button type="button" className="rounded-full border border-line px-2.5 py-1 hover:bg-paper" onClick={() => vote('up')}>{t(lang, 'fb_yes')}</button>
      <button type="button" className="rounded-full border border-line px-2.5 py-1 hover:bg-paper" onClick={() => vote('down')}>{t(lang, 'fb_no')}</button>
    </div>
  )
}

export default function FAQ({ lang, data, focusId, focusKey, sub }) {
  const [cat, setCat] = useState(sub || 'all')
  useEffect(() => { if (!focusId) setCat(sub || 'all') }, [sub])
  const [mode, setMode] = useState('formal')
  const [open, setOpen] = useState(focusId || null)
  // A question clicked on the Overview: open it and bring it to the middle of
  // the screen, in card or table view, waiting for the list to render (the
  // page loads on demand). Clicking the same question again does it again.
  useEffect(() => {
    if (!focusId) return
    setOpen(focusId); setCat('all')
    let tries = 0, timer
    const go = () => {
      const el = document.getElementById(`faq-${focusId}`) || document.getElementById(`row-${focusId}`)
      if (el) { el.scrollIntoView({ block: 'center', behavior: 'smooth' }); el.classList.add('ring-2', 'ring-brand-300'); return }
      if (++tries < 40) timer = setTimeout(go, 75)
    }
    timer = setTimeout(go, 30)
    return () => clearTimeout(timer)
  }, [focusId, focusKey])
  const rows = (data.faq || []).filter((f) => f.status !== 'hidden' && (cat === 'all' || f.category === cat))
  const q = (f) => (lang === 'bm' ? f.question_bm || f.question_en : f.question_en || f.question_bm)
  const a = (f) => f[`answer_${mode}_${lang}`] || f[`answer_formal_${lang}`] || f.answer_formal_en
  // Answer texts of the deploy's snapshot come in chunks (lib/api.js): fetch
  // the ones the rows on screen need, then the rest while the reader reads, so
  // paging and filtering do not wait. A row whose text is not here yet shows
  // grey lines in its place.
  const shown = (list) => loadAnswers(data, list).then(() => {
    const later = window.requestIdleCallback || ((fn) => setTimeout(fn, 1500))
    later(() => loadAllAnswers(data))
  })
  const pending = (f) => !('answer_formal_en' in f)
  const ansLines = <span className="block space-y-1.5 mt-2.5" aria-hidden="true"><span className="block h-3 rounded bg-line/70 animate-pulse" /><span className="block h-3 w-4/5 rounded bg-line/70 animate-pulse" /></span>
  const filters = (
    <>
      <CategoryFilter lang={lang} value={cat} onChange={setCat} />
      <div className="seg">
        {['formal', 'layman'].map((m) => <button key={m} onClick={() => setMode(m)} className={`px-3 py-1.5 ${mode === m ? 'bg-ink-900 text-white' : 'bg-white text-ink-600 hover:bg-paper'}`}>{t(lang, m)}</button>)}
      </div>
    </>
  )
  return (
    <div>
    <div className="card p-3 mb-4 text-xs text-ink-600 bg-amber-50 border-amber-200"><b>{t(lang, 'disclaimer_title')}.</b> {t(lang, 'disclaimer_faq')}</div>
    <Segment id="faq" onShown={shown} focusId={focusId} focusKey={focusKey} lang={lang} title={t(lang, 'faq')} rows={rows} filters={filters}
      columns={[
        { key: 'category', label: t(lang, 'category'), render: (f) => catChip(f.category, lang) },
        { key: 'subcategory', label: 'Topic' },
        { key: 'q', label: t(lang, 'question'), render: q },
        { key: 'a', label: t(lang, 'answer'), render: (f) => (pending(f) ? ansLines : <span className="whitespace-pre-wrap">{a(f)}</span>) },
        { key: 'updated_at', label: t(lang, 'updated'), render: (f) => fmtDate(f.updated_at, lang) },
      ]}
      renderCard={(f) => (
        <article key={f.id} id={`faq-${f.id}`} className={`card overflow-hidden ${open === f.id ? 'ring-2 ring-brand-300' : ''}`}>
          <Cover icon={MessagesSquare} category={f.category} label={f.subcategory || t(lang, 'faq')} lang={lang} />
          <div className="p-4">
          <div className="flex items-center justify-between gap-2 mb-2">{catChip(f.category, lang)}<span className="text-xs text-ink-400">{f.subcategory}</span></div>
          <button className="text-left font-semibold leading-snug" onClick={() => setOpen(open === f.id ? null : f.id)}>{q(f)}</button>
          {pending(f) && ansLines}
          {!pending(f) && (open === f.id) && <p className="mt-2 text-sm whitespace-pre-wrap text-ink-900">{a(f)}</p>}
          {!pending(f) && open === f.id && <Helpful id={f.id} lang={lang} />}
          {!pending(f) && open !== f.id && <p className="mt-2 text-sm text-ink-600 line-clamp-3">{a(f)}</p>}
          <div className="mt-1 text-xs text-ink-400 text-right">{t(lang, 'updated')} {fmtDate(f.updated_at, lang)}</div>
          </div>
        </article>
      )} />
    </div>
  )
}
