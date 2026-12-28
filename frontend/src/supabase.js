import { createClient } from "@supabase/supabase-js";

// My Supabase project. The website uses it only for login (Google). All data still goes through my API.
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY
);