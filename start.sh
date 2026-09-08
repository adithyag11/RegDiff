#!/bin/bash
# Starts RegDiff end to end: Colima (Docker), Neo4j + Qdrant, the backend, and the frontend.
# Safe to re-run — skips anything that's already up.
set -e
cd "$(dirname "$0")"

if ! colima status &>/dev/null; then
  echo "Starting Colima (Docker runtime)..."
  colima start
fi

echo "Starting Neo4j + Qdrant..."
docker-compose up -d

if ! curl -sf http://localhost:8000/api/health >/dev/null 2>&1; then
  echo "Starting backend..."
  ( cd backend && source .venv/bin/activate && \
    nohup uvicorn app.main:app --port 8000 --reload > /tmp/regdiff-backend.log 2>&1 & )
else
  echo "Backend already running."
fi

if ! curl -sf http://localhost:5173 >/dev/null 2>&1; then
  echo "Starting frontend..."
  ( cd frontend && nohup npm run dev > /tmp/regdiff-frontend.log 2>&1 & )
else
  echo "Frontend already running."
fi

wait_for() {
  echo -n "Waiting for $1"
  for _ in $(seq 1 30); do
    curl -sf "$1" >/dev/null 2>&1 && { echo " ready"; return 0; }
    echo -n "."
    sleep 1
  done
  echo " timed out — check the logs"
  return 1
}

wait_for http://localhost:8000/api/health
wait_for http://localhost:5173

echo ""
echo "RegDiff is running: http://localhost:5173"
echo "Logs: /tmp/regdiff-backend.log  /tmp/regdiff-frontend.log"
