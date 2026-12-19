# The booking as a saga

## Step 3: hold, charge, confirm

On fresh databases (`docker compose down -v`, then `up -d --wait`):

| Booking | What happened | saga_runs | Card company |
|---|---|---|---|
| R101, Maya, R7, 12-14 Nov | 201 | done, Booked | c-R101 charge 240.00 |
| R102, Ali, R7, 25-27 Nov | 402 DepositDeclined: 100 on his card | compensated, DepositDeclined | c-R102 declined 0.00 |

R101 is Confirmed and its note 9001 was emailed; R102 is Cancelled, written in the same transaction as
the decision - the room did not wait. Maya has 260.00, Ali still has 100.00.

## Step 4: a later step refused

- Nora booked R8 with HOTEL_CRASH_AFTER_CHARGE=1. The card company took 240 under c-R103 and the app
  died: "HOTEL_CRASH_AFTER_CHARGE: c-R103 is charged and the run still says room_reserved - stopping now."
  Nora got no answer (curl: connection reset), the run stayed at room_reserved, R103 Pending.
- While the app was down, R103 held R8: an overlapping booking typed in psql (R999, R8, 15-17 November)
  was refused by reservations_no_overlap - Pending counts. (Our nora-r8.json is 14-16 November, so the
  overlapping INSERT used 15-17 rather than the course's 21-23.)
- R8 out of service (`UPDATE rooms SET in_service = false`), Nora's card closed
  (`UPDATE accounts SET closed = true`), app started. Its first line: "Recovery: R103 was room_reserved,
  now stuck." The charge was asked again under c-R103 and answered from the card company's record -
  charges still has one row for R103. R103 was Cancelled; the refund r-R103 was refused because the
  card is closed, so the run is stuck with the note "refund r-R103 refused: the card is closed".
- The in-tray (`SELECT ... FROM saga_runs WHERE state NOT IN ('done', 'compensated')`) lists only R103.
  Nora is owed 240 (her card shows 260.00, closed), and nothing automatic will pay it: a person at the
  hotel has to, some other way - a bank transfer, or cash at the desk - and then mark the run by hand.
- The same crash with Maya's open card (R8 back in service, maya-r8.json, crash, R8 out again, start):
  "Recovery: R104 was room_reserved, now compensated." The card company has c-R104 charge 240.00 and
  r-R104 refund 240.00; Maya is back at 260.00, and R104 is Cancelled.
