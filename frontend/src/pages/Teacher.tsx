import { useState } from 'react'
import ActivityFeed from '../components/ActivityFeed'
import ApprovalCard from '../components/ApprovalCard'
import InsightsCard from '../components/InsightsCard'
import { api, type Member, type Room, type UpdateStatus } from '../lib/api'
import { AiBadge, Button, Card, CardTitle, Empty, ErrorNote, Spinner, formatDate, timeAgo, useLoad } from '../lib/ui'

const SAMPLE_CSV = `studentId,topic,score,maxScore
student-aarav,Torque,14,20
student-aarav,Moment of inertia,14,20
student-aarav,Rolling motion,13,20
student-diya,Torque,17,20
student-diya,Moment of inertia,16,20
student-diya,Rolling motion,15,20
student-kabir,Torque,10,20
student-kabir,Moment of inertia,8,20
student-kabir,Rolling motion,9,20
student-ishaan,Torque,19,20
student-ishaan,Moment of inertia,11,20
student-ishaan,Rolling motion,18,20`

export default function Teacher({ room, teacher }: { room: Room; teacher: Member }) {
  const [tab, setTab] = useState<UpdateStatus>('pending')
  const [tick, setTick] = useState(0)
  const bump = () => setTick(t => t + 1)
  const queue = useLoad(() => api.updates(tab), [tab, tick])
  const pendingCount = useLoad(() => api.updates('pending'), [tick])

  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_340px]">
      <div className="min-w-0 space-y-5">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{room.name}</h1>
          <p className="text-sm text-slate-500">
            {room.members.filter(m => m.role === 'student').length} students · {room.members.filter(m => m.role === 'parent').length} parents
          </p>
        </div>

        <UploadMarks onUploaded={() => { setTab('pending'); bump() }} />

        <Card>
          <CardTitle right={<span className="text-xs text-slate-500">Nothing reaches a parent without your approval</span>}>
            Approval Queue
          </CardTitle>
          <div className="mb-3 flex gap-1 rounded-xl bg-slate-100 p-1 text-sm">
            {(['pending', 'approved', 'rejected'] as const).map(s => (
              <button key={s} onClick={() => setTab(s)}
                className={`flex-1 rounded-lg px-3 py-1.5 font-medium capitalize ${tab === s ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-500'}`}>
                {s}{s === 'pending' && pendingCount.data ? ` (${pendingCount.data.items.length})` : ''}
              </button>
            ))}
          </div>
          <ErrorNote error={queue.error} />
          {queue.loading && !queue.data && <p className="flex items-center gap-2 text-sm text-slate-500"><Spinner /> Loading…</p>}
          <div className="space-y-3">
            {queue.data?.items.length === 0 && (
              <Empty>{tab === 'pending' ? 'No drafts waiting. Upload marks to get new drafts from the Progress Agent.' : `No ${tab} updates yet.`}</Empty>
            )}
            {tab === 'pending' && queue.data?.items.map(u => (
              <ApprovalCard key={u.updateId} update={u} teacherId={teacher.userId} onDone={bump} />
            ))}
            {tab !== 'pending' && queue.data?.items.map(u => (
              <article key={u.updateId} className="rounded-xl border border-slate-200 p-3">
                <p className="mb-1 flex flex-wrap items-center gap-2 text-sm">
                  <span className="font-semibold text-slate-900">{u.studentName}</span>
                  <span className="text-xs text-slate-500">{u.testName}</span>
                  <AiBadge label={u.edited ? 'AI draft · edited' : 'AI draft'} />
                  <span className="ml-auto text-xs text-slate-400">{formatDate(u.approvedAt ?? u.createdAt)}</span>
                </p>
                <p className="whitespace-pre-line text-sm text-slate-700">{u.finalText ?? u.draftText}</p>
              </article>
            ))}
          </div>
        </Card>

        <InsightsCard onChange={bump} />
        <ClassDoubts tick={tick} />
      </div>

      <div className="lg:sticky lg:top-20 lg:self-start">
        <ActivityFeed refreshKey={tick} channel="jee-physics-batch-a" />
      </div>
    </div>
  )
}

function UploadMarks({ onUploaded }: { onUploaded: () => void }) {
  const [csv, setCsv] = useState(SAMPLE_CSV)
  const [testName, setTestName] = useState('Rotational Motion')
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<string | null>(null)

  async function submit() {
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const r = await api.uploadTest(csv, testName, date)
      setResult(`Progress Agent drafted ${r.drafted.length} parent updates${r.failed.length ? ` (${r.failed.length} failed, try again)` : ''}. Review them below.`)
      onUploaded()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card>
      <CardTitle>Upload test marks</CardTitle>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm">
          <span className="mb-1 block font-medium text-slate-700">Test name</span>
          <input value={testName} onChange={e => setTestName(e.target.value)}
            className="w-full rounded-xl border border-slate-200 px-3 py-2 focus:border-brand-500 focus:outline-none" />
        </label>
        <label className="text-sm">
          <span className="mb-1 block font-medium text-slate-700">Date</span>
          <input type="date" value={date} onChange={e => setDate(e.target.value)}
            className="w-full rounded-xl border border-slate-200 px-3 py-2 focus:border-brand-500 focus:outline-none" />
        </label>
      </div>
      <label className="mt-3 block text-sm">
        <span className="mb-1 flex items-center justify-between font-medium text-slate-700">
          Marks CSV <span className="font-normal text-slate-400">studentId, topic, score, maxScore</span>
        </span>
        <textarea value={csv} onChange={e => setCsv(e.target.value)} rows={5} spellCheck={false}
          className="w-full rounded-xl border border-slate-200 bg-slate-50 p-3 font-mono text-xs focus:border-brand-500 focus:outline-none" />
      </label>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button onClick={submit} disabled={busy || !csv.trim() || !testName.trim()}>
          {busy ? <><Spinner /> Progress Agent is drafting…</> : 'Upload & draft updates'}
        </Button>
        <label className="cursor-pointer text-sm text-brand-700 hover:underline">
          or choose a .csv file
          <input type="file" accept=".csv,text/csv" className="hidden"
            onChange={async e => { const f = e.target.files?.[0]; if (f) setCsv(await f.text()) }} />
        </label>
      </div>
      <ErrorNote error={error} />
      {result && <p className="mt-2 rounded-lg bg-brand-50 px-3 py-2 text-sm text-brand-900">{result}</p>}
    </Card>
  )
}

function ClassDoubts({ tick }: { tick: number }) {
  const { data } = useLoad(() => api.doubts(), [tick])
  const [open, setOpen] = useState(false)
  const items = data?.items ?? []
  return (
    <Card>
      <CardTitle right={
        <Button variant="ghost" onClick={() => setOpen(!open)}>{open ? 'Hide' : `Show ${items.length}`}</Button>
      }>
        Student doubts <span className="ml-1 text-xs font-normal text-slate-500">private: you and each student only</span>
      </CardTitle>
      {open && (
        <ul className="divide-y divide-slate-100">
          {items.map(d => (
            <li key={d.doubtId} className="py-2.5 text-sm">
              <p className="flex flex-wrap items-center gap-2">
                <span className="font-medium text-slate-900">{d.studentName}</span>
                <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs text-sky-800">{d.topic}</span>
                <span className="text-xs text-slate-400">{timeAgo(d.updatedAt ?? d.createdAt)}</span>
              </p>
              <p className="mt-0.5 text-slate-600">{d.question}</p>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
