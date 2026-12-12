# P09 · Protect the last seat: repair the double booking four ways (my work)

Folder: `hotel-booking/` is the project at the end of P09 (commit 3bb2600), with docs completed from a live run on 2026-12-12.

| Check | Where | Status |
|---|---|---|
| 16 tests, then "Contracts: 3 kept, 0 broken" | test_*.py | ✓ |
| --race: "Only one guest has R7." | main.py --race | ✓ |
| Race tool, two instances: one 201 and one 409 | tools/race_http.py | ✓ with the constraint |
| psql: exactly one confirmed reservation for R7 | | ✓ |
| A direct INSERT in psql is refused by "reservations_no_overlap" | | ✓ 23P01 |
| docs/interleaving.md: my trace and all four repairs with what each cost | docs/interleaving.md | ✓ (FOR UPDATE: Omar waited 0.92 s; optimistic: loser did the work twice; clean-up cancelled 1 row) |
| docs/adr-003-booking-concurrency.md: decision, three rejected, consequences, when to revisit | docs/ | ✓ |
| db/init.sql: btree_gist, the named constraint, the id sequence | db/init.sql, db/p09-migration.sql | ✓ |
