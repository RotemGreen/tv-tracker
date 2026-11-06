# open the connection to postgres database using psycopg
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    return psycopg.connect(os.environ["DATABASE_URL"])