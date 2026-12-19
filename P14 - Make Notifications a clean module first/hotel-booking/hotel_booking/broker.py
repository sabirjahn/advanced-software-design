# hotel_booking/broker.py
"""P12c Step 2: the message broker - Redis Streams, on the broker service in docker-compose.yml.

A stream is a log with acknowledgements. Every note published stays in it; a reader is handed the
notes it has not been handed yet; and a note handed over but never acknowledged is handed back when
the same reader asks again from the start - which is what saves an email whose reader was killed.

P14: shared by both sides of the line - the booking's relay publishes, the email service reads.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import ResponseError
from redis.exceptions import TimeoutError as RedisTimeoutError
from sqlalchemy.exc import DBAPIError

from hotel_booking.notifications import Note

STREAM = "notes"
GROUP = "email"     # one group per kind of reader; today the email service is the only one
CONSUMER = "hotel"  # a fixed name: after a restart this reader is handed back what it never acknowledged

# SQLSTATE classes that mean the database could not be reached: 08 connection exception, 57 operator
# intervention (shutting down, starting up). The same rule as the card company's.
UNREACHABLE_CLASSES = ("08", "57")


class Reconnects(Protocol):
    def reconnect(self) -> None: ...


@dataclass(frozen=True)
class Delivery:
    """One note as the broker handed it over. entry_id is the broker's id for this copy: a note
    published twice is two entries carrying the same note id."""
    entry_id: str
    note: Note


class RedisStreamBroker:
    """Publish, read and acknowledge, and nothing else: the only file that knows the broker is Redis."""

    def __init__(self, connect: Callable[[], Redis]) -> None:
        self._connect = connect
        self._redis = connect()

    def ensure_group(self) -> None:
        # From id 0, so notes published before the email service first started are read too.
        # The group already existing is the normal case after the first start.
        try:
            self._redis.xgroup_create(STREAM, GROUP, id="0", mkstream=True)
        except ResponseError as error:
            if "BUSYGROUP" not in str(error):
                raise

    def publish(self, note: Note) -> None:
        # With appendfsync always, XADD answers only once the note is on the broker's disk.
        self._redis.xadd(STREAM, {"note": str(note.id), "event": note.event, "reservation": note.reservation_id,
                                  "payload": note.payload})

    def read(self) -> list[Delivery]:
        # This reader's own unacknowledged notes first (id 0), then new ones (">"). No BLOCK: the
        # email service asks again every 200 ms, which every course language can do the same way.
        for start in ("0", ">"):
            answer = self._redis.xreadgroup(GROUP, CONSUMER, {STREAM: start}, count=10)
            deliveries = [Delivery(entry_id, Note(int(fields["note"]), fields["event"], fields["reservation"],
                                                  fields["payload"]))
                          for _, entries in answer for entry_id, fields in entries if fields]
            if deliveries:
                return deliveries
        return []

    def acknowledge(self, delivery: Delivery) -> None:
        self._redis.xack(STREAM, GROUP, delivery.entry_id)

    def reconnect(self) -> None:
        """After any error: drop the connection and open a new one, so a broker that was restarted is
        simply connected to afresh."""
        try:
            self._redis.close()
        finally:
            self._redis = self._connect()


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


def reconnect_quietly(broker: Reconnects) -> None:
    """Drops the broker connection after an error. A broker that is still down fails here too; the loop
    tries again in a second either way."""
    try:
        broker.reconnect()
    except Exception:
        pass
