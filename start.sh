#!/bin/sh
set -e

cd /app/frontend/standalone
PORT=3000 HOSTNAME=127.0.0.1 node server.js &
NEXT_PID=$!

trap 'kill "$NEXT_PID" 2>/dev/null || true' EXIT INT TERM

cd /app/backend
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
