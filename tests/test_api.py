"""API tests: each test calls an endpoint through TestClient
and checks the status code and the JSON. Uses the "client" fixture from conftest.py,
so the tv_test DB and FakeTMDB are used, never the real data or the real TMDB.

Every test starts from an EMPTY test DB, so tests that need a followed show
follow it first (Arrange), then send the one request being tested (Act), then
check the result (Assert).

What FakeTMDB knows: Severance (95396), genres Drama + Mystery, creator Dan Erickson,
season 0 (specials, must be skipped) + season 1 with 2 episodes, one airing in 3 days.
"""
from datetime import date, timedelta

from backend.app.main import app, get_tmdb
import jwt

from backend.app.auth import get_current_user
from backend.app import main, auth

SEVERANCE = 95396


def follow_severance(client):
    """Arrange helper: follow Severance and make sure it worked."""
    response = client.post("/follows", json={"show_id": SEVERANCE})
    assert response.status_code == 201


# ---------- GET /health ----------
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ---------- GET /search ----------
def test_search_returns_results(client):
    response = client.get("/search", params={"query": "severance"})
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 2
    assert results[0]["id"] == SEVERANCE
    assert results[0]["name"] == "Severance"
    assert results[1]["first_air_date"] is None  # TMDB sent "", my code turned it into null


def test_search_empty_query_is_refused(client):
    response = client.get("/search", params={"query": ""})
    assert response.status_code == 422


class BrokenTMDB:
    """A second fake: TMDB is down. Every call fails, like the real client after 5 retries."""

    def get(self, path, params=None):
        raise RuntimeError("TMDB is down")


def get_broken_tmdb():
    return BrokenTMDB()


def test_search_when_tmdb_is_down_returns_502(client):
    app.dependency_overrides[get_tmdb] = get_broken_tmdb  # only for this test
    response = client.get("/search", params={"query": "severance"})
    assert response.status_code == 502


# ---------- POST /follows ----------
def test_follow_new_show(client):
    response = client.post("/follows", json={"show_id": SEVERANCE})
    assert response.status_code == 201
    assert response.json() == {"id": SEVERANCE, "name": "Severance"}


def test_follow_twice_is_refused(client):
    follow_severance(client)
    response = client.post("/follows", json={"show_id": SEVERANCE})
    assert response.status_code == 409


def test_follow_unknown_show_returns_404(client):
    response = client.post("/follows", json={"show_id": 999999999})
    assert response.status_code == 404


# ---------- GET /follows ----------
def test_watchlist_is_empty_at_start(client):
    response = client.get("/follows")
    assert response.status_code == 200
    assert response.json() == []


def test_watchlist_shows_followed_show(client):
    follow_severance(client)
    response = client.get("/follows")
    assert response.status_code == 200
    shows = response.json()
    assert len(shows) == 1
    assert shows[0]["name"] == "Severance"
    assert shows[0]["genres"] == ["Drama", "Mystery"]
    in_3_days = (date.today() + timedelta(days=3)).isoformat()
    assert shows[0]["next_episode"] == {
        "season_number": 1,
        "episode_number": 2,
        "name": "Future Episode",
        "air_date": in_3_days,
    }


# ---------- GET /shows/{show_id} ----------
def test_show_details(client):
    follow_severance(client)
    response = client.get(f"/shows/{SEVERANCE}")
    assert response.status_code == 200
    show = response.json()
    assert show["name"] == "Severance"
    assert show["creators"] == ["Dan Erickson"]
    assert show["is_followed"] is True
    assert show["my_rating"] is None
    assert len(show["seasons"]) == 1  # season 0 (specials) was skipped by sync_show
    assert show["seasons"][0]["season_number"] == 1
    assert len(show["seasons"][0]["episodes"]) == 2


def test_unknown_show_returns_404(client):
    response = client.get("/shows/1")
    assert response.status_code == 404


def test_show_id_must_be_a_number(client):
    response = client.get("/shows/abc")
    assert response.status_code == 422


# ---------- GET /episodes/upcoming ----------
def test_upcoming_shows_future_episode(client):
    follow_severance(client)
    response = client.get("/episodes/upcoming", params={"days": 14})
    assert response.status_code == 200
    episodes = response.json()
    assert len(episodes) == 1  # the 2022 episode is in the past
    assert episodes[0]["show_name"] == "Severance"
    assert episodes[0]["name"] == "Future Episode"


def test_upcoming_is_empty_without_follows(client):
    response = client.get("/episodes/upcoming")
    assert response.status_code == 200
    assert response.json() == []


def test_upcoming_days_0_is_refused(client):
    response = client.get("/episodes/upcoming", params={"days": 0})
    assert response.status_code == 422


def test_upcoming_days_366_is_refused(client):
    response = client.get("/episodes/upcoming", params={"days": 366})
    assert response.status_code == 422


# ---------- PUT /ratings/{show_id} ----------
def test_rate_followed_show(client):
    follow_severance(client)
    response = client.put(f"/ratings/{SEVERANCE}", json={"rating": 9})
    assert response.status_code == 200
    assert response.json() == {"show_id": SEVERANCE, "rating": 9}


def test_rating_again_replaces_old_rating(client):
    follow_severance(client)
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 9})
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 7})
    response = client.get(f"/shows/{SEVERANCE}")
    assert response.json()["my_rating"] == 7


def test_rating_11_is_refused(client):
    follow_severance(client)
    response = client.put(f"/ratings/{SEVERANCE}", json={"rating": 11})
    assert response.status_code == 422


def test_rating_unfollowed_show_is_accepted(client):
    follow_severance(client)
    client.delete(f"/follows/{SEVERANCE}")  # the show stays in the DB, but isn't followed
    response = client.put(f"/ratings/{SEVERANCE}", json={"rating": 8})
    assert response.status_code == 200


def test_rating_show_not_in_db_syncs_it(client):
    # I never followed Severance, so rating it must copy it from (fake) TMDB first
    response = client.put(f"/ratings/{SEVERANCE}", json={"rating": 9})
    assert response.status_code == 200
    show = client.get(f"/shows/{SEVERANCE}").json()
    assert show["my_rating"] == 9
    assert show["is_followed"] is False


def test_rating_unknown_show_returns_404(client):
    response = client.put("/ratings/1", json={"rating": 8})
    assert response.status_code == 404


# ---------- DELETE /follows/{show_id} ----------
def test_unfollow(client):
    follow_severance(client)
    response = client.delete(f"/follows/{SEVERANCE}")
    assert response.status_code == 204
    assert client.get("/follows").json() == []


def test_unfollow_not_followed_returns_404(client):
    response = client.delete(f"/follows/{SEVERANCE}")
    assert response.status_code == 404


def test_rating_is_kept_after_unfollow(client):
    follow_severance(client)
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 7})
    client.delete(f"/follows/{SEVERANCE}")
    show = client.get(f"/shows/{SEVERANCE}").json()
    assert show["is_followed"] is False
    assert show["my_rating"] == 7


# ---------- DELETE /ratings/{show_id} ----------
def test_remove_rating(client):
    follow_severance(client)
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 7})
    response = client.delete(f"/ratings/{SEVERANCE}")
    assert response.status_code == 204
    assert client.get(f"/shows/{SEVERANCE}").json()["my_rating"] is None


def test_remove_missing_rating_returns_404(client):
    follow_severance(client)
    response = client.delete(f"/ratings/{SEVERANCE}")
    assert response.status_code == 404


# ---------- Login check (the real get_current_user, no network needed) ----------

def test_request_without_login_is_refused(client):
    app.dependency_overrides.pop(get_current_user)  # turn the real login check back on
    response = client.get("/follows")
    assert response.status_code == 401


def test_request_with_fake_token_is_refused(client):
    app.dependency_overrides.pop(get_current_user)
    response = client.get("/follows", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_health_needs_no_login(client):
    app.dependency_overrides.pop(get_current_user)
    response = client.get("/health")
    assert response.status_code == 200


def test_login_check_unavailable_returns_503(client, monkeypatch):
    # Supabase's keys can't be downloaded: a server problem, so 503 (not 401, which would sign the user out)
    app.dependency_overrides.pop(get_current_user)

    def fail_to_download(token):
        raise jwt.PyJWKClientConnectionError("Supabase keys could not be downloaded")

    monkeypatch.setattr(auth.jwks_client, "get_signing_key_from_jwt", fail_to_download)
    response = client.get("/follows", headers={"Authorization": "Bearer any-token"})
    assert response.status_code == 503


# ---------- Two users: each one sees only their own data ----------

OTHER_USER_ID = "00000000-0000-0000-0000-000000000002"


def switch_to_other_user():
    """From here on in this test, requests come from a second user."""
    app.dependency_overrides[get_current_user] = lambda: OTHER_USER_ID


def test_users_have_separate_watchlists(client):
    follow_severance(client)  # the test user follows Severance
    switch_to_other_user()
    assert client.get("/follows").json() == []
    assert client.get(f"/shows/{SEVERANCE}").json()["is_followed"] is False


def test_two_users_can_follow_the_same_show(client):
    follow_severance(client)
    switch_to_other_user()
    response = client.post("/follows", json={"show_id": SEVERANCE})
    assert response.status_code == 201


def test_users_have_separate_ratings(client):
    follow_severance(client)
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 9})
    switch_to_other_user()
    assert client.get(f"/shows/{SEVERANCE}").json()["my_rating"] is None


def test_unfollow_does_not_touch_other_users(client):
    follow_severance(client)
    switch_to_other_user()
    response = client.delete(f"/follows/{SEVERANCE}")  # the other user never followed it
    assert response.status_code == 404


# ---------- Daily sync (/cron/sync), protected by CRON_SECRET ----------

def test_cron_sync_refuses_without_secret(client, monkeypatch):
    monkeypatch.setattr(main, "CRON_SECRET", "test-secret")  # pretend the secret is set, only in this test
    response = client.post("/cron/sync")
    assert response.status_code == 401


def test_cron_sync_refuses_wrong_secret(client, monkeypatch):
    monkeypatch.setattr(main, "CRON_SECRET", "test-secret")
    response = client.post("/cron/sync", headers={"Authorization": "Bearer wrong"})
    assert response.status_code == 401


def test_cron_sync_syncs_followed_shows(client, monkeypatch):
    monkeypatch.setattr(main, "CRON_SECRET", "test-secret")
    follow_severance(client)
    response = client.post("/cron/sync", headers={"Authorization": "Bearer test-secret"})
    assert response.status_code == 200
    assert response.json() == {"synced": 1, "failed": []}


# ---------- my rating in the watchlist, and the ratings count (8.4) ----------
def test_watchlist_shows_my_rating(client):
    follow_severance(client)
    assert client.get("/follows").json()[0]["my_rating"] is None  # not rated yet
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 9.5})
    assert client.get("/follows").json()[0]["my_rating"] == 9.5


def test_ratings_count(client):
    assert client.get("/ratings/count").json() == {"count": 0}
    follow_severance(client)
    client.put(f"/ratings/{SEVERANCE}", json={"rating": 8})
    assert client.get("/ratings/count").json() == {"count": 1}
    client.delete(f"/follows/{SEVERANCE}")  # unfollowing keeps the rating, so it still counts
    assert client.get("/ratings/count").json() == {"count": 1}
