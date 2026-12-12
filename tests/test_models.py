"""Unit tests for the models.
test the models that have RULES, because they are the gates for outside data:
- ShowIn, EpisodeIn (backend/sync/models.py): check TMDB data. Validators turn "" into
  None, text becomes a date, required fields (id, name, season_number) must exist,
  extra TMDB keys are ignored.
- RatingIn, FollowIn (backend/app/schemas.py): check what the website sends.
  RatingIn is tested at its boundaries (0, 1, 10, 11), where bugs like gt vs ge show up.
The Out models have no rules of their own; they are tested through the endpoints
in test_api.py.
"""
from datetime import date

import pytest
from pydantic import ValidationError

from backend.sync.models import ShowIn, EpisodeIn
from backend.app.schemas import RatingIn, FollowIn

# ---------- ShowIn ----------
def valid_show(): # for the happy path
    return {
        "id": 95396,
        "name": "Severance",
        "overview": "Mark leads a team of office workers...",
        "first_air_date": "2022-02-17",
        "status": "Returning Series",
        "vote_average": 8.4,
        "poster_path": "/abc.jpg",
    }


def test_valid_show_is_accepted():
    show = ShowIn(**valid_show())
    assert show.id == 95396
    assert show.name == "Severance"
    assert show.first_air_date == date(2022, 2, 17)


def test_show_without_id_is_refused():
    data = valid_show()
    del data["id"]
    with pytest.raises(ValidationError):
        ShowIn(**data)

def test_air_date_can_be_null():
    data = valid_show()
    data["first_air_date"] = ""
    show = ShowIn(**data)
    assert show.first_air_date is None


def test_missing_air_date_becomes_none():
    data = valid_show()
    del data["first_air_date"]
    show = ShowIn(**data)
    assert show.first_air_date is None


def test_show_without_name_is_refused():
    data = valid_show()
    del data["name"]
    with pytest.raises(ValidationError):
        ShowIn(**data)


def test_extra_keys_are_ignored():
    data = valid_show()
    data["genres"] = [{"id": 18, "name": "Drama"}]
    data["seasons"] = [{"season_number": 1}]
    show = ShowIn(**data)
    assert show.id == 95396


def test_broken_date_is_refused():
    data = valid_show()
    data["first_air_date"] = "abc"
    with pytest.raises(ValidationError):
        ShowIn(**data)


def test_text_id_is_refused():
    data = valid_show()
    data["id"] = "abc"
    with pytest.raises(ValidationError):
        ShowIn(**data)


def test_number_as_text_id_is_converted():
    data = valid_show()
    data["id"] = "95396"
    show = ShowIn(**data)
    assert show.id == 95396


# ---------- EpisodeIn ----------
def valid_episode(): # for the happy path
    return {
        "id": 1971015,
        "name": "Good News About Hell",
        "air_date": "2022-02-17",
        "season_number": 1,
        "episode_number": 1,
        "vote_average": 8.1,
        "runtime": 57,
    }


def test_valid_episode_is_accepted():
    episode = EpisodeIn(**valid_episode())
    assert episode.season_number == 1
    assert episode.episode_number == 1
    assert episode.air_date == date(2022, 2, 17)


def test_episode_empty_air_date_becomes_none():
    data = valid_episode()
    data["air_date"] = ""
    episode = EpisodeIn(**data)
    assert episode.air_date is None


def test_episode_without_season_number_is_refused():
    data = valid_episode()
    del data["season_number"]
    with pytest.raises(ValidationError):
        EpisodeIn(**data)


# ---------- RatingIn ----------
def test_rating_1_is_accepted():
    rating = RatingIn(rating=1)
    assert rating.rating == 1


def test_rating_10_is_accepted():
    rating = RatingIn(rating=10)
    assert rating.rating == 10


def test_rating_0_is_refused():
    with pytest.raises(ValidationError):
        RatingIn(rating=0)


def test_rating_11_is_refused():
    with pytest.raises(ValidationError):
        RatingIn(rating=11)


def test_rating_with_decimal_is_accepted():
    rating = RatingIn(rating=9.5)
    assert rating.rating == 9.5


def test_rating_10_5_is_refused():
    # just above the top boundary, now that decimals are allowed
    with pytest.raises(ValidationError):
        RatingIn(rating=10.5)


# ---------- FollowIn ----------
def test_follow_without_show_id_is_refused():
    with pytest.raises(ValidationError):
        FollowIn(id=5)
