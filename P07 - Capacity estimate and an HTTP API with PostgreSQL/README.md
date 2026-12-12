# P07 · Capacity estimate and an HTTP API with PostgreSQL (my work)

Folder: `hotel-booking/` is the project at the end of P07 (commit 6daea79), with docs completed against the checklist.

| Checklist item | Where | Status |
|---|---|---|
| docs/capacity.md: five assumptions, five results, two things to measure in P08 | docs/capacity.md | ✓ |
| docker-compose.yml, db/init.sql: PostgreSQL starts with R7 and R8 | docker-compose.yml, db/init.sql | ✓ started on 2026-12-12 |
| docs/openapi.yaml: three operations, five error titles | docs/openapi.yaml | ✓ |
| The API file: three endpoints outside the four modules; GET /openapi.yaml serves the contract | hotel_booking/api.py | ✓ |
| Checks: 12 tests and 3 contracts | test_booking_service.py, test_api.py | ✓ Ran 12, OK; 3 kept |
| The PostgreSQL stores in Rooms' and Reservations' internal code; only the wiring names them | rooms/internal.py, reservations/internal.py, main.py | ✓ |
| docs/api-check.md: seven ✓ and the booking survived the restart | docs/api-check.md | ✓ run on 2026-12-12 |
| docs/design-notes.md: API decisions, API tests, After | docs/design-notes.md | ✓ |
| docs/l04-notes.md (the three L04 answers P07 starts from) | docs/l04-notes.md | ✓ |

Run: `docker compose up -d`, then `python main.py` (API on http://localhost:5080). On this laptop: db on 15432 and `HOTEL_DB_PORT=15432`.
