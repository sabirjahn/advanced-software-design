# ADR-006: reads that may be a moment old go to a replica

## Status
Accepted (P12)

## Context
The hotel app sends every read and every write to one PostgreSQL. Reads far outnumber writes:
every booking is preceded by searches, and every booking page is refreshed. A second PostgreSQL
that copies the first (a streaming replica, `replica` in docker-compose.yml) can take the reads -
but it copies a moment later, because the primary confirms a commit without waiting for it.

Measured on my laptop (docs/replica-lag.md), both servers in Docker on one machine: a single-row
insert reached the replica in about 6 ms (42 ms at worst in twenty tries); three bursts of 200 000
rows took 169, 240 and 656 ms. Straight after a burst `replay_lag` still showed an older figure;
`bytes_behind` showed the 8-15 MB still to apply. With the replica's replay paused, a guest who
booked and then opened her booking page was told it does not exist (404 from the replica).

## Decision
Writes, and every read inside a write, go to the primary: the pre-check, the idempotency key and
the INSERT all run in the booking's transaction there, as in ADR-003 and ADR-005.

Reads that may be a moment old go to the replica:
  - GET /rooms/availability, on a cache miss (a hit is answered by Redis, as since ADR-002)
  - GET /reservations/{id}, the guest's booking page

Except for a guest who has just written. A booking (201) or a cancel (204) sets the cookie
`hotel-wrote-at` with the time of the write; for 5 seconds after it
(HOTEL_READ_YOUR_WRITES_SECONDS), that client's reads go to the primary. 5 s is about seven times
the worst burst I measured (656 ms) and over a hundred times the worst single booking (42 ms).

If the replica is stopped, restarting or refusing connections, the read is asked again on the
primary. Opening a connection to the replica gives up after 2 s per address (`connect_timeout`),
so a stopped replica costs a read at most about 4 s, not psycopg's default 130 s. Every read that
reached a database answers with `Hotel-Read-From: primary` or `replica`.

The primary does not wait for the replica before it confirms a booking (asynchronous replication).

## Consequences
The replica takes every read except those of guests who wrote in the last five seconds. A guest
always sees her own booking and her own cancel on the device she made them from.

Someone else may see the hotel up to the replica's lag behind: Omar, asking for R109 while the
replica was paused, got 404 while Maya, with her cookie, got 200 from the primary.

A search that misses the cache straight after a booking can read the replica before it has the
booking and put that answer in the cache, where it stays for the cache's 30 seconds. The guest who
acts on it is refused with 409 by the primary's exclusion constraint, so the room is never sold
twice - she is told late. That cached answer reaches the guest who booked too: her search with the
cookie still asks Redis first. Her booking page is never cached, so it is always right.

The promise belongs to the device. Maya on her laptop has no cookie and reads the replica like
anybody else.

Five seconds is a guess about the future: a replica that falls further behind than that (a long
burst, a replica restarting and catching up) breaks the promise again.

A stopped replica makes reads slower, not wrong: each read that cannot connect waits up to about
4 s before the primary answers it. A replica that takes the connection and then never answers -
frozen, or behind a network that drops packets silently - is not detected at all: reads sent to it
wait, and in Python, where a waiting read holds one of the threads the bookings also need, that can
stall the bookings too. Limiting that wait is a query timeout (L06.1); P12 does not add one.

If the primary is lost, bookings the replica had not received yet are lost with it: the guest was
told they were made. A replica for reads does not protect bookings.

## Rejected
Every read on the primary: always correct, and the replica does nothing.

Waiting for the replica before confirming (`synchronous_commit = remote_apply`): no read is ever
stale, but every booking waits for a second machine, and while the replica is down no booking is
confirmed at all. In Step 5 Ali's booking waited in `SyncRep` with no answer; curl gave up after
10 s, and when the replica came back the booking was saved (R113) without Ali ever being told.

Remembering the guest's last write position (the LSN) and using the replica only once it has
replayed that far: precise, and no window to guess. It needs a query to the replica on every read
and the position carried in the cookie; worth it when five seconds is too long or too short to be
safe.
