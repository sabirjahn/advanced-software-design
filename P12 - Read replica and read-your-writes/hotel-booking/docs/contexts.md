# Hotel contexts

## Words

| Word | Meaning here | Name in our code |
|---|---|---|
| Guest | The person who stays in the room, for example Maya (name and email) | Guest |
| Room | A room the hotel sells, for example R7 | Room (number, type) |
| Room type | The kind of room: Standard or Deluxe | Room.type |
| Nightly price | What one night in a room costs; it depends on the room type | not in code yet |
| Out of service | The room is not on sale, for example while it is repaired | not in code yet |
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th | DateRange (check_in, check_out) |
| Reservation | Guest + room number + stay + status, with an id such as R101 | Reservation (id, guest, room, stay, status) |
| Confirmed | The room is promised to this guest for these nights | ReservationStatus.CONFIRMED |
| Cancelled | The promise is withdrawn; the nights are free again, and the reservation is kept as history | ReservationStatus.CANCELLED |
| Book | Ask for a room for a stay; the answer is Accepted with an id, Unavailable or InvalidDates | BookingService.reserve(guest, room, stay) |
| Cancel | Withdraw a reservation by its id, for example R101 | BookingService.cancel(reservation_id) |
| Free rooms | The rooms that no Confirmed reservation blocks for a stay: 12–14 Nov in an empty hotel → R7, R8 | BookingService.find_free_rooms(stay) |
| Deposit | 30% of the stay's price, taken when the guest books | not in code yet |
| Paid | The deposit arrived | not in code yet |
| Declined | The card company refused the deposit | not in code yet |
| Confirmation message | The email or SMS that tells the guest her booking is confirmed | NotificationSender.send_confirmation(reservation) |
| Sent | The message left the hotel and reached the provider | not in code yet |
| Failed | The message could not be sent, for example the mail server was down | not in code yet |

## Rooms

Job: knows which rooms the hotel sells.

| Word | Meaning here |
|---|---|
| Room | A room the hotel sells, for example R7, with its number and type |
| Room type | Standard or Deluxe |
| Nightly price | What one night costs; it depends on the room type |
| Out of service | The room is not on sale |

Rules this context owns:
- A room that is out of service is not offered to guests.
- The nightly price depends on the room type (Deluxe costs more than Standard).

Needs from other contexts: nothing.
Tells other contexts: the list of rooms, when Reservations asks for it.

## Reservations

Job: decides whether a guest gets a room for some nights, and keeps every reservation.

| Word | Meaning here |
|---|---|
| Guest | The person who stays, for example Maya |
| Stay | Check-in to check-out, half-open: 12–14 Nov = the nights of the 12th and 13th |
| Reservation | Guest + room number + stay + status, with an id such as R101 |
| Confirmed | The room is promised to this guest for these nights |
| Cancelled | The promise is withdrawn; the nights are free again |
| Book | Ask for a room for a stay |
| Cancel | Withdraw a reservation by its id |
| Free rooms | The rooms no Confirmed reservation blocks for a stay |

Rules this context owns:
- A room never has two Confirmed reservations that share a night.
- Check-out must be after check-in.
- Cancelling a reservation frees its nights for new bookings.

Needs from other contexts: the list of rooms (Rooms); from P17, a deposit taken (Payments).
Tells other contexts: ReservationConfirmed (Notifications).

## Payments

Job: takes deposits and records whether they were paid.

| Word | Meaning here |
|---|---|
| Deposit | 30% of the stay's price, taken when the guest books |
| Paid | The deposit arrived |
| Declined | The card company refused the deposit |

Rules this context owns:
- The deposit is 30% of the stay's price.
- Only a Paid deposit can be refunded.

Needs from other contexts: the nightly price (Rooms), to work out 30% of the stay.
Tells other contexts: Paid or Declined, as the answer to Reservations' question (from P17).

## Notifications

Job: tells guests what happened, by email or SMS.

| Word | Meaning here |
|---|---|
| Confirmation message | The email or SMS that tells the guest her booking is confirmed |
| Sent | The message left the hotel |
| Failed | The message could not be sent |

Rules this context owns:
- A failed message is recorded as Failed and never changes the reservation.

Needs from other contexts: nothing; the ReservationConfirmed event brings every field it needs.
Tells other contexts: nothing.

## Same word, different meaning

| Word | Rooms | Reservations | Payments | Notifications |
|---|---|---|---|---|
| Room | R8: Deluxe, nightly price, out of service | Just the number R8 on a reservation | Not used | Text in the message: "Room R8" |
| Status | In service / out of service | Confirmed / Cancelled | Paid / Declined | Sent / Failed |
| Cancel | Take a room off sale | Withdraw a reservation | Refund a deposit | Not used |

If Notifications could change a reservation's status to Failed, one failed SMS would overwrite Confirmed with Failed and Maya would lose R7 because of a message, which breaks rule R6 (a failed message keeps the booking). So each context keeps its own status.

## Rule owners

| Card | Rule | Owner | Why this owner |
|---|---|---|---|
| 1 | A room never has two Confirmed reservations that share a night. | Reservations | It keeps every reservation of the room, so it can check them all together. |
| 2 | Check-out must be after check-in. | Reservations | The stay is its word, and it refuses wrong dates before anything else. |
| 3 | Cancelling a reservation frees its nights for new bookings. | Reservations | Only Confirmed reservations block; it keeps the status that changes. |
| 4 | A room that is out of service is not offered to guests. | Rooms | It knows which rooms are on sale. |
| 5 | The nightly price depends on the room type. | Rooms | It keeps each room's type and price. |
| 6 | The deposit is 30% of the stay's price. | Payments | Money rules belong to Payments; it asks Rooms for the nightly price. |
| 7 | Only a Paid deposit can be refunded. | Payments | It keeps the payment status. |
| 8 | A failed message is recorded as Failed and never changes the reservation. | Notifications | It keeps the message status (rule R6). |

## Between contexts

### Reservations → Rooms: which rooms exist? (question)

Sent when: a guest searches free rooms or books a room.

What Reservations sends: nothing but the question.

The answer and its fields:
- each room's number: R7, R8
- each room's type: Standard, Deluxe

Never crosses: reservations. Rooms never asks which rooms are booked.

### Reservations → Payments: take a deposit (question, from P17)

Sent when: a booking is about to be confirmed.

What Reservations sends:
- reservationId: R101
- amount: 30% of the stay's price

The answer: Paid or Declined. Reservations decides what that answer means for the booking.

Never crosses: the list of reservations, or whether R7 is free. A Paid deposit never decides that.

### Reservations → Notifications: ReservationConfirmed (event)

Sent when: a reservation is saved as Confirmed.

Fields:
- reservationId: R101
- guestEmail: maya@example.com
- roomNumber: R7
- checkIn: 2026-11-12
- checkOut: 2026-11-14

Reservations does not wait for an answer. A failed message never changes R101 (rule R6).

Never crosses: Reservations' list of reservations. Notifications never reads it.
