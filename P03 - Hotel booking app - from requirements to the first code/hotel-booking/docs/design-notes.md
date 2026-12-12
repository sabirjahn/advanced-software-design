# P03 design notes

## Why design before code
Low-level design decides which classes the app has, what information each class keeps, which methods it has, and which class calls which. We decide this before writing code so that every rule, like "is the room free?", is written in one place only.

## Use cases
Two actors use the app: the Guest (website) and the Receptionist (phone and walk-in guests). Both can search free rooms, book a room, view a booking and cancel a booking: 2 actors, 4 goals, 8 lines. When Nora phones the hotel, the actor is the receptionist, because the receptionist is the one using the app. Checking dates and saving are steps inside "Book a room", not goals of their own.

## Where the methods live
- Cancel() lives in Reservation, because cancelling changes the reservation's own status.
- HasOverlap(room, stay) lives in ReservationStore, because only the store can see all the reservations.

## Sequence and activity diagrams
A booking has two decisions: are the dates valid, and does a Confirmed reservation share a night? Only if both pass do we create, save, send the email and answer Accepted. The check and the save are two separate steps, and another request can arrive between them.

## Activity traces
- Omar, R7, 13–15 November (Maya has 12–14): first diamond, is check-out after check-in? Yes. Second diamond, does a Confirmed booking share a night? Yes, the 13th. The request ends at "Unavailable · save nothing".
- Nora, R7, 14–16 November (Maya has 12–14): first diamond Yes. Second diamond No: Maya leaves on the 14th, so no night is shared. The request goes on: create R102, save it, send the confirmation, and ends at "Accepted R102".
- Omar, R8, 15–15 November: first diamond, is check-out after check-in? No (15 is not after 15). The request ends at "InvalidDates · save nothing"; the second diamond is never reached.

## Prediction
Nora books R7 14–16 Nov: Accepted R102. Maya's stay ends on the 14th and the check-out day does not count, so no night is shared; R101 is Maya's, so Nora gets the next id, R102.
Result after running: the program printed "Nora books R7 14-16 Nov: Accepted R102", as predicted.

## The race
Prediction: when Maya and Omar book R7 for 12–14 November at the same moment, R7 will have 2 Confirmed reservations.

Maya and Omar both booked R7 for 12–14 Nov at the same moment, and both were Accepted (R101 and R102), so 2 Confirmed reservations share the same nights and rule R3 is broken. The problem appears between store.has_overlap(...) (the check) and store.save(...) (the act) in Reserve: both requests checked before either one saved, so each acted on an answer that was already out of date. Version 1 does not fix it on purpose; P09 does.
