# Run Next Step Tech v10 (Windows)
Backend (PowerShell, one line at a time):
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v10\next-step-tech-fyp-v10\backend"
copy .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py embed_knowledge
python manage.py check
python manage.py test
ollama run phi3 "Say hello in one sentence."
daphne -b 127.0.0.1 -p 8000 config.asgi:application
Frontend (new PowerShell):
cd "C:\Users\EURO COMPUTERS\Downloads\Next-Step-Tech-FYP-v10\next-step-tech-fyp-v10\frontend"
npm install
npm run dev
New: 
Appointment calendar, Permissions, Export Center, Ctrl+K command palette.
