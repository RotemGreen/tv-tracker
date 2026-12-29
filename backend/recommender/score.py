"""My scoring: one number per candidate, higher = better match.
score = average of my genre weights + a bonus if I like one of its creators
        + a small part of TMDB's vote (kept small so my taste outweighs popularity)
        + a bonus per favorite of mine that points to it.
"""

LIKED_CREATOR_BONUS = 1.0
TMDB_VOTE_FACTOR = 0.05
MENTION_BONUS = 0.5  # per favorite of mine that TMDB says is similar to this show

def score(candidate, profile):
    """Return a score for a candidate show based on my profile.
    affected by the genres and creators I like, the TMDB vote average,
    and how many of my favorites point to it."""
    if candidate["genre_ids"]:
        weights = [profile["genres"].get(g, 0) for g in candidate["genre_ids"]]  # unknown genre = 0
        genre_score = sum(weights) / len(weights)  # average, so many genres don't add up
    else:
        genre_score = 0
    
    creator_score = LIKED_CREATOR_BONUS if any(profile["creators"].get(c, 0) > 0 for c in candidate["creator_ids"]) else 0 # only give a bonus if I liked at least one of the creators
    vote_score = TMDB_VOTE_FACTOR * candidate["vote_average"] if candidate["vote_average"] is not None else 0
    mention_score = MENTION_BONUS * candidate.get("mentions", 0)  # 0 if none of my favorites pointed to it
    return genre_score + creator_score + vote_score + mention_score