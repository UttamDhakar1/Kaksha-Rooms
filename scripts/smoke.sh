#!/usr/bin/env bash
# Smoke test for the deployed Kaksha Rooms API (runs the real core loop, calls Bedrock).
# Usage: bash scripts/smoke.sh            (reads ApiUrl from the CloudFormation stack)
#        API_URL=https://... bash scripts/smoke.sh
# Expects the seeded demo room (python backend/seed/seed.py).
set -uo pipefail

STACK_NAME="${STACK_NAME:-kaksha-rooms}"
REGION="${AWS_REGION:-us-east-1}"
PY="${PYTHON:-python}"
ROOM="${ROOM:-demo-room}"
HERE="$(cd "$(dirname "$0")" && pwd)"

if [[ -z "${API_URL:-}" ]]; then
  API_URL=$(aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='ApiUrl'].OutputValue" --output text | tr -d '\r')
fi
API_URL="${API_URL%/}"
echo "API: $API_URL   room: $ROOM"

PASS=0; FAIL=0
pass() { echo "  PASS  $1"; PASS=$((PASS+1)); }
fail() { echo "  FAIL  $1"; FAIL=$((FAIL+1)); }

# req METHOD PATH [JSON_BODY]  -> prints response body
req() {
  if [[ $# -ge 3 ]]; then
    curl -sS -X "$1" -H 'content-type: application/json' --data-binary "$3" "$API_URL$2"
  else
    curl -sS -X "$1" "$API_URL$2"
  fi
}
# ok NAME JSON PYTHON_EXPR_ON_d
ok() {
  if printf '%s' "$2" | "$PY" -c "import json,sys; d=json.load(sys.stdin); sys.exit(0 if ($3) else 1)" 2>/dev/null; then
    pass "$1"
  else
    fail "$1 -> $(printf '%s' "$2" | head -c 300)"
  fi
}
# jget JSON PYTHON_EXPR_ON_d -> prints value
jget() { printf '%s' "$1" | "$PY" -c "import json,sys; d=json.load(sys.stdin); print($2)"; }

echo "== P1 health"
ok "GET /health" "$(req GET /health)" 'd.get("ok") is True'

echo "== P2 room + activity"
ROOM_JSON=$(req GET "/rooms/$ROOM")
ok "GET room has meta + 9 members" "$ROOM_JSON" 'd["name"] and len(d["members"]) == 9'
ok "GET activity returns items" "$(req GET "/rooms/$ROOM/activity")" 'len(d["items"]) > 0'
ok "GET student scores" "$(req GET "/rooms/$ROOM/students/student-diya/scores")" 'len(d["tests"]) >= 3'

echo "== P3 core loop: upload -> pending -> approve -> parent sees it"
CSV_JSON=$("$PY" -c "import json,sys; print(json.dumps({'csv': open(sys.argv[1]).read(), 'testName': 'Rotational Motion', 'date': '2026-12-19'}))" "$HERE/../backend/seed/test4.csv")
UP=$(req POST "/rooms/$ROOM/tests" "$CSV_JSON")
ok "upload CSV drafts 4 pending updates" "$UP" 'len(d["drafted"]) == 4 and all(x["status"] == "pending" for x in d["drafted"])'
DIYA_ID=$(jget "$UP" 'next(x["updateId"] for x in d["drafted"] if x["studentId"] == "student-diya")' 2>/dev/null || echo "")
PENDING=$(req GET "/rooms/$ROOM/updates?status=pending")
ok "approval queue lists the drafts" "$PENDING" "any(x['updateId'] == '$DIYA_ID' for x in d['items'])"
ok "pending draft NOT in parent feed" "$(req GET "/rooms/$ROOM/parent/parent-diya/feed")" \
  "all(x['updateId'] != '$DIYA_ID' for x in d['items'])"
ok "non-teacher cannot approve" "$(req POST "/rooms/$ROOM/updates/$DIYA_ID/approve" '{"finalText":"x","approvedBy":"parent-diya"}')" \
  '"error" in d'
ok "teacher approves (edited)" "$(req POST "/rooms/$ROOM/updates/$DIYA_ID/approve" '{"finalText":"Diya improved again in Rotational Motion. Smoke-test edit.","approvedBy":"teacher-meera"}')" \
  'd["status"] == "approved" and d["approvedBy"] == "teacher-meera"'
OTHER_IDS=$(jget "$UP" '",".join(x["updateId"] for x in d["drafted"] if x["studentId"] != "student-diya")')
FEED=$(req GET "/rooms/$ROOM/parent/parent-diya/feed")
ok "parent feed shows the approved one, only approved, no drafts" "$FEED" \
  "'$DIYA_ID' in [x['updateId'] for x in d['items']] and all(x.get('approvedBy') for x in d['items']) and all('draftText' not in x for x in d['items'])"
ok "other parents don't see it; pending drafts hidden" "$(req GET "/rooms/$ROOM/parent/parent-ishaan/feed")" \
  "all(x['updateId'] not in '$OTHER_IDS'.split(',') + ['$DIYA_ID'] for x in d['items'])"

echo "== P4 doubts + insights"
D1=$(req POST "/rooms/$ROOM/doubts" '{"studentId":"student-diya","question":"Why is friction on a rolling ball pointing forward sometimes?"}')
ok "Doubt Agent gives a hint first, tags topic" "$D1" 'd["stage"] == "hint" and d["topic"] and d["answer"]'
D1_ID=$(jget "$D1" 'd["doubtId"]' 2>/dev/null || echo "")
ok "follow-up gets full solution" "$(req POST "/rooms/$ROOM/doubts" "{\"studentId\":\"student-diya\",\"doubtId\":\"$D1_ID\",\"question\":\"Still stuck, please show the full solution\"}")" \
  'd["stage"] == "solution"'
ok "parent cannot ask doubts" "$(req POST "/rooms/$ROOM/doubts" '{"studentId":"parent-diya","question":"hi"}')" '"error" in d'
ok "student sees only own doubts" "$(req GET "/rooms/$ROOM/doubts?studentId=student-diya")" \
  'd["items"] and all(x["studentId"] == "student-diya" for x in d["items"])'
ok "doubts never in parent feed" "$(req GET "/rooms/$ROOM/parent/parent-diya/feed")" \
  "'$D1_ID' not in json.dumps(d) and 'question' not in json.dumps(d)"
ok "Class Insights regenerate" "$(req POST "/rooms/$ROOM/insights")" 'd["summary"] and len(d["stuckTopics"]) >= 1'
ok "activity logged agent actions" "$(req GET "/rooms/$ROOM/activity?limit=20")" \
  'any(x["actorName"] == "Progress Agent" for x in d["items"]) and any(x["actorName"] == "Doubt Agent" for x in d["items"])'

echo
echo "Passed: $PASS  Failed: $FAIL"
[[ $FAIL -eq 0 ]]
