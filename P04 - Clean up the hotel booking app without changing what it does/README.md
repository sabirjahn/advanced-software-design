# P04 · Clean up the hotel booking app without changing what it does (my work)

Folder: `hotel-booking/` is the finished P04 project (P03 code refactored with SOLID).

| Checklist item | Where | Status |
|---|---|---|
| Tests: 8 pass (6 from Step 2 + R6 + SMS) | hotel-booking/test_booking_service.py | ✓ `python -m unittest`: Ran 8, OK |
| BookingService's constructor takes the storage promise and the notification promise; classes in separate modules | hotel_booking/booking.py, domain.py, stores.py, notifications.py | ✓ |
| Demo and race: the same nine lines as P03; the race still double-books | main.py | ✓ checked on 2026-12-12 |
| docs/requirements.md: R6 added | docs/requirements.md | ✓ |
| docs/design-notes.md: P04 sections Refactoring, What our code breaks, Proof | docs/design-notes.md | ✓ |
| diagrams.drawio · Classes - after: 2 interfaces, 5 classes, 2 "uses" arrows, 4 "implements" lines | docs/diagrams.drawio | ✓ |

SOLID in this code: D - BookingService depends on the ReservationStore and NotificationSender protocols, main.py (composition root) picks the real classes; O - SmsNotificationSender was added without editing BookingService; S - one job per module.

Run: `cd hotel-booking` then `python -m unittest -v`, `python main.py`, `python main.py --race`.
