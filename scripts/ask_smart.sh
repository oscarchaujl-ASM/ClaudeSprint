#!/usr/bin/env bash
# ask_smart.sh — query the SMART KB AI agent (Confluence + internal sources)
# Usage:   bash scripts/ask_smart.sh "your question"
# Output:  plain text response from the agent
# Note:    This endpoint returns text/plain — no thread_id is available
# Error:   Must be on Office Wifi or VPN (intranet only)

HASH_ID="8r8xwg8u92ty5inj21wrnrc7"
KEY="jkhn3nwuk97vwxpkyvts9f43"
USER_ID="matheus.aaron@shopee.com"
URL="https://smart.shopee.io/apis/smart/v1/orchestrator/deployments/invoke"
TMPFILE=$(mktemp /tmp/smart_response_XXXXXX.txt)

MSG="$1"

if [ -z "$MSG" ]; then
  echo "Usage: $0 \"your question\"" >&2
  exit 1
fi

# Build payload via Python to handle all JSON escaping safely
PAYLOAD=$(python3 -c "
import json, sys
msg = sys.argv[1]
payload = {
    'endpoint_deployment_hash_id': '$HASH_ID',
    'endpoint_deployment_key': '$KEY',
    'user_id': '$USER_ID',
    'message': {'input_str': msg}
}
print(json.dumps(payload))
" "$MSG")

HTTP_STATUS=$(curl -s --max-time 90 -X POST "$URL" \
  -H "Content-Type: application/json" \
  -d "$PAYLOAD" \
  -o "$TMPFILE" \
  -w "%{http_code}")

if [ "$HTTP_STATUS" != "200" ]; then
  echo "ERROR: HTTP $HTTP_STATUS" >&2
  cat "$TMPFILE" >&2
  rm -f "$TMPFILE"
  exit 1
fi

ANSWER=$(cat "$TMPFILE")
rm -f "$TMPFILE"

if [ -z "$ANSWER" ]; then
  echo "ERROR: Empty response from SMART agent" >&2
  exit 1
fi

echo "$ANSWER"
