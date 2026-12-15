#!/usr/bin/env bash
# Start the React frontend on http://localhost:5173
set -e
cd "$(dirname "$0")/frontend"
if [ ! -d node_modules ]; then npm install; fi
exec npm run dev -- --host 127.0.0.1
