# ADR-007: a booking and its deposit commit together, with two-phase commit

## Status

Superseded by ADR-008.

## Context

From P12b a booking takes a deposit of 120 EUR a night from the guest's account. The accounts are in a
second PostgreSQL - the payments database - which commits on its own. Committing the two one after the
other leaves a moment in which half the job is done: in Step 2 the hotel database committed booking
R901, the app died before the payments COMMIT, and the payments database rolled the deposit back. R901
was Confirmed, nobody had paid for it, Omar still had 500.00, and nothing anywhere recorded that the
two belonged together (docs/two-databases.md).

## Decision

- The app is the coordinator. A booking that took a deposit is committed with two-phase commit, in
  this order:
  1. the deposit and the booking, each in the request's own transaction in its database;
  2. phase one: `PREPARE TRANSACTION 'booking-R<n>'` on the hotel database, then `'payment-R<n>'` on
     payments;
  3. the decision - `commit` - written to the decisions table in the hotel database, in its own
     transaction on the coordinator's own connection, before anybody is told;
  4. phase two: `COMMIT PREPARED` on the hotel database, then on payments, on the coordinator's own
     connections.
- A no from either side - a declined deposit, a database that does not answer, a PREPARE that fails -
  means abort: the decision `abort` is written, everything that was asked is rolled back, nothing is
  booked, and the guest gets 402 (DepositDeclined) or 503 (NotBooked).
- Once the decision is written, nothing is undone. A COMMIT PREPARED that fails is finished later -
  never rolled back - and the guest is still told 201. If the decision itself cannot be written, both
  stay prepared, the request answers 500, and a person finishes them.
- A request that took no deposit (a cancel, a retry answered from its Idempotency-Key) commits on the
  hotel database alone.
- `max_prepared_transactions` is 10 on the hotel database, its replica and the payments database. The
  replica needs at least as many as the hotel database, or it stops replaying.
- The deposit is not given back when a guest cancels.

## Consequences

- No booking without its payment and no payment without its booking, through a crash: in Step 5 the
  app died between the phases and R118 was still finished whole, on both databases.
- Every booking writes to disk five times instead of two: 36.5 ms more at the median on this laptop -
  64.2 ms against 27.7 ms, 2.3 times as long (docs/two-phase-cost.md) - and a network round trip more
  per write if the databases were apart.
- The locks are held for the whole exchange: while a booking is prepared, nobody can book that room
  for those nights and nobody can spend that guest's money.
- If the app dies between the phases, those rows stay locked - with no error and no timeout - until
  somebody finishes them from the decisions table. In Step 5 Omar's booking for a night of R118 hung,
  blocked by `{0}` (a promise, not a process), with six locks on the hotel database and four on
  payments that no session held, until the decisions table was read ("R118 commit") and
  `COMMIT PREPARED` was run on both; then he got 409. There is no automatic recovery: somebody has to watch `pg_prepared_xacts` on both
  databases and finish every promise the way the decisions table says - commit if it says commit,
  roll back if it says abort or has no row.
- The confirmation email is queued before the commit, so a booking aborted at its last step can still
  have sent one. P12c's outbox fixes that.
- It works only because both databases are ours. A card company's system does not speak
  `PREPARE TRANSACTION`; for that, the answer is a saga (L06.4, P12c).

## Rejected

- One after the other: the half-finished booking of Step 2 - R901 booked, nobody paid.
- One database for both: the cheapest correct answer, and the right one if the hotel could keep the
  money in its own database. Here the payments database stands for a separate system.
- A saga - commit each step, and undo by compensation when a later one fails: no locks held across two
  systems, but the half-finished states are visible to others, and an undo can itself fail. L06.4.
