# hotel_booking/api_commit.py
"""P12b: two-phase commit. A booking that took a deposit changed two databases - the hotel database
and the payments database - and they commit together, or neither does.

The app is the coordinator. For one request it asks every participant to PREPARE TRANSACTION (phase
one), writes its decision to the decisions table in a transaction of its own, and only then tells
every participant to COMMIT PREPARED (phase two). Once the decision is written nothing is undone.

It lives outside the four modules, beside the unit of work in main.py, and knows nothing about
bookings or money: only transactions, promises and decisions. docs/adr-007-two-phase-commit.md says
why, and docs/two-databases.md how to finish by hand what a dead coordinator left behind.
"""
from __future__ import annotations

from enum import Enum
from typing import Callable, Protocol

from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

# The SQLSTATE classes that mean "the server cannot be reached or is going away": 08 is a
# connection exception, 57 an operator intervention such as a shutdown. A connection that never got
# an answer has no SQLSTATE at all, which means the same. (Payments keeps the same rule for its own
# reads and writes.)
UNREACHABLE_CLASSES = ("08", "57")
# ROLLBACK PREPARED of a name PostgreSQL does not hold: "prepared transaction ... does not exist".
UNDEFINED_OBJECT = "42704"


class Outcome(Enum):
    COMMITTED = "Committed"  # every participant promised, the decision is commit
    ABORTED = "Aborted"      # somebody did not promise: everything asked was rolled back


class DecisionNotWritten(Exception):
    """The decision could not be written, so it is unknown whether it was. Every participant stays
    prepared, and a person reads the decisions table and finishes them (docs/two-databases.md)."""


class Participant(Protocol):
    """One database in a two-phase commit, holding one request's open transaction."""

    name: str  # booking, payment: the first half of its global transaction id, booking-R101

    def prepare(self, gid: str) -> bool:
        """PREPARE TRANSACTION: keep the work and the locks, and promise to be able to finish.
        False is a no: an error, or a database that did not answer."""
        ...

    def commit_prepared(self, gid: str) -> bool:
        """COMMIT PREPARED. False if it did not go through: the promise is still there."""
        ...

    def rollback_prepared(self, gid: str) -> None:
        """ROLLBACK PREPARED, if this participant may hold a promise under that name."""
        ...


class DecisionLog(Protocol):
    """The coordinator's notebook: one decision per transaction, readable after a crash."""

    def write(self, transaction: str, decision: str) -> bool:
        """Writes and commits the decision - commit or abort. False if it may not have been written."""
        ...


class TwoPhaseCommit:
    def __init__(self, log: DecisionLog, between_phases: Callable[[str], None] = lambda transaction: None) -> None:
        self._log = log
        # Called after the decision is written and before anybody is told. HOTEL_CRASH_BETWEEN_PHASES
        # makes it stop the process there (Step 5); otherwise it does nothing.
        self._between_phases = between_phases

    def commit(self, transaction: str, participants: list[Participant]) -> Outcome:
        """Commits the work every participant holds for this request, or none of it.

        transaction names the job (R101); each participant's global transaction is
        "<its name>-<transaction>", booking-R101 and payment-R101.
        """
        # Phase one: everybody promises, or nobody commits.
        asked: list[Participant] = []
        for participant in participants:
            asked.append(participant)
            if not participant.prepare(f"{participant.name}-{transaction}"):
                self._abort(transaction, asked)
                return Outcome.ABORTED

        # The decision, on the coordinator's own table, before anybody is told. If it cannot be
        # written, it is unknown whether it was: both stay prepared, and a person decides.
        if not self._log.write(transaction, "commit"):
            names = " and ".join(f"{participant.name}-{transaction}" for participant in participants)
            print(f"Not finished: {names} are prepared and the decision for {transaction} may not be written; "
                  "read the decisions table and finish both by hand (docs/two-databases.md).")
            raise DecisionNotWritten(transaction)
        self._between_phases(transaction)

        # Phase two: a participant that promised may not refuse, and the decision may not be taken
        # back. One that does not answer is finished later, by hand - never undone.
        for participant in participants:
            gid = f"{participant.name}-{transaction}"
            if not participant.commit_prepared(gid):
                print(f"Not finished: COMMIT PREPARED '{gid}' did not go through. The decision is commit, "
                      "so finish it by hand (docs/two-databases.md).")
        return Outcome.COMMITTED

    def _abort(self, transaction: str, asked: list[Participant]) -> None:
        # Nobody was told to commit, so undoing is safe. The row is for people reading the log: with
        # no row at all the answer would be the same, because "commit" is always written first.
        self._log.write(transaction, "abort")
        # Every participant that was asked, the one that did not promise included: if its answer was
        # lost on the way back, its promise may have landed. Each one knows which: a participant that
        # PostgreSQL answered "no" has nothing under that name, and leaves it alone.
        for participant in asked:
            participant.rollback_prepared(f"{participant.name}-{transaction}")


def one_line(error: DBAPIError) -> str:
    """psycopg's message spans several lines; a log line needs one."""
    return " ".join(str(error.orig).split())


class PostgresParticipant:
    """One PostgreSQL database in a two-phase commit, holding one request's open transaction."""

    def __init__(self, name: str, session: Session, commits: Engine) -> None:
        self.name = name
        # The request's own transaction there: PREPARE TRANSACTION turns it into a promise.
        self._session = session
        # The coordinator's own small pool to the same database. COMMIT PREPARED may not run inside a
        # transaction block, and it must never wait for a connection a request is still holding.
        self._commits = commits
        # True when PostgreSQL itself answered PREPARE with an error. Then this transaction made no
        # promise, and the name may even be another transaction's (42710, "already in use").
        self._answered_no = False

    def prepare(self, gid: str) -> bool:
        try:
            # gid is built from a reservation id the sequence handed out (R101), never from a request.
            self._session.execute(text(f"PREPARE TRANSACTION '{gid}'"))
            return True
        except DBAPIError as error:
            state = getattr(error.orig, "sqlstate", None)
            self._answered_no = state is not None and state[:2] not in UNREACHABLE_CLASSES
            print(f"{gid} did not promise ({one_line(error)}).")
            return False

    def commit_prepared(self, gid: str) -> bool:
        try:
            self._finish(f"COMMIT PREPARED '{gid}'")
            return True
        except DBAPIError as error:
            print(f"COMMIT PREPARED '{gid}' failed ({one_line(error)}).")
            return False

    def rollback_prepared(self, gid: str) -> None:
        if self._answered_no:
            # It said no out loud, so there is no promise of ours under this name - and undoing the
            # name could undo somebody else's job. Only a lost answer may hide a promise that landed.
            return
        try:
            self._finish(f"ROLLBACK PREPARED '{gid}'")
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == UNDEFINED_OBJECT:
                return  # it never promised: nothing to undo
            print(f"Not finished: ROLLBACK PREPARED '{gid}' failed ({one_line(error)}); undo it by hand.")

    def _finish(self, statement: str) -> None:
        with self._commits.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.execute(text(statement))


class PostgresDecisionLog:
    """The coordinator's log: the decisions table in the hotel database (db/init.sql).

    Each decision is its own short transaction on the coordinator's own pool, so it is committed -
    and readable by anybody - before either database is told to finish.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def write(self, transaction: str, decision: str) -> bool:
        try:
            with Session(self._engine) as session, session.begin():
                session.execute(text("INSERT INTO decisions (reservation_id, decision) VALUES (:id, :decision)"),
                                {"id": transaction, "decision": decision})
            return True
        except DBAPIError as error:
            print(f"The decision {decision} for {transaction} was not written ({one_line(error)}).")
            return False
