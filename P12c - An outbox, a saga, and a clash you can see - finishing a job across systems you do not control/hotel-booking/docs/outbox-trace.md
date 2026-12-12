# The confirmation that was owed

## Step 1: P12b's app, killed after the commit

- Maya booked R7, 12-14 November, with HOTEL_EMAIL_SECONDS=10: 201, R101. /stats before the kill:
  `"notificationsAccepted":1,"notificationsCompleted":0` - the email was in the queue.
- The app was killed by its process id (`Stop-Process -Force`: no drain, nothing runs on the way out).
  After the restart: /stats all 0; GET /reservations/R101 answered 200 from the replica, Confirmed; the
  hotel database has R101 Confirmed and the payments database has Maya at 260.00. Eleven seconds later
  still no email.
- Nothing anywhere recorded that an email was owed: the queue lived only in the app's memory, and died
  with it.

## Step 2: the outbox

- With the broker stopped (`docker compose stop broker`), Maya's booking still answered 201, R101.
  Note 9001 waited in the outbox (`sent = f`), and the relay and the email service each said once
  "the broker did not answer - trying again every second". When the broker came back
  (`docker compose start broker`), the relay said "publishing again", the note was published and marked
  sent, and one email went out: "Email for R101 sent (note 9001)".
- With HOTEL_CRASH_BEFORE_MARK=1, Nora booked R7, 14-16 November: 201, R102. The app stopped after
  publishing note 9002 and before marking it: "HOTEL_CRASH_BEFORE_MARK: note 9002 is published and not
  marked sent - stopping now." The outbox showed 9002 `sent = f`; the stream had 2 entries.
- After a normal restart the relay published 9002 again: `XRANGE notes - +` has 9002 twice (XLEN 3),
  under two entry ids. The email service sent one email and skipped the second copy: "Email for R102
  sent (note 9002)", then "Note 9002 again: already handled, no second email." The outbox has 9001 and
  9002 sent; emails has 9001 and 9002 once each; XPENDING for the group email is 0.
- Publish first, then mark: a crash can repeat a note, never lose it. The email service's table of
  handled notes is what makes the repeat harmless.
