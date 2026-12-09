# Code Riddler

Django backend and template fallback for a community of short code-reading riddles. The JSON API is designed for the team's React frontend.

- [API_HANDOFF.md](API_HANDOFF.md) lists the API routes, authentication, and JSON examples for React.
- [DEPLOY.md](DEPLOY.md) explains how to update a local copy, configure Firebase providers and moderation, deploy through Firebase Hosting and Cloud Run, and verify the release against the PRD.

## Local setup

Use Python 3.12 or 3.13 and a virtual environment. From the directory containing `manage.py`, install `requirements.txt`, copy `.env.example` to `.env` if you are starting fresh, and set a strong Django secret. Retain your existing Firebase settings when updating.

```powershell
.\.venv_core\Scripts\python.exe -m pip install -r requirements.txt
.\.venv_core\Scripts\python.exe manage.py migrate
.\.venv_core\Scripts\python.exe manage.py seed_demo
.\.venv_core\Scripts\python.exe manage.py runserver
```

Browse http://localhost:8000. For an offline development session, set `CONTENT_SCREENING_ENABLED=false` and `DJANGO_DEBUG=true`. With debug enabled, the fallback also supports logging in with a Django account created using `createsuperuser`. Firebase configuration is required for real API calls from React.

To run the isolated tests in PowerShell:

```powershell
$env:CONTENT_SCREENING_ENABLED = "false"
$env:DJANGO_DEBUG = "true"
.\.venv_core\Scripts\python.exe manage.py test
Remove-Item Env:CONTENT_SCREENING_ENABLED, Env:DJANGO_DEBUG
```

The test suite uses Django's test database. Firebase token verification and Google Cloud moderation are mocked in integration tests.

## Run the full app (backend + React frontend) on Windows

This is the setup for a local demo. You need Python 3.12 or 3.13 and Node.js 20.19+.

**Terminal 1, backend**, from the folder containing `manage.py`:

```powershell
py -3.13 -m venv .venv_core
.\.venv_core\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env`: set `DJANGO_SECRET_KEY` to any long random string, `DJANGO_DEBUG=true`, `FIREBASE_PROJECT_ID=code-riddler`, `CONTENT_SCREENING_ENABLED=false`, and `FIREBASE_CHECK_REVOKED=false` (this lets Django verify logins without a service-account key). Then:

```powershell
.\.venv_core\Scripts\python.exe manage.py migrate
.\.venv_core\Scripts\python.exe manage.py seed_demo
.\.venv_core\Scripts\python.exe manage.py runserver
```

**Terminal 2, frontend:**

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (use `localhost`, not `127.0.0.1`) and sign in. See `frontend/README.md` for details.

## Run this merged copy separately

Extract to a new location and open PowerShell in the extracted folder containing
`manage.py`. Run `py -3.13 -m venv .venv_core` and
`Copy-Item .env.example .env`. Generate a local secret with
`py -3.13 -c "import secrets; print(secrets.token_urlsafe(50))"` and
put it in `DJANGO_SECRET_KEY` in .env. Set `DJANGO_DEBUG=true` and
`CONTENT_SCREENING_ENABLED=false` for a local demo. Install requirements and run
migrations and `seed_demo` using the commands above. Run
`.\.venv_core\Scripts\python.exe manage.py createsuperuser` and choose
**Use development login** on the site. Use `runserver 8001` if port 8000 is
already in use, then open http://localhost:8001/.

To use your existing Firebase project, copy your original .env locally instead
and check that the service-account path still points to the file on your PC.
The archive starts with a fresh database. To use your existing accounts and
progress, stop the original development server and copy its SQLite database into
the extracted folder before applying migrations to the copy.
