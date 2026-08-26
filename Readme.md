# Math Learning App — Backend (Login / Register Module)

A beginner-friendly guide to this project: what it does, where every piece of
code lives, how to install it, and how to test it. Read this top to bottom
the first time — after that, use it as a reference.

---

## 1. What this project actually does

This is the **backend** (server) for a Math Learning App, similar to
Duolingo or Math Quest. Right now it only handles one feature:
**creating an account (Register) and logging in (Login)**.

In plain terms, it:
1. Lets a new user sign up with a username, email, and password.
2. Safely stores their password (never in plain text — it's hashed).
3. Lets them log in and receive a "token" (like a digital ID card) that
   proves who they are on future requests.
4. Protects accounts from hackers guessing passwords (lockout after 5
   failed tries) and from brute-force spamming (rate limiting).

The frontend (Flutter app) will later talk to this backend over HTTP to
register/login users. Right now we're testing the backend on its own.

---

## 2. Tech stack — what each tool is for

| Tool | What it does here |
|---|---|
| **Python 3.11+** | The programming language everything is written in |
| **FastAPI** | The web framework — turns Python functions into API endpoints (URLs) |
| **SQLAlchemy** | The ORM — lets us work with database tables using Python classes instead of raw SQL |
| **PostgreSQL** | The production database — where user data is permanently stored |
| **Alembic** | Manages database migrations (safely creating/changing tables over time) |
| **Pydantic** | Validates incoming data (e.g. rejects a bad email or a weak password) |
| **python-jose** | Creates and verifies JWT tokens (the "digital ID card") |
| **passlib (bcrypt)** | Hashes passwords so we never store them as plain text |
| **slowapi** | Rate limiting — stops someone from spamming `/login` 1000 times a second |
| **pytest** | Runs automated tests to prove the code works |

---

## 3. Project structure — what's in every file

```
math-app-backend/
├── app/
│   ├── main.py                          ← App starts here
│   ├── core/
│   │   ├── config.py                    ← All settings (reads from .env)
│   │   ├── database.py                  ← Connects to PostgreSQL
│   │   ├── security.py                  ← Password hashing + JWT tokens
│   │   └── limiter.py                   ← Rate-limiting setup
│   ├── models/
│   │   ├── user.py                      ← The "users" database table
│   │   ├── refresh_token.py             ← The "refresh_tokens" database table
│   │   └── types.py                     ← Helper so UUIDs work on any database
│   ├── schemas/
│   │   ├── user.py                      ← Defines what Register/Login data must look like
│   │   ├── token.py                     ← Defines what a token response looks like
│   │   └── common.py                    ← Generic message response
│   ├── crud/
│   │   ├── user.py                      ← Functions that talk to the users table
│   │   └── refresh_token.py             ← Functions that talk to the refresh_tokens table
│   ├── api/
│   │   ├── deps.py                      ← Figures out "who is making this request?"
│   │   └── v1/
│   │       ├── auth.py                  ← ⭐ THE MAIN FILE: /register, /login, etc.
│   │       └── api.py                   ← Wires auth.py into the main app
│   └── utils/
│       └── exceptions.py                ← Turns errors into clean JSON responses
├── alembic/                             ← Database migration files
│   └── versions/...                     ← The actual "create users table" instructions
├── tests/
│   ├── conftest.py                      ← Test setup (fake in-memory database)
│   └── test_auth.py                     ← ⭐ Automated tests for register/login
├── requirements.txt                     ← List of Python packages to install
├── .env.example                         ← Template for your secret settings
├── docker-compose.yml                   ← Runs Postgres + the API together
├── Dockerfile                           ← Instructions to package the app in Docker
└── README.md                            ← You are here
```

### Explaining the important files in more depth

**`app/main.py`** — This is the entry point. When you run the server, this
file starts. It creates the FastAPI app, turns on CORS (so a Flutter app
can talk to it), registers error handlers, and includes all the routes
from `api/v1/auth.py`.

**`app/core/config.py`** — Instead of hardcoding things like database
passwords in the code, we read them from a `.env` file. This file defines
what settings exist (`SECRET_KEY`, `DATABASE_URL`, etc.) and their
default values.

**`app/core/security.py`** — Two jobs:
1. `hash_password()` / `verify_password()` — turns `"MyPass123"` into
   unreadable gibberish before saving it, and checks a typed password
   against that gibberish at login.
2. `create_access_token()` / `create_refresh_token()` — builds the JWT
   tokens a user gets after logging in.

**`app/models/user.py`** — Defines the `users` table: username, email,
hashed_password, is_active, failed_login_attempts, total_xp, level, etc.
Each attribute becomes a column in PostgreSQL.

**`app/schemas/user.py`** — This is the "bouncer" for incoming data.
`UserCreate` says: username must be 3–30 characters (letters/numbers/
underscores only), password must be 8+ characters with an uppercase
letter, lowercase letter, and a digit, email must be a real email format.
If the data sent doesn't match, FastAPI automatically rejects it before
your code even runs.

**`app/crud/user.py`** — The actual database queries: "find a user by
email," "create a new user row," "check if this account is locked," etc.
Keeping this separate from `auth.py` means the same functions could be
reused in other parts of the app later (like an admin panel).

**`app/api/v1/auth.py`** ⭐ — This is the file to read if you want to
understand how Register/Login actually work end-to-end. It defines:

| Route | What happens |
|---|---|
| `POST /api/v1/auth/register` | Checks username/email aren't taken → hashes password → saves new user |
| `POST /api/v1/auth/login` | Checks credentials → checks account isn't locked → issues tokens |
| `POST /api/v1/auth/refresh` | Trades an old refresh token for a new access+refresh pair |
| `POST /api/v1/auth/logout` | Invalidates a refresh token |
| `POST /api/v1/auth/logout-all` | Invalidates every session for that user |
| `GET /api/v1/auth/me` | Returns the logged-in user's profile (requires a valid token) |

**`alembic/versions/...create_users_and_refresh_tokens.py`** — This is
the file that actually creates the tables inside PostgreSQL. Think of it
as a recipe: "make a table called `users` with these columns." Running
`alembic upgrade head` executes this.

**`tests/test_auth.py`** ⭐ — Automated tests. Each function starting
with `test_` checks one specific behavior — e.g. `test_register_success`
registers a fake user and checks the response looks right;
`test_account_lockout_after_max_attempts` tries wrong passwords 5 times
and confirms the 6th attempt gets blocked. Running these proves the code
actually works without you manually clicking through Postman every time.

---

## 4. What you need to install

Pick **one** of the two setups below.

### Option A — Docker (recommended, easiest)

Only one thing to install:
- **Docker Desktop**: https://www.docker.com/products/docker-desktop

Docker will handle Python, PostgreSQL, and all dependencies for you
inside containers — you don't install Python packages manually at all.

### Option B — Install everything yourself (good for learning what's under the hood)

1. **Python 3.11 or 3.12** — https://www.python.org/downloads/
   (Check "Add Python to PATH" during install on Windows.)
2. **PostgreSQL 16** — https://www.postgresql.org/download/
   (Remember the password you set for the `postgres` user during setup.)
3. **Git** (optional, if pulling from a repo) — https://git-scm.com/downloads
4. A code editor — **VS Code** is recommended:
   https://code.visualstudio.com/

You do **not** need Postman — the built-in Swagger UI (`/docs`) covers
manual testing. But if you want it anyway: https://www.postman.com/downloads

---

## 5. Step-by-step setup

### Using Docker (Option A)

```bash
# 1. Unzip the project and go into it
cd math-app-backend

# 2. Copy the environment template
cp .env.example .env

# 3. Open .env in a text editor and set a real SECRET_KEY
#    Generate one with (Mac/Linux/WSL):
openssl rand -hex 32
#    Paste the output as the value of SECRET_KEY in .env

# 4. Start everything (Postgres + API)
docker compose up --build
```

Wait until you see logs saying the server is running. Then open your
browser to:

```
http://localhost:8000/docs
```

That's it — Postgres, the tables, and the API are all running.

### Without Docker (Option B)

```bash
# 1. Go into the project folder
cd math-app-backend

# 2. Create a virtual environment (keeps packages isolated per-project)
python -m venv venv

# 3. Activate it
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows

# 4. Install all required packages
pip install -r requirements.txt

# 5. Copy the environment template
cp .env.example .env
```

Now open `.env` and edit two things:
- `SECRET_KEY` → run `openssl rand -hex 32` (or any random 32+ character string) and paste it in
- `DATABASE_URL` → point it at your local Postgres, e.g.:
  ```
  DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/math_app_db
  ```
  (You'll need to create the `math_app_db` database first — open `psql`
  or pgAdmin and run: `CREATE DATABASE math_app_db;`)

```bash
# 6. Create the database tables
alembic upgrade head

# 7. Start the server
uvicorn app.main:app --reload
```

Open your browser to:

```
http://localhost:8000/docs
```

---

## 6. How to test it

### A) Automated tests (fastest, no database setup needed)

This project ships with tests that run against a fake, temporary,
in-memory database — you don't need Postgres running at all for this.

```bash
pip install -r requirements.txt   # if you haven't already
pytest -v
```

You should see something like:

```
tests/test_auth.py::TestRegister::test_register_success PASSED
tests/test_auth.py::TestRegister::test_register_duplicate_username PASSED
tests/test_auth.py::TestLogin::test_login_with_username PASSED
tests/test_auth.py::TestLogin::test_account_lockout_after_max_attempts PASSED
tests/test_auth.py::TestRefreshAndLogout::test_refresh_token_rotation PASSED
...
13 passed in 1.2s
```

If everything says `PASSED`, the register/login logic is working
correctly. This is the quickest way to prove the backend works, and
it's what you'd run every time you change the code.

### B) Manual testing with the Swagger UI (visual, good for demos)

1. Start the server (Docker or local — see Section 5).
2. Go to `http://localhost:8000/docs` in your browser.
3. Click on **POST /api/v1/auth/register** to expand it.
4. Click **"Try it out"**.
5. Fill in the example JSON, e.g.:
   ```json
   {
     "username": "math_wizard",
     "email": "wizard@example.com",
     "password": "StrongPass123",
     "full_name": "Ada Lovelace"
   }
   ```
6. Click **Execute**. You should get a `201` response with the new
   user's data (no password shown — it's never sent back).
7. Now expand **POST /api/v1/auth/login**, click "Try it out", and log
   in with:
   ```json
   {
     "identifier": "math_wizard",
     "password": "StrongPass123"
   }
   ```
8. You'll get back an `access_token` and `refresh_token`. Copy the
   `access_token`.
9. Scroll up, click the green **"Authorize"** button (top right of the
   page), paste the access token, and click Authorize.
10. Now expand **GET /api/v1/auth/me** and click Execute — it should
    return your logged-in user's profile. This proves the token works.

### C) Manual testing with curl (command line)

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"math_wizard","email":"wizard@example.com","password":"StrongPass123"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier":"math_wizard","password":"StrongPass123"}'

# Copy the access_token from the login response, then:
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer PASTE_YOUR_ACCESS_TOKEN_HERE"
```

### Things worth trying to see the security features in action

- Register the same username twice → should return `409 Conflict`.
- Try a password like `"weak"` → should return `422` (fails validation).
- Log in with the wrong password 5 times in a row → the 6th attempt
  returns `423 Locked`, even with the correct password.
- Call `/refresh` twice with the same refresh token → the second call
  fails with `401`, because refresh tokens are single-use (rotation).

---

## 7. Common problems

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | You forgot to activate the virtual environment, or run `pip install -r requirements.txt` |
| `could not connect to server` (Postgres) | Postgres isn't running, or `DATABASE_URL` in `.env` is wrong |
| `SECRET_KEY must be at least 32 characters` | Your `.env` still has the placeholder — generate a real one with `openssl rand -hex 32` |
| `relation "users" does not exist` | You forgot to run `alembic upgrade head` |
| Port 8000 already in use | Something else is using that port — stop it, or run `uvicorn app.main:app --reload --port 8001` |

---

## 8. What's next

This module only covers Register/Login. Fields like `is_verified`,
`total_xp`, `level`, and `current_streak` already exist on the `User`
table, ready for future features:

- Email verification
- Password reset
- Lessons, quizzes, XP and leveling
- Streaks and leaderboards
- Connecting the Flutter frontend to these exact endpoints
