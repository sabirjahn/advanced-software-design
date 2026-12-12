# P12 · Read replica and read-your-writes (my work)

Folder: `hotel-booking/` is the project at the end of P12 (commit 2f1c978). The page text I copied from the site is `P12-page-text.txt`.

| Check | Where | Status |
|---|---|---|
| The replica streams (pg_stat_replication: streaming, async) | docker-compose.yml, db/ | see docs/replica-lag.md |
| With replay paused: a read with the booking's cookie answers 200 from the primary; without it 404 from the replica; the window ends after 5 s | hotel_booking/api.py | ✓ recorded in docs/design-notes.md "# P12 design notes" |
| A stopped replica does not stop the app | main.py (connect_timeout=2) | ✓ |
| docs/replica-lag.md and docs/adr-006-read-replica.md | docs/ | ✓ |
| Checks: 27 tests, 3 contracts | test_*.py | ✓ |
