from backend.db import get_conn
from backend.sync.models import ShowIn, EpisodeIn
from backend.sync.loader import (
    save_raw, upsert_show, upsert_genres, upsert_creators, upsert_episodes,
)

def sync_show(client, conn, show_id: int) -> None:
    """Fetch a show and all its episodes from TMDB and save them"""
    details = client.get(f"/3/tv/{show_id}")
    save_raw(conn, f"/3/tv/{show_id}", show_id, details)
    
    model = ShowIn(**details)
    upsert_show(conn, model)
    upsert_genres(conn, show_id, details["genres"])
    upsert_creators(conn, show_id, details["created_by"])
    
    # upsert episodes for each season:
    for season in details["seasons"]:
        season_number = season["season_number"]
        if season_number == 0:  # skip special episodes, we dont want to track them
            continue
        season_details = client.get(f"/3/tv/{show_id}/season/{season_number}")
        episodes = []
        for episode in season_details["episodes"]:
            episodes.append(EpisodeIn(**episode)) # build one model per episode
        upsert_episodes(conn, show_id, episodes)
    
    conn.commit()