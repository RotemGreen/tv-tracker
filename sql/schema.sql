CREATE TABLE shows (
    id               BIGINT PRIMARY KEY,   -- shows ID from TMDB - BIGINT to support large IDs (safe side)
    name             TEXT NOT NULL,
    overview         TEXT, 
    first_air_date   DATE, 
    status           TEXT, -- eg returning series, ended, etc
    vote_average     NUMERIC(3,1), 
    poster_path      TEXT, -- path to poster image on TMDB
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now() -- last time the show was updated in our DB
);

CREATE TABLE genres (
    id    INT PRIMARY KEY, -- TMDB genre ID
    name  TEXT NOT NULL,
    UNIQUE(name) 
);

CREATE TABLE show_genres (
    show_id         BIGINT REFERENCES shows(id) ON DELETE CASCADE, -- showid must exist in shows table, if show is deleted, delete the row in this table as well
    genre_id        INT REFERENCES genres(id) ON DELETE CASCADE, -- likewise
    PRIMARY KEY (show_id, genre_id)
);

CREATE TABLE creators (
    id    INT PRIMARY KEY, -- TMDB creator ID
    name  TEXT NOT NULL
);

CREATE TABLE show_creators (
    show_id         BIGINT REFERENCES shows(id) ON DELETE CASCADE, -- showid must exist in shows table, if show is deleted, delete the row in this table as well
    creator_id      INT REFERENCES creators(id) ON DELETE CASCADE, -- likewise
    PRIMARY KEY (show_id, creator_id)
);

CREATE TABLE episodes (
    id               BIGINT PRIMARY KEY NOT NULL, -- TMDB episode ID
    show_id          BIGINT REFERENCES shows(id) ON DELETE CASCADE NOT NULL, -- showid must exist in shows table, if show is deleted, delete the row in this table as well
    season_number    INT NOT NULL,
    episode_number   INT NOT NULL, 
    name             TEXT NOT NULL,
    air_date         DATE,
    runtime          INT, -- in minutes
    vote_average NUMERIC(3,1),
    UNIQUE (show_id, season_number, episode_number) -- unique constraint to prevent duplicate episodes for the same show and season/episode number
);

-- Index for "episodes airing between two dates" (GET /episodes/upcoming).
-- Measured in Level 7 on 500,000 fake episodes (sql/bench_data.sql): see the README.
CREATE INDEX episodes_air_date_idx ON episodes (air_date);

CREATE TABLE follows (
    user_id          UUID NOT NULL, -- who follows: the Supabase user id ("sub" in the login token). No foreign key: auth.users exists only on Supabase
    show_id          BIGINT REFERENCES shows(id) ON DELETE CASCADE, -- showid must exist in shows table, if show is deleted, delete the row in this table as well
    followed_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, show_id) -- each user follows a show at most once; many users can follow the same show
);

CREATE TABLE ratings (
    user_id          UUID NOT NULL, -- who rated (same as in follows)
    show_id          BIGINT REFERENCES shows(id) ON DELETE CASCADE, -- showid must exist in shows table, if show is deleted, delete the row in this table as well
    rating           NUMERIC(3,1) NOT NULL CHECK (rating >= 1 AND rating <= 10), -- rating must be between 1 and 10, one decimal allowed (e.g. 9.5)
    rated_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, show_id) -- one rating per user per show
);

CREATE TABLE raw_tmdb (
    endpoint        TEXT NOT NULL, 
    tmdb_id               BIGINT,
    payload         JSONB NOT NULL, 
    fetched_at       TIMESTAMPTZ NOT NULL DEFAULT now(), 
    PRIMARY KEY (endpoint, tmdb_id)
);


-- Row Level Security: on for every table, with no policies.
-- On Supabase this blocks the public Data API from reading or writing any row.
-- My API connects as the tables' owner, which skips RLS, so it keeps working.
ALTER TABLE shows         ENABLE ROW LEVEL SECURITY;
ALTER TABLE genres        ENABLE ROW LEVEL SECURITY;
ALTER TABLE show_genres   ENABLE ROW LEVEL SECURITY;
ALTER TABLE creators      ENABLE ROW LEVEL SECURITY;
ALTER TABLE show_creators ENABLE ROW LEVEL SECURITY;
ALTER TABLE episodes      ENABLE ROW LEVEL SECURITY;
ALTER TABLE follows       ENABLE ROW LEVEL SECURITY;
ALTER TABLE ratings       ENABLE ROW LEVEL SECURITY;
ALTER TABLE raw_tmdb      ENABLE ROW LEVEL SECURITY;