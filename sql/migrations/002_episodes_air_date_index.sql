-- Migration 002: index on episodes.air_date for the upcoming-episodes query.
-- Run once on my Supabase DB. IF NOT EXISTS makes it safe to run twice.
CREATE INDEX IF NOT EXISTS episodes_air_date_idx ON episodes (air_date);