"""open the connection to postgres database using psycopg
DATABASE_URL comes from .env. Used by the sync CLI (run.py) and by the API's
get_db() in backend/app/main.py, which opens one connection per request."""
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    return psycopg.connect(os.environ["DATABASE_URL"])