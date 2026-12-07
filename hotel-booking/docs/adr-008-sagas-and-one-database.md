# ADR-008: which of the hotel's jobs are sagas, and which stay inside one database

## Status

Accepted - P12c. Supersedes ADR-007.

## Context

From P12c the deposit is taken by a card company: another company's system. It commits every charge and
refund at once, offers exactly two calls - charge and refund - and accepts a request id the hotel makes
with each, answering a request id it has seen from its own record. It will never hold a transaction open
for the hotel, so ADR-007's two-phase commit has nothing to prepare on its side.

Step 1 also showed a second hole that no transaction covered: P12b's app was killed after Maya's booking
committed, and her confirmation email was lost for good. The queue that owed it lived only in the app's
memory; afterwards no table, log or process knew an email was owed (docs/outbox-trace.md).

## Decision

| Job | Decided | How |
|---|---|---|
| A room is never sold twice | Inside one database | The exclusion constraint, which now counts Pending as well as Confirmed. |
| A booking and its deposit | A saga | Hold (Pending), charge `c-R<n>`, confirm; how far it got is in `saga_runs`. |
| The confirmation email | The outbox | A row in the confirm step's own transaction; the relay, the broker, the email service. |
| A cancel | Inside one database | One status change; the deposit is not given back (ADR-007's rule, kept). |
| The guest's special request | Version vectors | One counter per machine; a clash is kept for a person, never settled by a clock. |

- The saga is orchestrated by the app (hotel_booking/api_saga.py). Each step commits on its own system,
  and the step's new state is written to `saga_runs` in the same hotel transaction as the step's own
  change, with a compare-and-set on the old state as its first write - two drivers of one run cannot
  both move it.
- A request id is made once per step - `c-R<n>` for the charge, `r-R<n>` for the refund - and sent
  unchanged on every attempt, so a resumed charge is the same charge: in Step 4 c-R103 was asked twice and
  charged once.
- When a later step is refused, the one transaction that decides "not booked" also cancels the
  reservation and frees its Idempotency-Key: the room does not wait for the money. The refund follows; the
  run ends `compensated`, or `stuck` when the card company refuses the refund.
- A run nobody is driving is listed by one query, the in-tray, which a person reads every day:
  `SELECT * FROM saga_runs WHERE state NOT IN ('done', 'compensated')`.
- When the app starts, before it takes a request, it drives every unfinished run on from its state.
- The relay publishes a note before it marks it sent; the email service records each note id before it
  sends, and skips one it has recorded. A note can be delivered twice (Step 2: 9002 is in the stream
  twice) and is still emailed once - unless the service dies after sending and before its record commits.

## Consequences

- A booking is visibly half-made while its saga runs: Pending in the database, holding the room. Every
  query that asks "is this room free?" must count Pending - the database does not know what it means.
- A guest's statement can show a charge and its refund for a booking that was never confirmed (R104).
- A stuck run needs a person: Nora's 240 is owed and nothing automatic will pay it (R103).
- Recovery runs only when the app starts. A refund the card company could not be reached for waits until
  the next start, however long that is; a real orchestrator would also retry on a timer.
- The outbox and emails tables grow with every booking and nothing deletes from them. An emails row must
  outlive every repeat of its note: deleted too early, the duplicate emails come back.
- The broker is a second Redis written to disk on every note. A guest's email can wait for it; her
  booking does not (Step 2: 201 with the broker stopped).
- HOTEL_QUEUE_CAPACITY and HOTEL_WORKERS are no longer read; the four notification counters on GET /stats
  stay 0.
- An EditClash is a refusal whose write must be kept: the unit of work, which since P11 rolled back every
  non-2xx answer, now also commits that one (found in Step 5, when the clashes table stayed empty).
- Contract 1.6.0 changes what clients see: a repeat sent while its booking is still being made answers
  409 BookingInProgress with Retry-After 1, where P11 answered 201; 402, 409 RoomWithdrawn and 503 leave a
  Cancelled reservation, so Cancelled also means "never confirmed"; RoomWithdrawn and DepositUnconfirmed
  can leave a charge and its refund; notificationFailed is always false.

## Rejected

- Two-phase commit with the card company: it does not speak `PREPARE TRANSACTION`, and would not let the
  hotel hold its rows locked if it did.
- A choreographed saga, each module reacting to the last one's event: nobody would own the question "is
  this booking finished?", and the hotel's booking is a process with a name and an in-tray.
- Keeping the confirmation in a queue in memory: an email is owed only as long as the process lives.
- Last-write-wins on the special request: a clock 200 ms fast would keep the tablet's edit and drop Maya's
  without a word (docs/clash-report.md).
