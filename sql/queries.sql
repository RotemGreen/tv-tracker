-- 1. Upcoming episodes in the next 14 days for followed shows
SELECT s.name AS show_name, e.season_number, e.episode_number,
       e.name AS episode_name, e.air_date
FROM episodes e
JOIN follows f ON f.show_id = e.show_id
JOIN shows s ON s.id = e.show_id
WHERE e.air_date BETWEEN current_date AND current_date + 14
ORDER BY e.air_date;

-- 2. My average rating per genre
SELECT ge.name AS genre_name, AVG(r.rating) AS avg_rating
FROM ratings r
JOIN show_genres sg ON sg.show_id = r.show_id
JOIN genres ge ON ge.id = sg.genre_id
GROUP BY ge.name
ORDER BY avg_rating DESC;

-- 3. Shows rated 8+ that have no future episode
SELECT s.name, r.rating
FROM ratings r
JOIN shows s ON s.id = r.show_id
WHERE r.rating >= 8
  AND NOT EXISTS (
      SELECT 1 FROM episodes e
      WHERE e.show_id = r.show_id
        AND e.air_date > current_date
  );