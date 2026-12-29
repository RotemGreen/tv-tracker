# TV Tracker

[![Tests](https://github.com/RotemGreen/tv-tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/RotemGreen/tv-tracker/actions/workflows/tests.yml)

A web app that tracks new episodes of the TV shows you follow, lets you rate shows, and suggests new shows using my own recommendation logic based on those ratings.

**Live:** [tv-tracker-rotem.vercel.app](https://tv-tracker-rotem.vercel.app) (sign in with any Google account; every account gets its own watchlist).

I built it as a personal project to practice software engineering end to end: a data pipeline from an external API, a relational database, a REST API, a recommender, a React frontend, login, tests and deployment.

**Status:** live. Next: website improvements (see [Roadmap](#roadmap)).

## Features

- **Accounts**: sign in with Google. Every user has their own follows, ratings and recommendations, and can't see anyone else's.
- **Search and follow shows**: search TMDB by name and follow a show. Following copies the show and all its episodes into my database.
- **Upcoming episodes**: see every episode of my followed shows that airs in the next N days (14 by default, up to a year).
- **Ratings**: rate any show from 1 to 10 (one decimal, e.g. 9.5). A show that isn't in the database yet is synced first.
- **Recommendations**: get the top shows you're likely to enjoy, each with a reason, such as "because you like Drama and Comedy".
- **Always current**: every followed show is re-synced from TMDB once a day, so new episodes and changed air dates show up by themselves.

## Tech stack

| Layer | Tools |
|---|---|
| Language | Python |
| API | FastAPI, Uvicorn, Pydantic |
| Database | PostgreSQL on Supabase (Docker locally, for tests), psycopg |
| Login | Supabase Auth (Google sign-in), JWTs verified with PyJWT |
| External data | TMDB API, httpx |
| Frontend | React, Vite |
| Tests | pytest, FastAPI TestClient |
| Hosting | Vercel (API as a Python function in Frankfurt, website as static files, daily scheduled sync) |

## Architecture

Data flows one way:

```
TMDB API  ->  sync pipeline  ->  PostgreSQL  ->  FastAPI  ->  React website
             (backend/sync)      (Supabase)     (backend/app)      |
                                                    ^              |
                                                    |   token      v
                                                    +------  Supabase Auth (Google)
```

- The **sync pipeline** is the only code that writes TMDB data into the database. It runs when a show is followed, and once a day for every followed show.
- The **API** is the only way the website reaches the data. The website never talks to the database directly.
- **Login:** the website signs in with Google through Supabase Auth and sends the access token (a JWT) with every request. The API checks the token's signature with Supabase's public key and takes the user id from it. A request without a valid token gets `401`.
- The **recommender** is made of pure functions (no database, no network), so it's easy to test. The API endpoint collects the data and passes it in.

## How the sync pipeline works

`backend/sync/` copies a show and all its episodes from TMDB into PostgreSQL:

- **One client for every TMDB call** (`tmdb_client.py`), with a 10-second timeout. It retries rate limits (429) and server errors (5xx) with exponential backoff (waiting 1, 2, 4, 8… seconds). It never retries a 404 or a bad token.
- **Validation with Pydantic** (`models.py`): TMDB's data is checked and cleaned before it's saved. Text dates become real dates, and empty strings become `NULL`.
- **Upserts** (`loader.py`): every write is `INSERT … ON CONFLICT DO UPDATE`, so syncing the same show twice updates it instead of duplicating it.
- **One transaction per show** (`run.py`): a show is saved completely or not at all.
- TMDB's original JSON is also stored in `raw_tmdb`, so a field I didn't save can be recovered without calling the API again.

## How the recommender works

It's content-based: it learns what kind of show a user likes from their own ratings. (Collaborative filtering would need ratings from many users.)

1. **Taste profile:** for each genre and each creator, a weight shows how my ratings there compare to my overall average. I use shrinkage (`sum of deviations / (n + 2)`), so a genre I've rated only once counts less than one I've rated ten times.
2. **Candidates** (up to 45), from two sources. Shows I already rated are never candidates.
   - **Similar shows:** every show I rated above my own average (at most 15) is a *seed*. For each seed I read TMDB's list of similar shows and count how many seeds point to each show (its *mentions*). The 30 most-mentioned shows go in. On a tie, the show closer to the top of its list goes first, so every seed's best matches get in, not only my top seed's.
   - **Genre search:** for pairs of my 3 favorite genres, the 5 most-voted TMDB shows with both genres. Shows with a genre I dislike or never rated are skipped (this is what kept out anime and kids' shows).
3. **Score:** the average of the candidate's genre weights, +1 if it shares a creator I like, +0.5 for each seed that points to it, plus a small TMDB-rating part (`0.05 × vote_average`). This way my taste outweighs popularity, and a show several of my favorites point to beats a show that only matches my genres.
4. **Result:** the top N shows, each with a reason.

## API

Every endpoint except `/health` and `/cron/sync` needs a valid login token (`Authorization: Bearer <token>`) and works on the signed-in user's own data.

| Method | Path | What it does |
|---|---|---|
| GET | `/search?query=...` | Search TMDB for shows by name |
| POST | `/follows` | Follow a show (syncs it from TMDB first) |
| GET | `/follows` | My followed shows, with each one's next episode |
| DELETE | `/follows/{show_id}` | Unfollow a show (its rating is kept) |
| GET | `/shows/{show_id}` | A show's details, seasons and episodes |
| PUT | `/ratings/{show_id}` | Rate a show from 1 to 10 |
| DELETE | `/ratings/{show_id}` | Remove my rating |
| GET | `/episodes/upcoming?days=14` | Upcoming episodes of my followed shows |
| GET | `/recommendations?n=10` | Top N recommendations, each with a reason |
| POST | `/cron/sync` | Re-sync every followed show; called daily by a Vercel Schedule, protected by a shared secret |
| GET | `/health` | Health check |

Errors use standard status codes: 401 (not signed in), 404 (unknown show), 409 (already following), 422 (invalid input) and 502 (TMDB failed). Interactive docs are at `/docs` when the server is running.

## Database

9 tables (`sql/schema.sql`): `shows`, `episodes`, `genres`, `show_genres`, `creators`, `show_creators`, `follows`, `ratings`, `raw_tmdb`.

- TMDB ids are the primary keys, so loading a show again updates it.
- Many-to-many relations (show ↔ genre, show ↔ creator) use linking tables.
- `episodes` is unique on `(show_id, season_number, episode_number)`.
- `ratings` has a `CHECK` that keeps every rating between 1 and 10.
- Shows, episodes, genres and creators are **shared** by all users. Only `follows` and `ratings` belong to a user: their primary key is `(user_id, show_id)`.
- Changes to the live database are done with migrations (`sql/migrations/`), and `sql/schema.sql` always shows the current shape.
- **Row Level Security** is on for every table with no policies, so Supabase's public Data API can't read or write anything. Only my API, connecting as the tables' owner, can.
- **Index on `episodes.air_date`:** on a benchmark of 500,000 fake episodes (`sql/bench_data.sql`), the upcoming-episodes query took about **14 ms** without the index (a full table scan) and about **3 ms** with it (an index scan), measured with `EXPLAIN ANALYZE`.

## Tests

64 tests with pytest. GitHub Actions runs all of them on every push, on a fresh Linux machine with its own Postgres (`.github/workflows/tests.yml`):

- **Model tests**: the Pydantic models accept and reject the right data.
- **API tests**: every endpoint, including error cases, through FastAPI's TestClient. They also check the login (no token or a fake token gets `401`), that two users never see each other's data, and that the daily sync refuses calls without the secret.
- **Recommender tests**: small hand-made profiles where the right answer is known. For example, a show I rated is never recommended, and a loved genre ranks above a disliked one.

The tests never touch my real data or the real TMDB. They use a separate `tv_test` database that's wiped before each test, a fake TMDB client with fixed answers, and a fixed fake user instead of a real login.

## Deployment

- **Database:** PostgreSQL on Supabase (Frankfurt), reached through Supabase's connection pooler.
- **API:** the FastAPI app runs on Vercel as a Python function in Frankfurt (`fra1`), next to the database. `app.py` at the project root exposes it, and `vercel.json` sets the region and the daily schedule.
- **Website:** Vercel runs `npm run build` in `frontend/` and serves the static files. The API's address and Supabase's public key come from `frontend/.env.production`.
- **Secrets** (`DATABASE_URL`, `TMDB_TOKEN`, `CRON_SECRET`) live only in Vercel's environment variables and my local `.env`, never in git.
- **Daily sync:** a Vercel Schedule calls `POST /cron/sync` every day at 03:00 UTC.
- Every `git push` to `main` redeploys both the API and the website.

## Running it locally

Requirements: Python 3.12, Node.js, Docker, and a free [TMDB](https://www.themoviedb.org/settings/api) API read access token.

```bash
# 1. Install the Python packages
python -m venv .venv
.venv\Scripts\activate          # on macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. Create a .env file in the project root
#    TMDB_TOKEN=<your TMDB read access token>
#    DATABASE_URL=postgresql://tv:tv@localhost:5432/tv          (or a Supabase connection string)
#    TEST_DATABASE_URL=postgresql://tv:tv@localhost:5432/tv_test
#    SUPABASE_URL=https://<project-ref>.supabase.co             (login tokens are checked against it)

# 3. Start PostgreSQL and create the tables
docker compose up -d db
Get-Content sql/schema.sql | docker compose exec -T db psql -U tv -d tv

# 4. Run the API, then open http://127.0.0.1:8000/docs
uvicorn backend.app.main:app --reload

# 5. Run the website (needs Node.js), then open http://localhost:5173
cd frontend
npm install
npm run dev
```

The website needs `frontend/.env.development` with `VITE_API_URL`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`, and Google sign-in set up in a Supabase project.

Sync shows from the command line:

```bash
python -m backend.sync.run --search "Severance"   # find a show's TMDB id
python -m backend.sync.run --show 95396           # sync one show
python -m backend.sync.run --followed             # re-sync every followed show
```

Run the tests (create the test database once first):

```bash
docker compose exec db psql -U tv -d tv -c "CREATE DATABASE tv_test;"
Get-Content sql/schema.sql | docker compose exec -T db psql -U tv -d tv_test
python -m pytest
```

## Project structure

```
app.py               entry point for Vercel (exposes backend/app/main.py)
vercel.json          Vercel settings: region and the daily sync schedule
requirements.txt     Python packages
backend/
  db.py              get_conn(): the one way to connect to the database
  sync/              TMDB client, Pydantic models, upserts, sync command line
  app/               FastAPI app (main.py), login check (auth.py), response models (schemas.py)
  recommender/       taste profile, candidates, scoring, recommend()
frontend/            React app (Vite): pages, login, posters, privacy page
sql/                 schema, migrations, example queries, fake data for testing
tests/               model, API and recommender tests
docker-compose.yml   PostgreSQL 16 container for local development and tests
```

## Roadmap

- [x] Setup: Git, virtual environment, PostgreSQL in Docker
- [x] Database schema and SQL queries
- [x] Sync pipeline from TMDB
- [x] REST API with FastAPI, plus model and API tests
- [x] Recommender, plus unit tests
- [x] React frontend: watchlist, upcoming episodes, show page, recommendations
- [x] Accounts and deployment: Google sign-in, per-user data, Supabase + Vercel, daily sync
- [x] Quality: GitHub Actions CI, measuring an index on `episodes.air_date` with `EXPLAIN ANALYZE`, better recommender candidates
- [ ] Website improvements: clickable search results, clearer onboarding, sorting and filtering, an episode calendar

## Credits

This product uses the TMDB API but is not endorsed or certified by TMDB. Show data and images come from [The Movie Database (TMDB)](https://www.themoviedb.org/).
