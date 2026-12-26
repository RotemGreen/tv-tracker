// The credit line at the bottom of every page: TMDB's terms ask apps that use its data to credit it
function Footer() {
  return (
    <footer className="site-footer">
      This product uses the TMDB API but is not endorsed or certified by TMDB. Show data and images
      come from{" "}
      <a href="https://www.themoviedb.org/" target="_blank" rel="noreferrer">
        The Movie Database (TMDB)
      </a>
      .
    </footer>
  );
}

export default Footer;
