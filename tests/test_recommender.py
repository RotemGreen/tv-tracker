"""Unit tests for my recommender: pure functions with hand-made data,
plus get_candidates with a small fake TMDB. No DB, no real TMDB."""

import pytest
from backend.recommender.profile import build_profile
from backend.recommender.score import score, LIKED_CREATOR_BONUS, MENTION_BONUS
from backend.recommender.candidates import get_candidates
from backend.recommender.recommend import explain
from backend.recommender.evaluate import split_ratings, popularity_top

# My two hand-made rated shows (average 7: A is +2, B is -2)
RATED = [
    {"id": 1, "name": "Show A", "my_rating": 9.0, "genres": [18], "creators": [1]},
    {"id": 2, "name": "Show B", "my_rating": 5.0, "genres": [35], "creators": [2]},
]


class FakeRecTMDB:
    """Only what get_candidates needs. Returns a show I already rated (2)
    and the same new show (100) from two sources, to test both rules."""

    def get(self, path, params=None):
        if path.endswith("/recommendations"):
            return {"results": [{"id": 2, "name": "Show B"}, {"id": 100, "name": "New Show"}]}
        if path == "/3/discover/tv":
            return {"results": [{"id": 100, "name": "New Show"}, {"id": 200, "name": "Another New Show"}]}
        if path == "/3/genre/tv/list":
            return {"genres": [{"id": 18, "name": "Drama"}, {"id": 35, "name": "Comedy"}]}
        # any details call /3/tv/{id}
        return {"genres": [{"id": 18, "name": "Drama"}], "created_by": [],
                "vote_average": 8.0, "poster_path": None}


def test_profile_hand_example():
    profile = build_profile(RATED)
    assert profile["average"] == pytest.approx(7.0)
    assert profile["genres"][18] == pytest.approx(0.667, abs=0.001)
    assert profile["genres"][35] == pytest.approx(-0.667, abs=0.001)

def test_profile_empty():
    profile = build_profile([])
    assert profile["average"] is None
    assert profile["genres"] == {}
    assert profile["creators"] == {}

def test_profile_creators():
    profile = build_profile(RATED)
    assert profile["creators"][1] == pytest.approx(0.667, abs=0.001)
    assert profile["creators"][2] == pytest.approx(-0.667, abs=0.001)

def test_loved_genre_beats_hated_genre():
    profile = build_profile(RATED)
    loved = {"genre_ids": [18], "creator_ids": [], "vote_average": None}  # Drama (+0.667)
    hated = {"genre_ids": [35], "creator_ids": [], "vote_average": None}  # Comedy (-0.667)
    assert score(loved, profile) > score(hated, profile)

def test_liked_creator_adds_bonus():
    profile = build_profile(RATED)
    candidate = {"genre_ids": [], "creator_ids": [1], "vote_average": 0}
    assert score(candidate, profile) == pytest.approx(LIKED_CREATOR_BONUS)


def test_no_genres_no_vote_scores_zero():
    profile = build_profile(RATED)
    candidate = {"genre_ids": [], "creator_ids": [], "vote_average": None}
    assert score(candidate, profile) == 0


def test_explain_reasons():
    assert explain("you rated X 9", {}) == "you rated X 9"  # a string stays as it is
    names = {35: "Comedy", 18: "Drama"}
    assert explain([35, 18], names) == "because you like Comedy and Drama"  # order kept


def test_candidates_skip_rated_and_duplicates():
    profile = build_profile(RATED)
    result = get_candidates(FakeRecTMDB(), RATED, profile)
    ids = [c["id"] for c in result]
    assert 2 not in ids  # I already rated show 2
    assert ids.count(100) == 1  # show 100 came from two sources, kept once

# ---------- split_ratings: hiding part of my ratings for the offline evaluation ----------

def make_rated(n):
    """n fake rated shows, already sorted by rating (highest first)."""
    return [{"id": i, "name": f"Show {i}", "my_rating": 10 - i * 0.1} for i in range(n)]

def test_split_hides_about_30_percent():
    visible, hidden = split_ratings(make_rated(20))
    assert len(hidden) == 6
    assert len(visible) == 14

def test_split_has_no_overlap_and_loses_nothing():
    rated = make_rated(20)
    visible, hidden = split_ratings(rated)
    visible_ids = {s["id"] for s in visible}
    hidden_ids = {s["id"] for s in hidden}
    assert visible_ids & hidden_ids == set()  # no show is both hidden and visible
    assert visible_ids | hidden_ids == {s["id"] for s in rated}  # no show got lost

def test_split_is_the_same_every_run():
    assert split_ratings(make_rated(20)) == split_ratings(make_rated(20))  # fixed seed

def test_visible_keeps_rating_order():
    visible, _ = split_ratings(make_rated(20))
    ratings = [s["my_rating"] for s in visible]
    assert ratings == sorted(ratings, reverse=True)  # get_candidates needs my top shows first


# ---------- popularity_top: version A of my offline evaluation ----------

class FakePopularTMDB:
    """Most-voted pages: shows 1-20 on page 1, 21-40 on page 2, and so on."""
    def get(self, path, params=None):
        start = (params["page"] - 1) * 20 + 1
        return {"results": [{"id": i, "name": f"Show {i}"} for i in range(start, start + 20)]}

def test_popularity_skips_my_rated_shows():
    rated = [{"id": 1}, {"id": 3}]
    ids = [s["id"] for s in popularity_top(FakePopularTMDB(), rated)]
    assert ids == [2, 4, 5, 6, 7, 8, 9, 10, 11, 12]

def test_popularity_reads_the_next_page_when_needed():
    rated = [{"id": i} for i in range(1, 16)]  # I rated 15 of the 20 shows on page 1
    ids = [s["id"] for s in popularity_top(FakePopularTMDB(), rated)]
    assert ids == list(range(16, 26))

def test_candidates_count_mentions():
    result = get_candidates(FakeRecTMDB(), RATED, build_profile(RATED))
    by_id = {c["id"]: c for c in result}
    assert by_id[100]["mentions"] == 1  # only Show A (9) is above my average (7), so only it is a seed
    assert by_id[200]["mentions"] == 0  # came only from the genre search

def test_score_mentions_bonus():
    profile = build_profile(RATED)
    base = {"genre_ids": [18], "creator_ids": [], "vote_average": None}
    once = score({**base, "mentions": 1}, profile)
    three = score({**base, "mentions": 3}, profile)
    assert three - once == pytest.approx(2 * MENTION_BONUS)

class FakeTwoSeedsTMDB:
    """Each seed lists its own 20 shows, best first: seed 1 -> 1001..1020, seed 2 -> 2001..2020."""
    def get(self, path, params=None):
        if path.endswith("/recommendations"):
            seed = int(path.split("/")[3])  # "/3/tv/1/recommendations" -> 1
            return {"results": [{"id": seed * 1000 + i, "name": f"S{seed}-{i}"} for i in range(1, 21)]}
        if path == "/3/genre/tv/list":
            return {"genres": []}
        if path == "/3/discover/tv":
            return {"results": []}
        return {"genres": [], "created_by": [], "vote_average": None, "poster_path": None}

def test_candidates_take_turns_between_seeds():
    rated = [
        {"id": 1, "name": "Seed 1", "my_rating": 10.0, "genres": [18], "creators": []},
        {"id": 2, "name": "Seed 2", "my_rating": 9.0, "genres": [18], "creators": []},
        {"id": 3, "name": "Low", "my_rating": 2.0, "genres": [18], "creators": []},
    ]
    result = get_candidates(FakeTwoSeedsTMDB(), rated, build_profile(rated))
    ids = [c["id"] for c in result]
    assert ids[:4] == [1001, 2001, 1002, 2002]  # each seed's best match first, not all of seed 1
    assert all(i < 3000 for i in ids)  # "Low" (2) is below my average (7), so it's not a seed
