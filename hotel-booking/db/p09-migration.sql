-- P09: bring the RUNNING database up to date (init.sql only runs when a database is created).
-- Run:  docker compose exec -T db psql -U hotel -d hotel < db/p09-migration.sql
-- Do this AFTER you have watched the double booking happen (Steps 1-6).

-- Step 1: the id sequence, started above the ids that already exist.
CREATE SEQUENCE IF NOT EXISTS reservation_ids START 101;
SELECT setval('reservation_ids', GREATEST(101, (SELECT count(*) FROM reservations) + 101), false);

-- Step 7: a constraint cannot be added while rows already break it, so cancel the later
-- reservation of every overlapping pair first. A real hotel would telephone the guest.
UPDATE reservations r SET status = 'Cancelled'
WHERE r.status = 'Confirmed' AND EXISTS (
    SELECT 1 FROM reservations o
    WHERE o.room = r.room AND o.status = 'Confirmed' AND o.id < r.id
      AND o.check_in < r.check_out AND r.check_in < o.check_out);

CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE reservations
    ADD CONSTRAINT reservations_no_overlap
    EXCLUDE USING gist (
        room WITH =,
        daterange(check_in, check_out, '[)') WITH &&
    ) WHERE (status = 'Confirmed');
