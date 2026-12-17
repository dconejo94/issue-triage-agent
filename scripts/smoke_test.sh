#!/usr/bin/env bash
# Usage: scripts/smoke_test.sh https://my-app.example.com [expected_version]
# Waits for /ready, checks /version, and sends one real triage request.
set -euo pipefail
BASE="${1:?base url}"
EXPECTED="${2:-}"

for i in $(seq 1 30); do
  if curl -fsS "$BASE/ready" >/dev/null 2>&1; then break; fi
  [ "$i" = 30 ] && { echo "not ready after 150s"; exit 1; }
  sleep 5
done

if [ -n "$EXPECTED" ]; then
  got=$(curl -fsS "$BASE/version" | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])')
  [ "$got" = "$EXPECTED" ] || { echo "version is $got, expected $EXPECTED"; exit 1; }
fi

curl -fsS -X POST "$BASE/triage" -H 'content-type: application/json' \
  -d '{"title":"kubelet panics with nil pointer after upgrade","body":"stack trace attached"}' \
  | python3 -c 'import json,sys; r=json.load(sys.stdin); assert r["type"] in {"bug","feature","docs","question"}, r; print("smoke ok:", r)'
