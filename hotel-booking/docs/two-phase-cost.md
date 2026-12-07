# What two-phase commit costs

Measured with the Step 4 tool (`HOTEL_DB_PORT=15432 python tools/commit_cost.py`): the same job - one
row in each database - 200 times each way, after 20 to warm up, both databases in Docker Desktop on
one Windows laptop.

| Run | One after the other (median) | Two-phase commit (median) | Two-phase adds |
|-----|------------------------------|---------------------------|----------------|
| 1   | 27.7 ms                      | 64.2 ms                   | 36.5 ms        |
| 2   | 28.0 ms                      | 64.6 ms                   | 36.6 ms        |
| 3   | 27.5 ms                      | 63.8 ms                   | 36.3 ms        |

The 95th percentiles were 30.2-31.5 ms one after the other and 69.3-70.0 ms with two-phase commit.

Why about two and a third times: one after the other writes to disk twice (two commits). Two-phase
commit writes five times - two PREPAREs, the decision row, two COMMIT PREPAREDs - and each waits for
its own disk. It also sends nine statements instead of six. On this laptop every statement crosses
Docker Desktop's port forwarding - the six statements of one after the other took 27.7 ms, about
4.6 ms each - which is why both numbers are about five times the course laptop's (5.2 and 12.8 ms)
while the ratio is nearly the same (2.3 against 2.5).

What the number does not show: for the whole 64 ms the room and the guest's money are locked, not
for a moment at the end - and if the coordinator dies in between, for as long as nobody finishes the
promise (docs/two-databases.md). With the two databases in different cities, every one of those
writes would also wait for the network.
