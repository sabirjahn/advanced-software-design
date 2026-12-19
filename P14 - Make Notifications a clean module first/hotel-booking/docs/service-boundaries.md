# Service boundaries

Evidence from my own app (the P12c code, unchanged), run on 2026-12-12 on fresh databases. On this laptop db and replica are mapped to 15432 and 15433 (a native PostgreSQL owns 5432): `HOTEL_DB_PORT=15432 HOTEL_REPLICA_PORT=15433 python main.py`.

## What runs today

Maya booked R7 for 12-14 November: `201 Created {"id":"R101","status":"Confirmed","notificationFailed":false}` in 0.16 s. `docker compose ps` lists five services - broker, cache, db, payments, replica - and no container for any part of the app: the API, the saga, the relay and the email service are all inside one program.

The rows R101 left behind: reservations R101 Confirmed; saga_runs R101 done / Booked / c-R101 / 240.00; outbox 9001 BookingConfirmed sent = t; emails 9001 R101; card company charges c-R101 charge 240.00 and Maya's balance 260.00; broker stream notes holds note 9001 with the payload {room, checkIn, checkOut, guestEmail, reservationId}; the cache holds availability:version.

| Store | Runs where | Tables or keys | Written by |
|---|---|---|---|
| Hotel app | one process, port 5080 | nothing of its own | - |
| db: hotel database | Docker, port 5432 (15432 on this laptop) | reservations, saga_runs, idempotency_keys | the API and the saga |
| | | outbox | the saga writes the note; the relay marks it sent |
| | | emails | the email service |
| | | clashes | the API, when two edits of a special request clash |
| | | rooms | db/init.sql; the front desk sets in_service by hand |
| | | decisions | nobody any more: left from P12b's two-phase commit (0 rows), retired by ADR-008 |
| replica | Docker, port 5433 (15433 here) | a copy of db | PostgreSQL itself |
| payments: the card company | Docker, port 5434 | accounts, charges | the card company, when the saga asks |
| cache | Docker, port 6379 | copies of search answers, and availability:version that retires them | the API: answers on a miss, the version on every booking and cancel |
| broker | Docker, port 6380 | the stream notes | the relay |

Four parts of one program write to the hotel database: the API, the saga, the relay and the email service.

## One change, three ways

### Change 1: marketing rewrites the confirmation email (weekly)

| What happens | Monolith | Modular monolith (today) | Microservices |
|---|---|---|---|
| Which code changes | The email code, and anything else that touches it - nothing stops other code from calling it | Only the Notifications module; the checks prove nothing else uses its insides | Only the notification service |
| What is released | The whole app | The whole app | The notification service alone |
| What restarts | The API, the saga, the relay, the email loop | The same: they are one process | The notification service; bookings keep running |
| Who must agree on the day | Everybody | The booking team and marketing | Marketing alone |
| What a mistake can stop | Anything | Anything that brings the process down | Emails, which can wait (Step 4) |

### Change 2: the booking team changes the rule for overlapping stays (monthly)

| What happens | Monolith | Modular monolith (today) | Microservices |
|---|---|---|---|
| Which code changes | The overlap check, wherever it is called from - and the exclusion constraint in db/init.sql | Only the Reservations module (and the constraint in the hotel database) | Only the reservation service (and its database's constraint) |
| What is released | The whole app | The whole app | The reservation service |
| What restarts | The API, the saga, the relay, the email loop | The same: one process | The reservation service - which is the part that takes bookings, so bookings restart anyway |
| Who must agree on the day | Everybody | The booking team and marketing, though marketing changed nothing | The booking team alone |
| What a mistake can stop | Anything | Anything that brings the process down | Bookings - the very thing that changed |

Microservices help only the email change: it lives in a part that is not the booking, so releasing it alone spares the bookings. The overlap rule lives in the part that takes bookings, so in all three ways the bookings restart; splitting saves at most marketing's agreement.

## Who owns what

| Capability | Module | Owner | Data it owns | What it needs from others | How it gets it |
|---|---|---|---|---|---|
| Sell each room once | Rooms, Reservations | booking team | rooms, reservations, saga_runs, idempotency_keys, clashes | the deposit | a call to the card company |
| Take and refund deposits | Payments | booking team | none: the card company owns accounts and charges; saga_runs keeps the charge id | the guest's money | a call |
| Remember that an email is owed | the outbox and its relay | booking team | outbox | - | written in the booking's own transaction |
| Tell the guest | Notifications (the email service) | marketing team | emails | guest email, room, dates | an event: the note on the broker |

On the wrong side of the line: `emails` is the email service's table, kept in the booking team's database. The outbox stays with the booking even though its code sits in the Notifications module: it must commit with the reservation, or P12c's lost confirmation comes back. See the draw.io page "Service boundaries".

## What fails with what

- Broker stopped (an event): Nora's booking R102 (docs/requests/nora-r8.json: R8, 14-16 November) was answered 201 in 0.11 s. Note 9002 waited unsent in the outbox (sent = f), and within seconds of `docker compose start broker` it was sent and in emails. The email's failure stayed on its side of the line: the broker is not in the booking's failure domain.
- Card company stopped (a call): her second booking, R103 (docs/requests/nora-r7.json: R7, 14-16 November), was answered 503 DepositUnconfirmed after 6.09 s of trying, and was Cancelled at once; its run was left compensating with c-R103 and r-R103. After `docker compose start payments` and an app restart the app printed "Recovery: R103 was compensating, now compensated.", the card company holds c-R103 as a void of 0.00, and Nora's balance is 260.00 - only R102's deposit. Because the booking waits for it, the card company is in the booking's failure domain.
- Afterwards: `SELECT count(*) FROM outbox WHERE NOT sent` is 0, and saga_runs shows R101 and R102 done, R103 compensated.
