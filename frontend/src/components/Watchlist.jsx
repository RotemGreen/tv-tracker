import Poster from "./Poster";

// My watchlist table: the shows I follow, their next episode, and an unfollow button
// App gives it the data so it has no state of its own
function Watchlist({ shows, loading, onUnfollow, onOpenShow }) {
  // Check loading first: before the first answer my list is [] too, but that doesn't mean empty
  if (loading) {
    return <p>Loading my watchlist...</p>;
  }
  if (shows.length === 0) {
    return <p>You don't follow any shows yet, search to follow one</p>;
  }

  return (
    <div>
      <h2>My watchlist</h2>
      <table>
        <thead>
          <tr>
            <th></th>
            <th>Name</th>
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