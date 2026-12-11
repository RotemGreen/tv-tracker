"""models for making sure the data we get from TMDB is valid and can be inserted into our database, bad data is fixed.
Describing what the data should look like, and how to fix it if it doesn't match the expected format.
Using pydantic to validate the data.
Extra keys TMDB sends are ignored. TMDB sends "" for unknown dates, so the
validators turn "" into None before Pydantic converts text into a date.
(The API's own models live in backend/app/schemas.py.)
"""
from datetime import date
from pydantic import BaseModel, field_validator

class ShowIn(BaseModel):
    id: int
    name: str
    overview: str | None = None
    first_air_date: date | None  = None
    status: str | None  = None
    vote_average: float | None  = None  
    poster_path: str | None  = None

    @field_validator("first_air_date", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if value == "": 
            return None
        else:
            return value
        
class EpisodeIn(BaseModel):
    id: int
    name: str
    air_date: date | None = None
    season_number: int
    episode_number: int
    vote_average: float | None = None
    runtime: int | None = None

    @field_validator("air_date", mode="before")
    @classmethod
    def empty_to_none(cls, value):
        if value == "": 
            return None
        else:
            return value
