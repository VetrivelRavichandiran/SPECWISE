#!/usr/bin/env bash
# Live end-to-end check of the SPECWISE API through the Vite proxy.
set -u
BASE=${BASE:-http://127.0.0.1:5173/api}
EMAIL="flow-$(date +%s)@example.com"
PASS=0
FAIL=0
check() { # name expected actual
  if [ "$2" = "$3" ]; then PASS=$((PASS+1)); echo "ok   $1 ($3)";
  else FAIL=$((FAIL+1)); echo "FAIL $1 expected $2 got $3"; fi
}
code() { curl -s -o flow-resp.tmp.json -w "%{http_code}" "$@"; }

REG=$(curl -s -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"StrongPass123\",\"full_name\":\"Flow User\"}")
TOKEN=$(echo "$REG" | sed 's/.*"access_token":"\([^"]*\)".*/\1/')
check "register" 1 "$([ -n "$TOKEN" ] && echo 1 || echo 0)"
AUTH="Authorization: Bearer $TOKEN"

check "me" 200 "$(code "$BASE/auth/me" -H "$AUTH")"
check "dashboard" 200 "$(code "$BASE/dashboard" -H "$AUTH")"

PROJECT=$(curl -s -X POST "$BASE/projects" -H "$AUTH" -H "Content-Type: application/json" \
  -d '{"name":"Flow Project","description":"Live check"}')
PID=$(echo "$PROJECT" | sed 's/.*"id":\([0-9]*\).*/\1/')

# Write the sample file in the repo folder so Windows curl can read it.
cd "$(dirname "$0")/.."
cat > flow-spec.tmp.txt <<'SPEC'
Project Specification: Live Check
1. The system shall respond to login requests within 100 milliseconds.
2. The system shall respond to login requests in at least 200 milliseconds.
3. The system shall allow administrators to export all customer records.
4. The system shall not allow administrators to export all customer records.
5. The system shall log every login attempt to the audit log.
6. The reporting module shall depend on the authentication service.
7. The system must be fast and user-friendly.
SPEC

check "upload" 201 "$(code -X POST "$BASE/projects/$PID/documents" -H "$AUTH" -F "file=@flow-spec.tmp.txt;type=text/plain")"
check "analyze" 200 "$(code -X POST "$BASE/projects/$PID/analyze" -H "$AUTH")"
check "requirements" 200 "$(code "$BASE/projects/$PID/requirements" -H "$AUTH")"
REQS=$(python -c "import json;print(len(json.load(open('flow-resp.tmp.json'))))" 2>/dev/null || echo 0)
echo "     requirements extracted: $REQS"
check "findings" 200 "$(code "$BASE/projects/$PID/findings" -H "$AUTH")"
check "relationships" 200 "$(code "$BASE/projects/$PID/relationships" -H "$AUTH")"
check "quality" 200 "$(code "$BASE/projects/$PID/quality" -H "$AUTH")"
check "risks" 200 "$(code "$BASE/projects/$PID/risks" -H "$AUTH")"
check "risk matrix" 200 "$(code "$BASE/projects/$PID/risks/matrix" -H "$AUTH")"
check "graph" 200 "$(code "$BASE/projects/$PID/graph" -H "$AUTH")"
check "sessions" 200 "$(code "$BASE/projects/$PID/analysis/sessions" -H "$AUTH")"
check "compare" 200 "$(code "$BASE/projects/$PID/analysis/compare" -H "$AUTH")"
check "ai-status" 200 "$(code "$BASE/projects/$PID/ai-status" -H "$AUTH")"
check "chat" 200 "$(code -X POST "$BASE/projects/$PID/chat" -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"message":"Show the login requirements"}')"
check "chat history" 200 "$(code "$BASE/projects/$PID/chat/history" -H "$AUTH")"

REPORT=$(curl -s -X POST "$BASE/projects/$PID/reports" -H "$AUTH")
RID=$(echo "$REPORT" | sed 's/.*"id":\([0-9]*\).*/\1/')
check "report create" 200 "$(code "$BASE/projects/$PID/reports/$RID/download" -H "$AUTH")"
if head -c 4 flow-resp.tmp.json | grep -q '%PDF'; then PASS=$((PASS+1)); echo "ok   report is a PDF";
else FAIL=$((FAIL+1)); echo "FAIL report is not a PDF"; fi

check "update requirement page" 200 "$(code "$BASE/projects/$PID/requirements?limit=1" -H "$AUTH")"
check "profile update" 200 "$(code -X PUT "$BASE/auth/me" -H "$AUTH" \
  -H "Content-Type: application/json" -d '{"full_name":"Flow Updated"}')"
check "delete project" 204 "$(code -X DELETE "$BASE/projects/$PID" -H "$AUTH")"

rm -f flow-spec.tmp.txt flow-resp.tmp.json

python - "$EMAIL" <<'PY'
import sqlite3, sys
email = sys.argv[1]
c = sqlite3.connect("backend/specwise.db")
c.execute("delete from users where email = ?", (email,))
c.commit()
print("cleaned test user", email)
PY

echo "PASS=$PASS FAIL=$FAIL"
[ "$FAIL" -eq 0 ]
