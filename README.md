# SignalFire

SignalFire is a full-stack messaging application with a Django REST/WebSocket backend and a React frontend powered by Vite.

## Project Structure

```text
SignalFire/
├── Backend/                 # Django API, authentication, and real-time chat
│   ├── accounts/            # User accounts, verification, and notifications
│   ├── chats/               # Direct and group messaging
│   ├── signal_fire/         # Django project configuration and ASGI setup
│   ├── manage.py
│   ├── requirements.txt
│   ├── README.md
│   └── QUICKSTART.md
└── Frontend/
    └── signalfire-web/      # React application served by Vite
        ├── src/
        ├── public/
        └── package.json
```

## Technology Stack

- **Backend:** Python, Django, Django REST Framework, Django Channels, Daphne
- **Authentication:** JWT access and refresh tokens
- **Database:** PostgreSQL by default, with SQLite available for local development
- **Real-time messaging:** WebSockets through Django Channels and Redis
- **Frontend:** React 19 and Vite

## Prerequisites

Install the following before starting development:

- Python compatible with Django 6.1
- Node.js and npm
- Git
- Redis running at `127.0.0.1:6379`
- PostgreSQL, or SQLite for local development

## Backend Setup

Open PowerShell in the backend directory:

```powershell
cd Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Configure `Backend/.env`. For a simple local setup, use SQLite:

```env
DEBUG=True
USE_SQLITE=True
SECRET_KEY=replace-with-a-development-secret
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
REDIS_URL=redis://127.0.0.1:6379/0
```

Run migrations and start the backend:

```powershell
python manage.py check
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

To enable HTTP and WebSocket support through the ASGI server, use Daphne instead:

```powershell
daphne -b 127.0.0.1 -p 8000 signal_fire.asgi:application
```

The backend is then available at `http://127.0.0.1:8000`.

For the complete backend configuration and API reference, see [Backend/README.md](Backend/README.md) and [Backend/QUICKSTART.md](Backend/QUICKSTART.md).

## Frontend Setup

Open a second PowerShell terminal in the frontend directory:

```powershell
cd Frontend\signalfire-web
npm install
npm run dev
```

Vite prints the local frontend URL, normally `http://localhost:5173`.

Available commands:

```powershell
npm run dev       # Start the development server with hot reload
npm run build     # Create a production build
npm run preview   # Preview the production build locally
npm run lint      # Run ESLint
```

The frontend is currently based on the Vite React starter and is ready to be connected to the backend API.

## Backend Features

- Account signup, email verification, login, and password reset
- JWT-protected user profiles and notifications
- Direct chats and group chats
- Message history with pagination
- Text, image, and file message support through REST endpoints
- Real-time text messaging, typing indicators, and read events through WebSockets
- Django admin interface

## API and WebSockets

REST endpoints use the `/api/v1/` prefix:

```text
http://127.0.0.1:8000/api/v1/
```

WebSocket routes are:

```text
ws://127.0.0.1:8000/ws/direct/<chat_id>/?token=<access-token>
ws://127.0.0.1:8000/ws/group/<group_id>/?token=<access-token>
```

Protected REST requests use the following header:

```text
Authorization: Bearer <access-token>
```

Email verification and password-reset emails use Django's console email backend during local debug mode, so their codes appear in the backend terminal.

## Testing and Checks

From `Backend/`:

```powershell
python manage.py check
python manage.py test
```

From `Frontend/signalfire-web/`:

```powershell
npm run lint
npm run build
```

## Development Notes

- Start Redis before testing WebSocket chat or Redis-backed caching.
- Keep secrets and production credentials out of source control.
- Use PostgreSQL, HTTPS, SMTP, and deployment checks for production.
- The backend's non-debug security settings expect deployment behind an HTTPS reverse proxy.
