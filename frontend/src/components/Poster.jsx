const IMAGE_BASE = "https://image.tmdb.org/t/p/"; // TMDB's public image server

// The pixel width of each size I use
const WIDTHS = { w92: 92, w185: 185, w342: 342 };

// A show's poster, or a grey box when TMDB has no poster for it
function Poster({ path, size = "w92", name }) {
  const width = WIDTHS[size];
  const height = Math.round(width * 1.5); // posters are 2:3

  if (!path) {
    // width/height change per size, so they stay inline; the rest is in index.css
    return (
      <div className="poster-missing" style={{ width: width, height: height }}>
        No poster
      </div>
    );
  }

  return (
    <img
      src={`${IMAGE_BASE}${size}${path}`}
      alt={`${name} poster`}
      width={width}
      height={height}
      loading="lazy"
    />
  );
}

export default Poster;