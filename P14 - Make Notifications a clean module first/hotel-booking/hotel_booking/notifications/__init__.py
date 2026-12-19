"""Notifications: telling guests what happened. Public contract: Confirmation, NotificationSender,
the Note that crosses the broker and the four counters a queued sender publishes."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from typing import Protocol


@dataclass(frozen=True)
class Confirmation:
    """Notifications' own message: it no longer needs the Reservation class."""
    reservation_id: str
    guest_email: str
    room_number: str
    check_in: date
    check_out: date


@dataclass(frozen=True)
class Note:
    """One row of the outbox, as it crosses the broker: somebody must be told something. payload is the JSON as the outbox keeps it."""
    id: int
    event: str
    reservation_id: str
    payload: str

    def confirmation(self) -> Confirmation:
        """Notifications' own message, read back from the payload."""
        fields = json.loads(self.payload)
        return Confirmation(fields["reservationId"], fields["guestEmail"], fields["room"],
                            date.fromisoformat(fields["checkIn"]), date.fromisoformat(fields["checkOut"]))


class NotificationSender(Protocol):
    def send_confirmation(self, confirmation: Confirmation) -> None: ...


@dataclass(frozen=True)
class NotificationCounts:
    """What a queued sender has promised, refused, finished and still owes.

    Once nothing is in flight, accepted == completed + queued. If that ever fails to hold, work
    has been lost somewhere, and these counters are the only place it would show.
    """
    accepted: int
    rejected: int
    completed: int
    queued: int
