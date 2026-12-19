# ADR-003: Protect the booking rule in the database

- Status: accepted
- Date: 2026-11-14
- Extends ADR-001 (the modular monolith) and ADR-002 (the cache).

(Draft: rewrite in your own words and add your own measurements.)

## Context

The booking rule is: a room never has two Confirmed reservations covering the same night. It
lived only in `BookingService.reserve`, which checks for an overlap and then saves. With two
requests at the same moment both read "no clash", both insert, both commit: the room is
double-booked. `tools/race_http.py` reproduces it on every run; `docs/interleaving.md` has the
trace. The anomaly is write skew, so Repeatable Read does not stop it, and `SELECT ... FOR UPDATE`
on the reservations does not either: at check time there is no overlapping row to lock.

## Decision

Enforce the rule in PostgreSQL with an exclusion constraint:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE reservations
    ADD CONSTRAINT reservations_no_overlap
    EXCLUDE USING gist (
        room WITH =,
        daterange(check_in, check_out, '[)') WITH &&
    ) WHERE (status = 'Confirmed');
```

Keep the pre-check in `BookingService.reserve`: it answers the ordinary case with a readable
`409 Unavailable`; the constraint is what makes the rule true. When the constraint fires, the
Reservations module turns the violation into the same 409.

## Alternatives considered

- **In-process lock.** Correct with one instance, worthless with two: each process has its own
  lock. We watched the double booking come back with two instances (Step 4).
- **`SELECT ... FOR UPDATE` on a guard row.** Correct, but serialises every booking for a room;
  the loser waited 0.92 s for a room it never got (measured 2026-12-12). Needs a guard row per room forever.
- **Optimistic version checking.** Correct, nobody waits, but the loser redoes its work and every
  write path must remember to do it.
- **Serializable isolation.** Correct and needs no schema change, but every transaction must
  handle serialization failures and retry. Worth revisiting if a second write-skew rule appears.

## Consequences

- The rule is true whichever code path writes a reservation, including a psql session.
- A booking can fail with a constraint violation the app maps to 409 (covered by a test).
- Only covers a rule inside one table.
- Writes also maintain a GiST index; negligible at the capacity in docs/capacity.md.
- db/init.sql and the running database must both change (init.sql runs only on creation).
- The constraint could not be added while rows already broke the rule: we had to cancel R102 first.

## When to revisit

- A second rule that does not fit in one table.
- Booking writes frequent enough for the GiST index to show up in a measurement.
- More than one service writing reservations.
