import { useState } from 'react'
import { api, type Update } from '../lib/api'
import { AiBadge, Button, ErrorNote, Spinner, timeAgo } from '../lib/ui'

export default function ApprovalCard({ update, teacherId, onDone }: {
  update: Update; teacherId: string; onDone: (u: Update) => void
}) {
  const [text, setText] = useState(update.draftText ?? '')
  const [lang, setLang] = useState(update.lang)
  const [voiceNote, setVoiceNote] = useState(update.lang === 'hi')
  const [busy, setBusy] = useState<null | 'approve' | 'reject' | 'redraft'>(null)
  const [error, setError] = useState<string | null>(null)
  const edited = text.trim() !== (update.draftText ?? '').trim()

  async function run(kind: 'approve' | 'reject' | 'redraft', fn: () => Promise<Update>) {
    setBusy(kind)
    setError(null)
    try {
      const u = await fn()
      if (kind === 'redraft') {
        setText(u.draftText ?? '')
        setLang(u.lang)
      } else {
        onDone(u)
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(null)
    }
  }

  function switchLang(next: 'en' | 'hi') {
    if (next === lang || busy) return
    if (edited && !confirm('Redrafting replaces your edits. Continue?')) return
    void run('redraft', () => api.redraft(update.updateId, next, teacherId))
  }

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <h3 className="font-semibold text-slate-900">{update.studentName}</h3>
        <span className="text-xs text-slate-500">{update.testName} · {timeAgo(update.createdAt)}</span>
        <span className="ml-auto flex items-center gap-2">
          <AiBadge />
          <span className="inline-flex overflow-hidden rounded-lg ring-1 ring-slate-200" role="group" aria-label="Language">
            {(['en', 'hi'] as const).map(l => (
              <button key={l} onClick={() => switchLang(l)} disabled={!!busy}
                className={`px-2.5 py-1 text-xs font-semibold ${lang === l ? 'bg-slate-800 text-white' : 'bg-white text-slate-600 hover:bg-slate-50'}`}>
                {l === 'en' ? 'EN' : 'हि'}
              </button>
            ))}
          </span>
        </span>
      </div>

      <label className="sr-only" htmlFor={`t-${update.updateId}`}>Parent update text</label>
      <textarea id={`t-${update.updateId}`} value={text} onChange={e => setText(e.target.value)}
        rows={6} disabled={busy === 'redraft'}
        className="w-full resize-y rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm leading-relaxed text-slate-800 focus:border-brand-500 focus:bg-white focus:outline-none" />
      {busy === 'redraft' && <p className="mt-1 flex items-center gap-2 text-xs text-violet-700"><Spinner className="h-3 w-3" /> Progress Agent is rewriting…</p>}
      {edited && !busy && <p className="mt-1 text-xs text-amber-700">Edited by you. Parents will see your version.</p>}
      <ErrorNote error={error} />

      <div className="mt-3 flex flex-wrap gap-2">
        <Button disabled={!!busy || !text.trim()}
          onClick={() => run('approve', () => api.approve(update.updateId, text.trim(), teacherId, voiceNote))}>
          {busy === 'approve' ? <Spinner /> : '✓'} {edited ? 'Approve edited' : 'Approve'}
        </Button>
        <Button variant="danger" disabled={!!busy}
          onClick={() => run('reject', () => api.reject(update.updateId, teacherId))}>
          {busy === 'reject' ? <Spinner /> : '✕'} Reject
        </Button>
        <label className="flex items-center gap-1.5 self-center text-xs text-slate-600">
          <input type="checkbox" checked={voiceNote} onChange={e => setVoiceNote(e.target.checked)} className="accent-teal-700" />
          Add voice note (Polly)
        </label>
        <span className="ml-auto self-center text-xs text-slate-400">Goes to the parent only after you approve</span>
      </div>
    </article>
  )
}
