"""Checks the whole API flow of backend/app/main.py against my running server, Prints PASS or FAIL for every step.
"""
import sys

import httpx

from backend.db import get_conn

BASE = "http://127.0.0.1:8000"
SEVERANCE = 95396

passed = 0
failed = 0


def report(step, ok, message):
    """Print one PASS/FAIL line and count it."""
    global passed, failed
    if ok:
        passed += 1
        print(f"PASS  {step}: {message}")
    else:
        failed += 1
        print(f"FAIL  {step}: {message}")


def call(step, method, path, expected_status, json=None, params=None):
    """Send one request and check its status code. Returns the response."""
    response = httpx.request(method, BASE + path, json=json, params=params, timeout=120)
    ok = response.status_code == expected_status
    message = f"{method} {path} -> {response.status_code} (expected {expected_status})"
    if not ok:
        message += "\n        response: " + response.text[:300]
    report(step, ok, message)
    return response


# ---------- clean start: no follows, no ratings ----------
conn = get_conn()
conn.execute("TRUNCATE follows, ratings;")
conn.commit()
conn.close()
print("Cleared follows and ratings.\n")

# ---------- health and search ----------
call(1, "GET", "/health", 200)

r = call(2, "GET", "/search", 200, params={"query": "severance"})
if r.status_code == 200:
    ids = []
    for show in r.json():
        ids.append(show["id"])
    report("2b", SEVERANCE in ids, "search results include Severance (95396)")

call(3, "GET", "/search", 422, params={"query": ""})

# ---------- follow ----------
r = call(4, "POST", "/follows", 201, json={"show_id": SEVERANCE})
if r.status_code == 201:
    report("4b", r.json()["name"] == "Severance", "follow returns the show's name")

call(5, "POST", "/follows", 409, json={"show_id": SEVERANCE})
call(6, "POST", "/follows", 404, json={"show_id": 999999999})

second_show = None
if len(sys.argv) > 1:
    second_show = int(sys.argv[1])
    call(7, "POST", "/follows", 201, json={"show_id": second_show})
else:
    print("SKIP  7: no 2nd show id given")

# ---------- watchlist ----------
r = call(8, "GET", "/follows", 200)
if r.status_code == 200:
    shows = r.json()
    expected_count = 2 if second_show else 1
    report("8b", len(shows) == expected_count, f"watchlist has {len(shows)} show(s), expected {expected_count}")
    names = []
    for show in shows:
        names.append(show["name"])
    report("8c", names == sorted(names), f"watchlist is sorted by name: {names}")

# ---------- show page ----------
r = call(9, "GET", f"/shows/{SEVERANCE}", 200)
if r.status_code == 200:
    show = r.json()
    report("9b", show["is_followed"] is True, "is_followed is true")
    report("9c", show["my_rating"] is None, "my_rating is null")
    report("9d", len(show["seasons"]) > 0, f"has {len(show['seasons'])} season(s)")

call(10, "GET", "/shows/1", 404)

# ---------- upcoming ----------
r = call(11, "GET", "/episodes/upcoming", 200, params={"days": 365})
if r.status_code == 200:
    dates = []
    for episode in r.json():
        dates.append(episode["air_date"])
    report("11b", dates == sorted(dates), f"{len(dates)} upcoming episode(s), sorted by date")

call(12, "GET", "/episodes/upcoming", 422, params={"days": 0})

# ---------- rating ----------
call(13, "PUT", f"/ratings/{SEVERANCE}", 200, json={"rating": 9})
call(14, "PUT", f"/ratings/{SEVERANCE}", 200, json={"rating": 7})

r = call(15, "GET", f"/shows/{SEVERANCE}", 200)
if r.status_code == 200:
    report("15b", r.json()["my_rating"] == 7, "rating was replaced (7), not added")

call(16, "PUT", f"/ratings/{SEVERANCE}", 422, json={"rating": 11})

# ---------- unfollow ----------
call(17, "DELETE", f"/follows/{SEVERANCE}", 204)
call(18, "DELETE", f"/follows/{SEVERANCE}", 404)
call(19, "PUT", f"/ratings/{SEVERANCE}", 200, json={"rating": 8})  # no follow needed to rate

r = call(20, "GET", f"/shows/{SEVERANCE}", 200)
if r.status_code == 200:
    show = r.json()
    report("20b", show["is_followed"] is False, "is_followed is false after unfollow")
    report("20c", show["my_rating"] == 8, "rating works and is kept after unfollow")

# ---------- remove rating ----------
call(21, "DELETE", f"/ratings/{SEVERANCE}", 204)
call("21b", "DELETE", f"/ratings/{SEVERANCE}", 404)

# ---------- leave data for the next steps ----------
call(22, "POST", "/follows", 201, json={"show_id": SEVERANCE})

print(f"\n{passed} passed, {failed} failed")
