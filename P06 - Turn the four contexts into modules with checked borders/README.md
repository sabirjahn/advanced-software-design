# P06 · Turn the four contexts into modules with checked borders (my work)

Folder: `hotel-booking/` is the project at the end of P06 (from commit 79636e4 "P06 done"; the later commit "P06 updated" already started P07, so its main.py is not used here). Docs were completed against the P03–P06 checklists.

| Checklist item | Where | Status |
|---|---|---|
| Every class lives in one of the four modules; main.py is the only app file that names internal code | hotel_booking/rooms, reservations, payments, notifications; main.py | ✓ |
| Checks: 8 tests and 3 import-linter contracts | test_booking_service.py, pyproject.toml | ✓ Ran 8 OK; "Contracts: 3 kept, 0 broken" |
| Demo and race: the same nine lines; the race still double-books | main.py | ✓ checked on 2026-12-12 |
| docs/design-notes.md: Before, Modules, Architecture rules, Broken on purpose, After | docs/design-notes.md | ✓ ("Broken on purpose" holds the real lint-imports message from a run on 2026-12-12) |
| docs/adr-001-modular-monolith.md | docs/ | ✓ |
| diagrams.drawio · Modules: 5 boxes (Reservations green, internal sender purple), 4 dashed arrows and the red forbidden one | docs/diagrams.drawio | ✓ |

Run: `cd hotel-booking` then `python -m unittest`, `lint-imports`, `python main.py`, `python main.py --race`.
