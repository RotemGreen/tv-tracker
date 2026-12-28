""" Read cmd line args -> fetch data from TMDB -> clean it -> save to database.
sync_show(): one commit per show, atomic - a show is saved completely or not at all;
skips season 0 (specials). The API's POST /follows also calls sync_show().
"""
import time
import httpx
from backend.db import get_conn
from backend.sync.models import ShowIn, EpisodeIn
from backend.sync.loader import (
    save_raw, upsert_show, upsert_genres, upsert_creators, upsert_episodes,
)
import argparse
import os
import dotenv
from backend.sync import tmdb_client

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

def sync_all_followed(client, conn):
    """Re-sync every show that anyone follows (each show once), e.g. once a day.
    One show failing doesn't stop the others: its half-done changes are rolled back and it's reported.
    Returns (how many shows synced, list of show ids that failed)."""
    ids = conn.execute("SELECT DISTINCT show_id FROM follows").fetchall()  # each show once, whoever follows it
    synced = 0
    failed = []
    for (show_id,) in ids:
        try:
            sync_show(client, conn, show_id)
            synced += 1
        except (httpx.HTTPStatusError, RuntimeError):
            conn.rollback()  # undo this show's half-written changes, then go on with the next one
            failed.append(show_id)
        time.sleep(0.1)  # avoid hitting TMDB's rate limit
    return synced, failed

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--show", type=int)
    parser.add_argument("--search")
    parser.add_argument("--followed", action="store_true")
    args = parser.parse_args()

    dotenv.load_dotenv()
    token = os.environ["TMDB_TOKEN"]
    client = tmdb_client.TMDBClient(token)
    conn = get_conn()
    
    if args.search:
        data = client.get("/3/search/tv", params={"query": args.search})
        for result in data["results"]:
            print(result["id"], result["name"], result.get("first_air_date"))
    if args.show:
        sync_show(client, conn, args.show)
        print(f"Synced show {args.show}")
    if args.followed:
        synced, failed = sync_all_followed(client, conn)
        print(f"Synced {synced} shows. Failed: {failed}")
            
if __name__ == "__main__":
    main()