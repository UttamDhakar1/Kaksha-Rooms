// Typed client for the Kaksha Rooms HTTP API. Base URL comes from VITE_API_URL.
export const API_URL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, '') ?? ''
export const ROOM_ID = 'demo-room'

export type Role = 'teacher' | 'student' | 'parent'

export interface Member {
  userId: string
  role: Role
  name: string
  childId?: string
  lang?: 'en' | 'hi'
}

export interface Room {
  roomId: string
  name: string
  subject: string
  teacherId: string
  members: Member[]
}

export interface TopicScore { score: number; maxScore: number }

export interface TestResult {
  testId: string
  testName: string
  date: string
  studentId: string
  score: number
  maxScore: number
  topicScores: Record<string, TopicScore>
}

export type UpdateStatus = 'pending' | 'approved' | 'rejected'

export interface Update {
  updateId: string
  studentId: string
  studentName?: string
  testId?: string
  testName?: string
  lang: 'en' | 'hi'
  draftText?: string
  finalText?: string
  status: UpdateStatus
  edited?: boolean
  approvedBy?: string
  approvedByName?: string
  approvedAt?: string
  createdAt?: string
  audioUrl?: string
}

export interface DoubtTurn { role: 'student' | 'agent'; text: string; stage?: 'hint' | 'solution'; topic?: string }

export interface Doubt {
  doubtId: string
  studentId: string
  studentName?: string
  question: string
  answer: string
  topic: string
  stage: 'hint' | 'solution'
  turns: DoubtTurn[]
  createdAt: string
  updatedAt?: string
}

export interface StuckTopic { topic: string; evidence: string; suggestion: string }
export interface Insight {
  summary: string | null
  stuckTopics: StuckTopic[]
  generatedAt?: string
  source?: 'ai' | 'fallback'
}

export interface Activity {
  activityId?: string
  actor: 'agent' | 'user'
  actorName: string
  action: string
  refId?: string
  createdAt: string
}

export interface ParentFeed {
  parent: { userId: string; name: string; lang: 'en' | 'hi' }
  child: { userId: string; name: string }
  items: Update[]
}

async function call<T>(method: 'GET' | 'POST', path: string, body?: unknown): Promise<T> {
  if (!API_URL) throw new Error('VITE_API_URL is not set')
  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers: body !== undefined ? { 'content-type': 'application/json' } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error((data as { error?: string }).error ?? `Request failed (${res.status})`)
  return data as T
}

const r = (p = '') => `/rooms/${ROOM_ID}${p}`

export const api = {
  room: () => call<Room>('GET', r()),
  scores: (studentId: string) => call<{ name: string; tests: TestResult[] }>('GET', r(`/students/${studentId}/scores`)),
  uploadTest: (csv: string, testName: string, date: string) =>
    call<{ testId: string; drafted: Update[]; failed: { studentId: string; error: string }[] }>(
      'POST', r('/tests'), { csv, testName, date }),
  updates: (status?: UpdateStatus) =>
    call<{ items: Update[] }>('GET', r(`/updates${status ? `?status=${status}` : ''}`)),
  approve: (id: string, finalText: string, approvedBy: string, voiceNote = false) =>
    call<Update>('POST', r(`/updates/${id}/approve`), { finalText, approvedBy, voiceNote }),
  reject: (id: string, rejectedBy: string) => call<Update>('POST', r(`/updates/${id}/reject`), { rejectedBy }),
  redraft: (id: string, lang: 'en' | 'hi', requestedBy: string) =>
    call<Update>('POST', r(`/updates/${id}/redraft`), { lang, requestedBy }),
  parentFeed: (parentId: string) => call<ParentFeed>('GET', r(`/parent/${parentId}/feed`)),
  doubts: (studentId?: string) =>
    call<{ items: Doubt[] }>('GET', r(`/doubts${studentId ? `?studentId=${studentId}` : ''}`)),
  ask: (studentId: string, question: string, doubtId?: string) =>
    call<Doubt>('POST', r('/doubts'), { studentId, question, doubtId }),
  insights: () => call<Insight>('GET', r('/insights')),
  regenerateInsights: () => call<Insight>('POST', r('/insights')),
  activity: (limit = 40) => call<{ items: Activity[] }>('GET', r(`/activity?limit=${limit}`)),
}
