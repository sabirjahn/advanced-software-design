# P11 · Request failure and safe retry (my work)

Folder: `hotel-booking/` is the project at the end of P11 (commit 2dcac7e).

| Check | Where | Status |
|---|---|---|
| Two identical requests with the same Idempotency-Key get the same 201, one booking | test_api.py, hotel_booking/reservations/idempotency.py | ✓ (23 tests, 3 contracts) |
| The same key with a different room answers 422 | test_api.py | ✓ |
| Two different keys make two bookings; no key still works | test_api.py | ✓ |
| --demo and --race behave as before | main.py | ✓ |
| docs/adr-005-idempotent-booking.md with Context, Decision, Consequences, Rejected | docs/ | ✓ |
| design-notes: the Step 1 line and the duplicate-key line | docs/design-notes.md "# P11 design notes" | ✓ |
