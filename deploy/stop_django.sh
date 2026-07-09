#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/home/morophi/english_practice_django}"

cd "$APP_DIR"

if [ ! -f "gunicorn.pid" ]; then
  echo "No gunicorn.pid file found."
  exit 0
fi

PID="$(cat gunicorn.pid)"
if kill -0 "$PID" 2>/dev/null; then
  kill "$PID"
  echo "Stopped English Practice Django service: PID $PID"
else
  echo "PID $PID is not running."
fi

rm -f gunicorn.pid
