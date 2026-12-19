# ADR-004: Send confirmation emails from a bounded queue

- Status: accepted
- Date: 2026-11-28
- Supersedes: nothing. Extends ADR-003 (the booking rule in the database).

## Context

Sending the confirmation email inside the booking request made a booking of a few milliseconds
take over a second (`docs/queue-trace.md`). The guest waits for a mail server for no reason: the
room is already theirs the moment the reservation is committed, and the email tells them something
the 201 response has already told them.

Taking it out of the request needs somewhere to put it, and the obvious first answer - an
unbounded queue - trades a slow request for an unbounded memory leak. A burst of 30 bookings left
29 jobs in memory; a burst of 30,000 would leave 30,000, and the process would die taking the
bookings with it.

## Decision

Send confirmations from a **bounded in-memory queue** drained by a background worker.

- The queue holds 10 jobs (`HOTEL_QUEUE_CAPACITY`) and there is 1 worker (`HOTEL_WORKERS`).
- When the queue is full a job is **refused and counted**, not waited for. The booking still
  succeeds: a confirmation is not a booking.
- Four counters are published on `GET /stats`: accepted, rejected, completed and queued, with the
  invariant `accepted = completed + queued` once nothing is in flight.
- Stopping the app drains the queue before the worker stops.

The concurrency model is **one bounded queue with a worker** - the simplest thing that has a
limit. The alternatives below are all reasonable and all bigger.

## Alternatives considered

**No queue: keep sending inside the request.** Simplest, and already rejected by the measurement:
every guest waits a second for a mail server, and a mail server outage becomes a booking outage.

**An unbounded queue.** One line shorter than a bounded one, and it has no answer to "what happens
when the consumer is slower than the producer for long enough". Memory grows until the process
dies. Rejected: with no limit the limit is the machine, chosen by accident.

**An actor per room.** One mailbox per room, messages handled one at a time. It would also
serialise a room's bookings. Rejected: that moves the booking rule out of the database, which
ADR-003 decided against, and it is a much larger change than sending an email needs.

**A reactive pipeline.** Backpressure is built into the protocol, and it composes well when there
are many stages. Rejected for now: there is one stage, and the library and operators are a lot to
take on for one email.

**Fork-join.** Wrong shape. It splits one piece of work into parts and waits for all of them; the
email is not part of the booking and nobody waits for it.

**Structured concurrency.** The right default for work a request owns, because the task cannot
outlive its scope. That is exactly why it does not fit: the email must outlive the request.

**Software transactional memory.** Solves a different problem - composing shared in-memory state
without locks. There is no shared state to compose; the queue is the only shared thing and it is
already thread-safe.

## Consequences

- A booking answers in milliseconds and no longer depends on the mail server being up.
- Under a burst, some guests get a room and no email. That is now a counted, visible number
  (`notificationsRejected`) rather than a silent delay.
- The counters are the monitoring. A `rejected` count that is not zero in normal running means the
  bound or the worker count is wrong.
- The queue is in memory. A clean shutdown drains it; `kill -9` loses it, and nothing records what
  was lost.
- The booking and the confirmation now succeed and fail independently, which is what makes the
  first consequence possible and the fourth one tolerable.

## When to revisit

- When a lost confirmation stops being acceptable. That is the transactional outbox (P17).
- When `notificationsRejected` is regularly above zero: the bound, the worker count or the sender
  is wrong, and the counter says which.
- When a second kind of background job appears. Two queues with hand-rolled workers is the point
  where a real job runner starts being cheaper than maintaining your own.
