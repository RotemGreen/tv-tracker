# TV Watch-Next Tracker

Personal side project for my CV ("Coursework and Projects" section).
Follow shows, see upcoming episodes, rate shows, get recommendations.
Stack: Python, FastAPI, PostgreSQL (in Docker), TMDB API, React, small AWS
deploy at the end. I work on Windows with PowerShell and VS Code.

Full roadmap (all levels, substeps, open questions), the single source of truth:
https://claude.ai/artifact/8E14xHW4gJnvKitVqsaNbX

## How you must help me
- I am the engineer; you are my guide. I want to UNDERSTAND, not vibecode.
- I write the core logic myself. Do NOT write whole solutions. Give hints,
  explain concepts, and review my code when I ask.
- Before each step, explain briefly what we are doing and why the project
  needs it (its purpose).
- Keep explanations simple and short, for a student seeing this for the first
  time. Only what is needed now.
- Keep code as simple as possible (student level, no fancy constructs) while
  still correct.
- When I paste an error, explain what it means before suggesting a fix.
- Before running commands or editing files, tell me what and why.
- When something connects to an earlier level, say how.

## Project rules
- Secrets live in `.env` (gitignored): `TMDB_TOKEN`, `DATABASE_URL`.
  Never print, paste or commit them.
- Run Python from the project root, inside `.venv`
  (e.g. `python -m backend.sync.run --show 95396`).
- Postgres runs in Docker. Start it at the beginning of every session:
  `docker compose up -d db` (user tv, password tv, db tv, port 5432).
  "service db is not running" = it isn't started yet.
- Open a SQL prompt: `docker compose exec db psql -U tv -d tv`
- Commit after every level, e.g. "Level 3: API". Small fixes get their own commit.
- `sql/fake_data.sql` is for a test database only. Never load it into the
  real database (its genre names and ids clash with real TMDB data).
- Tests must never call the real TMDB or touch the real database.

## Architecture (data flows one way)
TMDB API -> sync pipeline (backend/sync) -> Postgres -> FastAPI (backend/app)
-> React website. The website and the recommender never touch the database
directly; everything goes through the API.

## Folder map
- `docker-compose.yml`: the Postgres 16 container, data in the `pgdata` volume.
- `backend/db.py`: `get_conn()`, the one way to connect to the DB.
- `backend/sync/tmdb_client.py`: every TMDB call; retries 429/5xx with
  exponential backoff, never retries 404 / bad token.
- `backend/sync/models.py`: Pydantic `ShowIn`, `EpisodeIn`; validate and
  convert TMDB data ("" -> None, text -> date).
- `backend/sync/loader.py`: one SQL upsert per kind of data (no TMDB calls,
  no commits).
- `backend/sync/run.py`: the manager. `sync_show()` (one commit per show,
  skips season 0) + CLI `--search`, `--show`, `--followed`.
- `backend/sync/smoke_test.py`: first TMDB call, proves the token works.
- `backend/app/main.py`: FastAPI app (only `/health` so far).
- `backend/recommender/`: empty, Level 4.
- `sql/schema.sql`, `sql/queries.sql`, `sql/fake_data.sql`.

## Database design decisions
- TMDB ids are primary keys, so re-loading a show updates it.
- No seasons table; each episode has `season_number`.
- Linking tables `show_genres`, `show_creators` (many-to-many).
- `episodes`: UNIQUE (show_id, season_number, episode_number).
- `ratings`: CHECK 1..10. One rating and one follow per show (single user, no login).
- `raw_tmdb`: full original JSON per (endpoint, tmdb_id).
- No index on `episodes.air_date` yet, on purpose (Level 6 measures it).

## Levels
- Level 0, setup: DONE
- Level 1, schema + 3 queries: DONE
- Level 2, sync from TMDB: DONE (fixed `except httpx.RequestError as e`)
- Level 3, backend API (FastAPI) + first tests: NEXT
- Level 4, recommender (content-based, from my ratings)
- Level 5, React frontend (Vite)
- Level 6, quality: pytest + GitHub Actions CI, air_date index measurement,
  offline recommender evaluation (A = popularity vs B = mine)
- Level 7, AWS deploy on the FREE plan only (never upgrade; 6-month limit)
- Level 8, README, CV entry, tag v1.0

## Current level: Level 3, backend API
Start with: commit the Level 2 cleanups, delete the fake data
(`TRUNCATE shows, genres, creators, raw_tmdb CASCADE;`), then design the
endpoints on paper with me before writing code.

## Decisions already made
- No real A/B testing (one user = no statistical meaning). Use the offline
  A vs B evaluation instead.
- Testing = pytest unit tests + API tests + GitHub Actions CI.
- AWS on the free plan; take screenshots/demo video while the site is live.
