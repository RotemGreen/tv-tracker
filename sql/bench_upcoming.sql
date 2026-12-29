-- The upcoming-episodes query from GET /episodes/upcoming (backend/app/main.py),
-- for the benchmark's fake user and 14 days, with its real plan and timing.
-- Run on tv_bench only.
EXPLAIN (ANALYZE, BUFFERS)
SELECT s.id, s.name, e.season_number, e.episode_number, e.name, e.air_date
FROM episodes e
JOIN follows f ON f.show_id = e.show_id
JOIN shows s ON s.id = e.show_id
WHERE f.user_id = '00000000-0000-0000-0000-000000000001'
  AND e.air_date BETWEEN current_date AND current_date + 14
ORDER BY e.air_date, s.name, e.season_number, e.episode_number;