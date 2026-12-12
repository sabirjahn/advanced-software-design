# P12b · Both or neither across two databases: two-phase commit (my work)

Folder: `hotel-booking/` is the project at the end of P12b (commit d5d7336). The page text I copied from the site is `P12b-page-text.txt`.

| Check | Where | Status |
|---|---|---|
| max_prepared_transactions = 10 on db, replica and payments | docker-compose.yml | ✓ (design-notes Step 1) |
| A booking takes its deposit on both databases; a decisions row says commit | hotel_booking/api_commit.py | ✓ |
| ali-r7.json answers 402 and Ali keeps 100.00; stopped payments answers 503 and nothing changes | docs/requests/ | ✓ (design-notes Step 3) |
| Nothing left prepared (pg_prepared_xacts = 0) | | ✓ |
| Checks: 31 tests, 3 contracts | test_*.py | ✓ |
| docs/two-databases.md, docs/two-phase-cost.md, docs/adr-007-two-phase-commit.md | docs/ | ✓ |
