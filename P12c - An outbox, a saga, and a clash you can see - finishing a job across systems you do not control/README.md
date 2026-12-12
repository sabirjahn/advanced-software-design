# P12c · An outbox, a saga, and a clash you can see (my work)

Folder: `hotel-booking/` is the project at the end of P12c (commit 6b2af42). The page text I copied from the site is `P12c-page-text.txt`.

| Check | Where | Status |
|---|---|---|
| 45 tests and "Contracts: 3 kept" | test_*.py | ✓ |
| No email owed by nobody: outbox WHERE NOT sent = 0, every note in emails once | hotel_booking/notifications/outbox.py, email_service.py | ✓ (also re-checked in the P13 run, 2026-12-12) |
| No booking held by nobody: the in-tray lists only runs left stuck on purpose | hotel_booking/api_saga.py | ✓ |
| Money adds up: 500 (Ali 100) minus charges plus refunds | db/payments.sql | ✓ |
| docs/outbox-trace.md, docs/saga-trace.md, docs/clash-report.md, ADR-008 | docs/ | ✓ |
| design-notes: which job moves inside one database if the hotel kept its own money | docs/design-notes.md "# P12c design notes" | ✓ |
