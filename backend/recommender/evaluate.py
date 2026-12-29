"""Offline evaluation of my recommender.
I hide part of my ratings, give the recommender only the rest,
and later check whether it finds the hidden shows I liked.
Nothing is written to the database: the hiding happens only in memory."""

import argparse
import os
import random

from backend.db import get_conn
from backend.recommender.data import load_rated_shows, load_genre_names
from backend.recommender.profile import build_profile
from backend.recommender.recommend import rank_candidates
from backend.sync.tmdb_client import TMDBClient

HIDE_FRACTION = 0.3  # I hide 30% of my ratings
SEED = 42  # fixed seed, so I get the same split on every run


def split_ratings(rated, hide_fraction=HIDE_FRACTION, seed=SEED):
    """rated: my rated shows, sorted by rating (highest first).
    Returns (visible, hidden). Both keep the original order."""
    n_hidden = round(len(rated) * hide_fraction)
    rng = random.Random(seed)  # my own random generator, so the seed affects only this split
    all_ids = sorted(show["id"] for show in rated)  # sorted, so ties in rating can't change the split
    hidden_ids = set(rng.sample(all_ids, n_hidden))
    visible = [show for show in rated if show["id"] not in hidden_ids]  # still sorted by rating
    hidden = [show for show in rated if show["id"] in hidden_ids]
    return visible, hidden


def popularity_top(tmdb, rated, n=10):
    """Version A: the n most-voted shows on TMDB that I haven't rated.
    The same list for every user - it ignores my taste completely."""
    rated_ids = set(show["id"] for show in rated)
    top = []
    page = 1
    while len(top) < n and page <= 5:  # 20 shows a page; 5 pages is far more than I need
        data = tmdb.get("/3/discover/tv", params={"sort_by": "vote_count.desc", "page": page})
        for res in data["results"]:
            if res["id"] not in rated_ids and len(top) < n:
                top.append({"id": res["id"], "name": res["name"]})
        page += 1
    return top


def print_top(title, top, hidden):
    """Print a top-10 list and mark the shows I hid."""
    hidden_ratings = {show["id"]: show["my_rating"] for show in hidden}
    print(title)
    for i, show in enumerate(top, start=1):
        mark = f"   <- hidden, I rated it {hidden_ratings[show['id']]}" if show["id"] in hidden_ratings else ""
        print(f"  {i:>2}. {show['name']}{mark}")


def print_debug(tmdb, visible, hidden, genre_names):
    """Debug view: my genre weights, and every candidate version B considered (best score first)
    with where it came from. It shows whether a hidden show never became a candidate,
    or became one and was ranked too low."""
    profile = build_profile(visible)
    print("My genre weights (visible ratings only), strongest first:")
    for genre_id, weight in sorted(profile["genres"].items(), key=lambda x: x[1], reverse=True):
        print(f"  {weight:+.2f}  {genre_names.get(genre_id, genre_id)}")

    hidden_ids = set(show["id"] for show in hidden)
    cands = rank_candidates(tmdb, visible, n=100)  # n=100 = all of them, best first
    print()
    print(f"All {len(cands)} candidates of version B, best score first:")
    for i, c in enumerate(cands, start=1):
        if isinstance(c["because"], str):
            source = c["because"]
        else:
            source = "genres " + " + ".join(genre_names.get(g, str(g)) for g in c["because"])
        genres = ", ".join(genre_names.get(g, str(g)) for g in c["genre_ids"])
        mark = "   <- HIDDEN" if c["id"] in hidden_ids else ""
        print(f"  {i:>2}. {c['score']:5.2f}  {c['name']}  [{genres}]  mentions={c.get('mentions', 0)}  from: {source}{mark}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--seed", type=int, default=SEED)  # a different seed = a different hidden set
    parser.add_argument("--show-candidates", action="store_true")  # print the debug view
    args = parser.parse_args()

    with get_conn() as conn:
        rated = load_rated_shows(conn, args.user_id)
        genre_names = load_genre_names(conn)
    visible, hidden = split_ratings(rated, seed=args.seed)

    print(f"{len(rated)} ratings: {len(visible)} visible, {len(hidden)} hidden")
    print("Hidden shows:")
    for show in hidden:
        print(f"  {show['my_rating']:>4}  {show['name']}")

    tmdb = TMDBClient(os.environ["TMDB_TOKEN"])  # .env is loaded by backend.db
    print()
    print_top("Version A (popularity):", popularity_top(tmdb, visible), hidden)
    print()
    print_top("Version B (my recommender):", rank_candidates(tmdb, visible), hidden)

    if args.show_candidates:
        print()
        print_debug(tmdb, visible, hidden, genre_names)


if __name__ == "__main__":
    main()
