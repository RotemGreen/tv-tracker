""" fetches the data from TMDB API and returns the parsed JSON. 
Retries on server errors 429 (too many requests), 5xx (TMDB server errors) and network errors,
waiting twice as long each time (exponential backoff).
Never retries other 4xx (404 not found, 401 bad token): retrying can't help, so it
raises httpx.HTTPStatusError. After max_attempts failures it raises RuntimeError."""
import httpx
import time 
import logging
logger = logging.getLogger(__name__)

class TMDBClient:
    def __init__(self, token: str, max_attempts: int = 5): 
        """Create the client with the given token and max attempts"""
        self.client = httpx.Client(base_url="https://api.themoviedb.org", headers={"Authorization": f"Bearer {token}"}, timeout=10)
        self.max_attempts = max_attempts

    def get(self, path: str, params: dict | None = None) -> dict:
        """GET a TMDB path and return the parsed JSON"""
        for attempt in range(self.max_attempts):
            try: # try getting the response
                response = self.client.get(path, params=params)
                response.raise_for_status()
                return response.json()
           
            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                if status ==  429 or status >= 500:  # rate limit or server error - we wait and retry 
                    logger.warning("GET %s returned %s, retrying (attempt %d/%d)", path, status, attempt + 1, self.max_attempts)
                    time.sleep(2 ** attempt)  # exponential backoff - don't know how long to wait, so we double the wait time each attempt
                else:  # retrying a 404 or bad token cant help
                    raise  # re-raise the exception for other status codes
           
            except httpx.RequestError as e:
                logger.warning("GET %s failed (%s), retrying (attempt %d/%d)", path, e, attempt + 1, self.max_attempts)
                time.sleep(2 ** attempt)
        
        logger.error("GET %s failed after %d attempts", path, self.max_attempts)
        raise RuntimeError(f"Failed to GET {path} after {self.max_attempts} attempts")
