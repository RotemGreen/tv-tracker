"""My recommender's main function: loads the signed-in user's ratings, builds their taste profile,
gets candidates from TMDB, scores them and returns the top n with a reason."""

from backend.recommender.data import load_rated_shows, load_genre_names
from backend.recommender.profile import build_profile
from backend.recommender.candidates import get_candidates
from backend.recommender.score import score
MIN_RATINGS = 3

def explain(because, genre_names):
    if isinstance(because, str):
        return because
    names = []  # a list keeps the order of my top genres (strongest first)
    for g in because:
        names.append(genre_names.get(g, "Unknown"))
    return "because you like " + " and ".join(names)

def rank_candidates(tmdb, rated, n=10):
    """My recommender's core: profile -> candidates -> scores -> top n.
    It takes the rated list itself, so my evaluation can give it only part of my ratings."""
    profile = build_profile(rated)
    cands = get_candidates(tmdb, rated, profile)
    for c in cands:
        c["score"] = score(c, profile)
    cands.sort(key=lambda c: c["score"], reverse=True)
    return cands[:n]

def recommend(conn, tmdb, user_id, n=10):
    rated = load_rated_shows(conn, user_id)

    if len(rated) < MIN_RATINGS:
        return []

    cands = rank_candidates(tmdb, rated, n)

    genre_names = load_genre_names(conn)
    for c in cands:
        c["reason"] = explain(c["because"], genre_names)
    return cands
