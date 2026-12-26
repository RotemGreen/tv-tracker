import { useState } from "react";
import { apiGet, apiPost } from "../api";
import Poster from "./Poster";

// The search box: search TMDB through my API and follow shows from the results
function SearchFollow({ followedIds, onFollowed }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]); // the list of shows the search returned
  const [message, setMessage] = useState(""); // note / error
  const [pendingId, setPendingId] = useState(null); // the show I'm following right now (null = none)
  const [searching, setSearching] = useState(false); // true while I wait for search results

  async function handleSearch(e) {
    e.preventDefault(); // stop the browser from reloading the page
    
    if (query.trim() === "") { // empty search, do nothing
        return;
    }
    setMessage("");
    setSearching(true);
    try {
      const data = await apiGet(`/search?query=${encodeURIComponent(query)}`); // wait for the results from the API
      setResults(data);
      if (data.length === 0) {
        setMessage("No shows found");
      }
    } catch (error) {
      setMessage("Search failed. Is the API running?");
    } finally {
      setSearching(false);
    }
  }

  async function handleFollow(showId) {
    setPendingId(showId); // show "Following..." on this row while I wait
    try {
        await apiPost("/follows", { show_id: showId });
        await onFollowed(); // tell App to reload the watchlist
    } 
    catch (error) {
        if (error.status === 409) {
            await onFollowed(); // tell App to reload the watchlist
      } else {
        setMessage("Follow failed. Try again.");
      }
    }
    setPendingId(null); // done waiting, success or not
  }

  return (
    <div>
      <h2>Search shows</h2>

      <form onSubmit={handleSearch}>
        <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Show name"
        />
        <button type="submit" disabled={searching}>
          {searching ? "Searching..." : "Search"}
        </button>
      </form>

      {message && <p>{message}</p>}
      {results.map((show) => (
        <div key={show.id} className="result">
          <Poster path={show.poster_path} size="w92" name={show.name} />{" "}
          {show.name} ({show.first_air_date ? show.first_air_date.slice(0, 4) : "?"}){" "}
          {followedIds.includes(show.id) ? (
            <span>Following</span>
          ) : pendingId === show.id ? (
            <span>Following...</span>
          ) : (
            <button onClick={() => handleFollow(show.id)}>Follow</button>
          )}
        </div>
        
      ))}
    </div>
  );
}

export default SearchFollow;