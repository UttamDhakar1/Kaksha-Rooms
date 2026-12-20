import DoubtChat from '../components/DoubtChat'
import GhostChart from '../components/GhostChart'
import { api, type Member, type Room } from '../lib/api'
import { Card, CardTitle, Spinner, useLoad } from '../lib/ui'

export default function Student({ room, student }: { room: Room; student: Member }) {
  const scores = useLoad(() => api.scores(student.userId), [student.userId])
  const first = student.name.split(' ')[0]

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Hi {first}</h1>
        <p className="text-sm text-slate-500">{room.name}</p>
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_380px]">
        <Card className="order-2 lg:order-1">
          <CardTitle>Your doubts</CardTitle>
          <p className="mb-3 flex items-center gap-2 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900 ring-1 ring-amber-100">
            <span aria-hidden>🔒</span> Private: only you and your teacher see this. Parents never see your doubts.
          </p>
          <DoubtChat studentId={student.userId} />
        </Card>

        <div className="order-1 space-y-5 lg:order-2">
          <Card>
            <CardTitle>Your scores</CardTitle>
            {scores.loading && !scores.data ? (
              <p className="flex items-center gap-2 py-8 text-sm text-slate-500"><Spinner /> Loading…</p>
            ) : (
              <GhostChart tests={scores.data?.tests ?? []} name={first} />
            )}
            <ul className="mt-3 space-y-1 text-sm">
              {scores.data?.tests.slice().reverse().map(t => (
                <li key={t.testId} className="flex justify-between border-t border-slate-100 pt-1.5">
                  <span className="text-slate-600">{t.testName}</span>
                  <span className="font-medium text-slate-900">{t.score}/{t.maxScore}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </div>
  )
}
