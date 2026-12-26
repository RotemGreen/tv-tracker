import { useState, useEffect } from "react";
import { apiGet } from "../api";

const MAX_DAYS = 365; // 1-365 days - to not overload the API
const DAYS_PER_UNIT = { days: 1, weeks: 7, months: 30 };

// "2026-12-30" -> "Wednesday, 30 Dec 2026"
function formatDay(text) {
  return new Date(text).toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

// Upcoming episodes of the shows I follow, in a chosen range, grouped by day
function Upcoming({ onOpenShow }) {
  const [amount, setAmount] = useState(14);     // the number in "next 14 days"
  const [unit, setUnit] = useState("days");     // days, weeks or months
  const [episodes, setEpisodes] = useState([]); // from GET /episodes/upcoming
  const [message, setMessage] = useState("");   // an error
  const [loading, setLoading] = useState(true); // true while I wait for the answer

  // The range in days: must be beteween 1-365
  const days = Math.min(Math.max(1, Number(amount) * DAYS_PER_UNIT[unit]), MAX_DAYS);

  // Load again whenever the range changes
  useEffect(() => {
    let ignore = false; // becomes true if the range changes before my answer arrives

    async function load() {
      setLoading(true);
      try {
        const data = await apiGet(`/episodes/upcoming?days=${days}`);
        if (!ignore) {
          setEpisodes(data);
          setMessage("");
        }
      } catch (error) {
        if (!ignore) {
          setMessage("Could not load upcoming episodes. Is the API running?");
        }
      } finally {
        if (!ignore) {
          setLoading(false);
        }
      }
    }

    load();
    return () => {
      ignore = true; // cleanup: React runs this before the next load, so a late old answer is dropped
    };
  }, [days]);

  // Group the episodes by air date
  // (a temporary object rebuilt on every redraw, not state, so push is fine here)
  const byDay = {};
  for (const ep of episodes) {
    if (!(ep.air_date in byDay)) {
      byDay[ep.air_date] = [];
    }
    byDay[ep.air_date].push(ep);
  }

  return (
    <div>
      <h2>Upcoming episodes</h2>

      <p>
        Next{" "}
        <input type="number" min="1" value={amount} onChange={(e) => setAmount(e.target.value)} />{" "}
        <select value={unit} onChange={(e) => setUnit(e.target.value)}>
          <option value="days">days</option>
          <option value="weeks">weeks</option>
          <option value="months">months</option>
        </select>
        {days === MAX_DAYS && " (max 1 year)"}
      </p>

      {message && <p>{message}</p>}
      {loading && <p>Loading...</p>}
      {!loading && episodes.length === 0 && !message && <p>No episodes in this range.</p>}

      {Object.entries(byDay).map(([day, eps]) => (
        <div key={day}>
          <h3>{formatDay(day)}</h3>
          <ul>
            {eps.map((ep) => (
              <li key={`${ep.show_id}-${ep.season_number}-${ep.episode_number}`}>
                <button className="link" onClick={() => onOpenShow(ep.show_id)}>{ep.show_name}</button>{" "}
                S{ep.season_number}E{ep.episode_number} · {ep.name}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}

export default Upcoming;