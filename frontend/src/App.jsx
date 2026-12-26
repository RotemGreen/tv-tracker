import { useState, useEffect } from "react";
import { apiGet, apiDelete } from "./api";
import SearchFollow from "./components/SearchFollow";
import Watchlist from "./components/Watchlist";

// My website's main component. It owns my watchlist, so the search box and the watchlist table use the same data
function App() {
  const [watchlist, setWatchlist] = useState([]); // my followed shows, from GET /follows
  const [message, setMessage] = useState(""); // an error / note 

  // Load (or reload) my watchlist from the API
  async function loadWatchlist() {
    try {
      const data = await apiGet("/follows");
      setWatchlist(data);
      setMessage("");
    } catch (error) {
      setMessage("Could not load my watchlist. Is the API running?");
    }
  }

  // Load it once when the page opens
  useEffect(() => {
    loadWatchlist();
  }, []);

  async function handleUnfollow(showId) {
    try {
      await apiDelete(`/follows/${showId}`);
    } catch (error) {
      if (error.status !== 404) { // not followed already
        setMessage("Unfollow failed. Try again.");
        return;
      }
    }
    loadWatchlist(); // reload, so the table matches the DB
  }

  const followedIds = watchlist.map((show) => show.id);

  return (
    <div>
      <h1>TV Tracker</h1>
      {message && <p>{message}</p>}
      <SearchFollow followedIds={followedIds} onFollowed={loadWatchlist} />
      <Watchlist shows={watchlist} onUnfollow={handleUnfollow} />
    </div>
  );
}

export default App;