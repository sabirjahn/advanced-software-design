# P14 · Make Notifications a clean module first (my work)

Folder: `hotel-booking/` is the P13 project after P14. Run live on 2026-12-19 on fresh databases.

| Check | Where | Status |
|---|---|---|
| Two searches: every reach across the line | docs/clean-module.md | ✓ |
| Outbox writer and relay in Reservations, broker client shared, Note public | hotel_booking/reservations/outbox.py, hotel_booking/broker.py | ✓ note 9002 sent |
| emails in the notifications schema | db/move-emails.sql, db/init.sql | ✓ note 9003 sent |
| Table-ownership test, two rules, failed once on a forbidden line | test_tables.py | ✓ |
| Page "Modules" redrawn | docs/diagrams.drawio | ✓ |
| 50 green | 47 tests + 3 contracts | ✓ |
