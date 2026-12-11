"""First TMDB call: proves the token in .env works."""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()
token = os.environ["TMDB_TOKEN"]
url = "https://api.themoviedb.org/3/search/tv"
headers = {"Authorization": f"Bearer {token}"}
params = {"query": "Severance"}
response = httpx.get(url, headers=headers, params=params)
response.raise_for_status()
data = response.json()
print (data["results"][0]["name"], data["results"][0]["id"], data["results"][0]["first_air_date"])