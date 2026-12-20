import { useState } from 'react'
import { api, type Doubt } from '../lib/api'
import { AiBadge, Button, Empty, ErrorNote, Spinner, timeAgo, useLoad } from '../lib/ui'

export default function DoubtChat({ studentId }: { studentId: string }) {
  const { data, setData, loading } = useLoad(() => api.doubts(studentId), [studentId])
  const [question, setQuestion] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const items = data?.items ?? []

  async function ask(q: string, doubtId?: string) {
    setBusy(doubtId ?? 'new')
    setError(null)
    try {
      const d = await api.ask(studentId, q, doubtId)
      setData({ items: [d, ...items.filter(x => x.doubtId !== d.doubtId)] })
      if (!doubtId) setQuestion('')
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div>
      <form onSubmit={e => { e.preventDefault(); if (question.trim()) void ask(question.trim()) }} className="space-y-2">
        <label htmlFor="q" className="text-sm font-medium text-slate-700">Ask a doubt</label>
        <textarea id="q" value={question} onChange={e => setQuestion(e.target.value)} rows={3}
          placeholder="e.g. On a banked road, why is there a speed where no friction is needed?"
          className="w-full rounded-xl border border-slate-200 p-3 text-sm focus:border-brand-500 focus:outline-none" />
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs text-slate-500">You'll get a hint first. Ask again for the full solution.</p>
          <Button type="submit" disabled={!question.trim() || !!busy}>
            {busy === 'new' ? <><Spinner /> Thinking…</> : 'Ask'}
          </Button>
        </div>
      </form>
      <ErrorNote error={error} />

      <div className="mt-4 space-y-3">
        {loading && !data && <p className="flex items-center gap-2 text-sm text-slate-500"><Spinner /> Loading your doubts…</p>}
        {data && items.length === 0 && <Empty>No doubts yet. Nothing is too small to ask.</Empty>}
        {items.map(d => <Thread key={d.doubtId} doubt={d} busy={busy === d.doubtId} onFollowUp={q => ask(q, d.doubtId)} />)}
      </div>
    </div>
  )
}

function Thread({ doubt, busy, onFollowUp }: { doubt: Doubt; busy: boolean; onFollowUp: (q: string) => void }) {
  const solved = doubt.stage === 'solution'
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-3">
      <p className="mb-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
        <span className="rounded-full bg-sky-50 px-2 py-0.5 font-medium text-sky-800 ring-1 ring-sky-100">{doubt.topic}</span>
        {timeAgo(doubt.updatedAt ?? doubt.createdAt)}
      </p>
      <div className="space-y-2">
        {doubt.turns.map((t, i) => t.role === 'student' ? (
          <p key={i} className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-brand-700 px-3 py-2 text-sm text-white">{t.text}</p>
        ) : (
          <div key={i} className="max-w-[92%] rounded-2xl rounded-bl-md bg-slate-100 px-3 py-2 text-sm text-slate-800">
            <p className="mb-1 flex items-center gap-2 text-xs font-semibold text-slate-600">
              Doubt Agent <AiBadge label="AI" /> <span className="font-normal">{t.stage === 'solution' ? 'Full solution' : 'Hint'}</span>
            </p>
            <p className="whitespace-pre-line leading-relaxed">{t.text}</p>
          </div>
        ))}
      </div>
      {!solved && (
        <div className="mt-2 flex justify-end">
          <Button variant="secondary" disabled={busy} onClick={() => onFollowUp('I tried but I am still stuck. Please show the full solution.')}>
            {busy ? <><Spinner /> Solving…</> : 'Still stuck? Show full solution'}
          </Button>
        </div>
      )}
    </article>
  )
}
