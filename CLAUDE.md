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
- `backend/app/main.py`: FastAPI app, all endpoints.
- `backend/app/schemas.py`: the API's In/Out models.
- `backend/recommender/`: Level 4. `data.py` (reads my ratings + genre names
  from the DB), `profile.py` (taste profile, pure), `candidates.py` (TMDB
  candidates, tmdb passed in), `score.py` (pure), `recommend.py` (`recommend()`
  glues them: top n with a reason).
- `sql/schema.sql`, `sql/queries.sql`, `sql/fake_data.sql`.

## Database design decisions
- TMDB ids are primary keys, so re-loading a show updates it.
- No seasons table; each episode has `season_number`.
- Linking tables `show_genres`, `show_creators` (many-to-many).
- `episodes`: UNIQUE (show_id, season_number, episode_number).
- `ratings`: NUMERIC(3,1), CHECK 1..10 (one decimal allowed, e.g. 9.5; changed in step 4.2). One rating and one follow per show (single user, no login).
- `raw_tmdb`: full original JSON per (endpoint, tmdb_id).
- No index on `episodes.air_date` yet, on purpose (Level 6 measures it).

## Levels
- Level 0, setup: DONE
- Level 1, schema + 3 queries: DONE
- Level 2, sync from TMDB: DONE (fixed `except httpx.RequestError as e`)
- Level 3, backend API (FastAPI) + first tests: IN PROGRESS
- Level 4, recommender (content-based, from my ratings)
- Level 5, React frontend (Vite)
- Level 6, quality: pytest + GitHub Actions CI, air_date index measurement,
  offline recommender evaluation (A = popularity vs B = mine)
- Level 7, AWS deploy on the FREE plan only (never upgrade; 6-month limit)
- Level 8, README, CV entry, tag v1.0

## Current level: Level 4, recommender
Level 3: all 8 endpoints in `backend/app/main.py`, models in
`backend/app/schemas.py`, tests in `tests/` (17 model tests + 26 API tests,
test DB `tv_test`, fake TMDB in `tests/conftest.py`). Still to confirm: full
pytest run (43 passed) and commit/push.
Decisions in the API: follow = sync_show() + insert into follows; rating does
NOT require following (a show missing from the DB is synced first, step 4.2);
unfollowing keeps the rating; one DB connection per request (get_db), one
shared TMDB client (get_tmdb).
Level 4 status: 4.2-4.7 done (26 real ratings, one decimal allowed;
`GET /recommendations?n=10` in main.py, model `RecommendationOut`: id, name,
poster_path, reason, score; fewer than 3 ratings = empty list; 422 n not 1-40;
502 TMDB failed). Next: 4.8 unit tests, 4.9 commit.
Level 4 decisions:
- Taste profile: weight = sum of my deviations from my overall average / (n + 2)
  (shrinkage, k = 2), for genres and for creators.
- Candidates: TMDB /3/tv/{id}/recommendations for my top 5 rated shows +
  /3/discover/tv for pairs of my top 3 liked genres (with_genres "A,B" = AND);
  PER_SOURCE = 5 results from each source; drop rated shows and duplicates;
  keep up to 40; no language or Animation filter (my choice);
  one /3/tv/{id} details call each for genres + creators; kept in memory only
  (never sync_show for candidates).
- Score = average of the candidate's genre weights + 1 if it shares a creator
  with a positive weight + 0.05 * TMDB vote_average (TMDB_VOTE_FACTOR). Top 10,
  each with a reason ("you rated X 9.4" or "because you like A and B").
- Pure functions in `backend/recommender/` (no DB, no TMDB); the endpoint
  gathers data and calls them. Described as content-based scoring with TMDB
  candidates (TMDB uses other people's data).

## Website design (step 3.4)
Whiteboard: https://claude.ai/artifact/8fHPPGRqiuv8aD6cKsP9Bb
- Top bar with 4 tabs: My Watchlist (default), Upcoming, Recommendations,
  My Stats (optional). Switching tabs is frontend only, no endpoint.
- Show page (opens when a show is clicked anywhere): details, seasons and
  episodes, rate 1-10, follow/unfollow.
- My Watchlist: table (poster, name, genres, first air date, next episode),
  search TMDB by name, follow from the results, unfollow.
- Upcoming: episodes of followed shows in a range (number + unit; default
  14 days, max 1 year), grouped by day. Calendar view maybe later (Level 5).
- Recommendations: ~10 shows, each with a reason (Level 4).
- My Stats (optional): favorite show, favorite genre, finished favorites, counts.
- Decisions: rate whole shows only (no episode ratings); no watched-episode
  tracking for now; follow = sync from TMDB + save; rating does not
  require following (changed in Level 4).

## Decisions already made
- No real A/B testing (one user = no statistical meaning). Use the offline
  A vs B evaluation instead.
- Testing = pytest unit tests + API tests + GitHub Actions CI.
- AWS on the free plan; take screenshots/demo video while the site is live.
