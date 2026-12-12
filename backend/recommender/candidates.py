"""Candidates for recommendations - shows the user hasn't rated yet, but might like based on their profile and the shows they have rated.
based on top 5 shows the user rated, and the top 3 genres in their profile.
The candidates are returned as a list of dicts with the following keys:
id, name, because, genre_ids, creator_ids, vote_average, poster_path
"""

def get_candidates(tmdb, rated_shows, profile, limit=40):
    rated_show_ids = set(show["id"] for show in rated_shows) # set so search is fast
    top_5_shows = rated_shows[:5] # already sorted
    candidates = {}

    # get recommendations for the top 5 shows I rated, and add them to the candidates list if I haven't rated them yet
    for show in top_5_shows:
        data = tmdb.get(f"/3/tv/{show['id']}/recommendations")
        for res in data["results"]:
            if res["id"] not in candidates and res["id"] not in rated_show_ids:
                candidates[res["id"]] = {
                    "id": res["id"],
                    "name": res["name"],
                    "because": f"you rated {show['name']} {show['my_rating']}",
                }
    # get recommendations for the best-rated shows in my top 3 genres
    top_3_genres = sorted(profile["genres"].items(), key=lambda x: x[1], reverse=True)[:3]
    for genre_id, weight in top_3_genres:
        if weight <= 0: # don't want to recommend shows from genres I don't like
            continue
        data = tmdb.get("/3/discover/tv", params={
            "with_genres": genre_id,
            "sort_by": "vote_average.desc",
            "vote_count.gte": 200, # to avoid shows with only a few votes
        })
        for res in data["results"]:
            if res["id"] not in candidates and res["id"] not in rated_show_ids:
                candidates[res["id"]] = {
                    "id": res["id"],
                    "name": res["name"],
                    "because": genre_id,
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