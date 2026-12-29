import { useState, useEffect } from "react";
import { apiGet, apiPost } from "../api";
import Poster from "./Poster";

// My recommendations: based on the backend recommendations logic
function Recommendations({ followedIds, onFollowed, ratedCount, onGoToWatchlist }) {
  const [recs, setRecs] = useState([]);              // from GET /recommendations
  const [loading, setLoading] = useState(true);      // true while I wait for the answer
  const [message, setMessage] = useState("");        // an error / note
  const [pendingId, setPendingId] = useState(null);  // the show I'm following right now
  const [needRatings, setNeedRatings] = useState(false); // true when my recommender returned nothing

  // Ask my API for recommendations
  async function load() {
    setLoading(true);
    setMessage("");
    try {
      const data = await apiGet("/recommendations?n=10");
      setRecs(data);
      setNeedRatings(data.length === 0); // my recommender returns [] when I rated fewer than 3 shows
    } catch (error) {
      setRecs([]);
      if (error.status === 502) {
        setMessage("TMDB is not available right now. Try again later");
      } else {
        setMessage("Could not load recommendations. Is the API running?");
      }
    } finally {
      setLoading(false); // runs whether it worked or failed
    }
  }

  // Load when the tab opens
  useEffect(() => {
    load();
  }, []);

  // follow, then let App reload my watchlist
  async function handleFollow(showId) {
    setPendingId(showId);
    try {
      await apiPost("/follows", { show_id: showId });
      await onFollowed();
    } catch (error) {
      if (error.status === 409) {
        await onFollowed(); // already followed: just sync the screen
      } else {
        setMessage("Follow failed. Try again");
      }
    } finally {
      setPendingId(null);
    }
  }

  return (
    <div>
      <h2>Recommended for me</h2>
      <button onClick={load} disabled={loading}>Refresh</button>

      {loading && <p>Finding shows for you...</p>}
      {message && <p>{message}</p>}
      {!loading && needRatings && (
        <div className="how-it-works">
          {ratedCount !== null && ratedCount >= 3 ? (
            <p>No recommendations found right now. Rating a few more shows usually helps.</p>
          ) : (
            <p>Rate at least 3 shows to unlock recommendations. You've rated {ratedCount ?? 0} so far.</p>
          )}
          <button onClick={onGoToWatchlist}>Rate shows in my watchlist</button>
        </div>
      )}

      {!loading && recs.length > 0 && (
        <table>
          <thead>
            <tr>
              <th></th>
              <th>Name</th>
              <th>Score</th>
              <th>Why</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {recs.map((rec) => (
              <tr key={rec.id}>
                <td>
                <Poster path={rec.poster_path} size="w92" name={rec.name} />
                </td>
                <td>{rec.name}</td>
                <td>{rec.score.toFixed(2)}</td>
                <td>{rec.reason}</td>
                <td>
                  {followedIds.includes(rec.id) ? (
                    "Following"
                  ) : pendingId === rec.id ? (
                    "Following..."
                  ) : (
                    <button onClick={() => handleFollow(rec.id)}>Follow</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default Recommendations;