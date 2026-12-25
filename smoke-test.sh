#!/usr/bin/env bash
set -euo pipefail

URL="${1:?Usage: bash smoke-test.sh https://your-app.azurewebsites.net}"
STATUS=$(curl -s -o /dev/null -w "%{http_code}" --max-time 120 "$URL/docs" || true)

if [[ "$STATUS" == "200" ]]; then
  echo "PASS: app is live"
else
  echo "FAIL: got status $STATUS"
  exit 1
fi
