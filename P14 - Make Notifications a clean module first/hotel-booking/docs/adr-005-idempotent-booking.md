# ADR-005: A booking can be retried safely

- Status: accepted
- Date: 2026-12-05
- Supersedes: nothing. Builds on ADR-003 (the booking rule in the database) and does not replace it.

## Context

A client that gets no reply cannot tell whether its booking was made. L06 named the three cases
it cannot tell apart: the request was lost on the way, the server crashed before COMMIT, or the
booking committed and the reply was lost on the way back. Only the third leaves a reservation,
and nothing the client can see says which one happened.

Retrying blindly is right twice and wrong once. In the third case the retry is a second booking
of the same room for the same nights, so ADR-003's exclusion constraint refuses it with
409 Unavailable - the room is taken, by the guest who is asking. Maya's phone says she has no
room while the hotel holds one in her name. The only honest advice to a P10 client was "do not
retry", which means a lost reply loses the booking.

A retry is also a load problem. Clients that fail together because of an overload and retry at
once come back together and re-create the overload (a retry storm).

## Decision

1. A client may send an `Idempotency-Key` header with `POST /reservations`. The key names the
   guest's intention to book: the client makes it once, when the guest taps Book, and sends it
   unchanged on every attempt at that booking. Without the header the endpoint behaves exactly
   as in P10.
2. The server claims the key and makes the booking in ONE transaction: insert the key with a
   hash of the request, book exactly as before, write the reservation id next to the key,
   commit. The key is the primary key of `idempotency_keys`, so a repeat collides there.
   The unit of work commits only a 2xx answer, so a refused booking leaves no key behind.
3. A collision (SQLSTATE 23505, caught by name inside a savepoint) is the signal that the request
   was seen before. The server compares the stored hash - md5 of
   guestName|guestEmail|room|checkIn|checkOut:
   - the hash matches -> answer 201 with the reservation it already made, and book nothing;
   - the hash differs -> answer 422 `IdempotencyKeyReused`; the client reused a key for a
     different request, and the server says so rather than guessing.
4. Two requests with the same key at the same moment cannot both book: the second INSERT of the
   key waits for the first transaction, then finds the key taken and answers like any retry.
5. The repeat is answered from the reservation id stored under the key, with the status of a
   successful booking. It is not a byte-for-byte replay from storage: if the reservation was
   cancelled in between, the repeat still says Confirmed, and GET or DELETE is how a client
   learns the current state.
6. Clients retry with `with_backoff` (`hotel_booking/api_retry.py`): a ceiling from 100 ms
   doubling to 3200 ms, a full-jitter wait anywhere between 0 and the ceiling, and a stop at the
   caller's deadline measured on a clock that counts the attempts as well as the waits. Only
   what might succeed next time is retried (a timeout, a lost connection, a 503), never a 400 or
   a 422.

## Consequences

- A retry after a lost reply gets the booking the first attempt made, so the guest is never told
  her own room is taken, and the client never has to work out what happened to the first try.
- It costs a table, a row per booking attempt, and a cleanup job: keys are deleted after
  24 hours, chosen to comfortably exceed how long any client keeps retrying. **A key deleted too
  early turns a retry back into a new booking** - the retry then gets 409 for its own room again,
  which is the bug this ADR exists to fix. Do not shorten the lifetime casually.
- The unit of work is now an explicit transaction that commits or rolls back from the answer, so
  every handler (search and cancel too) hands its answer back to it. The reservation store no
  longer commits on its own.
- Inside one transaction a refused INSERT must not poison the rest, so both stores INSERT inside
  a savepoint; a deadlock between two conflicting INSERTs (40P01) is retried once.
- The guarantee covers only what happens inside one database. If a future step calls a payment
  provider, no transaction spans both, and the attempt will have to be recorded before the call
  and marked complete after it.
- It does not replace ADR-003's exclusion constraint. That stops two bookings of one room for the
  same nights; this makes a repeated request get the answer the first one got. Both are needed,
  and neither does the other's job.
- Backoff and jitter spread retries out but do not stop a client from retrying a request that
  will never succeed; that is the deadline's job, and the client's choice of what to retry.

## Rejected

- **Check whether a matching booking already exists before booking again.** The check travels
  over the same network that just failed, it races with the first attempt if that one is still
  running, and "a booking like this" is not well defined when a guest may genuinely want two
  rooms for the same nights.
- **Write the key first, commit it, then book.** A crash between the two leaves a key that points
  at a booking that was never made, and every retry is then told about a reservation that does
  not exist.
- **Make the client ask before retrying.** It has nobody to ask: no answer is exactly the
  situation that started this.
- **Retry after a fixed number of tries, without jitter.** Backoff alone keeps clients in step at
  every doubling, and a fixed count ignores how long the caller is willing to wait.
