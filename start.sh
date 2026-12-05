#!/bin/sh
set -e

cd /app/frontend/standalone
export HOSTNAME=0.0.0.0
PORT=3000 node server.js &
NEXT_PID=$!

trap 'kill "$NEXT_PID" 2>/dev/null || true' EXIT INT TERM

cd /app/backend
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
