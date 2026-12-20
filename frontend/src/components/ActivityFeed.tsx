import { useEffect } from 'react'
import { api } from '../lib/api'
import { AiBadge, Avatar, Empty, Spinner, timeAgo, useLoad } from '../lib/ui'

/** Slack-style channel sidebar: every agent and human action in the room. */
export default function ActivityFeed({ refreshKey, channel }: { refreshKey: number; channel: string }) {
  const { data, loading, reload } = useLoad(() => api.activity(40))
  useEffect(() => { if (refreshKey) void reload() }, [refreshKey, reload])

  return (
    <aside className="rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
        <div>
          <p className="text-sm font-semibold text-slate-900"># {channel}</p>
          <p className="text-xs text-slate-500">Room activity</p>
        </div>
        <button onClick={() => void reload()} className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100" aria-label="Refresh activity">
          {loading ? <Spinner /> : '↻'}
        </button>
      </div>
      <ol className="max-h-[70vh] space-y-3 overflow-y-auto px-4 py-3">
        {data?.items.length === 0 && <Empty>No activity yet.</Empty>}
        {data?.items.map((a, i) => (
          <li key={a.activityId ?? i} className="flex gap-2.5">
            <Avatar name={a.actorName} agent={a.actor === 'agent'} />
            <div className="min-w-0">
              <p className="flex flex-wrap items-center gap-1.5 text-sm">
                <span className="font-semibold text-slate-900">{a.actorName}</span>
                {a.actor === 'agent' && <AiBadge label="AI" />}
                <span className="text-xs text-slate-400">{timeAgo(a.createdAt)}</span>
              </p>
              <p className="text-sm text-slate-600">{a.action}</p>
            </div>
          </li>
        ))}
      </ol>
    </aside>
  )
}
