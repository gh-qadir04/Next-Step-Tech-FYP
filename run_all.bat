@echo off
REM Start backend (8000) and frontend (5173) in two windows.
start "NextStep Backend" cmd /k "%~dp0run_backend.bat"
start "NextStep Frontend" cmd /k "%~dp0run_frontend.bat"
echo Backend: http://127.0.0.1:8000  Frontend: http://localhost:5173
