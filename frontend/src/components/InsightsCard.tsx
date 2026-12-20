import { useState } from 'react'
import { api } from '../lib/api'
import { AiBadge, Button, Card, CardTitle, Empty, ErrorNote, Spinner, timeAgo, useLoad } from '../lib/ui'

export default function InsightsCard({ onChange }: { onChange?: () => void }) {
  const { data, setData, error } = useLoad(() => api.insights())
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  async function regenerate() {
    setBusy(true)
    setErr(null)
    try {
      setData(await api.regenerateInsights())
      onChange?.()
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card className="border-sky-100 bg-gradient-to-b from-frost to-white">
      <CardTitle right={
        <Button variant="secondary" onClick={regenerate} disabled={busy}>
          {busy ? <Spinner /> : '↻'} Regenerate
        </Button>
      }>
        <span className="flex items-center gap-2">Class Insights <AiBadge label="AI" /></span>
      </CardTitle>
      <ErrorNote error={err ?? error} />
      {!data?.summary ? (
        <Empty>No insights yet. Click Regenerate to read the class's doubts and marks.</Empty>
      ) : (
        <>
          <p className="text-[15px] font-medium text-slate-800">{data.summary}</p>
          <ul className="mt-3 space-y-2">
            {data.stuckTopics.map(t => (
              <li key={t.topic} className="rounded-xl bg-white p-3 ring-1 ring-slate-200">
                <p className="text-sm font-semibold text-slate-900">Stuck on {t.topic}</p>
                <p className="mt-0.5 text-sm text-slate-600">{t.evidence}</p>
                <p className="mt-1.5 text-sm text-brand-900"><span className="font-medium">Try:</span> {t.suggestion}</p>
              </li>
            ))}
          </ul>
          <p className="mt-2 text-xs text-slate-400">
            Generated {timeAgo(data.generatedAt)}{data.source === 'fallback' ? ' · rule-based fallback' : ''}
          </p>
        </>
      )}
    </Card>
  )
}
