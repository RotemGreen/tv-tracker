-- Fake data for measuring query speed (Level 7): 2,000 shows, 500,000 episodes,
-- and one fake user who follows 1,000 of the shows.
-- Run ONLY on the benchmark database tv_bench, never on Supabase or tv_test.
-- setseed makes random() repeatable, so every run creates exactly the same data.
BEGIN;

SELECT setseed(0.42);

-- 2,000 fake shows
INSERT INTO shows (id, name)
SELECT g, 'Fake show ' || g
FROM generate_series(1, 2000) AS g;

-- 500,000 fake episodes: 250 per show (10 seasons x 25 episodes),
-- each with a random air date between 2006-01-01 and a year from today
INSERT INTO episodes (id, show_id, season_number, episode_number, name, air_date)
SELECT g,
       (g - 1) / 250 + 1,                     -- show: episodes 1-250 -> show 1, 251-500 -> show 2, ...
       ((g - 1) % 250) / 25 + 1,              -- season 1-10
       ((g - 1) % 250) % 25 + 1,              -- episode 1-25 within the season
       'Fake episode ' || g,
       DATE '2006-01-01' + floor(random() * (current_date + 365 - DATE '2006-01-01'))::int
FROM generate_series(1, 500000) AS g;

-- one fake user who follows half of the shows
INSERT INTO follows (user_id, show_id)
SELECT '00000000-0000-0000-0000-000000000001', g
FROM generate_series(1, 1000) AS g;

COMMIT;

-- refresh the planner's statistics after the big load
ANALYZE;