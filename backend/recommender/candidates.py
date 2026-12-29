"""Candidates for recommendations: shows I haven't rated yet, but might like.
Two sources:
1. TMDB's "similar shows" lists of every show I rated above my average. A show that several of my favorites
   point to is a stronger match, so I count those mentions and take the most-mentioned shows first.
2. Well-known shows that have TWO of my top 3 genres at once, skipping genres I dislike or never rated.
The candidates are returned as a list of dicts with the following keys:
id, name, because, mentions, genre_ids, creator_ids, vote_average, poster_path
"""

from itertools import combinations

FROM_FAVORITES = 30  # the 30 shows my favorites point to most
PER_GENRE_GROUP = 5  # 3 genre pairs, 5 results each = at most 15 more
MAX_SEEDS = 15  # at most 15 "similar shows" calls, so the request stays fast

def get_candidates(tmdb, rated_shows, profile, limit=45):
    rated_show_ids = set(show["id"] for show in rated_shows) # set so search is fast
    # my seeds: every show I rated above my own average (not a fixed top 10, so my comedies count too)
    seeds = [show for show in rated_shows if show["my_rating"] > profile["average"]][:MAX_SEEDS]
    candidates = {}

    # 1. count how many of my seeds TMDB says are similar to each show
    mentions = {}  # show id -> how many of my seeds point to it
    best_rank = {}  # show id -> its best place in any seed's list (0 = TMDB's top match)
    first_source = {}  # show id -> the first seed that pointed to it (my highest-rated one)
    names = {}
    for show in seeds:
        data = tmdb.get(f"/3/tv/{show['id']}/recommendations")
        for rank, res in enumerate(data["results"]):  # all of them: reading more results costs no extra call
            if res["id"] in rated_show_ids:
                continue
            mentions[res["id"]] = mentions.get(res["id"], 0) + 1
            if res["id"] not in first_source:
                first_source[res["id"]] = f"you rated {show['name']} {show['my_rating']}"
                names[res["id"]] = res["name"]
                best_rank[res["id"]] = rank
            else:
                best_rank[res["id"]] = min(best_rank[res["id"]], rank)

    # most mentions first; on a tie, the show closer to the top of its list first,
    # so every seed's best matches get in, not only my top seed's
    most_mentioned = sorted(mentions, key=lambda show_id: (-mentions[show_id], best_rank[show_id]))
    for show_id in most_mentioned[:FROM_FAVORITES]:
        candidates[show_id] = {
            "id": show_id,
            "name": names[show_id],
            "because": first_source[show_id],
            "mentions": mentions[show_id],
        }

    # 2. well-known shows that have TWO of my top 3 genres at once
    top_genres = []
    for genre_id, weight in sorted(profile["genres"].items(), key=lambda x: x[1], reverse=True):
        if weight > 0 and len(top_genres) < 3:  # only genres I like
            top_genres.append(genre_id)

    if len(top_genres) >= 2:
        genre_groups = list(combinations(top_genres, 2))
    else:
        genre_groups = [(g,) for g in top_genres]  # fewer than 2 liked genres: one genre each

    # genres I dislike or never rated: a show with any of them is skipped
    all_genres = [g["id"] for g in tmdb.get("/3/genre/tv/list")["genres"]]
    skip_genres = [g for g in all_genres if profile["genres"].get(g, -1) < 0]  # never rated counts as -1

    for group in genre_groups:
        params = {
            "with_genres": ",".join(str(g) for g in group),
            "sort_by": "vote_count.desc",  # well-known shows
        }
        if skip_genres:
            params["without_genres"] = "|".join(str(g) for g in skip_genres)
        data = tmdb.get("/3/discover/tv", params=params)
        for res in data["results"][:PER_GENRE_GROUP]:
            if res["id"] not in candidates and res["id"] not in rated_show_ids:
                candidates[res["id"]] = {
                    "id": res["id"],
                    "name": res["name"],
                    "because": list(group),  # genre ids, turned into names in explain()
                    "mentions": 0,  # none of my favorites pointed to it
                }

    # build the candidate list with (limit) candidates
    candidate_list = list(candidates.values())[:limit]
    for cand in candidate_list:
        details = tmdb.get(f"/3/tv/{cand['id']}")
        cand["genre_ids"] = [genre["id"] for genre in details["genres"]]
        cand["creator_ids"] = [creator["id"] for creator in details["created_by"]]
        cand["vote_average"] = details["vote_average"]
        cand["poster_path"] = details["poster_path"]
    return candidate_list