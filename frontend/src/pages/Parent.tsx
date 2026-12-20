import ScoreChart from '../components/ScoreChart'
import { api, type Member, type Room } from '../lib/api'
import { AiBadge, Card, CardTitle, Empty, ErrorNote, Spinner, formatDate, useLoad } from '../lib/ui'

const T = {
  en: { updates: 'Updates from the teacher', trend: 'Score trend', empty: 'No updates yet. You will see one here after the next test.',
        approved: 'Approved by', listen: 'Listen' },
  hi: { updates: 'शिक्षक की ओर से अपडेट', trend: 'अंकों का रुझान', empty: 'अभी कोई अपडेट नहीं। अगले टेस्ट के बाद यहाँ अपडेट दिखेगा।',
        approved: 'स्वीकृत:', listen: 'सुनें' },
}

export default function Parent({ room, parent }: { room: Room; parent: Member }) {
  const feed = useLoad(() => api.parentFeed(parent.userId), [parent.userId])
  const childId = parent.childId ?? ''
  const scores = useLoad(() => api.scores(childId), [childId])
  const t = T[parent.lang ?? 'en']
  const child = room.members.find(m => m.userId === childId)
  const childFirst = child?.name.split(' ')[0] ?? 'Your child'

  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">{childFirst}</h1>
        <p className="text-sm text-slate-500">{room.name} · {parent.name}</p>
      </div>

      <Card>
        <CardTitle>{t.updates}</CardTitle>
        <ErrorNote error={feed.error} />
        {feed.loading && !feed.data && <p className="flex items-center gap-2 text-sm text-slate-500"><Spinner /> Loading…</p>}
        {feed.data?.items.length === 0 && <Empty>{t.empty}</Empty>}
        <ul className="space-y-3">
          {feed.data?.items.map(u => (
            <li key={u.updateId} className="rounded-2xl border border-slate-200 p-4">
              <p className="mb-2 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                <span className="font-medium text-slate-700">{u.testName}</span>
                <AiBadge label="AI draft · teacher approved" />
              </p>
              <p className="whitespace-pre-line text-[15px] leading-relaxed text-slate-800">{u.finalText}</p>
              {u.audioUrl && (
                <div className="mt-3">
                  <p className="mb-1 text-xs font-medium text-slate-500">🔊 {t.listen} <AiBadge label="AI voice" /></p>
                  <audio controls preload="none" src={u.audioUrl} className="w-full" />
                </div>
              )}
              <p className="mt-3 flex items-center gap-1.5 border-t border-slate-100 pt-2 text-xs text-slate-500">
                <span className="text-brand-700">✓</span> {t.approved} {u.approvedByName} · {formatDate(u.approvedAt)}
              </p>
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <CardTitle>{t.trend}</CardTitle>
        {scores.data ? <ScoreChart tests={scores.data.tests} name={childFirst} /> :
          <p className="flex items-center gap-2 py-8 text-sm text-slate-500"><Spinner /> Loading…</p>}
      </Card>
    </div>
  )
}
