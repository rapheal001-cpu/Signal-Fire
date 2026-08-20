# SignalFire Backend

SignalFire is a Django 6.1 backend for account authentication, notifications, direct messaging, and group messaging. It exposes JSON REST endpoints through Django REST Framework and real-time chat through Django Channels and Redis.

## Stack

- Python and Django 6.1
- Django REST Framework 3.18
- Simple JWT access and refresh tokens
- Django Channels 4 with Daphne
- Redis for channel layers and caching
- PostgreSQL by default, with an opt-in SQLite development fallback
- WhiteNoise for static files
- SMTP email in production; console email is available in development

## Repository Layout

```text
Backend/
├── manage.py
├── requirements.txt
├── build.sh
├── .env
├── signal_fire/
│   ├── settings.py       # Environment, database, JWT, Redis, email, static/media
│   ├── urls.py            # Admin and versioned API mounts
│   ├── asgi.py            # HTTP and WebSocket application
│   ├── wsgi.py            # WSGI application
│   └── utils.py           # API version and shared helpers
├── accounts/
│   ├── models.py          # User, verification code, notifications
│   ├── serializers.py     # Authentication and profile contracts
│   ├── views.py
│   └── urls.py
├── chats/
│   ├── models.py          # Direct/group chats, messages, memberships, reads
│   ├── serializers.py
│   ├── views.py
│   ├── consumers.py       # JWT-authenticated WebSocket consumers
│   └── routing.py
└── templates/accounts/emails/
    ├── welcome.html
    └── verified.html
```

## Configuration

Django reads configuration from `.env` through `python-decouple`. Copy the existing `.env` as a starting point and replace every placeholder before using the backend outside local development.

Important settings:

| Variable                                                                              | Default                                                | Purpose                                                 |
| ------------------------------------------------------------------------------------- | ------------------------------------------------------ | ------------------------------------------------------- |
| `SECRET_KEY`                                                                          | required                                               | Django signing key                                      |
| `DEBUG`                                                                               | `False`                                                | Enables debug behavior and the browsable API when true  |
| `ENVIRONMENT`                                                                         | `production`                                           | Deployment environment label                            |
| `ALLOWED_HOSTS`                                                                       | `localhost,127.0.0.1`                                  | Comma-separated allowed hosts                           |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`                             | `signalfire`, `signalfire`, empty, `localhost`, `5432` | PostgreSQL connection                                   |
| `USE_SQLITE`                                                                          | `False`                                                | Uses `db.sqlite3` instead of PostgreSQL when true       |
| `REDIS_URL`                                                                           | `redis://127.0.0.1:6379/0`                             | Channels and cache backend                              |
| `EMAIL_BACKEND`                                                                       | Django console backend                                 | Email backend when `DEBUG=True` and `USE_SMTP` is false |
| `USE_SMTP`                                                                            | `False`                                                | Forces SMTP even when debug is enabled                  |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP defaults                                          | SMTP connection                                         |
| `DEFAULT_FROM_EMAIL`                                                                  | `noreply@signalfire.com`                               | SMTP sender                                             |
| `CORS_ALLOWED_ORIGINS`                                                                | localhost ports 3000                                   | Allowed frontend origins                                |
| `CSRF_TRUSTED_ORIGINS`                                                                | localhost ports 3000                                   | Trusted frontend origins                                |

The backend uses UTC, stores uploads below `mediafiles/`, and collects static files into `staticfiles/`. In non-debug mode it also enables HTTPS redirect, secure cookies, HSTS, and related security headers. Deploy behind an HTTPS reverse proxy before using those defaults.

## Running

See [QUICKSTART.md](QUICKSTART.md) for the complete local setup. The main commands, run from `Backend/`, are:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

For the ASGI server used by WebSockets:

```powershell
daphne -b 127.0.0.1 -p 8000 signal_fire.asgi:application
```

The included `build.sh` is a Bash deployment script. It installs dependencies, runs deployment checks, migrations, static collection, optional translations, and cache clearing. It expects a virtual environment, `.env`, Redis, and a configured database.

## API Conventions

- Base URL: `http://localhost:8000`
- REST prefix: `/api/v1/`
- JSON is the default response format.
- Protected endpoints require `Authorization: Bearer <access-token>`.
- Access tokens last 15 minutes. Refresh tokens last 30 days and rotate on refresh.
- Authentication, email verification, and password reset endpoints are public.
- Chat history uses page-number pagination: default `page_size=50`, maximum `100`.
- Message creation accepts text, image, or file; at least one must be supplied. Multipart form data is appropriate when uploading files.
- UUID route parameters are chat or group identifiers.

## REST API

### Authentication and Accounts

| Method         | Endpoint                                        | Auth   | Request body                                            | Result                                                               |
| -------------- | ----------------------------------------------- | ------ | ------------------------------------------------------- | -------------------------------------------------------------------- |
| `POST`         | `/api/v1/accounts/auth/signup/`                 | Public | `email`, `username`, `password1`, `password2`           | Creates an unverified account and emails a six-digit code            |
| `POST`         | `/api/v1/accounts/auth/verify-email/`           | Public | `email`, `code`                                         | Marks the email verified and returns `refresh`, `access`, and `user` |
| `POST`         | `/api/v1/accounts/auth/resend-verification/`    | Public | `email`                                                 | Replaces the code and returns a detail message                       |
| `POST`         | `/api/v1/accounts/auth/login/`                  | Public | `email` or `phone_number`, plus `password`              | Returns `refresh`, `access`, and a small `user` object               |
| `POST`         | `/api/v1/accounts/auth/password-reset/`         | Public | `email`                                                 | Emails a five-minute reset code                                      |
| `POST`         | `/api/v1/accounts/auth/password-reset/confirm/` | Public | `email`, `code`, `new_password`, `confirm_new_password` | Changes the password                                                 |
| `GET`          | `/api/v1/accounts/profile/`                     | JWT    | none                                                    | Returns the current user profile                                     |
| `PUT`, `PATCH` | `/api/v1/accounts/profile/`                     | JWT    | `first_name`, `last_name`, `username`, `phone_number`   | Updates profile fields                                               |
| `GET`          | `/api/v1/accounts/notifications/`               | JWT    | none                                                    | Lists only the current user's notifications                          |

Signup usernames are normalized to lowercase and cannot exceed 15 characters at the serializer boundary; the user model currently limits them to 10 characters. Disposable email domains and reserved usernames are rejected. Passwords must be at least eight characters; login currently accepts passwords up to eight characters at the serializer boundary.

### Direct Chats

| Method | Endpoint                                        | Auth | Request body / query                               | Result                                  |
| ------ | ----------------------------------------------- | ---- | -------------------------------------------------- | --------------------------------------- |
| `GET`  | `/api/v1/chats/direct/`                         | JWT  | none                                               | Lists the user's active direct chats    |
| `POST` | `/api/v1/chats/direct/create/`                  | JWT  | `receiver_email`                                   | Creates a direct chat                   |
| `GET`  | `/api/v1/chats/direct/<chat_id>/messages/`      | JWT  | `page`, optional `page_size`                       | Paginated, newest-first message history |
| `POST` | `/api/v1/chats/direct/<chat_id>/messages/send/` | JWT  | `content`, `image`, `file`, optional `reply_to_id` | Sends a message as the current user     |

A direct chat can only be read or written by its sender or receiver. Existing chats are rejected by creation with a `chat_id` in the validation error.

### Group Chats

| Method   | Endpoint                                                 | Auth       | Request body / query                                        | Result                                                                          |
| -------- | -------------------------------------------------------- | ---------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------- |
| `GET`    | `/api/v1/chats/group/`                                   | JWT        | none                                                        | Lists active groups where the user is an active member                          |
| `POST`   | `/api/v1/chats/group/create/`                            | JWT        | `name`, optional `description`, `avatar`, `member_emails[]` | Creates a group; creator becomes admin                                          |
| `GET`    | `/api/v1/chats/group/<identifier>/`                      | JWT        | none                                                        | Returns group details and active members                                        |
| `GET`    | `/api/v1/chats/group/<group_id>/messages/`               | JWT        | `page`, optional `page_size`                                | Paginated, newest-first message history                                         |
| `POST`   | `/api/v1/chats/group/<group_id>/messages/send/`          | JWT        | `content`, `image`, `file`, optional `reply_to_id`          | Sends a message as the current member                                           |
| `POST`   | `/api/v1/chats/group/<group_id>/members/add/`            | JWT, admin | `email`                                                     | Adds or reactivates a member                                                    |
| `DELETE` | `/api/v1/chats/group/<group_id>/members/remove/<email>/` | JWT        | none                                                        | Leaves the group when `<email>` is the caller; admins can remove another member |
| `PATCH`  | `/api/v1/chats/group/<group_id>/members/role/<email>/`   | JWT, admin | `role`: `admin` or `member`                                 | Changes a member's role                                                         |

Only active members can access group details or messages. Unknown member emails are ignored when a group is created; the creator is always added as an admin.

### Common Message Fields

Message responses include `identifier`, `sender`, `content`, `message_type`, `image`, `file`, `file_name`, `file_size`, `reply_to`, `is_edited`, `is_deleted`, and `created_at`. `message_type` is `text`, `image`, or `file`. A message must contain `content`, `image`, or `file`.

## WebSocket API

The ASGI application exposes these routes outside the REST prefix:

```text
ws://localhost:8000/ws/direct/<chat_id>/?token=<access-token>
ws://localhost:8000/ws/group/<group_id>/?token=<access-token>
```

The access token is read from the query string. The connection is closed with code `4001` for an invalid token and `4003` when the authenticated user is not a participant or active group member. Redis must be available for channel groups.

Client messages use JSON:

```json
{"type":"message","content":"Hello","reply_to":null}
{"type":"typing","is_typing":true}
{"type":"read","message_id":"message-uuid"}
```

The server broadcasts JSON with `type` values `message`, `typing`, or `read` and a corresponding `data` object. Opening a direct chat marks its latest message read; opening a group updates the member's last-read timestamp. WebSocket message creation currently supports text and replies; use the REST send endpoints for image and file uploads.

## Admin and Media

- Django admin: `/admin/`
- Uploaded media is served from the configured `MEDIA_URL` during development through Django's static URL helper.
- The admin site is configured with SignalFire branding through Unfold.

## Testing and Checks

The app test modules currently contain only Django test stubs. Run the available checks with:

```powershell
python manage.py check
python manage.py test
```

Before deployment, also run:

```powershell
python manage.py check --deploy
python manage.py collectstatic --noinput
```
