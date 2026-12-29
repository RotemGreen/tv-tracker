"""Offline evaluation of my recommender.
I hide part of my ratings, give the recommender only the rest,
and later check whether it finds the hidden shows I liked.
Nothing is written to the database: the hiding happens only in memory."""

import argparse
import random

from backend.db import get_conn
from backend.recommender.data import load_rated_shows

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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", required=True)
    args = parser.parse_args()

    with get_conn() as conn:
        rated = load_rated_shows(conn, args.user_id)
    visible, hidden = split_ratings(rated)

    print(f"{len(rated)} ratings: {len(visible)} visible, {len(hidden)} hidden")
    print("Hidden shows:")
    for show in hidden:
        print(f"  {show['my_rating']:>4}  {show['name']}")


if __name__ == "__main__":
    main()