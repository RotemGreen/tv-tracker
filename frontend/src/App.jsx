import { useState, useEffect } from "react";
import { apiGet, apiDelete } from "./api";
import SearchFollow from "./components/SearchFollow";
import Watchlist from "./components/Watchlist";
import ShowPage from "./components/ShowPage";
import Upcoming from "./components/Upcoming";
import Recommendations from "./components/Recommendations";
import Footer from "./components/Footer";
import headerImg from "./assets/header.png";

// My website's main component. It owns my watchlist, so the search box and the watchlist table use the same data
function App() {
  const [watchlist, setWatchlist] = useState([]); // my followed shows, from GET /follows
  const [message, setMessage] = useState(""); // an error / note 
  const [selectedShowId, setSelectedShowId] = useState(null); // null = main page, a number = that show's page
  const [activeTab, setActiveTab] = useState("watchlist"); // which tab is open: "watchlist", "upcoming" or "recs"
  const [loadingWatchlist, setLoadingWatchlist] = useState(true); // true only until the first load finishes

  // Load (or reload) my watchlist from the API
  async function loadWatchlist() {
    try {
      const data = await apiGet("/follows");
      setWatchlist(data);
      setMessage("");
    } catch (error) {
      setMessage("Could not load my watchlist. Is the API running?");
    } finally {
      setLoadingWatchlist(false); // never set back to true, so reloads don't make the table flicker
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
      <div className="app">
        <header className="site-header">
          <img src={headerImg} alt="TV Tracker" className="logo" />
        </header>
        <ShowPage showId={selectedShowId} onBack={() => setSelectedShowId(null)} />
        <Footer />
      </div>
    );
  }
  return (
    <div className="app">
      <header className="site-header">
        <img src={headerImg} alt="TV Tracker" className="logo" />
      </header>

      <nav className="tabs">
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
          <Watchlist shows={watchlist} loading={loadingWatchlist} onUnfollow={handleUnfollow} onOpenShow={setSelectedShowId} />
        </>
      )}

      {activeTab === "upcoming" && <Upcoming onOpenShow={setSelectedShowId} />}
    
      {activeTab === "recs" && (<Recommendations followedIds={followedIds} onFollowed={loadWatchlist} />)}

      <Footer />
    </div>

  );
}

export default App;