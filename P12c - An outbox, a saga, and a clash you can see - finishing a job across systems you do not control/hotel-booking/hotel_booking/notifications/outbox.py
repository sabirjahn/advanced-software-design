# hotel_booking/notifications/outbox.py
"""P12c Step 2: the transactional outbox, and the relay that empties it.

The fact "an email is owed" is a row in the outbox, written in the booking's own transaction, so it is
exactly as durable as the booking. The relay - a loop in the app, on its own connections - publishes
each unsent note to the broker first, and only then marks it sent.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from datetime import date
from typing import Callable, Protocol

from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from hotel_booking.notifications import Confirmation

# The one kind of note today: a booking was confirmed, so its guest must be told.
CONFIRMED_EVENT = "BookingConfirmed"

# SQLSTATE classes that mean the database could not be reached: 08 connection exception, 57 operator
# intervention (shutting down, starting up). The same rule as the card company's.
UNREACHABLE_CLASSES = ("08", "57")


@dataclass(frozen=True)
class Note:
    """One row of the outbox: somebody must be told something. payload is the JSON as the outbox keeps it."""
    id: int
    event: str
    reservation_id: str
    payload: str

    def confirmation(self) -> Confirmation:
        """Notifications' own message, read back from the payload."""
        fields = json.loads(self.payload)
        return Confirmation(fields["reservationId"], fields["guestEmail"], fields["room"],
                            date.fromisoformat(fields["checkIn"]), date.fromisoformat(fields["checkOut"]))


class OutboxNotificationSender:
    """Keeps the NotificationSender promise by writing a row, not by sending anything.

    It writes on the session it is given - the booking's own - so the note and the booking commit
    together or not at all. There is no try/except here on purpose: a note that cannot be written
    must fail the booking, or the booking would commit with nothing remembering that an email is owed.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def send_confirmation(self, confirmation: Confirmation) -> None:
        payload = {"reservationId": confirmation.reservation_id, "guestEmail": confirmation.guest_email,
                   "room": confirmation.room_number, "checkIn": confirmation.check_in.isoformat(),
                   "checkOut": confirmation.check_out.isoformat()}
        self._session.execute(
            text("INSERT INTO outbox (event, reservation_id, payload) VALUES (:event, :id, CAST(:payload AS jsonb))"),
            {"event": CONFIRMED_EVENT, "id": confirmation.reservation_id, "payload": json.dumps(payload)})


class Outbox(Protocol):
    """One pass of the relay over the outbox table, inside one transaction."""

    def lock_next_unsent(self) -> Note | None:
        """The oldest note not sent yet, locked for this pass; None when there is none."""
        ...

    def mark_sent(self, note_id: int) -> None: ...


class Publisher(Protocol):
    def publish(self, note: Note) -> None: ...

    def reconnect(self) -> None:
        """After any error: drop the connection, so a broker that was restarted is connected to afresh."""
        ...


def relay_one(outbox: Outbox, broker: Publisher, before_mark: Callable[[int], None]) -> bool:
    """Publishes the oldest unsent note, then marks it sent. False when there was none.

    The order is the whole point. Marking first and crashing would lose the note for ever;
    publishing first and crashing only sends it twice - and the email service skips a note it has
    already handled. before_mark is where Step 2's crash switch stops the app.
    """
    note = outbox.lock_next_unsent()
    if note is None:
        return False
    broker.publish(note)          # 1. tell the broker
    before_mark(note.id)
    outbox.mark_sent(note.id)     # 2. only then write down that it was told
    return True


class PostgresOutbox:
    """The relay's view of the outbox table for one pass: one transaction, one note."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def lock_next_unsent(self) -> Note | None:
        # FOR UPDATE SKIP LOCKED: the row stays locked until this pass commits, and a second relay
        # (a second app instance) skips it instead of publishing it at the same moment.
        row = self._session.execute(text(
            "SELECT id, event, reservation_id, payload::text AS payload FROM outbox WHERE NOT sent"
            " ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED")).first()
        return None if row is None else Note(row.id, row.event, row.reservation_id, row.payload)

    def mark_sent(self, note_id: int) -> None:
        self._session.execute(text("UPDATE outbox SET sent = true WHERE id = :id"), {"id": note_id})


class OutboxRelay:
    """Runs relay_one every 200 ms on its own connection, for as long as the app runs.

    A relay that stopped at its first error would be the lost email again, so an error is printed
    and the next pass simply tries again.
    """

    def __init__(self, engine: Engine, broker: Publisher, before_mark: Callable[[int], None]) -> None:
        self._engine = engine
        self._broker = broker
        self._before_mark = before_mark
        self._stopping = threading.Event()

    def start(self) -> None:
        threading.Thread(target=self._run, name="outbox-relay", daemon=True).start()

    def stop(self) -> None:
        self._stopping.set()

    def pass_once(self) -> bool:
        # One pass: one transaction, one note. A pass that fails halfway - the broker or the database
        # did not answer - rolls back when its session closes, row lock and all.
        with Session(self._engine) as session, session.begin():
            return relay_one(PostgresOutbox(session), self._broker, self._before_mark)

    def _run(self) -> None:
        failing = False
        while not self._stopping.is_set():
            try:
                published = self.pass_once()
            except Exception as error:
                # Said once, not every second: the relay keeps trying quietly until it works again.
                if not failing:
                    print(f"Relay: {describe(error)} - trying again every second.", flush=True)
                failing = True
                reconnect_quietly(self._broker)
                self._stopping.wait(1)
                continue
            if failing:
                print("Relay: publishing again.", flush=True)
                failing = False
            if not published:
                self._stopping.wait(0.2)  # nothing to send; after a note, look again at once


def describe(error: Exception) -> str:
    """One line for the log: which side did not answer, or the error itself."""
    if isinstance(error, (RedisConnectionError, RedisTimeoutError)):
        return "the broker did not answer"
    if isinstance(error, DBAPIError):
        state = getattr(error.orig, "sqlstate", None)
        if state is None or state[:2] in UNREACHABLE_CLASSES:
            return "the hotel database did not answer"
        return " ".join(str(error.orig).split())
    return " ".join(f"{type(error).__name__}: {error}".split())


def reconnect_quietly(broker: Publisher) -> None:
    """Drops the broker connection after an error. A broker that is still down fails here too; the loop
    tries again in a second either way."""
    try:
        broker.reconnect()
    except Exception:
        pass
