def load_rated_shows(conn):
    rows = conn.execute(
        """
        SELECT s.id, s.name, r.rating::float,
               ARRAY(SELECT genre_id FROM show_genres WHERE show_id = s.id) as genres,
               ARRAY(SELECT creator_id FROM show_creators WHERE show_id = s.id) as creators
        FROM ratings r
        JOIN shows s ON s.id = r.show_id
        ORDER BY r.rating DESC;
        """
    ).fetchall()

    row_dicts = []
    for row in rows:
        row_dicts.append({
            "id": row[0],
            "name": row[1],
            "my_rating": row[2],
            "genres": row[3],
            "creators": row[4],
        })
    return row_dicts

def load_genre_names(conn):
    rows = conn.execute("SELECT id, name FROM genres;").fetchall()
    return {row[0]: row[1] for row in rows}