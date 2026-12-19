# P14: Notifications is a clean module

Before Notifications can leave the program (ADR-009), nothing may reach into it, and it may reach into nothing.

## Every reach across the line (two editor searches, before the move)

1. Every table the SQL names (`FROM|JOIN|INTO|UPDATE|TABLE <name>`). In Notifications: `emails` (email_service.py) and `outbox` (outbox.py). `outbox` is the booking's table: it commits with the reservation.
2. Every use of `hotel_booking.notifications`. Outside the module: api.py (`NotificationCounts`), reservations/booking.py (`Confirmation`, `NotificationSender`) - both the public contract - main.py (the wiring: broker, email service, senders, outbox) and the tests.

So two things were on the wrong side: the outbox code (in Notifications, working on the booking's table) and `emails` (Notifications' table, in the schema everyone reads).

## What moved

| What | From | To |
|---|---|---|
| Outbox writer and relay | notifications/outbox.py | reservations/outbox.py |
| Broker client, `describe`, `reconnect_quietly` | notifications/broker.py and outbox.py | hotel_booking/broker.py (shared by both sides) |
| `Note` | notifications/outbox.py | notifications/__init__.py (public contract) |
| Table `emails` | public.emails | notifications.emails (db/move-emails.sql; db/init.sql for new databases) |

## The rules, and what checks them

- test_tables.py: only Notifications touches `notifications.emails`; Notifications touches only its own schema.
- lint-imports: the same 3 contracts, without the two modules that left Notifications.
- What they do not check: every part still logs in to PostgreSQL as `hotel`, so the database itself would let anyone read the table. The line is kept by the test, not by permissions.

## Evidence (my app, 2026-12-19, fresh databases)

| Step | Booking | Note in emails |
|---|---|---|
| Before the move | Maya R7, R101, 201 | 9001 in public.emails |
| Outbox moved | Nora R8, R102, 201 | 9002 |
| Schema moved | Nora R7, R103, 201 | 9003 in notifications.emails |

After the move, `SELECT * FROM emails` answers `relation "emails" does not exist`; notifications.emails has the three rows and its key `emails_pkey`.

A forbidden line naming `notifications.emails`, added to reservations/booking.py, failed the test with "Only Notifications may touch notifications.emails" and `hotel_booking/reservations/booking.py`; with the line removed it passed again.

Checks: 45 → 47 tests, plus 3 import contracts = 50.
