import { useState, useEffect } from "react";
import { apiGet, apiDelete } from "./api";
import { supabase } from "./supabase";
import Login from "./components/Login";
import SearchFollow from "./components/SearchFollow";
import Watchlist from "./components/Watchlist";
import ShowPage from "./components/ShowPage";
import Upcoming from "./components/Upcoming";
import Recommendations from "./components/Recommendations";
import Footer from "./components/Footer";
import headerImg from "./assets/header.png";

// My website's main component. It owns the login session and my watchlist,
// so every page uses the same data
function App() {
  const [session, setSession] = useState(undefined); // undefined = still checking, null = signed out, object = signed in
  const [watchlist, setWatchlist] = useState([]); // my followed shows, from GET /follows
  const [message, setMessage] = useState(""); // an error / note
  const [selectedShowId, setSelectedShowId] = useState(null); // null = main page, a number = that show's page
  const [activeTab, setActiveTab] = useState("watchlist"); // which tab is open: "watchlist", "upcoming" or "recs"
  const [loadingWatchlist, setLoadingWatchlist] = useState(true); // true only until the first load finishes

  // Keep "session" up to date: the one saved in the browser, then every sign in, sign out and token refresh
  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => setSession(data.session));
    const { data } = supabase.auth.onAuthStateChange((event, newSession) => setSession(newSession));
    return () => data.subscription.unsubscribe(); // cleanup: stop listening when App leaves the screen
  }, []);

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

  // Load it when a user signs in (and again if a different user signs in)
  const userId = session?.user.id;
  useEffect(() => {
    if (userId) {
      loadWatchlist();
    }
  }, [userId]);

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

  // Sign out, and clear what the last user saw
  async function handleSignOut() {
    await supabase.auth.signOut();
    setWatchlist([]);
    setSelectedShowId(null);
    setActiveTab("watchlist");
    setLoadingWatchlist(true);
  }

  // Still checking the browser for a saved login: draw nothing for that split second
  if (session === undefined) {
    return null;
  }
  // Signed out: only the login page
  if (session === null) {
    return <Login />;
  }

  const followedIds = watchlist.map((show) => show.id);

  // The top of every page: my logo, who's signed in, and a sign-out button
  const header = (
    <header>
      <div className="site-header">
        <img src={headerImg} alt="TV Tracker" className="logo" />
      </div>
      <div className="user-bar">
        <span>{session.user.email}</span>
        <button onClick={handleSignOut}>Sign out</button>
      </div>
    </header>
  );

  // A show is open: draw its page instead of the main page
  if (selectedShowId !== null) {
    return (
      <div className="app">
        {header}
        <ShowPage showId={selectedShowId} onBack={() => setSelectedShowId(null)} />
        <Footer />
      </div>
    );
  }

  return (
    <div className="app">
      {header}

      <nav className="tabs">
        <button onClick={() => setActiveTab("watchlist")} disabled={activeTab === "watchlist"}>
          My Watchlist
        </button>
        <button onClick={() => setActiveTab("upcoming")} disabled={activeTab === "upcoming"}>
          Upcoming
        </button>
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

      {activeTab === "recs" && <Recommendations followedIds={followedIds} onFollowed={loadWatchlist} />}

      <Footer />
    </div>
  );
}

export default App;