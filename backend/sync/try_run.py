import os
from dotenv import load_dotenv
from backend.db import get_conn
from backend.sync.tmdb_client import TMDBClient
from backend.sync.run import sync_show

load_dotenv()
client = TMDBClient(os.environ["TMDB_TOKEN"])
conn = get_conn()

sync_show(client, conn, 1399)
print(conn.execute("select count(*) from episodes where show_id = 1399").fetchone())
sync_show(client, conn, 1399)
print(conn.execute("select count(*) from episodes where show_id = 1399").fetchone())