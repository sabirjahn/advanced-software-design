# Scorecard: what to take out of the hotel app

Plan for next month (an assumption, from the hotel): 4 email changes, 1 booking-rule change.

**+** the choice helps the scenario, **0** it changes nothing, **−** it makes it worse.

| Scenario | Stay one app | Take Payments out | Take Notifications out |
|---|---|---|---|
| S1 · Performance | 0 Search runs exactly as today: cache, then the replica. | 0 Search touches neither payments nor emails. | 0 Search touches neither payments nor emails. |
| S2 · Data integrity | 0 The exclusion constraint stays in the hotel database. | 0 The exclusion constraint stays in the hotel database. | 0 The exclusion constraint and the outbox stay in the hotel database; the note still commits with the reservation. |
| S3 · Availability | 0 As today: the booking does not wait for the email (Step 4: 201 with the broker stopped), but a crash in the email loop takes the booking API down with it, because it is the same process. | − A booking would wait on one more program: the payments service, then the card company. | + The email code runs in its own process: a crash there cannot stop bookings, and the booking still never waits for it (Step 4: broker down, booking 201). |
| S4 · Security | 0 One program on the network, as today. | − One more program on the network to protect, and it handles money. | − One more program and one more database to protect, and they hold guests' email addresses. |
| S5 · Modifiability | 0 SMS is a new sender inside the Notifications module, as in P04, but it is released with the booking app. | 0 SMS confirmations do not touch payments. | + SMS is added and released inside the notification service alone; the booking app is not touched. |
| S6 · Sustainability | 0 One program, one hotel database: nothing extra runs. | − One more program running all day for one call per booking. | − One more program and one more database running all day for a few emails per booking. |
| S7 · Release | − Every email change is a release of the whole app: 5 restarts of the booking API a month, 4 of them for emails. | − Email changes still restart the booking app: Payments is not what changes weekly. | + An email change restarts only the notification service: 0 booking-API restarts for emails, 1 a month for the booking rule. |

## What each choice costs to run (counted from the plan and from Step 1)

| Cost | Stay one app | Take Payments out | Take Notifications out |
|---|---|---|---|
| Restarts of the booking app a month | 5 | 5 | 1 |
| Programs to start, update and watch | 1 | 2 | 2 |
| Hotel databases to run and back up | 1 | 1 or 2 | 2 |
| Programs a booking waits on | 2: hotel database, card company | 3: + the payments service | 2: unchanged |
| New contracts between the hotel's own programs, each with its own tests | 0 | 1: charge and refund | 1: the note |

Winner: take Notifications out. It wins on S3 (an email crash no longer stops bookings), S5 (SMS without touching bookings) and S7 (1 booking-app restart a month instead of 5); it pays on S4 and S6 with one more program and one more database. Taking Payments out wins nothing and costs S3, S4 and S6.
