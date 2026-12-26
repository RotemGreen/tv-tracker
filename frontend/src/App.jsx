import { useState, useEffect } from "react";
import { apiGet, apiDelete } from "./api";
import SearchFollow from "./components/SearchFollow";
import Watchlist from "./components/Watchlist";
import ShowPage from "./components/ShowPage";
import Upcoming from "./components/Upcoming";
import Recommendations from "./components/Recommendations";

// My website's main component. It owns my watchlist, so the search box and the watchlist table use the same data
function App() {
  const [watchlist, setWatchlist] = useState([]); // my followed shows, from GET /follows
  const [message, setMessage] = useState(""); // an error / note 
  const [selectedShowId, setSelectedShowId] = useState(null); // null = main page, a number = that show's page
  const [activeTab, setActiveTab] = useState("watchlist"); // which tab is open: "watchlist" or "upcoming"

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
  // A show is open: draw its page instead of the main page
  if (selectedShowId !== null) {
    return (
      <div>
        <h1>TV Tracker</h1>
        <ShowPage showId={selectedShowId} onBack={() => setSelectedShowId(null)} />
      </div>
    );
  }
  return (
    <div>
      <h1>TV Tracker</h1>

      <nav>
        <button onClick={() => setActiveTab("watchlist")} disabled={activeTab === "watchlist"}>
          My Watchlist
        </button>{" "}
        <button onClick={() => setActiveTab("upcoming")} disabled={activeTab === "upcoming"}>
          Upcoming
        </button>
        {" "}
        <button onClick={() => setActiveTab("recs")} disabled={activeTab === "recs"}>
          Recommendations
        </button>
      </nav>

      {message && <p>{message}</p>}

      {activeTab === "watchlist" && (
        <>
          <SearchFollow followedIds={followedIds} onFollowed={loadWatchlist} />
          <Watchlist shows={watchlist} onUnfollow={handleUnfollow} onOpenShow={setSelectedShowId} />
        </>
      )}

      {activeTab === "upcoming" && <Upcoming onOpenShow={setSelectedShowId} />}
    
      {activeTab === "recs" && (<Recommendations followedIds={followedIds} onFollowed={loadWatchlist} />)}
    </div>

  );
}

export default App;