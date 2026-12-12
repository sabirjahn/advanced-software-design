# Queue trace (P10)

Measured with the in-memory store and `HOTEL_EMAIL_SECONDS=1` (every email takes one second),
30 bookings sent one after another: R7 and R8, one night each, 1 to 15 December.

## Sending the email inside the request

| What | Result |
|---|---|
| One booking | `201 Created` in 1.16 s |
| Of that | a few milliseconds are the booking; the rest is the mail server |

The room is the guest's the moment the reservation is saved. The second spent waiting for the
mail server tells them nothing they have not already been told, and a mail server that is down
would make a booking that succeeded look like one that failed. 30 bookings would take about 30 s.

## With a queue in front of the sender

The booking hands the email to a background worker and answers. Same one-second sender, a queue
of 10,000 so that nothing is ever refused:

| What | Result |
|---|---|
| Bookings accepted | 30 of 30 |
| Slowest booking | 78 ms |
| Whole burst | 0.80 s |
| `GET /stats` | `notificationsAccepted 30, notificationsRejected 0, notificationsCompleted 0, notificationsQueued 29` |

Every guest was answered at once, and 29 emails are sitting in memory waiting for a worker that
sends one a second. Nothing refused them, and nothing would have refused 30,000: the limit is the
machine, chosen by accident.

## With a bound, and counted rejections

Capacity 10, one worker, same burst:

| What | Result |
|---|---|
| Bookings accepted | 30 of 30 (the booking and the email now fail separately) |
| Slowest booking | 48 ms |
| `GET /stats` right after | `accepted 11, rejected 19, completed 0, queued 10` |
| `GET /stats` 11.5 s later | `accepted 11, rejected 19, completed 11, queued 0` |

- `accepted + rejected = 30`, and `queued` never went above 10.
- The 11th accepted job is the one the worker had already taken off the queue (in flight), so it
  is neither queued nor completed for a moment. `accepted = completed + queued` holds once
  nothing is in flight; with one worker it can differ by one while a send is under way.
- 19 guests have a room and will not get an email. That is a cost, and it is now a counted one.
- `rejected` above zero in normal running means the bound, the worker count or the mail server
  is wrong. It should be zero normally and climb only under a genuine burst.

## What stopping the app does

`Ctrl+C` calls `close(drain=True)`: the queue is emptied before the worker stops, so a polite
shutdown owes nobody an email.

```
Draining the notification queue...
Notification worker stopped. NotificationCounts(accepted=11, rejected=19, completed=11, queued=0)
```

Without the drain (`close(drain=False)`) the worker stops where it is. `accepted = completed +
queued` is still true at that moment, so nothing looks wrong, and the jobs still queued die with
the process a moment later.

## What this design still loses

The queue is in memory. A clean shutdown drains it; `kill -9`, a crashed container or a power cut
loses everything queued, and no counter changes and nothing is logged. The reservation is durable
and the job is not, so the booking survives while the confirmation vanishes with no row and no log
line saying it was owed.

A drain also should not run for ever: a queue that is still being filled never empties and the
deploy would hang. A real system stops accepting first, drains with a time limit, then says what
it dropped. This one does not yet.

The honest fix is the transactional outbox: write the job into the database in the same
transaction as the booking, so the two are saved or lost together. P17 builds it. Until then the
bound and the counters make the loss visible rather than invisible, and that is all they buy.
