# MongoDB Setup (Django Backend)

## 1) Enable MongoDB settings
Copy `backend/.env.example` to your environment and set:

- `USE_MONGODB=true`
- `MONGODB_URI=<your mongo uri>`
- `MONGODB_NAME=examguard`

The backend config is in:
- `backend/examguard_backend/settings.py`

## 2) Install backend dependencies
Your project currently uses a backend virtual environment under `backend/.venv`.
Install the required packages from `backend/requirements.txt`:

```powershell
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Notes:
- `django-mongodb-backend` is the preferred choice for Django 6.
- `djongo` is left as a secondary fallback in settings for older setups.

## 3) Run server
After setting env vars and installing the backend packages:

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py runserver
```

Why this exact command matters:
- Running plain `python manage.py runserver` may use your global/system Python.
- If that interpreter does not have `django-mongodb-backend`, Mongo mode won't work.

Fail-fast behavior:
- With `USE_MONGODB=true`, the app now raises a startup error if no Mongo backend package is installed in the active interpreter.
- To intentionally allow SQLite fallback for local testing only, set:
	- `MONGODB_ALLOW_SQLITE_FALLBACK=true`

## 4) Verify data location
Create/register/login a user and verify records in your MongoDB database named by `MONGODB_NAME`.
