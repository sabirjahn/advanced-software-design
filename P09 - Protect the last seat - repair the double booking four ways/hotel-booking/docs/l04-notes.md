# L04 notes

1. Peak: 3.33 searches per second (200 a minute): 1,440 visitors a day × 20 searches = 28,800 a day ÷ 86,400 s = 0.33 a second, × a peak factor of 10.
2. Two instances need one shared store: with the reservations in each instance's own list, both instances could accept R7 for 12–14 November (even both as R101); with one PostgreSQL database every instance sees every booking.
3. Caching the free-room search risks a stale result: after Maya books R7, a cached search can still show R7 as free for up to 30 seconds. The rule that keeps bookings correct: booking never reads the cache, it always checks PostgreSQL (and every booking or cancel raises the cache version).
