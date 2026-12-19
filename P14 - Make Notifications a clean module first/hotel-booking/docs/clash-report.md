# A clash, reported

On fresh databases, after Maya booked docs/requests/maya-r7.json (R101):

| Edit | Based on | Stored then | Answer |
|---|---|---|---|
| Maya's phone: late checkout | {} | {} | 200, version {"A":1} |
| Maya's phone: early check-in | {} | {"A":1} | 409 VersionStale: older |
| The tablet: extra bed | {"B":1} | {"A":1} | 409 EditClash: kept both |

R101 still says "late checkout", version {"A":1}; the clashes table holds both requests for the front desk:
R101, kept "late checkout" {"A": 1}, other "extra bed" {"B": 1}. The tablet sending the same edit again got
409 EditClash once more, and the table still holds one row.

The first live run found a bug the tests could not: the clashes table stayed empty. The unit of work
commits only a 2xx answer, so the 409 rolled back the row it had just written - and "both are kept"
was not true. In memory there is no rollback, so the API test passed. Now an EditClash answer is marked
as one whose writes are kept (`keeps_writes` in hotel_booking/api.py), and the unit of work commits it.

With a timestamp instead, the tablet's clock - 200 ms fast - would have won, and the late checkout would
have disappeared without an error or a log line:

| Edit | Stamped | Kept |
|---|---|---|
| Maya's late checkout, machine A | 10:00:00.04 (A's clock is right) | late checkout |
| The tablet's extra bed, machine B | 10:00:00.20 (B's clock runs 200 ms fast) | extra bed |
| Last write wins keeps | the larger stamp: .20 | "extra bed" - and "late checkout" is gone, with no error and no log line |

The timestamp table is worked out, not observed.
