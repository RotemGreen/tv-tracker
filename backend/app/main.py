"""The FastAPI app: every endpoint of the API.
Errors: raise HTTPException(status_code=..., detail="...")
404 not found. 409 clashes with current state. 422 invalid input. 502 TMDB failed.
Decisions: I can rate a show without following it (a show not in my DB is synced
first); unfollowing keeps the rating.
"""
from fastapi.middleware.cors import CORSMiddleware
import os
import secrets
import httpx
from dotenv import load_dotenv

from fastapi import FastAPI, Depends, HTTPException, Query, Header
from backend.db import get_conn
from backend.app.schemas import (
    RecommendationOut, SearchResultOut, UpcomingEpisodeOut, FollowIn, FollowOut, WatchlistShowOut,
    ShowDetailsOut, RatingIn, RatingOut, RatingCountOut,
)
from backend.sync.tmdb_client import TMDBClient
from backend.sync.run import sync_show, sync_all_followed
from backend.recommender.recommend import recommend
from backend.app.auth import get_current_user

load_dotenv()
app = FastAPI(title="TV Tracker")
# Sites allowed to call my API from the browser (CORS).
# On Vercel, FRONTEND_ORIGINS is set in the project settings (comma-separated); locally the default is used.
FRONTEND_ORIGINS = os.environ.get("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "DELETE"], # all the methods my API uses
    allow_headers=["Content-Type", "Authorization"], # JSON bodies, and my login token on every request
)
tmdb_client = TMDBClient(os.environ["TMDB_TOKEN"])  # one client for the whole app
CRON_SECRET = os.environ.get("CRON_SECRET")  # set on Vercel; not set locally, so /cron/sync refuses everyone there

def get_tmdb():
    return tmdb_client

def get_db():
    conn = get_conn()
    try:
        yield conn
    finally:
        conn.close()

# GET /episodes/upcoming in the next (days) days
@app.get("/episodes/upcoming", response_model=list[UpcomingEpisodeOut])
def upcoming_episodes(days: int = Query(14, ge=1, le=365), conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    rows = conn.execute(
        """
        SELECT s.id, s.name, e.season_number, e.episode_number, e.name, e.air_date
        FROM episodes e
        JOIN follows f ON f.show_id = e.show_id
        JOIN shows s ON s.id = e.show_id
        WHERE f.user_id = %s
          AND e.air_date BETWEEN current_date AND current_date + %s::int
        ORDER BY e.air_date, s.name, e.season_number, e.episode_number;
        """,
        (user_id, days),
    ).fetchall()

    result = []
    for row in rows:
        result.append({
            "show_id": row[0],
            "show_name": row[1],
            "season_number": row[2],
            "episode_number": row[3],
            "name": row[4],
            "air_date": row[5],
        })
    return result

# GET /search
@app.get("/search", response_model=list[SearchResultOut])
def search_shows(query: str = Query(min_length=1), tmdb=Depends(get_tmdb), user_id: str = Depends(get_current_user)):
    try:
        data = tmdb.get("/3/search/tv", params={"query": query})
    except (httpx.HTTPStatusError, RuntimeError):
        raise HTTPException(status_code=502, detail="TMDB is not available right now")

    results = []
    for show in data["results"]:
        results.append({
            "id": show["id"],
            "name": show["name"],
            "first_air_date": show.get("first_air_date") or None,
            "poster_path": show.get("poster_path"),
        })
    return results

# POST /follows
@app.post("/follows", status_code=201, response_model=FollowOut)
def follow_show(follow_in: FollowIn, conn=Depends(get_db), tmdb=Depends(get_tmdb), user_id: str = Depends(get_current_user)):
    show_id = follow_in.show_id

    # Check if the show is already followed
    existing = conn.execute(
        "SELECT 1 FROM follows WHERE user_id = %s AND show_id = %s", (user_id, show_id)
    ).fetchone()
    if existing:
        raise HTTPException(status_code=409, detail="Show is already followed")

    # Copy the show and its episodes from TMDB into my DB (Level 2)
    try:
        sync_show(tmdb, conn, show_id)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(status_code=404, detail="TMDB has no show with this id")
        raise HTTPException(status_code=502, detail="TMDB is not available right now")
    except RuntimeError:
        raise HTTPException(status_code=502, detail="TMDB is not available right now")

    # Insert the follow record
    conn.execute(
        "INSERT INTO follows (user_id, show_id) VALUES (%s, %s)", (user_id, show_id)
    )
    conn.commit()

    row = conn.execute("SELECT id, name FROM shows WHERE id = %s", (show_id,)).fetchone()
    return {"id": row[0], "name": row[1]}

# GET /follows
@app.get("/follows", response_model=list[WatchlistShowOut])
def get_follows(conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    # Query 1: one row per followed show, with its genres
    rows = conn.execute(
        """
        SELECT s.id, s.name, s.poster_path, s.first_air_date,
               ARRAY_AGG(g.name ORDER BY g.name) AS genres,
               r.rating::float AS my_rating
        FROM follows f
        JOIN shows s ON s.id = f.show_id
        LEFT JOIN ratings r ON r.show_id = s.id AND r.user_id = f.user_id
        LEFT JOIN show_genres sg ON sg.show_id = s.id
        LEFT JOIN genres g ON g.id = sg.genre_id
        WHERE f.user_id = %s
        GROUP BY s.id, r.rating
        ORDER BY s.name;
        """,
        (user_id,),
    ).fetchall()

    result = []
    for row in rows:
        # a show with no genres gets [None] from ARRAY_AGG, so keep only real names
        genres = []
        for genre in row[4]:
            if genre is not None:
                genres.append(genre)

        # Query 2: the next episode of this show (None if nothing is announced)
        episode = conn.execute(
            """
            SELECT season_number, episode_number, name, air_date
            FROM episodes
            WHERE show_id = %s AND air_date >= current_date
            ORDER BY air_date, season_number, episode_number
            LIMIT 1;
            """,
            (row[0],),
        ).fetchone()

        if episode is None:
            next_episode = None
        else:
            next_episode = {
                "season_number": episode[0],
                "episode_number": episode[1],
                "name": episode[2],
                "air_date": episode[3],
            }

        result.append({
            "id": row[0],
            "name": row[1],
            "poster_path": row[2],
            "first_air_date": row[3],
            "genres": genres,
            "next_episode": next_episode,
            "my_rating": row[5],
        })
    return result

# GET /shows/{show_id}
@app.get("/shows/{show_id}", response_model=ShowDetailsOut)
def get_show(show_id: int, conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    # 1. the show itself
    row = conn.execute(
        """
        SELECT id, name, overview, poster_path, status, first_air_date,
               vote_average::float
        FROM shows
        WHERE id = %s;
        """,
        (show_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Show not found")

    # 2. its genres
    genre_rows = conn.execute(
        """
        SELECT g.name
        FROM show_genres sg
        JOIN genres g ON g.id = sg.genre_id
        WHERE sg.show_id = %s
        ORDER BY g.name;
        """,
        (show_id,),
    ).fetchall()
    genres = []
    for genre_row in genre_rows:
        genres.append(genre_row[0])

    # 3. its creators
    creator_rows = conn.execute(
        """
        SELECT c.name
        FROM show_creators sc
        JOIN creators c ON c.id = sc.creator_id
        WHERE sc.show_id = %s
        ORDER BY c.name;
        """,
        (show_id,),
    ).fetchall()
    creators = []
    for creator_row in creator_rows:
        creators.append(creator_row[0])

    # 4. follow? + rating if followed
    follow_row = conn.execute(
        "SELECT 1 FROM follows WHERE user_id = %s AND show_id = %s;", (user_id, show_id)
    ).fetchone()
    is_followed = follow_row is not None

    rating_row = conn.execute(
        "SELECT rating::float FROM ratings WHERE user_id = %s AND show_id = %s;", (user_id, show_id)
    ).fetchone()
    if rating_row is None:
        my_rating = None
    else:
        my_rating = rating_row[0]

    # 5. its episodes, sorted, then grouped into seasons
    episode_rows = conn.execute(
        """
        SELECT season_number, episode_number, name, air_date, runtime,
               vote_average::float
        FROM episodes
        WHERE show_id = %s
        ORDER BY season_number, episode_number;
        """,
        (show_id,),
    ).fetchall()

    seasons = []
    for ep in episode_rows:
        # a new season starts when the season number changes
        if len(seasons) == 0 or seasons[-1]["season_number"] != ep[0]:
            seasons.append({"season_number": ep[0], "episodes": []})
        seasons[-1]["episodes"].append({
            "episode_number": ep[1],
            "name": ep[2],
            "air_date": ep[3],
            "runtime": ep[4],
            "vote_average": ep[5],
        })

    return {
        "id": row[0],
        "name": row[1],
        "overview": row[2],
        "poster_path": row[3],
        "status": row[4],
        "first_air_date": row[5],
        "vote_average": row[6],
        "genres": genres,
        "creators": creators,
        "is_followed": is_followed,
        "my_rating": my_rating,
        "seasons": seasons,
    }

# PUT /ratings/{show_id}
@app.put("/ratings/{show_id}", response_model=RatingOut)
def rate_show(show_id: int, rating_in: RatingIn, conn=Depends(get_db), tmdb=Depends(get_tmdb), user_id: str = Depends(get_current_user)):
    # I don't need to follow a show to rate it (Level 4 decision).
    # If the show isn't in my DB yet, I copy it from TMDB first (same as follow).
    show_row = conn.execute("SELECT 1 FROM shows WHERE id = %s;", (show_id,)).fetchone()
    if show_row is None:
        try:
            sync_show(tmdb, conn, show_id)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise HTTPException(status_code=404, detail="TMDB has no show with this id")
            raise HTTPException(status_code=502, detail="TMDB is not available right now")
        except RuntimeError:
            raise HTTPException(status_code=502, detail="TMDB is not available right now")

    # insert the rating, or replace the old one
    conn.execute(
        """
        INSERT INTO ratings (user_id, show_id, rating, rated_at)
        VALUES (%s, %s, %s, now())
        ON CONFLICT (user_id, show_id) DO UPDATE SET
            rating = EXCLUDED.rating,
            rated_at = EXCLUDED.rated_at;
        """,
        (user_id, show_id, rating_in.rating),
    )
    conn.commit()
    return {"show_id": show_id, "rating": rating_in.rating}


# GET /ratings/count
@app.get("/ratings/count", response_model=RatingCountOut)
def count_ratings(conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    # how many shows I rated (followed or not), so the website can say "rate 3 shows to get recommendations"
    row = conn.execute("SELECT COUNT(*) FROM ratings WHERE user_id = %s;", (user_id,)).fetchone()
    return {"count": row[0]}


# DELETE /follows/{show_id}
@app.delete("/follows/{show_id}", status_code=204)
def unfollow_show(show_id: int, conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    # the rating is kept on purpose, so the recommender still learns from it
    cursor = conn.execute("DELETE FROM follows WHERE user_id = %s AND show_id = %s;", (user_id, show_id))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="You don't follow this show")
    conn.commit()


# DELETE /ratings/{show_id}
@app.delete("/ratings/{show_id}", status_code=204)
def delete_rating(show_id: int, conn=Depends(get_db), user_id: str = Depends(get_current_user)):
    cursor = conn.execute("DELETE FROM ratings WHERE user_id = %s AND show_id = %s;", (user_id, show_id))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="No rating for this show")
    conn.commit()

# GET /recommendations
@app.get("/recommendations", response_model=list[RecommendationOut])
def get_recommendations(n: int = Query(10, ge=1, le=40), conn=Depends(get_db), tmdb=Depends(get_tmdb), user_id: str = Depends(get_current_user)):
    try:
        return recommend(conn, tmdb, user_id, n)
    except (httpx.HTTPStatusError, RuntimeError):
        raise HTTPException(status_code=502, detail="TMDB is not available right now")


# POST /cron/sync: called once a day by a Vercel Schedule (see vercel.json), never by users.
# Re-syncs every followed show from TMDB, so new episodes and changed air dates show up.
# Protected by CRON_SECRET instead of a user login: Vercel sends "Authorization: Bearer <CRON_SECRET>".
@app.post("/cron/sync")
def cron_sync(authorization: str | None = Header(default=None), conn=Depends(get_db), tmdb=Depends(get_tmdb)):
    expected = f"Bearer {CRON_SECRET}"
    if CRON_SECRET is None or authorization is None or not secrets.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Not allowed")
    synced, failed = sync_all_followed(tmdb, conn)
    return {"synced": synced, "failed": failed}


@app.get("/health")
def health(): # will be used to check if the service is up and running
    return {"status": "ok"}