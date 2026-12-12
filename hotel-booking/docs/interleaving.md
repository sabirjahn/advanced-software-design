# The interleaving that double-books R7

## What I ran

`tools/race_http.py` sends two `POST /reservations` for room R7, 2026-11-12 to
2026-11-14, at the same moment: one for Maya, one for Omar. The app ran with `HOTEL_SLOW_STEP=1`
on a fresh PostgreSQL 18 without the exclusion constraint (my run, 2026-12-12).

```
Two bookings for R7, 2026-11-12 to 2026-11-14, sent at the same moment.

Maya -> 201 Created   {"id":"R101","status":"Confirmed","notificationFailed":false}
Omar -> 201 Created   {"id":"R102","status":"Confirmed","notificationFailed":false}

Confirmed reservations for R7 on 12-14 Nov: 2
DOUBLE BOOKED: the room has two confirmed reservations for the same nights.
```

psql afterwards: `SELECT count(*) FROM reservations WHERE room='R7' AND status='Confirmed' AND check_in < '2026-11-14' AND '2026-11-12' < check_out;` → 2.

## The interleaving, statement by statement

| # | Maya's request | Omar's request | What the database holds |
|---|---|---|---|
| 1 | `BEGIN` | | no confirmed reservation for R7 |
| 2 | `SELECT count(*)` -> 0 | | unchanged |
| 3 | | `BEGIN` | unchanged |
| 4 | | `SELECT count(*)` -> 0 | unchanged: Maya has inserted nothing yet |
| 5 | `INSERT R101` | | R101 exists, uncommitted and invisible to Omar |
| 6 | | `INSERT R102` | both rows exist, each invisible to the other |
| 7 | `COMMIT` | | R101 is now visible to everyone |
| 8 | | `COMMIT` | R101 and R102 are both Confirmed for the same nights |

## Which anomaly this is

Write skew: both transactions read the same set (the confirmed reservations that overlap the
stay), found it empty, and then each inserted a different row. No row was overwritten, so it is
not a lost update, and Repeatable Read does not stop it (no row either one read ever changed).

## The invariant this breaks

> A room never has two Confirmed reservations covering the same night.

## Why SELECT ... FOR UPDATE on the reservations does not help

At check time there are no overlapping reservations, so the query returns no rows and there is
nothing to lock.

## The four repairs, and what each one cost

| Repair | Did it stop the double booking? | What it cost, measured |
|---|---|---|
| In-process lock | One instance: yes (`python main.py --race`: Maya Accepted R101, Omar Unavailable, 1 confirmed). Two instances: no - Maya on 5080 and Omar on 5081 both got 201 (R101, R102), 2 confirmed. | Almost nothing: one lock held for a check and an append - but it protects only one process's threads. |
| `SELECT ... FOR UPDATE` on a guard row | Yes: 1 confirmed; Omar's overlap check saw 1 after the wait and refused. | Omar waited 0.92 seconds at his FOR UPDATE for a room he never got; every booking for a room queues behind the one in front. Needs a guard row per room. |
| Optimistic version checking | Yes: 1 confirmed; Maya's `UPDATE ... WHERE version = 0` matched 0 rows, she rolled back, re-read version 1 and refused. | Nobody waited for a lock; the loser did its work twice (Maya: 2 passes, Omar: 1). Every write path must remember to check the version, and the retry needs a limit. |
| Exclusion constraint | Yes: the same two-instance race gave Maya 201 R101 and Omar 409 Unavailable, 1 confirmed; a hand-written overlapping INSERT in psql failed with 23P01. | One table only; the violation (SQLSTATE 23P01) must be mapped to 409; a GiST index on every write; and the clean-up before it switched on: the migration had to cancel 1 row (R102 of an old double booking) because a constraint cannot be added while rows break it. |

Where must a rule live if several processes have to obey it? In the one thing they all share and every writer must pass through: the database.

## What I kept

The exclusion constraint, with the pre-check left in front of it. The pre-check answers the ordinary case with a readable 409; the constraint makes the rule true for every code path, every instance and even a psql session (ADR-003).
