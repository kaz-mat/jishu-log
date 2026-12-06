# Jishu (jishu-log)

[![CI](https://github.com/kaz-mat/jishu-log/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kaz-mat/jishu-log/actions/workflows/ci.yml)

[日本語](README.md) | English

An app for tracking and reviewing study time by category, such as reading, English or programming. The name comes from the Japanese word *jishu* (自習), meaning self-study.

The API (`backend/`) is working. The web UI (React and TypeScript) has not been built yet.

Error messages from the API are in English. The descriptions in the API docs and [the specification](docs/spec.md) are written in Japanese.

## Why I built it

- To relearn Python, FastAPI, PostgreSQL and GitHub Actions and put them into practice
- I study several subjects every day, such as reading, English and programming, and wanted an app to record each of them

## Features

- Sign-up and login (JWT), with a time zone setting for each user
- Creating, editing and archiving categories
- Timing study sessions (start and stop), and adding, editing and deleting them manually
- Statistics: today's total, total and daily average for a period, study streak, daily totals and share by category

## Tech stack

| Area | Tools |
| --- | --- |
| API | Python 3.14, FastAPI, Pydantic |
| Database | PostgreSQL, SQLModel, Alembic |
| Tests and CI | pytest, Ruff, GitHub Actions |
| Package management | uv |

## Running locally

### Requirements

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 if you do not have it)
- PostgreSQL 18

### 1. Get the code

```bash
git clone https://github.com/kaz-mat/jishu-log.git
cd jishu-log/backend
```

Run all the following commands in `backend/`.

### 2. Create the databases

Connect to PostgreSQL as an administrator (for example `psql -d postgres`) and run the SQL below. Replace `<password>` with your own.

```sql
CREATE ROLE jishu LOGIN PASSWORD '<password>';
CREATE DATABASE jishu OWNER jishu;       -- for development
CREATE DATABASE jishu_test OWNER jishu;  -- for tests
```

A migration enables the `btree_gist` extension to prevent overlapping sessions. The database user needs the `CREATE` privilege on the database, which the owner has.

### 3. Configure

```bash
cp .env.example .env
```

Fill in the values in `.env`. This file is not committed to the repository.

| Variable | Description |
| --- | --- |
| `DATABASE_URL` | Development database, e.g. `postgresql+psycopg://jishu:<password>@localhost:5432/jishu` |
| `TEST_DATABASE_URL` | Test database, e.g. `postgresql+psycopg://jishu:<password>@localhost:5432/jishu_test` |
| `JWT_SECRET` | A random value of at least 32 characters. Generate one with `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `CORS_ORIGINS` | Optional. Web origins allowed to call the API (default: `["http://localhost:5173"]`) |

If the password contains characters such as `@` or `/`, URL-encode it.

### 4. Start the server

```bash
uv sync                      # install dependencies
uv run alembic upgrade head  # create the tables
uv run fastapi dev           # start the development server
```

Open http://127.0.0.1:8000/docs to browse and try the API.

### 5. Try it

On the `/docs` page, register with `POST /auth/register`, then click "Authorize" and enter your email address as `username` along with your password.

With `curl`:

```bash
# Register
curl -X POST http://127.0.0.1:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email": "you@example.com", "password": "password123", "timezone": "Asia/Tokyo"}'

# Log in (put the returned access_token in TOKEN)
curl -X POST http://127.0.0.1:8000/auth/login \
  -d 'username=you@example.com' -d 'password=password123'
TOKEN='<access_token>'

# Create a category
curl -X POST http://127.0.0.1:8000/categories \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name": "English", "color": "#4F8EF7"}'

# Start the timer (category_id is the id returned above), then stop it
curl -X POST http://127.0.0.1:8000/sessions/start \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"category_id": 1, "note": "vocabulary"}'
curl -X POST http://127.0.0.1:8000/sessions/stop -H "Authorization: Bearer $TOKEN"

# Add a session manually
curl -X POST http://127.0.0.1:8000/sessions \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"category_id": 1, "started_at": "2026-12-01T20:00:00+09:00", "ended_at": "2026-12-01T21:00:00+09:00"}'

# Statistics
curl "http://127.0.0.1:8000/stats/summary?from=2026-12-01&to=2026-12-07" \
  -H "Authorization: Bearer $TOKEN"
```

## API

See `/docs` on the running server, or [docs/spec.md](docs/spec.md), for request and response details. All endpoints except `GET /health`, registration and login require authentication.

| Area | Method and path | Description |
| --- | --- | --- |
| Operations | `GET /health` | Health check |
| Auth | `POST /auth/register` | Register a user |
| Auth | `POST /auth/login` | Log in and receive a JWT |
| User | `GET /users/me` | Your profile |
| User | `PATCH /users/me` | Change your time zone |
| Categories | `GET /categories` | List |
| Categories | `POST /categories` | Create |
| Categories | `PATCH /categories/{id}` | Edit or archive |
| Categories | `DELETE /categories/{id}` | Delete (only without sessions) |
| Timer | `POST /sessions/start` | Start |
| Timer | `POST /sessions/stop` | Stop |
| Timer | `GET /sessions/current` | The running session |
| Sessions | `GET /sessions` | List, filtered by period and category |
| Sessions | `POST /sessions` | Add manually |
| Sessions | `PATCH /sessions/{id}` | Edit |
| Sessions | `DELETE /sessions/{id}` | Delete |
| Statistics | `GET /stats/summary` | Today's total, period total, daily average and streak |
| Statistics | `GET /stats/daily` | Totals per day and category |
| Statistics | `GET /stats/by-category` | Totals and share per category |

## Error responses

Errors carry a `code` that stays stable, so clients can choose their own wording, and a `detail` in English.

```json
{"code": "category_name_taken", "detail": "A category with this name already exists"}
```

For input that does not match the expected types (422), `code` is `validation_error` and `detail` is FastAPI's standard list. The codes are listed in [docs/spec.md](docs/spec.md).

## Design decisions

### The timer lives on the server

The start time is stored in the database, and `ended_at` stays empty until the session is stopped. Closing the browser does not lose the timer, and it can be checked or stopped from another device.

### Important rules are enforced by both the API and the database

| Rule | API | Database |
| --- | --- | --- |
| One running timer per user | Checked before starting | Partial unique index (only rows with an empty `ended_at`) |
| Sessions do not overlap | Checked before adding or editing | Exclusion constraint (`btree_gist`, `tstzrange`) |

The API checks exist to return clear errors. Concurrent requests can both pass them, so the database constraints have the final say, and the API returns 409.

### Times are stored in UTC and aggregated in the user's time zone

Stored values are UTC, and a day starts at midnight in each user's time zone. Statistics convert with PostgreSQL's `AT TIME ZONE`, which also handles days of 23 or 25 hours around daylight saving time. After a time zone change, past sessions are aggregated in the new zone.

A session that crosses midnight is split at midnight in the user's time zone, and each part counts toward its own day (23:30 to 00:30 next day counts 30 minutes for the first day and 30 minutes for the next). I considered counting the whole session on its start date, but a forgotten timer or a long session would pile onto one day and push a daily total past 24 hours, so I split it. The session list, however, filters by start date, so the same session can appear under a different date there than in the statistics.

During implementation I found time zone names that PostgreSQL and Python convert differently, and handled them as follows:

- `CET`, `EET`, `MET` and `WET` are rejected, because PostgreSQL reads them as abbreviations and ignores daylight saving time
- The two can carry different versions of the time zone data, which shifts results in some regions, so the session list, the statistics and "today" are all determined by PostgreSQL

### Left out at the current scale

- The session list is filtered by period, so it has no pagination
- The study streak aggregates all sessions up to today on every request. This will be revisited if the data grows significantly

## How it is built

I treat myself as the customer and work from problem to requirements to implementation. Next, I will use the app daily and improve what I notice.

- I decide the API specification and keep it in [docs/spec.md](docs/spec.md), updating that file before changing behaviour
- I use Claude Code in development, checking its plans and diffs as I go, and I review all of the code
- Work is split into GitHub issues, and each pull request comes with tests and is merged after CI passes
- The web UI will be generated with AI and reviewed by me

## Tests and checks

```bash
uv run pytest                # tests (use the TEST_DATABASE_URL database)
uv run ruff check .          # lint
uv run ruff format --check . # formatting check
```

Tests refuse to run against a database with the same name as the development one, and the data each test writes is rolled back. GitHub Actions runs the same checks on pull requests and on pushes to `main`.

## Repository layout

| Path | Contents |
| --- | --- |
| `backend/` | FastAPI application |
| `frontend/` | Web UI (not built yet) |
| `docs/spec.md` | Specification (Japanese) |
