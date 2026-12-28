-- Migration 001: follows and ratings belong to a user. (previously the app was local, now adjusting to fit multiple users logging in via Google)
-- Run once, on a database that still has the old single-user tables (my Supabase DB).
-- Before running: replace MY-USER-ID (twice) with my User UID from Supabase (Authentication -> Users),
-- so my existing follows and ratings become mine. Don't save the real id in this file.
-- All or nothing: if any line fails, the whole migration is undone.
BEGIN;

ALTER TABLE follows ADD COLUMN user_id UUID;
UPDATE follows SET user_id = 'MY-USER-ID';
ALTER TABLE follows ALTER COLUMN user_id SET NOT NULL;
ALTER TABLE follows DROP CONSTRAINT follows_pkey;
ALTER TABLE follows ADD PRIMARY KEY (user_id, show_id);

ALTER TABLE ratings ADD COLUMN user_id UUID;
UPDATE ratings SET user_id = 'MY-USER-ID';
ALTER TABLE ratings ALTER COLUMN user_id SET NOT NULL;
ALTER TABLE ratings DROP CONSTRAINT ratings_pkey;
ALTER TABLE ratings ADD PRIMARY KEY (user_id, show_id);

COMMIT;