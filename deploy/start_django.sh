#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${APP_DIR:-/home/morophi/english_practice_django}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8787}"
WORKERS="${WORKERS:-2}"

cd "$APP_DIR"
mkdir -p logs

if [ -f "gunicorn.pid" ] && kill -0 "$(cat gunicorn.pid)" 2>/dev/null; then
  echo "English Practice Django service is already running: PID $(cat gunicorn.pid)"
  exit 0
fi

export PATH="$HOME/.local/bin:$PATH"
export DJANGO_ALLOWED_HOSTS="${DJANGO_ALLOWED_HOSTS:-127.0.0.1,localhost,192.168.50.200}"
export DJANGO_DEBUG="${DJANGO_DEBUG:-1}"

nohup gunicorn english_practice_site.wsgi:application \
  --bind "$HOST:$PORT" \
  --workers "$WORKERS" \
  --pid gunicorn.pid \
  --access-logfile - \
  --error-logfile - \
  > logs/gunicorn.log 2>&1 &

sleep 1
echo "English Practice Django service started at http://192.168.50.200:$PORT"
if [ -f "gunicorn.pid" ]; then
  echo "PID: $(cat gunicorn.pid)"
else
  echo "PID file was not created yet. Check logs/gunicorn.log if the service does not respond."
fi
