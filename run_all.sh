#!/usr/bin/env bash
# Start backend (8000) and frontend (5173) together. Ctrl+C stops both.
cd "$(dirname "$0")"
./run_backend.sh &
BACKEND_PID=$!
./run_frontend.sh &
FRONTEND_PID=$!
trap "kill $BACKEND_PID $FRONTEND_PID" INT TERM
wait
