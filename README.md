# Kaksha Rooms

**Switch Rooms for coaching.** One room per class where the teacher, students, parents and AI agents
share the same context. Agents do the work, the teacher approves, and parents finally see what's happening.

Built for Winter Hacks 2026 (AWS × WeMakeDevs).

- Live demo: [Kaksha Rooms](https://d1ugtn1q2y3ctw.cloudfront.net/)
- Demo video: [Video](https://drive.google.com/file/d/1xmQGjDMo3gVm3xOuWW9UUW-G3kqmo0A0/view?usp=sharing)

---

## The problem

It's exam season. A JEE coaching batch has one teacher, dozens of students and their anxious parents.

- **Parents are blind until results day.** The only signal they get is a rank list, or a forwarded marks sheet in a WhatsApp group.
- **WhatsApp chaos.** Teachers answer the same "how is my child doing?" question 40 times, at 11 PM.
- **Students hide doubts.** They won't ask "basic" questions in front of the class, so the teacher can't see where the class is stuck.
- **Teachers have no time** to write a thoughtful note per student after every test.

## The solution

A **room** per class. Everyone in the room sees what they're allowed to see, and AI agents do the busywork:

| Agent | What it does | Who sees the output |
|---|---|---|
| **Progress Agent** | Reads each student's last 3 tests and drafts a 4–5 line parent update (strength, concern, one thing to do at home) in English or Hindi | Teacher first. Parents **only after approval** |
| **Doubt Agent** | JEE physics tutor. Gives a hint first, the full solution only if the student asks again. Tags each doubt with a topic | The student and the teacher. **Never parents** |
| **Insights Agent** | Reads the class's doubts plus per-topic marks and writes a "class is stuck on X" card with a classroom suggestion | Teacher |
| **Voice Agent** (Polly) | Optionally turns an approved Hindi/English update into a voice note | Parent (approved updates only) |

Every agent and human action lands in a Slack-style **Room Activity** feed:
"Progress Agent drafted 4 updates · pending approval", "Meera Iyer edited and approved the update for Diya".

### Core loop
1. Teacher uploads test marks (CSV).
2. Progress Agent (Amazon Bedrock) drafts a parent update per student, in the parent's language.
3. Drafts land in the **Approval Queue** as `pending`.
4. Teacher approves, edits or rejects each one (and can flip EN ↔ हिंदी to redraft).
5. Only approved updates appear in that student's Parent view.

## Who it's for, and why now

- **Coaching teachers** (JEE/NEET/boards) running batches of 30–200 students. They get back hours every test cycle.
- **Parents**, many of whom prefer Hindi and read on a phone. They get calm, specific, teacher-approved updates instead of rank anxiety.
- **Students** get a private, judgement-free place to ask "silly" doubts.

December–April is peak exam season in India (JEE Main in January, boards in February–March). This is exactly
when parent anxiety and teacher workload peak, and when a single well-written note matters most.

## Safety by design

- **Teacher approval gate, enforced in the backend.** The parent feed endpoint only returns updates with
  `status=approved` **and** an `approvedBy` set, re-checked in code. Only the room's teacher can approve.
  Draft text never leaves the server on parent routes (field whitelist). Covered by tests.
- **Private student space.** Doubts are visible only to the student who asked and the teacher. The parent
  handler never reads doubts at all.
- **Synthetic data only.** Every name, score and doubt is made up. The "AIR-500 profile" on the student chart
  is a synthetic target curve, labelled as a profile, never a real student.
- **AI is always labelled.** Every AI output carries an "AI draft" / "AI" badge, and approved updates say
  "AI draft · teacher approved" plus "Approved by <teacher>".
- **Tone guardrails.** The Progress Agent never compares with named classmates, never mentions rank,
  and avoids alarming words.
- **Roadmap:** DPDP-style verified parental consent before any parent receives updates.

## AWS services used

| Service | Why |
|---|---|
| **Amazon Bedrock** (Converse API) | All four agents. Model chosen via the `BedrockModelId` SAM parameter (default `amazon.nova-pro-v1:0`), maxTokens 800, temperature ≤ 0.4, retries on throttling |
| **AWS Lambda** (Python 3.12, arm64) | One function per route group; no servers to run |
| **Amazon API Gateway** (HTTP API) | Cheap, fast JSON API with CORS |
| **Amazon DynamoDB** | Single-table design, on-demand billing (see `backend/src/handlers/common/db.py`) |
| **Amazon S3** | Static frontend hosting (private bucket) and Polly MP3s (private, presigned URLs) |
| **Amazon CloudFront** | HTTPS + edge caching for the frontend, Origin Access Control to the bucket |
| **Amazon Polly** | Hindi/English voice notes for parents (Kajal neural, Aditi fallback) |

Architecture diagram: [docs/architecture.md](docs/architecture.md)

## Repo layout

```
backend/
  template.yaml            SAM: HTTP API, DynamoDB, 8 Lambdas, S3 + CloudFront, IAM
  samconfig.toml           non-interactive deploy settings (no secrets)
  src/handlers/            one file per route group (rooms, marks, updates, parent, doubts, insights, activity, health)
  src/agents/              bedrock.py (Converse wrapper), progress.py, doubt.py, insights.py, voice.py
  agents/prompts/          progress.md, doubt.md, insights.md  (agent prompts live here, not inline)
  seed/seed.py             synthetic room: 1 teacher, 4 students, 4 parents, 3 tests, doubts
  seed/test4.csv           sample marks upload for the demo
  tests/                   pytest + moto: core loop and safety rules
frontend/                  Vite + React + TypeScript + Tailwind + Recharts
scripts/                   smoke.sh, deploy_frontend.sh, reset_demo.sh
docs/                      architecture.md, demo_script.md
HANDOFF.md                 exact deploy steps and current status
```

## Run and deploy

The live demo runs in Mumbai (`ap-south-1`) using the APAC Nova Pro inference profile.
See [HANDOFF.md](HANDOFF.md) for deployment and demo checks. Use synthetic data only.

```bash
# prerequisites: AWS CLI v2, SAM CLI, Python 3.12, Node 20+
export AWS_PROFILE=kaksha-rooms AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1
aws login --profile "$AWS_PROFILE" --region "$AWS_REGION"
python3.12 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\Activate.ps1
pip install "boto3[crt]" "moto[dynamodb]" pytest

cd backend
python -m pytest -q                     # local tests (no AWS needed)
sam build && sam deploy --region "$AWS_REGION" --parameter-overrides BedrockModelId=apac.amazon.nova-pro-v1:0
python seed/seed.py                     # replaces the contents of demo-room
cd .. && bash scripts/smoke.sh          # full live loop: upload -> draft -> approve -> parent sees it
bash scripts/deploy_frontend.sh         # build + upload frontend, prints the live URL
```

Local frontend dev: create `frontend/.env.local` with `VITE_API_URL=<ApiUrl output>`, then `npm run dev`.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | `{"ok": true}` |
| GET | `/rooms/{roomId}` | room meta + members |
| GET | `/rooms/{roomId}/students/{studentId}/scores` | a student's tests |
| POST | `/rooms/{roomId}/tests` | `{csv, testName, date}` → Progress Agent drafts pending updates |
| GET | `/rooms/{roomId}/updates?status=` | approval queue |
| POST | `/rooms/{roomId}/updates/{id}/approve` | `{finalText, approvedBy, voiceNote?}`, teacher only |
| POST | `/rooms/{roomId}/updates/{id}/reject` | `{rejectedBy}`, teacher only |
| POST | `/rooms/{roomId}/updates/{id}/redraft` | `{lang: en\|hi, requestedBy}`, teacher only |
| GET | `/rooms/{roomId}/parent/{parentId}/feed` | **only** approved updates for that parent's child |
| POST | `/rooms/{roomId}/doubts` | `{studentId, question, doubtId?}` hint first, solution on follow-up |
| GET | `/rooms/{roomId}/doubts?studentId=` | teacher: all; student: own |
| POST / GET | `/rooms/{roomId}/insights` | regenerate / read Class Insights |
| GET | `/rooms/{roomId}/activity` | activity feed |

## Roadmap

- **WhatsApp delivery** of approved updates (WhatsApp Business API), still behind the teacher approval gate
- **Amazon Cognito** sign-in, replacing the demo role switcher
- **DPDP-style parental consent** flow and per-parent data controls
- Pilots with real coaching centres; multiple rooms per teacher; practice-attempt tracking
