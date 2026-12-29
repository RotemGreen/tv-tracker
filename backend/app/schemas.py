"""API models: the shape of the data the API receives and sends

- "In" models check data the website SENDS to the API (a JSON body)
- "Out" models describe what the API SENDS BACK. Each one is the "Output"
  FastAPI checks every response against them (response_model=...) and drops
  any extra keys, so the website always gets exactly this shape.
"""

from datetime import date
from pydantic import BaseModel, Field


# GET /search
class SearchResultOut(BaseModel):
    id: int
    name: str
    first_air_date: date | None = None
    poster_path: str | None = None


# POST /follows
class FollowIn(BaseModel):
    show_id: int


class FollowOut(BaseModel):
    id: int
    name: str


# PUT /ratings/{show_id}
class RatingIn(BaseModel):
    rating: float = Field(ge=1, le=10)  # one decimal allowed, e.g. 9.5


class RatingOut(BaseModel):
    show_id: int
    rating: float


# GET /ratings/count
class RatingCountOut(BaseModel):
    count: int


# GET /episodes/upcoming
class UpcomingEpisodeOut(BaseModel):
    show_id: int
    show_name: str
    season_number: int
    episode_number: int
    name: str
    air_date: date  # always set: the query only returns episodes with a date


# GET /follows
class NextEpisodeOut(BaseModel):
    season_number: int
    episode_number: int
    name: str
    air_date: date


class WatchlistShowOut(BaseModel):
    id: int
    name: str
    poster_path: str | None = None
    genres: list[str]
    first_air_date: date | None = None
    next_episode: NextEpisodeOut | None = None  # None = nothing announced yet
    my_rating: float | None = None  # None = I haven't rated this show


# GET /shows/{show_id}
class EpisodeOut(BaseModel):
    episode_number: int
    name: str
    air_date: date | None = None
    runtime: int | None = None
    vote_average: float | None = None


class SeasonOut(BaseModel):
    season_number: int
    episodes: list[EpisodeOut]


class ShowDetailsOut(BaseModel):
    id: int
    name: str
    overview: str | None = None
    poster_path: str | None = None
    status: str | None = None
    first_air_date: date | None = None
    vote_average: float | None = None
    genres: list[str]
    creators: list[str]
    is_followed: bool
    my_rating: float | None = None  # None = not rated yet
    seasons: list[SeasonOut]

# GET /recommendations
class RecommendationOut(BaseModel):
    id: int
    name: str
    score: float
    poster_path: str | None = None
    reason: str
    