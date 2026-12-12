# P10 · Bounded async processing: take the email out of the request (my work)

Folder: `hotel-booking/` is the project at the end of P10 (commit 54d7bee). Earlier docs (P03–P09) were completed; the P10 docs are my own run.

| Check | Where | Status |
|---|---|---|
| 19 tests, then "Contracts: 3 kept, 0 broken" | test_*.py | ✓ |
| Booking with HOTEL_EMAIL_SECONDS=1 answers in milliseconds; burst of 30: accepted + rejected = 30, queued never above capacity, drains on Ctrl+C | hotel_booking/notifications/internal.py, tools/burst.py | see docs/queue-trace.md |
| GET /stats: four notification counters next to the four cache counters | hotel_booking/api.py | ✓ |
| docs/queue-trace.md: before, unbounded, bounded, shutdown, what it still loses | docs/queue-trace.md | ✓ |
| docs/adr-004-notification-concurrency.md: the model, five rejected, consequences, when to revisit | docs/ | ✓ |
| design-notes: five rejected shapes and the choice with its limit | docs/design-notes.md "# P10 design notes" | ✓ |
