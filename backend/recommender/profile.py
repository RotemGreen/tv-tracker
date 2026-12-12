"""
The taste profile: turns the ratings into one weight per genre and per creator.
Weight = damped mean of my rating deviations: sum of deviations / (count + k).
"""

def build_profile(rated_shows, k=2):
    """rated_shows: list of {"my_rating", "genres": [genre ids], "creators": [creator ids]}.
    Returns {"average", "genres": {genre_id: weight}, "creators": {creator_id: weight}}."""
    
    if len(rated_shows) == 0:
        return {"average": None, "genres": {}, "creators": {}}
    
    avg_rating = sum(show["my_rating"] for show in rated_shows) / len(rated_shows)
    totals_genres = {}
    count_genres = {}
    totals_creators = {}
    count_creators = {}
    genre_weights = {}
    creator_weights = {}
    
    for show in rated_shows:
        deviation = show["my_rating"] - avg_rating # how much (more or less) I liked this show in comparison to my usual rating
        for g in show["genres"]:
            totals_genres[g] = totals_genres.get(g, 0) + deviation
            count_genres[g] = count_genres.get(g, 0) + 1
        for c in show["creators"]:
            totals_creators[c] = totals_creators.get(c, 0) + deviation
            count_creators[c] = count_creators.get(c, 0) + 1
    
    for g in totals_genres:
        genre_weights[g] = totals_genres[g] / (count_genres[g] + k) # damped mean with k as the damping term
    for c in totals_creators:
        creator_weights[c] = totals_creators[c] / (count_creators[c] + k) # damped mean with k as the damping term
    
    return {"average": avg_rating, "genres": genre_weights, "creators": creator_weights}