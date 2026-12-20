# Handoff: Kaksha Rooms

**Deadline: submit by Sunday 20 Dec 2026, 8 PM IST (hard limit midnight).**
Project rules and scope are in [CLAUDE.md](CLAUDE.md). Read it first. If you use Claude Code, it picks that file up automatically.

## Live deployment

[Open Kaksha Rooms](https://d1ugtn1q2y3ctw.cloudfront.net/). The AWS account restricts CloudFormation in us-east-1. This deployment uses Mumbai and the APAC Nova Pro profile. Run the following in each new terminal before using the scripts. The checked-in SAM defaults still target us-east-1, so use the explicit deploy command below.

```bash
export AWS_PROFILE=kaksha-rooms AWS_REGION=ap-south-1 AWS_DEFAULT_REGION=ap-south-1
```

The Mumbai deployment passed all 18 live smoke checks. Chrome checks covered teacher approval, EN/HI redrafting, mobile parent visibility, English and Hindi Polly playback, student hints and follow-ups, and AI class insights. The role switcher is public. Use synthetic data only.

## What you need

- An AWS account you can deploy to, with the CLI signed in to **ap-south-1**:
  `aws login --profile kaksha-rooms --region ap-south-1` (browser). Check: `aws sts get-caller-identity`.
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- **Python 3.12** (must match the Lambda runtime for `sam build`; or use `sam build --use-container` with Docker)
- Node 20+ and npm
- Bash (macOS/Linux, or Git Bash on Windows) for the `scripts/*.sh`

## Step by step (about 30–40 min, mostly waiting for CloudFront)

### 1. Local setup and tests (no AWS needed)
```bash
git clone <this repo> && cd kaksha-rooms
python3.12 -m venv .venv && source .venv/bin/activate      # Windows: py -3.12 -m venv .venv; .venv\Scripts\Activate.ps1
pip install "boto3[crt]" "moto[dynamodb]" pytest
cd backend && python -m pytest -q                            # expect: 8 passed
```
Keep the venv at the **repo root**, not inside `backend/`. `CodeUri: .` would package it into every Lambda.

### 2. Check the Bedrock model works on your account
Live model: `apac.amazon.nova-pro-v1:0`.
```bash
aws bedrock-runtime converse --region ap-south-1 --model-id apac.amazon.nova-pro-v1:0 \
  --messages '[{"role":"user","content":[{"text":"Say hello in Hindi"}]}]'
```
- If it returns text, you're good.
- If you get `AccessDeniedException`, check IAM permissions, organization policies, account verification and the model's regional availability.
- To use a different model, pass its supported inference profile in the `BedrockModelId` deploy override below.
- List options: `aws bedrock list-inference-profiles --region ap-south-1 --query "inferenceProfileSummaries[].inferenceProfileId"`

### 3. Deploy the backend
```bash
# From the repository root, enter backend if you aren't already there.
cd backend
sam build            # needs python3.12 on PATH (activate the venv)
sam deploy --region ap-south-1 --parameter-overrides BedrockModelId=apac.amazon.nova-pro-v1:0
```
First deploy creates the CloudFront distribution too. That can take **10–20 minutes**.
Outputs: `ApiUrl`, `TableName`, `SiteUrl`, `SiteBucketName`, `DistributionId`.

### 4. Seed and smoke test
```bash
python seed/seed.py            # reads TableName from the stack; wipes + reseeds demo-room
cd .. && bash scripts/smoke.sh # health, room, full core loop, doubts, insights (calls Bedrock)
```
All checks should say PASS. Each smoke run leaves one extra approved update for Diya and some pending drafts.
Run `bash scripts/reset_demo.sh` to get back to a clean state.

### 5. Deploy the frontend
```bash
bash scripts/deploy_frontend.sh     # builds with VITE_API_URL=ApiUrl, syncs to S3, invalidates CloudFront, prints the URL
```
Local dev instead: put `VITE_API_URL=<ApiUrl>` in `frontend/.env.local`, then `cd frontend && npm install && npm run dev`.

### 6. Click-through checklist on the live URL
- [ ] Landing shows the room and the role switcher (Teacher, 4 students, 4 parents)
- [ ] Teacher: upload the prefilled CSV → 4 pending drafts with "AI draft" badges (Kabir/Ishaan in Hindi)
- [ ] Teacher: EN ↔ हि toggle redrafts a card
- [ ] Teacher: edit + approve one (with voice note ticked) → it leaves the queue, activity feed updates
- [ ] Parent of that student: sees exactly the approved text, "Approved by Meera Iyer", audio player plays
- [ ] Other parents: don't see it. No pending drafts anywhere in parent views
- [ ] Student: 🔒 private label, ask a doubt → hint; "Still stuck?" → full solution
- [ ] Student chart shows the dashed "AIR-500 profile (synthetic)" line
- [ ] Teacher: Class Insights → Regenerate gives a "stuck on X" card
- [ ] Parent view looks right at phone width (375px)

### 7. Finish
- `bash scripts/reset_demo.sh`, then record the video using [docs/demo_script.md](docs/demo_script.md)
- Put the live URL and video link at the top of [README.md](README.md)
- Commit, push, submit

## Known risks and where to look

| Symptom | Likely cause / fix |
|---|---|
| `sam build` complains about Python | python3.12 not on PATH → activate the venv, or `sam build --use-container` |
| Upload returns 503/timeout | Bedrock slow or throttled. Drafts run in parallel (4 threads) inside a 29s Lambda. Check CloudWatch logs for `MarksFunction` |
| Drafts fail with AccessDenied | Check model permissions and confirm the Mumbai deployment uses the APAC inference profile |
| Insights shows "rule-based fallback" | The model returned non-JSON. The fallback is by design. Tweak `backend/agents/prompts/insights.md` if it happens every time |
| No audio on parent card | Polly error (CloudWatch logs for `UpdatesFunction`). Approval still succeeds by design |
| Frontend shows "VITE_API_URL is not set" | Build wasn't given the API URL. Use `scripts/deploy_frontend.sh` |
| Frontend: CORS errors | Check `CorsConfiguration` on `HttpApi` in `template.yaml` |

## Code map

- Approval gate: `backend/src/handlers/updates.py` (approve, reject, redraft; teacher-only) and
  `backend/src/handlers/parent.py` + `db.approved_updates_for_student` (approved + approvedBy only, field whitelist)
- Agents: `backend/src/agents/*.py`, prompts in `backend/agents/prompts/*.md`
- Bedrock wrapper: `backend/src/agents/bedrock.py` (maxTokens 800, temperature capped at 0.4, retries)
- Seed data (all synthetic): `backend/seed/seed.py`
- Tests: `backend/tests/test_core_loop.py`
- Frontend: `frontend/src/pages/*`, `frontend/src/components/*`, API client `frontend/src/lib/api.ts`

## Cost

Everything is on-demand or free tier: Lambda, HTTP API, DynamoDB on-demand, S3, CloudFront, a few cents of Bedrock and Polly.
To tear it all down after judging: empty the two S3 buckets, then `sam delete --stack-name kaksha-rooms --region ap-south-1 --profile kaksha-rooms`.
