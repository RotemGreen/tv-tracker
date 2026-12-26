import { useState } from "react";
import { apiGet, apiPost } from "../api";

// The search box: search TMDB through my API and follow shows from the results
function SearchFollow() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]); // the list of shows the search returned
  const [followedIds, setFollowedIds] = useState([]); // shows I followed from this page
  const [message, setMessage] = useState(""); // note / error
  const [pendingId, setPendingId] = useState(null); // the show I'm following right now (null = none)

  async function handleSearch(e) {
    e.preventDefault(); // stop the browser from reloading the page
    
    if (query.trim() === "") { // empty search, do nothing
        return;
    }
    setMessage("");
    try {
        const data = await apiGet(`/search?query=${encodeURIComponent(query)}`); // wait for the results from the API
        setResults(data);
        if (data.length === 0) {
            setMessage("No shows found");
        }
    } 
    catch (error) {
      setMessage("Search failed. Is the API running?");
    }
    }    

  async function handleFollow(showId) {
    setPendingId(showId); // show "Following..." on this row while I wait
    try {
        await apiPost("/follows", { show_id: showId });
        setFollowedIds([...followedIds, showId]); // add it, so its row shows "Following"
    } 
    catch (error) {
        if (error.status === 409) {
        setFollowedIds([...followedIds, showId]); // already following counts as followed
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
        <button type="submit">Search</button>
      </form>

      {message && <p>{message}</p>}
      {results.map((show) => (
        <div key={show.id}>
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