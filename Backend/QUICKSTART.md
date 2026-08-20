# SignalFire Backend Quickstart

This guide runs the Django backend locally from Windows PowerShell.

## Prerequisites

Install or start:

- Python compatible with Django 6.1
- Git
- PostgreSQL, or use SQLite for local development
- Redis running at `127.0.0.1:6379`

PostgreSQL is the default database. SQLite is supported only when `USE_SQLITE=True`.

## 1. Open the backend

```powershell
cd C:\Users\HP\OneDrive\Desktop\Projects\SignalFire\Backend
```

## 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation for the current user, run PowerShell as your normal user and use:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the environment again.

## 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 4. Configure `.env`

The repository includes a `.env` file. Replace placeholder values before use. At minimum, set a real `SECRET_KEY` and choose one database configuration.

### SQLite development option

Add or change:

```env
DEBUG=True
USE_SQLITE=True
SECRET_KEY=replace-with-a-long-random-development-key
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

With debug enabled, email uses Django's console backend by default, so verification and password-reset codes appear in the terminal instead of being sent through SMTP.

### PostgreSQL option

Leave `USE_SQLITE` unset or false and configure:

```env
DEBUG=True
SECRET_KEY=replace-with-a-long-random-development-key
DB_NAME=signalfire
DB_USER=signalfire
DB_PASSWORD=your-password
DB_HOST=127.0.0.1
DB_PORT=5432
```

Create the database and role in PostgreSQL before migrating if they do not already exist.

## 5. Start Redis

Redis is required by the configured Channels and cache backends, including for WebSocket chat. Start Redis locally and confirm that `REDIS_URL` points to it:

```env
REDIS_URL=redis://127.0.0.1:6379/0
```

## 6. Run checks and migrations

```powershell
python manage.py check
python manage.py makemigrations
python manage.py migrate
```

There are currently no application migration files beyond `__init__.py`, so `makemigrations` is included to generate migrations if the database schema is not yet represented in the repository.

Create an administrator when needed:

```powershell
python manage.py createsuperuser
```

The custom user model uses email as its login field.

## 7. Run the backend

For HTTP-only development:

```powershell
python manage.py runserver 127.0.0.1:8000
```

For HTTP plus WebSockets, use Daphne:

```powershell
daphne -b 127.0.0.1 -p 8000 signal_fire.asgi:application
```

The admin is available at `http://127.0.0.1:8000/admin/`.

## 8. Verify authentication

The API prefix is `/api/v1/`.

Create an account:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/accounts/auth/signup/ `
  -ContentType 'application/json' `
  -Body '{"email":"you@example.com","username":"signaluser","password1":"devpassword","password2":"devpassword"}'
```

Read the six-digit verification code from the console email output, then verify:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/accounts/auth/verify-email/ `
  -ContentType 'application/json' `
  -Body '{"email":"you@example.com","code":"123456"}'
```

Login after verification:

```powershell
$login = Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/v1/accounts/auth/login/ `
  -ContentType 'application/json' `
  -Body '{"email":"you@example.com","password":"devpassword"}'

$headers = @{ Authorization = "Bearer $($login.access)" }
Invoke-RestMethod `
  -Method Get `
  -Uri http://127.0.0.1:8000/api/v1/accounts/profile/ `
  -Headers $headers
```

## Endpoint Summary

### Public account endpoints

- `POST /api/v1/accounts/auth/signup/`
- `POST /api/v1/accounts/auth/verify-email/`
- `POST /api/v1/accounts/auth/resend-verification/`
- `POST /api/v1/accounts/auth/login/`
- `POST /api/v1/accounts/auth/password-reset/`
- `POST /api/v1/accounts/auth/password-reset/confirm/`

### JWT-protected account endpoints

- `GET, PUT, PATCH /api/v1/accounts/profile/`
- `GET /api/v1/accounts/notifications/`

### JWT-protected chat endpoints

- `GET /api/v1/chats/direct/`
- `POST /api/v1/chats/direct/create/`
- `GET /api/v1/chats/direct/<chat_id>/messages/`
- `POST /api/v1/chats/direct/<chat_id>/messages/send/`
- `GET /api/v1/chats/group/`
- `POST /api/v1/chats/group/create/`
- `GET /api/v1/chats/group/<identifier>/`
- `GET /api/v1/chats/group/<group_id>/messages/`
- `POST /api/v1/chats/group/<group_id>/messages/send/`
- `POST /api/v1/chats/group/<group_id>/members/add/`
- `DELETE /api/v1/chats/group/<group_id>/members/remove/<email>/`
- `PATCH /api/v1/chats/group/<group_id>/members/role/<email>/`

For full request fields, permissions, WebSocket messages, and response behavior, see [README.md](README.md).

## Production Build

The included `build.sh` is intended for Bash environments such as Linux, WSL, or CI. It activates `venv` or `.venv`, installs requirements, runs deployment checks, applies migrations, collects static files, and clears the Django cache.

From Bash:

```bash
chmod +x build.sh
./build.sh
daphne -b 0.0.0.0 -p 8000 signal_fire.asgi:application
```

Before running it, make sure `.env`, the database, Redis, and production SMTP settings are ready. The script checks `SECRET_KEY` in the shell environment, so export it in the deployment environment as well as keeping it in `.env`:

```bash
export SECRET_KEY='replace-with-a-real-production-secret'
```

Do not use the placeholder credentials in the committed `.env` for a real deployment.
