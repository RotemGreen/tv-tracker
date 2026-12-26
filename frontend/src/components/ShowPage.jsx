import { useState, useEffect } from "react";
import { apiGet, apiPut, apiDelete } from "../api";
import Poster from "./Poster";

// One show's page: details, my rating (set, change or remove), seasons and episodes.
function ShowPage({ showId, onBack }) {
  const [details, setDetails] = useState(null); // the show from GET /shows/{id} (null = still loading)
  const [ratingInput, setRatingInput] = useState(""); // from the rating box
  const [message, setMessage] = useState(""); // a note / error
  const [saving, setSaving] = useState(false); // true while a rating is being saved or removed

  // Load the show when the page opens, and again if showId changes
  useEffect(() => {
    async function load() {
      try {
        const data = await apiGet(`/shows/${showId}`);
        setDetails(data);
        setRatingInput(data.my_rating ?? ""); // start the box with my current rating, if exists
      } catch (error) {
        setMessage("Could not load this show");
      }
    }
    load();
  }, [showId]);

  async function handleSaveRating(e) {
    e.preventDefault(); // stop the browser from reloading the page
    const rating = Number(ratingInput);
    if (ratingInput === "" || rating < 1 || rating > 10) {
      setMessage("A rating must be a number from 1 to 10");
      return;
    }
    setSaving(true);
    try {
      await apiPut(`/ratings/${showId}`, { rating: rating });
      setDetails({ ...details, my_rating: rating }); // a new object with my new rating
      setMessage("Rating saved.");
    } catch (error) {
      setMessage("Saving the rating failed. Try again");
    } finally {
      setSaving(false);
    }
  }

  async function handleRemoveRating() {
    setSaving(true);
    try {
      await apiDelete(`/ratings/${showId}`);
    } catch (error) {
      if (error.status !== 404) { // 404 = no rating anyway, which is fine
        setMessage("Removing the rating failed. Try again.");
        setSaving(false);
        return;
      }
    }
    setSaving(false);
    setDetails({ ...details, my_rating: null });
    setRatingInput("");
    setMessage("Rating removed.");
  }

  // Still loading (or loading failed)
  if (details === null) {
    return (
      <div>
        <button onClick={onBack}>← Back</button>
        <p>{message || "Loading..."}</p>
      </div>
    );
  }

  return (
    <div>
      <button onClick={onBack}>← Back</button>

      <h2>{details.name}</h2>
      <Poster path={details.poster_path} size="w342" name={details.name} />
      <p>{details.overview}</p>
      <p>
        {details.genres.join(", ")} · First aired {details.first_air_date ?? "?"} · {details.status ?? "?"}
      </p>
      <p>
        Created by {details.creators.length > 0 ? details.creators.join(", ") : "?"} · TMDB rating{" "}
        {details.vote_average ?? "?"}
      </p>

      <h3>My rating: {details.my_rating ?? "not rated yet"}</h3>
      <form onSubmit={handleSaveRating}>
        <input
          type="number"
          min="1"
          max="10"
          step="0.1"
          value={ratingInput}
          onChange={(e) => setRatingInput(e.target.value)}
        />
        <button type="submit" disabled={saving}>
          {saving ? "Saving..." : "Save rating"}
        </button>
        {details.my_rating !== null && (
          <button type="button" onClick={handleRemoveRating} disabled={saving}>
            Remove rating
          </button>
        )}
      </form>
      {message && <p>{message}</p>}

      <h3>Seasons</h3>
      {details.seasons.map((season) => (
        <details key={season.season_number}>
          <summary>
            Season {season.season_number} ({season.episodes.length} episodes)
          </summary>
          <ul>
            {season.episodes.map((episode) => (
              <li key={episode.episode_number}>
                E{episode.episode_number} · {episode.name} · {episode.air_date ?? "no date yet"}
              </li>
            ))}
          </ul>
        </details>
      ))}
    </div>
  );
}

export default ShowPage;