import { useState } from 'react'
import type { Member, Room } from '../lib/api'
import { AiBadge, Avatar } from '../lib/ui'

const ROLES = [
  { role: 'teacher' as const, title: 'Teacher', blurb: 'Upload marks, approve AI drafts, see where the class is stuck.' },
  { role: 'student' as const, title: 'Student', blurb: 'Ask doubts privately and track your own scores.' },
  { role: 'parent' as const, title: 'Parent', blurb: 'Teacher-approved updates on your child, in English or Hindi.' },
]

export default function Landing({ room }: { room: Room }) {
  const [open, setOpen] = useState<string | null>(null)
  const byRole = (role: string) => room.members.filter(m => m.role === role)
  const childName = (m: Member) => room.members.find(x => x.userId === m.childId)?.name.split(' ')[0]

  return (
    <div className="mx-auto max-w-3xl">
      <div className="py-6 text-center sm:py-10">
        <p className="mb-3 inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-600 ring-1 ring-slate-200">
          <AiBadge label="Agents" /> do the work · teachers approve · parents finally see
        </p>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">Kaksha Rooms</h1>
        <p className="mx-auto mt-3 max-w-xl text-slate-600">
          One room per class, shared by the teacher, students, parents and AI agents, all working from the same context.
        </p>
        <p className="mt-4 text-sm text-slate-500">
          Room: <span className="font-medium text-slate-700">{room.name}</span>
        </p>
      </div>

      <p className="mb-3 text-sm font-medium text-slate-500">Pick a demo user to enter the room</p>
      <div className="grid gap-3 sm:grid-cols-3">
        {ROLES.map(({ role, title, blurb }) => {
          const users = byRole(role)
          const single = users.length === 1
          return (
            <div key={role} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <h2 className="font-semibold text-slate-900">{title}</h2>
              <p className="mt-1 min-h-10 text-sm text-slate-500">{blurb}</p>
              {single ? (
                <a href={`#/${role}/${users[0].userId}`}
                  className="mt-3 flex items-center gap-2 rounded-xl bg-brand-700 px-3 py-2.5 text-sm font-medium text-white hover:bg-brand-900">
                  Enter as {users[0].name} →
                </a>
              ) : (
                <>
                  <button onClick={() => setOpen(open === role ? null : role)}
                    className="mt-3 w-full rounded-xl bg-brand-700 px-3 py-2.5 text-left text-sm font-medium text-white hover:bg-brand-900">
                    Choose a {title.toLowerCase()} ({users.length}) {open === role ? '▴' : '▾'}
                  </button>
                  {open === role && (
                    <ul className="mt-2 space-y-1">
                      {users.map(u => (
                        <li key={u.userId}>
                          <a href={`#/${role}/${u.userId}`}
                            className="flex items-center gap-2 rounded-lg px-2 py-2 text-sm hover:bg-slate-50">
                            <Avatar name={u.name} />
                            <span>
                              <span className="font-medium text-slate-800">{u.name}</span>
                              {role === 'parent' && (
                                <span className="block text-xs text-slate-500">
                                  Parent of {childName(u)} · {u.lang === 'hi' ? 'हिंदी' : 'English'}
                                </span>
                              )}
                            </span>
                          </a>
                        </li>
                      ))}
                    </ul>
                  )}
                </>
              )}
            </div>
          )
        })}
      </div>
      <p className="mt-6 text-center text-xs text-slate-400">No login for the demo. Cognito sign-in is on the roadmap.</p>
    </div>
  )
}
