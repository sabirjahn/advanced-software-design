# hotel_booking/reservations/booking.py
from __future__ import annotations

import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from hotel_booking.notifications import Confirmation, NotificationSender
from hotel_booking.reservations.domain import DateRange, Guest, Reservation, ReservationStatus
from hotel_booking.reservations.versions import MACHINE, Comparison, advance, compare
from hotel_booking.rooms import FrontDesk, Room

# What a booking takes from the guest's card, per night, in euros. The deposit is not given back when a
# guest cancels: that is the hotel's rule (docs/adr-008-sagas-and-one-database.md). P12c: the saga
# takes it from the card company, between hold and confirm.
DEPOSIT_PER_NIGHT = Decimal(120)


class OverlapRejected(Exception):
    """The store refused a save because it would give the room two reservations that hold it
    covering the same night.

    Every store promises this, and the promise is part of the ReservationStore contract. How a
    store keeps it is its own business: the list store checks inside save, and PostgreSQL refuses
    the INSERT with the exclusion constraint reservations_no_overlap. BookingService turns it into
    Unavailable - the same answer the pre-check gives - so a guest never sees a database error.
    """


@dataclass(frozen=True)
class SpecialRequestState:
    """P12c Step 5: what a reservation's special request is now, read with a lock for one edit."""
    status: ReservationStatus
    text: str | None
    version: dict[str, int]


class ReservationStore(Protocol):
    """What BookingService needs from storage. Today a list in memory; from P07 a database."""

    def count(self) -> int: ...
    def has_overlap(self, room: Room, stay: DateRange) -> bool: ...

    def next_reservation_id(self) -> str:
        """The id for the next reservation.

        The store owns this, because only the store can hand out an id that no other request can
        also be given. Counting the rows and adding one cannot: two requests that count before
        either has saved both get R101, and the second INSERT then fails on the primary key instead
        of on the booking rule. PostgreSQL answers from a sequence; the list store counts, which is
        safe there because it holds a lock.
        """
        ...

    def save(self, reservation: Reservation) -> None:
        """Writes the reservation.

        Raises OverlapRejected if writing it would give the room two reservations that hold it
        covering the same night. The pre-check in hold() usually catches that first; this promise is
        what makes the rule true when two requests check at the same moment.
        """
        ...

    def find(self, reservation_id: str) -> Reservation | None: ...
    def count_confirmed(self, room: Room, stay: DateRange) -> int: ...

    # P12c Step 5: the special request.
    def lock_special_request(self, reservation_id: str) -> SpecialRequestState | None:
        """The reservation's status, special request and version, locked until the end of the
        request's transaction. None if there is no such reservation."""
        ...

    def write_special_request(self, reservation_id: str, request_text: str | None, version: dict[str, int]) -> None: ...

    def keep_clash(self, reservation_id: str, kept: SpecialRequestState, other_text: str | None,
                   other_version: dict[str, int]) -> None:
        """Keeps both sides of a clash for the front desk. The same clash twice is kept once."""
        ...


@dataclass(frozen=True)
class BookingResult:
    """P12c: the answer of hold(), the saga's first step. Held with an id, or refused with a reason.
    The confirmation is a row in the confirm step's own commit, so there is no notificationFailed."""
    outcome: str
    reservation_id: str | None = None

    def __str__(self) -> str:
        return self.outcome if self.reservation_id is None else f"{self.outcome} {self.reservation_id}"


@dataclass(frozen=True)
class SpecialRequestEdit:
    """P12c Step 5: what happened to one edit. Applied, Stale, Clash, Ahead or NotFound."""
    outcome: str
    text: str | None = None
    version: dict[str, int] | None = None


class BookingService:
    """Owns the booking rule. Uses only the public contracts of Rooms and Notifications.

    P12c: a booking is a saga (hotel_booking/api_saga.py), and this service owns its hotel steps:
    hold, confirm and release. The deposit is the card company's business, between hold and confirm.
    """

    def __init__(self, rooms: list[Room], store: ReservationStore, front_desk: FrontDesk,
                 notifications: NotificationSender, slow_step_seconds: float = 0) -> None:
        self.rooms = rooms
        self.store = store
        self.front_desk = front_desk  # P12c: asked live whether a room is in service
        self.notifications = notifications
        self.slow_step_seconds = slow_step_seconds

    def find_free_rooms(self, stay: DateRange) -> list[Room]:
        return [room for room in self.rooms if not self.store.has_overlap(room, stay)]

    def hold(self, guest: Guest, room: Room, stay: DateRange) -> BookingResult:
        """Saga step 1: write the reservation as Pending, which holds the room. Nothing is paid yet."""
        if not stay.is_valid():
            return BookingResult("InvalidDates")
        if not self.front_desk.in_service(room) or self.store.has_overlap(room, stay):
            return BookingResult("Unavailable")

        time.sleep(self.slow_step_seconds)  # 0 normally; the race tool makes this step slow

        reservation = Reservation(self.store.next_reservation_id(), guest, room, stay)  # born Pending
        try:
            self.store.save(reservation)
        except OverlapRejected:
            # Another request saved an overlapping reservation after our check and before our save.
            # The check was honest when it ran; it had simply stopped being true. The guest gets the
            # same answer either way.
            return BookingResult("Unavailable")
        return BookingResult("Held", reservation.id)

    def can_confirm(self, reservation_id: str) -> bool:
        """Saga step 3, asked first: is the held room still in service? The front desk has the last word."""
        reservation = self.store.find(reservation_id)
        return reservation is not None and self.front_desk.in_service(reservation.room)

    def confirm(self, reservation_id: str) -> None:
        """Saga step 3: the reservation is Confirmed, and its confirmation is written in the same
        transaction - the outbox row. A note that cannot be written fails the step.

        P12c Step 2: there is no try/except around the confirmation any more. P10's rule - "a failed
        message must not undo the booking" - was right for a queue in memory and is wrong for a row in
        the same commit: a booking that commits with nothing remembering the email is the lost email.
        """
        reservation = self.store.find(reservation_id)
        if reservation is None or not reservation.confirm():
            raise LookupError(f"There is no held reservation {reservation_id} to confirm.")
        # Notifications gets its own message: the five fields it needs, not the Reservation.
        self.notifications.send_confirmation(
            Confirmation(reservation.id, reservation.guest.email, reservation.room.number,
                         reservation.stay.check_in, reservation.stay.check_out))

    def release(self, reservation_id: str) -> None:
        """The saga decided "not booked": the held room is let go. Already let go is fine."""
        reservation = self.store.find(reservation_id)
        if reservation is not None:
            reservation.release()

    def find_reservation(self, reservation_id: str) -> Reservation | None:
        """P12: one reservation, Pending, Confirmed or Cancelled, for the guest's booking page. None if
        this store has no such id - which, on a replica that is behind, includes a booking made a moment ago."""
        return self.store.find(reservation_id)

    def cancel(self, reservation_id: str) -> bool:
        reservation = self.store.find(reservation_id)
        return reservation is not None and reservation.cancel()

    def edit_special_request(self, reservation_id: str, text: str | None,
                             based_on: dict[str, int]) -> SpecialRequestEdit:
        """P12c Step 5: compare the version the edit was based on with the stored one, counter by counter."""
        current = self.store.lock_special_request(reservation_id)
        if current is None or current.status != ReservationStatus.CONFIRMED:
            return SpecialRequestEdit("NotFound")
        if based_on.get(MACHINE, 0) > current.version.get(MACHINE, 0):
            return SpecialRequestEdit("Ahead")  # only this machine counts its own changes
        comparison = compare(based_on, current.version)
        if comparison in (Comparison.SAME, Comparison.NEWER):
            version = advance(based_on, current.version)
            self.store.write_special_request(reservation_id, text, version)
            return SpecialRequestEdit("Applied", text, version)
        if comparison == Comparison.OLDER:
            if current.text == text:
                # The same edit again, after its reply was lost: it is already stored.
                return SpecialRequestEdit("Applied", current.text, current.version)
            return SpecialRequestEdit("Stale")
        self.store.keep_clash(reservation_id, current, text, based_on)
        return SpecialRequestEdit("Clash")
