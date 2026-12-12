"""Tests for the booking service after the P06 move into modules.

P12c: a booking is a saga - hold, charge, confirm - so these tests book through BookingSaga, on lists
in memory, exactly as the demo does.

Run them from the hotel-booking folder:  python -m unittest -v
"""
import unittest
from datetime import date

from hotel_booking.api_saga import BookingSaga, HotelWork, InMemorySagaLog
from hotel_booking.notifications.internal import SmsNotificationSender
from hotel_booking.payments.internal import STARTING_BALANCES, InMemoryCardCompany
from hotel_booking.reservations import BookingService, DateRange, Guest
from hotel_booking.reservations.internal import InMemoryIdempotencyStore, InMemoryReservationStore
from hotel_booking.rooms import Room
from hotel_booking.rooms.internal import InMemoryFrontDesk

R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")
MAYA = Guest("Maya", "maya@example.com")
OMAR = Guest("Omar", "omar@example.com")
NORA = Guest("Nora", "nora@example.com")


def nov(check_in: int, check_out: int) -> DateRange:
    return DateRange(date(2026, 11, check_in), date(2026, 11, check_out))


class FakeNotificationSender:
    """A stand-in sender for tests: remembers what it would send, or fails on purpose."""

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.sent: list[str] = []

    def send_confirmation(self, confirmation) -> None:
        if self.fail:
            raise RuntimeError("The mail server is down.")
        self.sent.append(confirmation.reservation_id)


def saga_for(service: BookingService) -> BookingSaga:
    """P12c: the saga on lists in memory - keys, saga_runs, and the card company with the four guests'
    accounts of db/payments.sql. In memory a step has no transaction to commit."""
    keys, runs = InMemoryIdempotencyStore(), InMemorySagaLog()
    return BookingSaga(lambda work: work(HotelWork(service, keys, runs)), InMemoryCardCompany(STARTING_BALANCES))


def new_service(failing_sender: bool = False):
    """The only place that builds the service: after the refactoring it takes any sender.
    P12c: and a front desk, and the saga that books through it."""
    store = InMemoryReservationStore()
    sender = FakeNotificationSender(failing_sender)
    service = BookingService([R7, R8], store, InMemoryFrontDesk(), sender)
    return service, saga_for(service), store, sender


class BookingServiceTests(unittest.TestCase):
    def test_maya_gets_r7_when_it_is_free(self):
        _, saga, _, _ = new_service()
        self.assertEqual("Booked R101", str(saga.book(MAYA, R7, nov(12, 14))))

    def test_omar_is_refused_when_a_night_is_shared(self):
        _, saga, store, _ = new_service()
        saga.book(MAYA, R7, nov(12, 14))
        self.assertEqual("Unavailable", str(saga.book(OMAR, R7, nov(13, 15))))
        self.assertEqual(1, store.count())

    def test_nora_can_arrive_on_the_day_maya_leaves(self):
        _, saga, _, _ = new_service()
        saga.book(MAYA, R7, nov(12, 14))
        self.assertEqual("Booked R102", str(saga.book(NORA, R7, nov(14, 16))))

    def test_check_out_must_be_after_check_in(self):
        _, saga, store, _ = new_service()
        self.assertEqual("InvalidDates", str(saga.book(OMAR, R8, nov(15, 15))))
        self.assertEqual(0, store.count())

    def test_cancelling_frees_the_room_again(self):
        service, saga, _, _ = new_service()
        saga.book(MAYA, R7, nov(12, 14))
        self.assertTrue(service.cancel("R101"))
        self.assertIn(R7, service.find_free_rooms(nov(12, 14)))

    def test_one_confirmation_per_accepted_booking(self):
        _, saga, _, sender = new_service()
        saga.book(MAYA, R7, nov(12, 14))
        saga.book(OMAR, R7, nov(13, 15))
        saga.book(NORA, R7, nov(14, 16))
        self.assertEqual(["R101", "R102"], sender.sent)

    def test_a_note_that_cannot_be_written_fails_the_booking(self):
        """P12c Step 2: the confirmation is part of the confirm step now, not a message after it. In
        PostgreSQL the step's transaction rolls back, and the run stays charged for the next start."""
        _, saga, _, _ = new_service(failing_sender=True)
        with self.assertRaises(RuntimeError):
            saga.book(MAYA, R7, nov(12, 14))

    def test_sms_confirmations_need_no_change_to_booking_service(self):
        sms = SmsNotificationSender()
        service = BookingService([R7, R8], InMemoryReservationStore(), InMemoryFrontDesk(), sms)
        saga_for(service).book(MAYA, R7, nov(12, 14))
        self.assertEqual(1, sms.sent)


if __name__ == "__main__":
    unittest.main()
