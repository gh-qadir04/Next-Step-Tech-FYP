@echo off
REM Start the Django backend on http://127.0.0.1:8000
cd /d %~dp0backend
if not exist .venv python -m venv .venv
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
python manage.py migrate
daphne -b 127.0.0.1 -p 8000 config.asgi:application
