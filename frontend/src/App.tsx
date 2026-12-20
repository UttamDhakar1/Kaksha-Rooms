import { useEffect, useState } from 'react'
import { api, API_URL, type Room } from './lib/api'
import { ErrorNote, Spinner } from './lib/ui'
import Landing from './pages/Landing'
import Teacher from './pages/Teacher'
import Student from './pages/Student'
import Parent from './pages/Parent'

// Tiny hash router: #/ , #/teacher/<id>, #/student/<id>, #/parent/<id>
function useHash() {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const on = () => { setHash(window.location.hash); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return hash.replace(/^#\/?/, '').split('/').filter(Boolean)
}

export default function App() {
  const [room, setRoom] = useState<Room | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [view, userId] = useHash()

  useEffect(() => {
    api.room().then(setRoom).catch(e => setError(e instanceof Error ? e.message : String(e)))
  }, [])

  const user = room?.members.find(m => m.userId === userId)
  const roleLabel = { teacher: 'Teacher', student: 'Student', parent: 'Parent' }[user?.role ?? 'teacher']

  return (
    <div className="min-h-screen">
      <header className="frost sticky top-0 z-20 border-b border-slate-200/70 bg-white/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3">
          <a href="#/" className="flex items-center gap-2">
            <img src="/favicon.svg" alt="" className="h-8 w-8" />
            <span className="font-semibold tracking-tight text-slate-900">Kaksha Rooms</span>
          </a>
          {user && (
            <div className="flex items-center gap-3 text-sm">
              <span className="hidden text-slate-500 sm:inline">{room?.name}</span>
              <span className="rounded-full bg-brand-50 px-3 py-1 font-medium text-brand-900 ring-1 ring-brand-100">
                {roleLabel} · {user.name.split(' ')[0]}
              </span>
              <a href="#/" className="text-slate-500 underline-offset-2 hover:underline">Switch</a>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-5 sm:py-8">
        {!API_URL && <ErrorNote error="VITE_API_URL is not set. Add it to frontend/.env.local and restart." />}
        {error && <ErrorNote error={`Could not load the room: ${error}`} />}
        {!room && !error && API_URL && (
          <div className="flex items-center gap-2 py-20 text-slate-500"><Spinner /> Loading room…</div>
        )}
        {room && (() => {
          if (view === 'teacher' && user?.role === 'teacher') return <Teacher room={room} teacher={user} />
          if (view === 'student' && user?.role === 'student') return <Student room={room} student={user} />
          if (view === 'parent' && user?.role === 'parent') return <Parent room={room} parent={user} />
          return <Landing room={room} />
        })()}
      </main>

      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-slate-400">
        Demo with synthetic data only. AI drafts are reviewed by the teacher before any parent sees them.
      </footer>
    </div>
  )
}
