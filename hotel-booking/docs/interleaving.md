# The interleaving that double-books R7

(Draft skeleton: replace the output and the table with YOUR own run, and fill every ___.)

## What I ran

`tools/race_http.py` sends two `POST /reservations` for room R7, 2026-11-12 to
2026-11-14, at the same moment: one for Maya, one for Omar.

```
(paste the output of your own race tool here)
```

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
| In-process lock | One instance: yes. Two instances: ___ | ___ |
| `SELECT ... FOR UPDATE` on a guard row | ___ | Omar waited ___ seconds |
| Optimistic version checking | ___ | ___ |
| Exclusion constraint | ___ | one table only; the violation must be mapped to 409; ___ (clean-up before it switched on) |

Where must a rule live if several processes have to obey it? ___

## What I kept

The exclusion constraint, with the pre-check left in front of it. ___
