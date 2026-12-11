""" functions to save the data we get from TMDB into our database.
Each function runs one upsert (INSERT ... ON CONFLICT DO UPDATE), so syncing a show
again updates it instead of creating duplicates. No TMDB calls and no commits here:
run.py decides when to commit. """
from backend.sync.models import ShowIn, EpisodeIn
from psycopg.types.json import Jsonb

def save_raw(conn, endpoint, tmdb_id, payload):
    sql = """
    INSERT INTO raw_tmdb(endpoint, tmdb_id, payload, fetched_at)
    VALUES (%s, %s, %s, now())
    ON CONFLICT (endpoint, tmdb_id) DO UPDATE SET
        payload = EXCLUDED.payload,
        fetched_at = now();
    """
    conn.execute(sql, (endpoint, tmdb_id, Jsonb(payload)))

def upsert_show(conn, show: ShowIn) -> None:
    """Insert the show, or update it if its id already exists"""
    sql = """
    INSERT INTO shows(id, name, overview, first_air_date, status, vote_average, poster_path, updated_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, now())
    ON CONFLICT (id) DO UPDATE SET
        name = EXCLUDED.name,
        overview = EXCLUDED.overview,
        first_air_date = EXCLUDED.first_air_date,
        status = EXCLUDED.status,
        vote_average = EXCLUDED.vote_average,
        poster_path = EXCLUDED.poster_path,
        updated_at = now();
    """
    conn.execute(sql, (show.id, show.name, show.overview, show.first_air_date, show.status, show.vote_average, show.poster_path))

def upsert_genres(conn, show_id, genres) -> None:
    sql_genres ="""
        INSERT INTO genres (id, name) 
        VALUES (%s, %s)
        ON CONFLICT (id) DO UPDATE SET 
        name = EXCLUDED.name;
        """
    sql_show_genres = """
    INSERT INTO show_genres (show_id, genre_id) 
    VALUES (%s, %s)
    ON CONFLICT DO NOTHING;
    """
    for g in genres:
        conn.execute(sql_genres, (g["id"], g["name"]))
        conn.execute(sql_show_genres, (show_id, g["id"]))

def upsert_creators(conn, show_id, creators):
    sql_creators = """
    INSERT INTO creators (id, name) 
    VALUES (%s, %s)
    ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name;
    """
    sql_show_creators = """
    INSERT INTO show_creators (show_id, creator_id) 
    VALUES (%s, %s)
    ON CONFLICT DO NOTHING;
    """

    for c in creators:
        conn.execute(sql_creators, (c["id"], c["name"]))
        conn.execute(sql_show_creators, (show_id, c["id"]))

def upsert_episodes(conn, show_id, episodes):
    sql = """
    INSERT INTO episodes (id, show_id, season_number, episode_number, name, air_date, runtime, vote_average)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (show_id, season_number, episode_number) DO UPDATE SET
    id = EXCLUDED.id,
    name = EXCLUDED.name,
    air_date = EXCLUDED.air_date,
    runtime = EXCLUDED.runtime,
    vote_average = EXCLUDED.vote_average;
    """
    for ep in episodes:
        conn.execute(sql, (ep.id, show_id, ep.season_number, ep.episode_number, ep.name, ep.air_date, ep.runtime, ep.vote_average))