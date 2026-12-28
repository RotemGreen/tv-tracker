"""Shared test setup for API tests
pytest loads this file automatically, so every test file can use the "client" fixture.
API tests never touch the real DB or the real TMDB:
- get_db is replaced by get_test_db: the separate tv_test database, wiped before each test
- get_tmdb is replaced by FakeTMDB: fixed answers, no network, no token needed
- get_current_user is replaced by a fixed test user: no real login, no network
"""
import os
from datetime import date, timedelta

import httpx
import psycopg
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from backend.app.main import app, get_db, get_tmdb
from backend.app.auth import get_current_user

load_dotenv()
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
TEST_USER_ID = "00000000-0000-0000-0000-000000000001"  # a fixed fake user for every API test


class FakeTMDB:
    """Behaves like TMDBClient (it has the same .get method), but returns fixed data.
    It knows one show: Severance (95396). Any other show id gets a 404, like real TMDB."""

    def get(self, path, params=None):
        if path == "/3/search/tv":
            return {"results": [
                {"id": 95396, "name": "Severance", "first_air_date": "2022-02-17", "poster_path": "/sev.jpg"},
                {"id": 555, "name": "Not Aired Yet", "first_air_date": "", "poster_path": None},
            ]}

        if path == "/3/tv/95396":
            return {
                "id": 95396,
                "name": "Severance",
                "overview": "Office workers with split memories.",
                "first_air_date": "2022-02-17",
                "status": "Returning Series",
                "vote_average": 8.4,
                "poster_path": "/sev.jpg",
                "genres": [{"id": 18, "name": "Drama"}, {"id": 9648, "name": "Mystery"}],
                "created_by": [{"id": 1, "name": "Dan Erickson"}],
                "seasons": [{"season_number": 0}, {"season_number": 1}],  # 0 = specials, skipped
            }

        if path == "/3/tv/95396/season/1":
            in_3_days = (date.today() + timedelta(days=3)).isoformat()  # always in the future
            return {"episodes": [
                {"id": 1001, "name": "Good News About Hell", "air_date": "2022-02-17",
                 "season_number": 1, "episode_number": 1, "vote_average": 8.1, "runtime": 57},
                {"id": 1002, "name": "Future Episode", "air_date": in_3_days,
                 "season_number": 1, "episode_number": 2, "vote_average": None, "runtime": None},
            ]}

        # any other path: answer like real TMDB does for an unknown show
        request = httpx.Request("GET", "https://api.themoviedb.org" + path)
        response = httpx.Response(404, request=request)
        raise httpx.HTTPStatusError("404 Not Found", request=request, response=response)


def get_test_db():
    """Same as get_db in main.py, but connects to tv_test."""
    conn = psycopg.connect(TEST_DATABASE_URL)
    try:
        yield conn
    finally:
        conn.close()


def get_fake_tmdb():
    return FakeTMDB()


@pytest.fixture
def client():
    # 1. clean start: empty every table of the test DB
    #    (CASCADE also empties follows, ratings, episodes and the linking tables)
    conn = psycopg.connect(TEST_DATABASE_URL)
    conn.execute("TRUNCATE shows, genres, creators, raw_tmdb CASCADE;")
    conn.commit()
    conn.close()

    # 2. swap the real DB, the real TMDB and the real login check for the test ones
    app.dependency_overrides[get_db] = get_test_db
    app.dependency_overrides[get_tmdb] = get_fake_tmdb
    app.dependency_overrides[get_current_user] = lambda: TEST_USER_ID  # skip the real login check

    # 3. the test runs here
    yield TestClient(app)

    # 4. clean up: put the real dependencies back
    app.dependency_overrides.clear()
