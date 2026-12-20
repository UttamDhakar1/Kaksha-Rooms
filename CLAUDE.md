# CLAUDE.md — Kaksha Rooms (Winter Hacks 2026, AWS × WeMakeDevs)

## What we are building
Kaksha Rooms: "Switch Rooms for coaching." One room per class where the teacher, students,
parents and AI agents share the same context. Agents do the work, the teacher approves,
and parents finally see what's happening.

Deadline: submit by Sunday 20 Dec, 8 PM IST (hard limit is midnight). Ship over polish.

## Core loop (this MUST work end to end before anything else)
1. Teacher uploads test marks (CSV) to a room.
2. Progress Agent (Bedrock) drafts a short parent update per student, in English or Hindi.
3. Drafts land in an Approval Queue with status `pending`.
4. Teacher approves / edits / rejects each one.
5. Only approved updates appear in that student's Parent view.

## Secondary features (in this order, only after the core loop works)
- Doubt Agent: students ask doubts in their view. Doubts are PRIVATE to the student and the
  teacher; parents never see them.
- Class Insights: an agent summarises the class's doubts and marks into a "class is stuck on X"
  card for the teacher.
- Room Activity Feed: a timeline of every agent and human action
  ("Progress Agent drafted 6 updates · pending approval", "Teacher approved 4").
- STRETCH: Topper-ghost chart (student's score curve vs a synthetic "AIR-500 profile" curve).
- STRETCH: Polly voice note (Hindi) attached to an approved parent update.

## Non-negotiable rules
- Agents NEVER send anything to a parent directly. Every parent-facing item needs
  `status=approved` and an `approvedBy` field. Enforce this in the backend, not just the UI.
- Student doubts and practice attempts are never shown in the parent view.
- All data is synthetic seed data. No real student names, no real topper data.
  Ghost profiles are labelled as profiles ("AIR-500 profile"), never real people.
- Every AI output in the UI carries a small "AI draft" or "AI" badge.
- No secrets in the repo. Config comes from env vars or SAM parameters.

## Stack (do not change without asking)
- Region: us-east-1
- Backend: AWS SAM, Python 3.12 Lambdas, API Gateway HTTP API, DynamoDB single table.
- AI: Amazon Bedrock via the Converse API (boto3 `bedrock-runtime.converse`).
  Model ID comes from env var `BEDROCK_MODEL_ID`. Never hardcode it.
  Set maxTokens ≤ 800 and temperature ≤ 0.4. Handle throttling with a retry.
- Optional voice: Amazon Polly (Hindi voice), MP3s stored in S3.
- Frontend: Vite + React + TypeScript + Tailwind + Recharts. Static build hosted on
  S3 + CloudFront (or Amplify Hosting if quicker).
- Auth: NO Cognito for the hackathon. A role switcher on the landing page with seeded demo
  users (Teacher, 2–3 Students, matching Parents). Note "Cognito" as roadmap in the README.

## Data model (DynamoDB single table, PK/SK)
- ROOM#<roomId> / META                          → name, subject, teacherId
- ROOM#<roomId> / MEMBER#<userId>                → role (teacher|student|parent), name, childId (parents)
- ROOM#<roomId> / TEST#<testId>#STUDENT#<id>     → score, maxScore, topicScores, date
- ROOM#<roomId> / UPDATE#<updateId>              → studentId, draftText, finalText, lang,
                                                   status (pending|approved|rejected),
                                                   approvedBy, createdAt, audioKey?
- ROOM#<roomId> / DOUBT#<doubtId>                → studentId, question, answer, topic, createdAt
- ROOM#<roomId> / ACTIVITY#<ts>#<id>             → actor (agent|user), action, refId
- ROOM#<roomId> / INSIGHT#LATEST                 → summary, stuckTopics[], generatedAt

## API (HTTP API, JSON)
- GET  /rooms/{roomId}                     room meta + members
- POST /rooms/{roomId}/tests               upload marks (CSV text in body) → triggers Progress Agent
- GET  /rooms/{roomId}/updates?status=     approval queue (teacher)
- POST /rooms/{roomId}/updates/{id}/approve   body: { finalText, approvedBy }
- POST /rooms/{roomId}/updates/{id}/reject
- GET  /rooms/{roomId}/parent/{parentId}/feed   ONLY approved updates for their child
- POST /rooms/{roomId}/doubts              student asks → Doubt Agent answers
- GET  /rooms/{roomId}/doubts?studentId=   (teacher sees all; student sees own)
- POST /rooms/{roomId}/insights            regenerate Class Insights
- GET  /rooms/{roomId}/activity

## Working style
- MVP first. If a step takes over ~45 min, stop and propose a simpler path.
- Keep agent prompts in `backend/agents/prompts/*.md`, not inline strings.
- After every phase: deploy, run the smoke test (`scripts/smoke.sh`), commit.
- Prefer boring, well-known code over clever code. No new frameworks.
- Ask before adding any paid AWS service beyond: Lambda, API GW, DynamoDB, S3,
  CloudFront, Bedrock, Polly.

## Repo layout
```
backend/
  template.yaml
  src/handlers/      one file per route group
  src/agents/        progress.py, doubt.py, insights.py, bedrock.py
  agents/prompts/    progress.md, doubt.md, insights.md
  seed/seed.py       synthetic room, members, 3 tests
frontend/
  src/pages/         Landing (role switcher), Teacher, Student, Parent
  src/components/    ApprovalCard, ActivityFeed, InsightsCard, DoubtChat, GhostChart
scripts/smoke.sh
README.md
docs/architecture.md (mermaid)
```
