"""Rates my real shows through my running API (step 4.2).
For each show I search TMDB by name, take the top result, and PUT my rating.
Rating a show that isn't in my DB syncs it first, so this takes a minute.

Run:  python -m scripts.rate_my_shows --dry-run   (only shows which show each name matches)
      python -m scripts.rate_my_shows             (really rates them)
If a name matches the wrong show, I put its TMDB id instead of the name.
"""
import sys

import httpx

BASE = "http://127.0.0.1:8000"

# (name to search, or TMDB id if the search picks the wrong show, my rating)
MY_SHOWS = [
    ("Widow's Bay", 9.5),
    ("Succession", 9.8),
    ("Ted Lasso", 9),
    ("Shrinking", 8.7),
    ("Stick", 7.2),
    ("The White Lotus", 8.9),
    ("Veep", 9.4),
    ("Brooklyn Nine-Nine", 4),
    ("The Good Place", 6.5),
    ("The Bear", 6),
    ("Killing Eve", 8),
    ("Andor", 9.5),
    ("Only Murders in the Building", 9.5),
    ("Loot", 7.2),
    ("Parks and Recreation", 8.6),
    ("Dig", 8.5),
    ("Schitt's Creek", 9.4),
    ("The Studio", 9.2),
    ("Hacks", 7.5),
    ("Derry Girls", 9),
    ("Black Doves", 5),
    ("The Night Agent", 5),
    ("The Gentlemen", 4),
    ("Lupin", 4),
    ("Nobody Wants This", 5.6),
    ("Modern Family", 8.5),
]


def find_show_id(name_or_id):
    """Return (id, label) for a name (top search result) or for an id I already know."""
    if isinstance(name_or_id, int):
        return name_or_id, f"id {name_or_id}"
    response = httpx.get(BASE + "/search", params={"query": name_or_id}, timeout=60)
    response.raise_for_status()
    results = response.json()
    if len(results) == 0:
        return None, "no results"
    top = results[0]
    year = (top["first_air_date"] or "????")[:4]
    return top["id"], f'{top["name"]} ({year}), id {top["id"]}'


def main():
    dry_run = "--dry-run" in sys.argv
    problems = 0
    for name_or_id, rating in MY_SHOWS:
        show_id, label = find_show_id(name_or_id)
        if show_id is None:
            problems += 1
            print(f"MISSING  {name_or_id}: {label}")
            continue
        if dry_run:
            print(f"MATCH    {name_or_id!s:30} -> {label}")
            continue
        response = httpx.put(f"{BASE}/ratings/{show_id}", json={"rating": rating}, timeout=180)
        if response.status_code == 200:
            print(f"RATED    {label}: {rating}")
        else:
            problems += 1
            print(f"FAIL     {label}: {response.status_code} {response.text}")
    print(f"\nDone. {len(MY_SHOWS)} shows, {problems} problems.")


if __name__ == "__main__":
    main()
