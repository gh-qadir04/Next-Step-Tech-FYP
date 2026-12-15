#!/usr/bin/env bash
# Start the Django backend on http://127.0.0.1:8000
set -e
cd "$(dirname "$0")/backend"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python manage.py migrate
exec .venv/bin/daphne -b 127.0.0.1 -p 8000 config.asgi:application
