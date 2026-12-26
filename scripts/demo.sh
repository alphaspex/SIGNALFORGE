#!/usr/bin/env bash
# Demo: create -> join -> submit items -> bid -> vote -> finalize -> export -> restart reset
# Exact routes/payloads live in routes.json; this script checks health and
# walks through the flow in the UI, then demonstrates restart non-persistence.
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8080}"
CONTAINER="${CONTAINER:-ephemeral-auction}"

echo "== Health check =="
curl -fsS "$BASE_URL/health" || curl -fsS "$BASE_URL/_framework/health"
echo
echo "Open $BASE_URL/ in a browser:"
echo " 1. Owner creates a room (title, TTL, capacity, point budget, tie-breaker)"
echo " 2. Participants join with the join code + display name (up to capacity)"
echo " 3. Participants submit items; place bids within budget (Bidding phase)"
echo " 4. Moderator locks bidding -> Voting; participants vote per eligible item"
echo " 5. Moderator/owner finalizes (run twice - result must be identical)"
echo " 6. Owner/moderator exports room state (before and after closure)"
echo
echo "== Restart reset (ephemeral: all data must disappear) =="
if command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' | grep -qx "$CONTAINER"; then
  docker restart "$CONTAINER"
  sleep 2
  curl -fsS "$BASE_URL/health" || curl -fsS "$BASE_URL/_framework/health"
  echo "Container restarted with no volumes - previous rooms/sessions are gone."
else
  echo "Skipped: container '$CONTAINER' not running. Start it with:"
  echo "  docker run --rm --name $CONTAINER -p 8080:8080 ephemeral-auction"
  echo "then re-run this script to see the restart reset."
fi
