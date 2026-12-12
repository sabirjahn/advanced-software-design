# Cache experiment: the free-room search

PostgreSQL is the source of truth. Redis keeps copies of search answers for 30 seconds.

## Measurements

1,000 searches for 12–14 Nov, one after another, with the measurement tool.
Times from my laptop (Windows 11, app and Docker on the same machine, 2026-12-12). The no-cache row used the same app with a cache that never hits, so every search went to PostgreSQL.

| Run | Searches | Database queries | Cache hits | Average | p95 |
|---|---|---|---|---|---|
| No cache | 1,000 | 2,000 | 0 | 14.2 ms | 20.4 ms |
| Cache-aside, TTL 30 s | 1,000 | 2 | 999 | 7.8 ms | 10.2 ms |

Totals: 14.2 s without the cache, 7.8 s with it. GET /stats difference with the cache: searches 1000, databaseQueries 2, cacheHits 999, cacheMisses 1.

S1 asks for p95 ≤ 1 second: both runs meet it (20.4 ms and 10.2 ms). The cache halves the time, but its real gain is the 1,998 database queries it removes.
The cache removes 1,998 of 2,000 database queries. With 40 rooms it would remove
39,960 of 40,000.

## Stale result (Step 5, before invalidation)

1. Empty cache. Search 12–14 Nov: R7 and R8 (a miss: the answer is cached for 30 s).
2. Maya books R7 for 12–14 Nov: 201 R101.
3. Search again within 30 s: R7 and R8. STALE: R7 is booked. (Seen on my app with invalidation switched off: stats showed 1 cache hit, 1 miss.)
4. Omar asks for R7 for 13–15 Nov: 409 Unavailable. Booking reads PostgreSQL,
   not the cache, so the booking rule still holds.

## After invalidation (Step 6)

Same four requests, but a successful booking raises availability:version.
The third answer is now R8 only: the search builds a new key, misses, and asks PostgreSQL.
Omar still gets 409. (My run: Maya's booking was R102, because R101 from the stale run was cancelled first; stats showed 0 hits, 2 misses.)

## Hot key and the next bottleneck (Step 7)

- New Year: everyone searches 31 Dec–2 Jan, so one key answers almost every search:
  availability:v{version}:2026-12-31:2027-01-02.
- Every booking raises the version, so in a busy sale each booking throws that copy
  away and the next search asks PostgreSQL again.
- Searches now cost Redis, not PostgreSQL. What is left for PostgreSQL is
  POST /reservations: 3 questions per booking, and they must be exact.
  That is the next bottleneck: P09.
