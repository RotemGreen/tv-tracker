import { useState } from "react";
import { supabase } from "../supabase";
import Footer from "./Footer";
import headerImg from "../assets/header.png";

// The page seen when signed out: one button that starts Google sign-in
function Login() {
  const [message, setMessage] = useState("");

  async function handleSignIn() {
    // Sends the browser to Google. Supabase brings it back to this site, signed in
    const { error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: window.location.origin }, // back to the address I'm on (localhost now, Vercel later)
    });
    if (error) {
      setMessage("Sign in failed. Try again.");
    }
  }

  return (
    <div className="app login">
      <header className="site-header">
        <img src={headerImg} alt="TV Tracker" className="logo" />
      </header>
      <p>Follow your shows, see when new episodes air, rate what you watched and get recommendations based on your own taste.</p>
      <button onClick={handleSignIn}>Sign in with Google</button>
      {message && <p>{message}</p>}
      <Footer />
    </div>
  );
}

export default Login;