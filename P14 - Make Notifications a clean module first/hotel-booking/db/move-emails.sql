-- P14: emails leaves the booking's public schema for Notifications' own. The rows, the primary key and
-- its index move with the table; plain "emails" no longer exists.
-- For a database created before P14. From the hotel-booking folder (PowerShell and bash):
--   docker compose cp db/move-emails.sql db:/tmp/move-emails.sql
--   docker compose exec db psql -U hotel -d hotel -v ON_ERROR_STOP=1 -f /tmp/move-emails.sql
-- Safe to run twice, and on a new database, where init.sql has already put the table there.
BEGIN;
CREATE SCHEMA IF NOT EXISTS notifications;
ALTER TABLE IF EXISTS public.emails SET SCHEMA notifications;
COMMIT;
