# Context sketch: who talks to the ticket app

```text
                    booking request  ->
  Customer  <--------------------------------->  +-------------+
                    <- booking result            |             |
                                                 |             |   send confirmation for B42 ->
  Organiser Claire  -- request list -->          | Ticket app  | ---------------------------->  Email provider
                    <- confirmed-booking list -- |             | <----------------------------
                                                 |             |        <- sent or failed
  Support Daniel    -- lookup B42 -->            |             |
                    <- B42 booking status ------ +-------------+
```

| From → To | Message |
|---|---|
| Customer → Ticket app | booking request |
| Ticket app → Customer | booking result |
| Organiser Claire → Ticket app | request confirmed-booking list |
| Ticket app → Organiser Claire | confirmed-booking list |
| Support Daniel → Ticket app | lookup B42 |
| Ticket app → Support Daniel | B42 booking status |
| Ticket app → Email provider | send confirmation for B42 |
| Email provider → Ticket app | sent or failed |

Inside the app (not part of this outside sketch), each part has one job:
- Booking decides whether to confirm the request.
- Storage remembers the booking and its status.
- Notification tries to deliver the email. It never decides who gets the last ticket: if the email fails, Booking and Storage keep the same confirmed B42.
