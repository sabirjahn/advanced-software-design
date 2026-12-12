# Requirements: concert ticket booking, version 1

Friday's concert has a capacity of 20 tickets.

## Three functional needs

| Need | Start | Customer action | Visible result | Saved-data result |
|---|---|---|---|---|
| 1 · See availability | Friday is listed with 1 ticket left | Alex selects Friday | The current stated availability: "1 ticket left". This is information at that moment, not a promise that a later booking will succeed. | No saved data changes. |
| 2 · Book one ticket | Friday has 19 confirmed bookings | Alex clicks Book for Friday | "Booking confirmed: B42, Friday" | B42 is saved as Confirmed; Friday now has 20 confirmed bookings. |
| 3 · Check status | Alex's B42 is saved for Friday | Alex opens My bookings | B42 appears as Confirmed for Friday | No new booking is saved. |

## Booking rules

- Capacity: confirmed bookings for one concert never exceed that concert's capacity (Friday: never more than 20).
  - Check with the last ticket: Friday has 19 confirmed bookings; Alex and Emma request Friday while their requests overlap. A passing result is one new confirmation, one Sold out and a saved count of 20 (proposed acceptance example, not yet run).
- Duplicates: one customer has at most one confirmed booking for one concert in this first version.
  - Check with the repeat click: Alex already has B42 for Friday and sends the same request again. Return B42; save no second Friday booking for Alex.
- Meaning of Confirmed: Confirmed refers to a saved booking, not to an email or a green banner.

## Sold-out requirement

Given Friday has 20 confirmed bookings for 20 tickets, when Alex clicks Book, then the app shows "This concert is sold out", saves no new booking, and the count stays at 20.

## Three quality concerns

| Concern | Condition | Action | Observable result |
|---|---|---|---|
| Accessibility | Alex uses only a keyboard | He selects Friday, requests a ticket and moves to the result | He can complete the booking and read its outcome. |
| Recovery | Alex's first reply did not arrive | He opens My bookings before trying again | He finds B42's saved status, so he does not book twice. |
| Clarity | B42 is saved but the email is not delivered yet | Alex reads the result | The app shows "Booking confirmed" and "Email pending" as two separate facts. |
| Performance (proposed) | 20 synthetic booking requests in one stated test environment | Measure the time from request arrival to the visible booking result | Record the measured times and compare them with a target "to agree". No target is claimed as passed before the test. |
