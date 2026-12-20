import { useState } from 'react'
import type { TestResult } from '../lib/api'
import ScoreChart, { type GhostPoint } from './ScoreChart'

// Synthetic "AIR-500 profile": a made-up target curve, NOT a real student's data.
// Shape: a strong-but-human trajectory that dips on harder chapters and recovers.
const AIR500_PROFILE: Record<string, number> = {
  Kinematics: 86,
  'Laws of Motion': 82,
  'Work-Energy': 88,
  'Rotational Motion': 84,
}
const DEFAULT_PROFILE = 85
export const GHOST_LABEL = 'AIR-500 profile (synthetic)'

export default function GhostChart({ tests, name }: { tests: TestResult[]; name: string }) {
  const [show, setShow] = useState(true)
  const ghost: GhostPoint[] = tests.map(t => ({ testName: t.testName, percent: AIR500_PROFILE[t.testName] ?? DEFAULT_PROFILE }))
  return (
    <div>
      <ScoreChart tests={tests} name={name} ghost={show ? ghost : undefined} ghostLabel={GHOST_LABEL} />
      {tests.length > 0 && (
        <label className="mt-1 flex items-center gap-2 text-xs text-slate-500">
          <input type="checkbox" checked={show} onChange={e => setShow(e.target.checked)} className="accent-teal-700" />
          Compare with a synthetic AIR-500 profile curve (a target pace, not a real person)
        </label>
      )}
    </div>
  )
}
