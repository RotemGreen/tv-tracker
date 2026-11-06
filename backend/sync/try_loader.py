from backend.db import get_conn
from backend.sync.models import ShowIn, EpisodeIn
from backend.sync.loader import upsert_show, upsert_episodes

conn = get_conn()
upsert_show(conn, ShowIn(id=999, name="Loader Test"))
eps = [
    EpisodeIn(id=1, name="Pilot", season_number=1, episode_number=1, air_date="2022-02-18"),
    EpisodeIn(id=2, name="Second", season_number=1, episode_number=2, air_date=""),
]
upsert_episodes(conn, 999, eps)
upsert_episodes(conn, 999, eps)
conn.commit()
print(conn.execute("select count(*) from episodes where show_id = 999").fetchall())
print(conn.execute("select episode_number, name, air_date from episodes where show_id = 999 order by episode_number").fetchall())