# P08 · Cache the free-room search, measure it, find the stale-cache risk (my work)

Folder: `hotel-booking/` is the project at the end of P08 (commit 83c51ee), with docs completed against the checklist.

| Checklist item | Where | Status |
|---|---|---|
| docs/openapi.yaml: version 1.1.0 with GET /stats and the Stats schema | docs/openapi.yaml | ✓ |
| docker-compose.yml: db and cache start; redis-cli ping answers PONG | docker-compose.yml | ✓ PONG on 2026-12-12 |
| Stats, the counting store, the cache file; search reads Redis first; POST and DELETE raise the version | hotel_booking/api.py, api_cache.py | ✓ |
| The measurement tool prints average, p95, total and the GET /stats difference | tools/measure.py | ✓ |
| Checks: 14 tests and 3 contracts | test_*.py | ✓ Ran 14, OK; 3 kept |
| docs/cache-experiment.md: two rows of measurements, the stale result, after invalidation, the hot key | docs/cache-experiment.md | ✓ measured 2026-12-12: no cache 14.2 ms / p95 20.4 ms; cache 7.8 ms / p95 10.2 ms |
| docs/adr-002-cache-availability.md | docs/ | ✓ |
| docs/design-notes.md: Cache rule, After | docs/design-notes.md | ✓ |
