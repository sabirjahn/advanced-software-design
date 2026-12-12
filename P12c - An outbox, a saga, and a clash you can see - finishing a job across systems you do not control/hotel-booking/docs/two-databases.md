# Two databases, one booking

## One after the other (Step 2)

Omar books R8 for the night of 24 December: booking R901 and a deposit of 120 EUR.

| Moment | Hotel database | Payments database |
|--------|----------------|-------------------|
| Both pieces of work done | R901 written, not committed | 120 taken from Omar, payment written, not committed |
| The hotel database commits | R901 committed: everybody can see it | still not committed |
| The app dies before the second COMMIT | R901 Confirmed | the transaction is rolled back: no payment, Omar still has 500.00 |

A booking with no payment. Nothing anywhere records that the two belonged together, so nothing will
ever finish the second half. The only repair is by hand - `DELETE FROM reservations WHERE id = 'R901'` -
and only if somebody notices.

## Promises first (Step 2)

The same booking, R902, with `PREPARE TRANSACTION` instead of `COMMIT`.

| Moment | Hotel database | Payments database |
|--------|----------------|-------------------|
| Both prepared | booking-R902: nobody can see it | payment-R902: Omar still shows 500.00 |
| Both psql sessions closed | still prepared | still prepared |
| Decision written | decisions: R902 commit | - |
| COMMIT PREPARED on both | R902 Confirmed | 120.00 taken, Omar has 380.00 |

The promises outlived the sessions that made them. Whoever comes back - you, or a restarted
coordinator - can finish the job, because each side is still holding its half.

## The coordinator killed between the phases (Step 5)

On this laptop the hotel database still holds the bookings of P11 and P12 (`docker compose down -v`
was not run), so the ids and dates differ from the course: Maya booked R7 for 3-5 December and got
R118; Omar asked for R7 for 4-6 December, which shares the 4th.

**What was left.** The app was started with `HOTEL_CRASH_BETWEEN_PHASES=1`. Maya's booking ran phase
one and wrote its decision, and the app stopped before telling anybody. Her curl got
`Recv failure: Connection was reset` (exit 56), and the app's last line was:

```
HOTEL_CRASH_BETWEEN_PHASES: booking-R118 and payment-R118 are prepared and the decision is written; stopping before either database is told.
```

| Database | `pg_prepared_xacts` | What a reader sees |
|----------|---------------------|--------------------|
| Hotel | booking-R118 | no R118: it is only promised |
| Payments | payment-R118 | Maya still shows 260.00: the 240 is neither taken nor free |

Neither database may finish on its own. The hotel database cannot commit - for all it knows, payments
said no - and cannot roll back - it promised, and payments may already have been told to commit.

**Who waited, and on what.** With the app restarted normally, Omar's booking passed the pre-check
(R118 is not committed, so nobody sees it), then its INSERT hit the exclusion constraint on Maya's
promised row and waited. His curl printed nothing.

```
 pid | state  | wait_event_type |  wait_event   | blocked_by
-----+--------+-----------------+---------------+------------
 131 | active | Lock            | transactionid | {0}
```

`{0}` is no process at all: the lock belongs to a promise, not to a session. Nothing ends that wait -
there is no timeout on it.

**The locks nobody holds** (`pg_locks WHERE pid IS NULL`):

| Hotel database | Payments database |
|----------------|-------------------|
| reservations: AccessShareLock, RowExclusiveLock | accounts: RowExclusiveLock |
| reservations_pkey: AccessShareLock | accounts_pkey: RowExclusiveLock |
| reservations_no_overlap: AccessShareLock | payments: RowExclusiveLock |
| reservation_ids: RowExclusiveLock | transactionid: ExclusiveLock |
| transactionid: ExclusiveLock | |

Six locks on the hotel database and four on payments, held by two promises: R7 for those nights and
Maya's money are locked until somebody finishes them.

**How it was finished.** The decisions table is the coordinator's notebook:

| The decisions table says | On both databases | Why |
|--------------------------|-------------------|-----|
| commit | COMMIT PREPARED | The app decided before it died. A database may already have been told; finishing the other way would split the job. |
| nothing for that reservation | ROLLBACK PREPARED | The decision is always written first, so nobody can have been told to commit. |
| abort | ROLLBACK PREPARED | The app decided to undo it. |

R118 said commit, so: `COMMIT PREPARED 'booking-R118'` on the hotel database, then
`COMMIT PREPARED 'payment-R118'` on payments. The moment the hotel database was told, Omar's INSERT
learned how the promise ended - it conflicts with R118 - and his terminal printed
`409 Unavailable`, 12 seconds after he sent it (the time it took me to look and finish).

| After | Hotel database | Payments database |
|-------|----------------|-------------------|
| Maya | R118 Confirmed, R7 3-5 December | 240 taken: 20.00 left |
| Omar | no booking | his deposit was never committed: 380.00 |
| Prepared | 0 | 0 |

The replica replayed R118 as well: it allows ten prepared transactions too, so a promise on the
primary did not stop it.
