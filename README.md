# Math Learning App — Backend (Auth Module)

Production-ready FastAPI backend for a Duolingo-style Math Learning App.
This first milestone implements **Login / Register** end-to-end with
security practices suitable for production: hashed passwords, rotating
JWT refresh tokens, account lockout, rate limiting, and Alembic migrations.

## Stack

- **FastAPI** + **Pydantic v2** — API layer & validation
- **SQLAlchemy 2.0** (ORM) + **Alembic** (migrations)
- **PostgreSQL** — production database (SQLite in-memory for tests)
- **python-jose** — JWT signing/verification
- **passlib[bcrypt]** — password hashing
- **slowapi** — rate limiting
- **pytest** + **httpx** — testing

## Project layout

```
app/
├── main.py                # FastAPI app, middleware, exception handlers
├── core/
│   ├── config.py           # Settings (env vars via pydantic-settings)
│   ├── database.py         # SQLAlchemy engine/session
│   ├── security.py         # Password hashing + JWT helpers
│   └── limiter.py          # slowapi rate limiter instance
├── models/
│   ├── user.py              # User table
│   ├── refresh_token.py     # RefreshToken table (hashed, revocable)
│   └── types.py             # Cross-dialect UUID column type
├── schemas/                # Pydantic request/response models
├── crud/                   # DB access functions (no HTTP concerns)
├── api/
│   ├── deps.py              # get_current_user dependency
│   └── v1/auth.py           # /register /login /refresh /logout /me
└── utils/exceptions.py     # Global exception handlers

alembic/                   # DB migrations
tests/                      # pytest suite (SQLite in-memory)
```

## Setup

### 1. Environment variables

```bash
cp .env.example .env
# Generate a strong secret:
openssl rand -hex 32
# Paste it into SECRET_KEY in .env
```

### 2. Run with Docker (recommended)

```bash
docker compose up --build
```

This starts Postgres + the API, and automatically runs Alembic
migrations on container start. API available at `http://localhost:8000`.

### 3. Run locally (without Docker)

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Start Postgres however you prefer, then:
alembic upgrade head
uvicorn app.main:app --reload
```

Interactive API docs: `http://localhost:8000/docs`

### 4. Run tests

Tests use an in-memory SQLite DB, so no Postgres instance is required:

```bash
pytest -v
```

## API Endpoints

| Method | Endpoint                    | Auth required | Description                          |
|--------|------------------------------|:--------------:|---------------------------------------|
| POST   | `/api/v1/auth/register`      | No             | Create a new account                  |
| POST   | `/api/v1/auth/login`         | No             | Log in, returns access + refresh token|
| POST   | `/api/v1/auth/refresh`       | No (refresh token in body) | Rotate a refresh token for a new pair |
| POST   | `/api/v1/auth/logout`        | No (refresh token in body) | Revoke a single refresh token         |
| POST   | `/api/v1/auth/logout-all`    | Yes (access token) | Revoke all sessions for the user      |
| GET    | `/api/v1/auth/me`            | Yes (access token) | Get the current user's profile        |

### Register

```
POST /api/v1/auth/register
{
  "username": "math_wizard",
  "email": "wizard@example.com",
  "password": "StrongPass123",
  "full_name": "Ada Lovelace"
}
```
Password rules: 8–128 chars, at least one uppercase, one lowercase, one digit.

### Login

```
POST /api/v1/auth/login
{
  "identifier": "math_wizard",   // username OR email
  "password": "StrongPass123"
}
```
Response:
```
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Authenticated requests

```
GET /api/v1/auth/me
Authorization: Bearer <access_token>
```

## Security features implemented

- **Bcrypt password hashing** via passlib.
- **Short-lived access tokens** (30 min default) + **rotating refresh
  tokens** (30 days default) stored server-side only as SHA-256 hashes,
  so a stolen DB row alone can't be replayed.
- **Refresh token rotation**: every `/refresh` call revokes the old
  token and issues a new pair — reuse of an old token is rejected,
  which helps detect token theft.
- **Account lockout**: after `MAX_FAILED_LOGIN_ATTEMPTS` (default 5)
  wrong passwords, the account is locked for `ACCOUNT_LOCKOUT_MINUTES`
  (default 15).
- **Rate limiting** on `/register` and `/login` via slowapi, keyed by
  client IP.
- **Generic error messages** on login failures (never reveal whether a
  username/email exists).
- **CORS** restricted to an explicit allow-list from env config.
- **Docs disabled in production** (`ENVIRONMENT=production` hides
  `/docs`, `/redoc`, `/openapi.json`).
- Pydantic input validation on every request body (username charset,
  password strength, valid email via `email-validator`).

## Database migrations

```bash
# Create a new migration after changing models
alembic revision --autogenerate -m "add lessons table"

# Apply migrations
alembic upgrade head

# Roll back one revision
alembic downgrade -1
```

## Next milestones (not yet implemented)

- Email verification flow (the `is_verified` field and structure are
  already in place).
- Password reset via email token.
- OAuth2 social login (Google/Apple).
- Lessons, quizzes, XP/leveling logic, streaks, leaderboards — the
  `User` model already reserves `total_xp`, `level`, and
  `current_streak` fields for this.
