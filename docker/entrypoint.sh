#!/usr/bin/env bash
set -euo pipefail

cd /app/website

# Bootstrap gitignored initial migrations on a brand-new container checkout
if [ ! -f "getting_started/migrations/0001_initial.py" ]; then
  echo "[entrypoint] Bootstrapping initial migrations for gitignored apps..."
  if [ -f "coding/migrations/0001_initial.py" ]; then
    mv coding/migrations/0001_initial.py /tmp/coding_0001_initial.py
  fi
  if [ -f "labs/migrations/0001_initial.py" ]; then
    mv labs/migrations/0001_initial.py /tmp/labs_0001_initial.py
  fi

  python manage.py makemigrations \
    getting_started blog events events_calendar forum interview_exp team user_profile \
    --noinput

  if [ -f "/tmp/coding_0001_initial.py" ]; then
    mv /tmp/coding_0001_initial.py coding/migrations/0001_initial.py
  fi
  if [ -f "/tmp/labs_0001_initial.py" ]; then
    mv /tmp/labs_0001_initial.py labs/migrations/0001_initial.py
  fi
fi

echo "[entrypoint] Running database migrations..."
python manage.py migrate --noinput

echo "[entrypoint] Collecting static files..."
python manage.py collectstatic --noinput

if [ "${SEED_ON_START:-false}" = "true" ]; then
  echo "[entrypoint] Running idempotent seeders..."
  python manage.py seed_cs_core
  python manage.py seed_labs
fi

echo "[entrypoint] Starting Gunicorn..."
exec gunicorn \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout "${GUNICORN_TIMEOUT:-120}" \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile - \
  website.wsgi:application
