# Scope: concert ticket booking, version 1

## People, needs and first-version scope

| Person | Action | Result they need |
|---|---|---|
| Customer Alex (and Emma) | asks for a ticket for Friday's concert | an honest result: Confirmed with a reference such as B42, or Sold out |
| Organiser Claire | opens Friday's confirmed-booking list | an accurate list of the bookings the app saved |
| Support worker Daniel | looks up B42 | enough information to tell Alex whether his booking exists, without creating another booking |

Included in version one:
- See a concert and its stated availability.
- Reserve one ticket and receive a clear booking result.
- Check a saved booking in My bookings.

Excluded for now: payment, cancellation, waiting list, numbered seats and several tickets for one customer. Claire has not agreed those policies yet.

Check: Daniel can look up B42 without creating another booking.

## Unresolved policies

All three are questions for Claire, the organiser, who decides the service's business policy. Our pair records her answer when it is known. None of them is promised as a feature today.

| Question | Why it matters | Owner | Status |
|---|---|---|---|
| If a customer cancels, should a person on a waiting list get first choice of the freed ticket? | The capacity rule needs an agreed result before a cancelled ticket can become available again. | Claire | Unresolved |
| Can a customer cancel, until when, and when does the capacity change? | Cancellation changes the confirmed count that the capacity rule protects. | Claire | Unresolved |
| Is "one ticket per customer" always the policy, or only for this first version? | The duplicate rule depends on it. | Claire | Unresolved |
