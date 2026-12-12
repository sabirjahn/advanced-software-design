# P03 design notes

## Why design before code
Low-level design decides which classes the app has, what information each class keeps, which methods it has, and which class calls which. We decide this before writing code so that every rule, like "is the room free?", is written in one place only.

## Use cases
Two actors use the app: the Guest (website) and the Receptionist (phone and walk-in guests). Both can search free rooms, book a room, view a booking and cancel a booking: 2 actors, 4 goals, 8 lines. When Nora phones the hotel, the actor is the receptionist, because the receptionist is the one using the app. Checking dates and saving are steps inside "Book a room", not goals of their own.

## Where the methods live
- Cancel() lives in Reservation, because cancelling changes the reservation's own status.
- HasOverlap(room, stay) lives in ReservationStore, because only the store can see all the reservations.

## Sequence and activity diagrams
A booking has two decisions: are the dates valid, and does a Confirmed reservation share a night? Only if both pass do we create, save, send the email and answer Accepted. The check and the save are two separate steps, and another request can arrive between them.

## Activity traces
- Omar, R7, 13–15 November (Maya has 12–14): first diamond, is check-out after check-in? Yes. Second diamond, does a Confirmed booking share a night? Yes, the 13th. The request ends at "Unavailable · save nothing".
- Nora, R7, 14–16 November (Maya has 12–14): first diamond Yes. Second diamond No: Maya leaves on the 14th, so no night is shared. The request goes on: create R102, save it, send the confirmation, and ends at "Accepted R102".
- Omar, R8, 15–15 November: first diamond, is check-out after check-in? No (15 is not after 15). The request ends at "InvalidDates · save nothing"; the second diamond is never reached.

## Prediction
Nora books R7 14–16 Nov: Accepted R102. Maya's stay ends on the 14th and the check-out day does not count, so no night is shared; R101 is Maya's, so Nora gets the next id, R102.
Result after running: the program printed "Nora books R7 14-16 Nov: Accepted R102", as predicted.

## The race
Prediction: when Maya and Omar book R7 for 12–14 November at the same moment, R7 will have 2 Confirmed reservations.

Maya and Omar both booked R7 for 12–14 Nov at the same moment, and both were Accepted (R101 and R102), so 2 Confirmed reservations share the same nights and rule R3 is broken. The problem appears between store.has_overlap(...) (the check) and store.save(...) (the act) in Reserve: both requests checked before either one saved, so each acted on an answer that was already out of date. Version 1 does not fix it on purpose; P09 does.

# P04 design notes

## Refactoring
Refactoring changes how the code is organised, but not what it does.

Must stay the same:
- The tests from Step 2: all of them still pass after every move.
- The demo output: the same nine lines as in P03.
- The race demo: still "Double booking!" because refactoring does not fix bugs.

## What our code breaks
- BookingService asks for exactly ReservationStore (D: dependency inversion). In P07 we would have to edit BookingService just to use a database.
- BookingService asks for exactly EmailSender (D and O). Adding SMS meant changing BookingService instead of adding a new class, and there was no way to make the email fail in a test.
- S: all classes lived in one file, so every change touched the same file.

## Target design
BookingService depends only on two interfaces: ReservationStore and NotificationSender (Python protocols). InMemoryReservationStore, EmailNotificationSender, SmsNotificationSender and FakeNotificationSender implement them (see the draw.io page "Classes - after").

## Proof
- Tests: 6 passed after the refactoring (8 after Step 7: + R6 and SMS).
- Demo: the same nine lines as in P03.
- Race: still double-booked (Maya: Accepted R101, Omar: Accepted R102, 2 Confirmed).

# P06 design notes

## Before
- Tests: 8 passing.
- Demo: the nine lines from P03.
- Race: still double-books R7.

## Modules
| Module | Public contract (others may use) | Internal code (only the module, the wiring and the tests) |
|---|---|---|
| Rooms | Room, the room catalog promise | InMemoryRoomCatalog |
| Reservations | BookingService, BookingResult, Reservation, DateRange, Guest, ReservationStatus, the store promise | InMemoryReservationStore |
| Payments | PaymentStatus, the payment service promise | SimulatedPaymentService |
| Notifications | Confirmation, the notification sender promise | EmailNotificationSender, SmsNotificationSender |

## Architecture rules
1. Reservations uses only the public contracts of other modules: BookingService may use the Notifications contract, never the email sender.
2. Rooms does not depend on any other module.
3. Payments and Notifications do not depend on Reservations: the arrows point one way, so there is no dependency circle.

## Broken on purpose
Rule 1 ("Reservations uses only the public contracts of other modules") failed when booking.py imported EmailNotificationSender: lint-imports said "hotel_booking.reservations is not allowed to import hotel_booking.notifications.internal: hotel_booking.reservations.booking -> hotel_booking.notifications.internal (l.2)" and reported 2 kept, 1 broken. After removing the line: 3 kept, 0 broken.

## After
- Tests: 8 passing, plus 3 architecture contracts kept.
- Demo: the same nine lines as before.
- Race: still double-books R7.

# P07 design notes

## API decisions
- Free rooms come in text order of the room number (R10 before R7), and "after" for the next page compares text too, so every client knows what the next page means.
- Clients compare the error's title (Unavailable, InvalidDates, UnknownRoom, InvalidRequest, NotFound); detail is a sentence for people and may change.
- The room type is not a fixed list in the contract: it is catalog data from the rooms table, such as Standard or Deluxe.

## API tests
- GET /rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14 → 200 with R7 Standard and R8 Deluxe, next null.
- POST /reservations Maya R7 12–14 Nov → 201 {"id":"R101","status":"Confirmed","notificationFailed":false}; then Omar R7 13–15 Nov → 409 Unavailable.
- POST /reservations Omar R8 15–15 Nov → 400 application/problem+json, title InvalidDates, "checkOut must be after checkIn."
- DELETE /reservations/R101 → 204; the same DELETE again → 404 NotFound.

## After
- Checks: 15 green - 12 tests (8 behaviour + 4 API), then "Contracts: 3 kept, 0 broken".
- The seven answers of docs/api-check.md: all seven ✓ against PostgreSQL in Docker (run on 2026-12-12).
- Restart check: Maya's R102 was still booked after the app was stopped and started again; the reservations table holds R101 Cancelled and R102 Confirmed.

# P08 design notes

## Cache rule
Booking never reads the cache: POST /reservations always checks PostgreSQL, and every successful booking or cancel raises availability:version so the next search builds a new key.

## After
- Checks: 17 green - 14 tests (8 behaviour + 6 API), then "Contracts: 3 kept, 0 broken".
- Measurements (1,000 searches for 12–14 Nov): no cache 14.2 ms average, p95 20.4 ms, 2,000 database queries; cache-aside 7.8 ms average, p95 10.2 ms, 2 database queries and 999 hits.
- Stale result: with invalidation switched off, the search right after Maya's booking still showed R7 free; with every booking and cancel raising availability:version it showed R8 only, and Omar got 409 both times, because booking never reads the cache.

# P09 design notes

The interleaving, the four repairs and their costs are in docs/interleaving.md; the decision is ADR-003 (docs/adr-003-booking-concurrency.md).

# P10 design notes

Rejected shapes (each reason is a property of the work, not of a library):
- Actor: it would serialise bookings per room and move the booking rule out of the database, which ADR-003 decided against.
- Reactive pipeline: there is only one stage, so built-in backpressure across stages buys nothing.
- Fork-join: the email is not part of the booking and nobody waits for it, so there is nothing to join.
- Structured concurrency: it stops work outliving its scope, and this work must outlive the request.
- Software transactional memory: there is no shared mutable state to compose; the queue is the only shared thing.

Kept: a bounded queue with one worker - one stage, nobody waiting, and a limit is required.

It still cannot survive the process dying. The queue is in memory, so kill -9 loses what is queued and nothing records it; the transactional outbox (P17) fixes that.

# P11 design notes

- Step 1: the test sends Maya's booking twice with `Idempotency-Key: k-7f3a` and expects the same 201 R101 both times and one reservation; on the P10 app the retry gets 409 Unavailable - for Maya's own room.
- Step 4: a 23505 duplicate key on `idempotency_keys` now means "this request was seen before": roll back to the savepoint, read the stored row and answer with its reservation instead of booking again.
- Step 5: the same key with a different hash is a client bug, answered 422 IdempotencyKeyReused - never guessed at.
- Checked on PostgreSQL with HOTEL_SLOW_STEP=1: two requests with the same key 0.3 s apart. The retry waited on the primary key until the first transaction committed (answered at 1.25 s, the first at 1.24 s); both got 201 R107 and there is one row.
- A refused booking (409) leaves no key behind: the unit of work rolls back, so the same key may try again.

# P12 design notes

- Step 3: the refresh said 404 because the booking was committed on the primary but the read went to the replica, whose replay was paused: it had received R108 (bytes_behind 1680) but not applied it, so it truthfully had no such row. Nothing was broken - the replica was behind. After `pg_wal_replay_resume()` the same read answered 200 from the replica.
- Step 4: with replay paused, Maya's refresh with the hotel-wrote-at cookie answered 200 from the primary (R109); the same read with no cookie answered 404 from the replica, and so did hers six seconds later, when the cookie had expired.
- Step 5: the Python sample's replica engine had no connect timeout. On this Windows laptop a refused connection is not reported at once, so the second read after `docker compose stop replica` waited psycopg's default 130 s before falling back. `connect_timeout=2` bounds it at about 4 s (2 s for each of ::1 and 127.0.0.1).

# P12b design notes

- Step 1: this laptop's hotel database kept its P11/P12 volume (`docker compose down -v` was not run), so init.sql did not run again: the decisions table was created by hand from the end of db/init.sql. The payments database was new, so db/payments.sql ran on its first start. All three servers answer `max_prepared_transactions` = 10.
- Step 2: R901 one after the other ended booked and unpaid (Omar still 500.00); R902 with promises first survived both psql sessions ending and was finished from its decision: Omar 380.00. See docs/two-databases.md.
- Step 3: with the old bookings still in the hotel database the course's request files clash with them, so the live checks used other dates: Nora R8 20-22 Nov 201 R114; Ali R8 25-27 Nov 402 DepositDeclined; Maya R8 28-30 Nov 503 NotBooked in 2.08 s with payments stopped, then 201 R117 after `docker compose start payments`. Three decisions, three payments, nothing prepared on either database; balances Maya 260, Nora 260, Omar 380, Ali 100 - the course's numbers.
- The deposit goes through the Payments contract (`take_deposit(reservation_id, guest_email, amount)`), so Reservations still depends only on public contracts. The coordinator (hotel_booking/api_commit.py) sits beside the unit of work and knows nothing about bookings or money.
- A read never takes a deposit: main.py gives the read path an empty in-memory payment service, so a read never opens the payments database. A cancel opens no payments transaction either - the payments session connects only when a deposit is taken.
- Step 4: two-phase commit took 64 ms against 28 ms at the median, 2.3 times as long (docs/two-phase-cost.md).
- Step 5: killed between the phases, the app left booking-R118 and payment-R118 prepared; Omar's overlapping booking waited on `{0}` until both were finished by hand from "R118 commit", then got 409.

# P12c design notes

- If the hotel could keep its own money, I would move "a booking and its deposit" back inside one database: the deposit becomes a row next to the reservation, one transaction books and charges, and Pending, saga_runs, the refunds and the in-tray all go away.
- Step 1 ran on P12b's app before any P12c code; Steps 2 to 5 ran on the finished P12c app, each on fresh databases (`docker compose down -v`, then `up -d --wait`), with the local override that moves db and replica to 15432 and 15433.
- Step 4: our docs/requests/nora-r8.json is R8 14-16 November (the course's is 20-22), so the overlapping INSERT used 15-17 November. It was refused by reservations_no_overlap all the same.
- Step 5: the first live run left the clashes table empty - the unit of work rolled back the 409 together with the row it had written. `keeps_writes` in hotel_booking/api.py now marks an EditClash as an answer whose writes are committed; the in-memory API test could not see this, because a list has no rollback.

# P13 design notes

- Before the notification service can be released alone, both teams must first agree the note's contract: its fields (reservation id, guest email, room, check-in, check-out), their names and types, and that the booking team may not rename or remove one without asking - checked by a contract test on every release.
