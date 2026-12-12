"""Candidates for recommendations - shows the user hasn't rated yet, but might like based on their profile and the shows they have rated.
based on top 5 shows the user rated, and pairs of the top 3 genres in their profile.
The candidates are returned as a list of dicts with the following keys:
id, name, because, genre_ids, creator_ids, vote_average, poster_path
I take only the first PER_SOURCE results from each source (5 favorites + 3 genre pairs),
so every source gets a share of the list instead of the first favorite filling it.
"""

from itertools import combinations

PER_SOURCE = 5  # 5 favorites + 3 genre pairs, 5 results each = at most 40 candidates

def get_candidates(tmdb, rated_shows, profile, limit=40):
    rated_show_ids = set(show["id"] for show in rated_shows) # set so search is fast
    top_5_shows = rated_shows[:5] # already sorted
    candidates = {}

    # get recommendations for the top 5 shows I rated, and add them to the candidates list if I haven't rated them yet
    for show in top_5_shows:
        data = tmdb.get(f"/3/tv/{show['id']}/recommendations")
        for res in data["results"][:PER_SOURCE]:  # TMDB lists its best matches first
            if res["id"] not in candidates and res["id"] not in rated_show_ids:
                candidates[res["id"]] = {
                    "id": res["id"],
                    "name": res["name"],
                    "because": f"you rated {show['name']} {show['my_rating']}",
                }
    # get the best-rated shows that have TWO of my top 3 genres at once (closer to my taste
    # than one genre alone, which brought in shows like anime that only share one genre with me)
    top_genres = []
    for genre_id, weight in sorted(profile["genres"].items(), key=lambda x: x[1], reverse=True):
        if weight > 0 and len(top_genres) < 3:  # only genres I like
            top_genres.append(genre_id)

    if len(top_genres) >= 2:
        genre_groups = list(combinations(top_genres, 2))  # e.g. [(A, B), (A, C), (B, C)]
    else:
        genre_groups = [(g,) for g in top_genres]  # fewer than 2 liked genres: one genre each

    for group in genre_groups:
        data = tmdb.get("/3/discover/tv", params={
            "with_genres": ",".join(str(g) for g in group),  # "35,10768" = comma means AND
            "sort_by": "vote_average.desc",
            "vote_count.gte": 200, # to avoid shows with only a few votes
        })
        for res in data["results"][:PER_SOURCE]:
            if res["id"] not in candidates and res["id"] not in rated_show_ids:
                candidates[res["id"]] = {
                    "id": res["id"],
                    "name": res["name"],
                    "because": list(group),  # genre ids, turned into names in 4.6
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