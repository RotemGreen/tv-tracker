INSERT INTO shows (id, name, first_air_date, status, vote_average)
VALUES (1, 'Test Show 1', '2022-02-18', 'Returning Series', 8.4),
       (2, 'Test Show 2', '2026-08-28', 'Ended', 3.2),
       (3, 'Test Show 3', '2023-01-15', 'Returning Series', 7.6);

INSERT INTO genres (id, name)
VALUES (1, 'Drama'),
       (2, 'Comedy'),
       (3, 'Sci-Fi');

INSERT INTO show_genres (show_id, genre_id)
VALUES (1, 1),
       (1, 3),
       (2, 2),
       (3, 1);

INSERT INTO episodes (id, show_id, season_number, episode_number, name, air_date, runtime, vote_average)
VALUES (1, 1, 1, 1, 'Test episode 1', current_date - 60, 60, 8.5),
       (2, 1, 1, 2, 'Test episode 2', current_date + 3, 60, 5.3),
       (3, 1, 1, 3, 'Test episode 3', current_date + 30, 60, NULL),
       (4, 2, 1, 1, 'Test episode 4', current_date - 70, 30, 3.0),
       (5, 3, 1, 1, 'Test episode 5', current_date - 40, 45, 7.0);

INSERT INTO follows (user_id, show_id)
VALUES ('00000000-0000-0000-0000-000000000001', 1);

INSERT INTO ratings (user_id, show_id, rating)
VALUES ('00000000-0000-0000-0000-000000000001', 1, 9),
       ('00000000-0000-0000-0000-000000000001', 2, 8),
       ('00000000-0000-0000-0000-000000000001', 3, 4);