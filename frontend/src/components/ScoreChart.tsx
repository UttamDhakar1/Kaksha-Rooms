import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { TestResult } from '../lib/api'

export interface GhostPoint { testName: string; percent: number }

/** Score trend in percent. Optional ghost series = a synthetic profile curve (never a real person). */
export default function ScoreChart({ tests, name, ghost, ghostLabel }: {
  tests: TestResult[]; name: string; ghost?: GhostPoint[]; ghostLabel?: string
}) {
  const data = tests.map((t, i) => ({
    test: t.testName,
    you: Math.round((100 * t.score) / t.maxScore),
    ghost: ghost?.[i]?.percent,
  }))
  if (!data.length) return <p className="py-8 text-center text-sm text-slate-500">No tests yet.</p>
  return (
    <div className="h-56 w-full">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: -18 }}>
          <CartesianGrid stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey="test" tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} axisLine={false} interval={0} />
          <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} tickLine={false} axisLine={false} unit="%" />
          <Tooltip formatter={(v) => `${v}%`} contentStyle={{ borderRadius: 12, fontSize: 12 }} />
          <Line type="monotone" dataKey="you" name={name} stroke="#0f766e" strokeWidth={3} dot={{ r: 4 }} />
          {ghost && (
            <Line type="monotone" dataKey="ghost" name={ghostLabel} stroke="#94a3b8" strokeWidth={2}
              strokeDasharray="6 5" dot={{ r: 3 }} connectNulls />
          )}
          {ghost && <Legend wrapperStyle={{ fontSize: 12 }} />}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
