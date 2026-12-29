import { useState, useEffect } from "react";
import { apiPut, apiDelete } from "../api";
import Poster from "./Poster";

// One "My rating" cell: a number box (1-10) and a Save button that shows up when I change the number.
// Saving an empty box removes my rating.
function RatingCell({ show, onRated }) {
  const [value, setValue] = useState(show.my_rating ?? ""); // what's in the box
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // if my rating changed somewhere else (e.g. on the show page), show the new one
  useEffect(() => {
    setValue(show.my_rating ?? "");
  }, [show.my_rating]);

  const changed = String(value) !== String(show.my_rating ?? "");

  async function handleSave(e) {
    e.preventDefault(); // stop the browser from reloading the page
    setError("");
    if (value !== "" && (Number(value) < 1 || Number(value) > 10)) {
      setError("1 to 10");
      return;
    }
    setSaving(true);
    try {
      if (value === "") {
        await apiDelete(`/ratings/${show.id}`); // an empty box removes my rating
      } else {
        await apiPut(`/ratings/${show.id}`, { rating: Number(value) });
      }
      onRated(); // App reloads my watchlist and my ratings count
    } catch (error) {
      if (error.status === 404) {
        onRated(); // there was no rating to remove: fine
      } else {
        setError("Saving failed");
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="rating-cell" onSubmit={handleSave}>
      <input
        type="number" min="1" max="10" step="0.1" placeholder="1-10"
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      {changed && <button type="submit" disabled={saving}>{saving ? "..." : "Save"}</button>}
      {error && <span className="error">{error}</span>}
    </form>
  );
}

// My watchlist table: the shows I follow, my rating, their next episode, and an unfollow button
// App gives it the data so it has no state of its own (each rating box keeps only what I'm typing)
function Watchlist({ shows, loading, onUnfollow, onOpenShow, onRated }) {
  // Check loading first: before the first answer my list is [] too, but that doesn't mean empty
  if (loading) {
    return <p>Loading my watchlist...</p>;
  }
  if (shows.length === 0) {
    return <p>Your watchlist is empty. Search for a show you've watched above and click Follow.</p>;
  }

  return (
    <div>
      <h2>My watchlist</h2>
      <p className="hint">Rate the shows you've watched. The more you rate, the better your recommendations get!</p>
      <table>
        <thead>
          <tr>
            <th></th>
            <th>Name</th>
            <th className="no-wrap">My rating</th>
            <th>Genres</th>
            <th className="no-wrap">First aired</th>
            <th className="no-wrap">Next episode</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {shows.map((show) => (
            <tr key={show.id}>
              <td>
                <Poster path={show.poster_path} size="w92" name={show.name} />
              </td>
              <td>
                <button className="link" onClick={() => onOpenShow(show.id)}>{show.name}</button>
              </td>
              <td>
                <RatingCell show={show} onRated={onRated} />
              </td>
              <td>{show.genres.join(", ")}</td>
              <td className="no-wrap">{show.first_air_date ?? "?"}</td>
              <td className="no-wrap">
                {show.next_episode
                  ? `S${show.next_episode.season_number}E${show.next_episode.episode_number} · ${show.next_episode.air_date}`
                  : "Nothing announced"}
              </td>
              <td>
                <button onClick={() => onUnfollow(show.id)}>Unfollow</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default Watchlist;
