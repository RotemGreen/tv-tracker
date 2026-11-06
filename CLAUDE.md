# TV Watch-Next Tracker

Personal project for my CV. Follow shows, see upcoming episodes, rate shows,
get recommendations. Stack: Python, FastAPI, Postgres (Docker), TMDB API,
React, small AWS deploy at the end. Windows + PowerShell.

## How you must help me
- I am learning. I write the core logic myself. Do NOT write whole solutions.
- Explain concepts briefly, give hints, and review my code when I ask.
- When I paste an error, explain what it means before suggesting a fix.
- Before running commands or editing files, tell me what and why.

## Project rules
- Secrets live in .env, which is gitignored. Never print or commit tokens.
- Run Python from the project root inside the .venv.
- Postgres runs via `docker compose up -d db` (user tv, password tv, db tv).
- Commit after every level, e.g. "Level 1: schema and queries".

## Current level: Level 1, database schema (sql/schema.sql)
Goal: tables for shows, episodes, ratings and follows, plus a table keeping
raw API responses, and three SQL queries I write myself in sql/queries.sql.
Design decisions:
- TMDB ids are the primary keys, so loading a show twice updates it.
- Seasons are not a table; each episode has a season_number.
- Tables: shows, genres, show_genres, creators, show_creators, episodes,
  follows, ratings, raw_tmdb (endpoint, tmdb_id, payload JSONB, fetched_at).
- episodes: UNIQUE (show_id, season_number, episode_number).
- ratings: rating CHECK between 1 and 10. raw_tmdb: UNIQUE (endpoint, tmdb_id).
- No index on episodes.air_date yet (Level 6 measures it).
Queries to write: (1) episodes airing in the next 14 days for followed shows,
(2) my average rating per genre, (3) shows rated 8+ with no future episode.