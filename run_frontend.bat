@echo off
REM Start the React frontend on http://localhost:5173
cd /d %~dp0frontend
if not exist node_modules npm install
npm run dev
