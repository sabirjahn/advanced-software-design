# How far behind the replica runs

Measured on my laptop (Windows 11, Docker Desktop), PostgreSQL 18 in Docker, one replica on the
same machine. The burst inserts 200 000 rows in one statement; the queries are the ones from P12
Step 2, run in one psql session on the primary.

| Moment | replay_lag (burst 1 / 2 / 3) | bytes_behind (burst 1 / 2 / 3) |
| --- | --- | --- |
| Nothing happening | empty / 37 ms / 47 ms | 0 / 0 / 0 |
| Straight after inserting 200 000 rows | 292 ms / 347 ms / 246 ms (old) | 15 500 968 / 14 081 472 / 8 452 648 |
| One second later | 228 ms / 136 ms / 9 ms | 0 / 0 / 0 |

Empty replay_lag before the first burst: the replica had caught up and nothing had been written
for a while, so there was no recent change to time.

Timed until the replica had the last row (polling `pg_last_wal_replay_lsn()` on the replica
until it reached the primary's `pg_current_wal_lsn()` after the commit):

- three 200 000-row bursts took 656, 169 and 240 ms;
- a one-row insert, twenty times: 4.7 ms at best, 6.4 ms typically, 41.7 ms at worst.

Straight after the burst, replay_lag already showed a number, but it was the lag of the last
change the replica had confirmed, not of the 8-15 MB it still had to apply: it did not say "you
are 15 MB behind". bytes_behind did. **Right after a large write I trust bytes_behind**, because it
is a distance between two positions in the same log, measured now; replay_lag describes a change
that has already arrived.

So on this laptop a read sent to the replica within about half a second of a large write can miss
it, and a read within a few milliseconds of a single booking can too.

## When the replica stops (Step 5)

- **Experiment 1 - asynchronous, as built:** `docker compose stop replica`. Reads kept answering 200
  with `Hotel-Read-From: primary` and a booking still answered 201 in 0.06 s: bookings never need the
  replica. The first read after the stop fell back at once (0.02 s, its pooled connection was dead),
  but every later read first tried to open a new connection. Without a connect timeout that took
  **130 s** (psycopg's default) on this Windows laptop, because a refused connection to a stopped
  container is not reported at once; with `connect_timeout=2` in main.py it costs 2-4 s, once per
  address of localhost. So a stopped replica slows reads down until it is back; it does not stop them.
- **Experiment 2 - `synchronous_commit = remote_apply`:** with the replica running, a booking took
  0.06 s and a read with no cookie straight after it already came from the replica. With the replica
  stopped, Ali's booking got no answer at all: curl gave up after 10 s, the COMMIT waited in
  `pg_stat_activity` as `SyncRep`, and other sessions counted 0 Ali bookings. When the replica was
  started the count became 1 (R113) and the app logged 201 to a client that had stopped listening:
  a booking Ali was never told about. Put back to `async` afterwards.
