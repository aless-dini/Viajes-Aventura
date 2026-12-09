from datetime import date, datetime

from business.catalog_service import CatalogService
from business.exceptions import BusinessRuleError, NotFoundError, PermissionDeniedError
from business.reservation_service import ReservationService
from business.trip_service import TripService
from domain.exceptions import ValidationError
from domain.reservation import COMPLETED, IN_PROGRESS
from domain.user import Session
from persistence.package_repository import PackageRepository
from persistence.reservation_repository import ReservationRepository
from tests.engines import EngineTestCase

PHONE = ("CL", "912345678")

NOW = datetime(2026, 11, 25, 9, 30)
ADMIN = Session(1, "Admin Agencia", "admin")
ANA = Session(2, "Ana Rojas", "client")
PEDRO = Session(3, "Pedro Soto", "client")


class TripChecks:
    def setUp(self):
        super().setUp()
        self.db.load_seed_data()
        self.repository = ReservationRepository(self.db)
        self.trips = TripService(self.repository, ADMIN, clock=lambda: NOW)
        catalog = CatalogService(PackageRepository(self.db), today=lambda: NOW.date())
        self.bookings = ReservationService(self.repository, catalog)

    def _stage(self, reservation_id, passenger, order):
        _, _, stages = self.trips.reservation_detail(reservation_id)
        return next(stage for stage in stages
                    if stage.document_id == passenger and stage.visit_order == order)

    def test_same_document_cannot_be_booked_twice_on_a_departure(self):
        self.bookings.book(ANA, 5, [("Ana Rojas", "111111111")], PHONE)
        with self.assertRaises(BusinessRuleError) as context:
            self.bookings.book(PEDRO, 5, [("Ana Rojas", "111111111"),
                                          ("Pedro Soto", "444444444")], PHONE)
        self.assertIn("111111111", str(context.exception))
        offer = self.bookings._catalog.get_offer(5)
        self.assertEqual(offer.available_slots, 5)
        self.assertEqual(len(self.bookings.my_reservations(PEDRO)), 2)

    def test_cancelled_reservation_frees_the_document(self):
        first = self.bookings.book(ANA, 5, [("Ana Rojas", "111111111")], PHONE)
        self.bookings.cancel(ANA, first.reservation_id)
        self.bookings.book(ANA, 5, [("Ana Rojas", "111111111")], PHONE)

    def test_same_document_on_another_departure_is_allowed(self):
        self.bookings.book(ANA, 5, [("Carla Díaz", "333333333")], PHONE)

    def test_complete_current_stage_for_all_passengers_keeps_date_and_person(self):
        count = self.trips.record_stage(1, 2, COMPLETED)
        self.assertEqual(count, 2)
        stage = self._stage(1, "111111111", 2)
        self.assertEqual(stage.status, COMPLETED)
        self.assertEqual((stage.started_at, stage.started_by),
                         (datetime(2026, 11, 22, 19, 0), "Admin Agencia"))
        self.assertEqual((stage.completed_at, stage.completed_by), (NOW, "Admin Agencia"))

    def test_start_next_stage_for_one_passenger(self):
        self.trips.record_stage(1, 2, COMPLETED)
        self.trips.record_stage(1, 3, IN_PROGRESS, passenger_number=1)
        self.assertEqual(self._stage(1, "111111111", 3).status, IN_PROGRESS)
        self.assertIsNone(self._stage(1, "222222222", 3).status)

    def test_stages_follow_the_itinerary_order(self):
        with self.assertRaises(ValidationError) as context:
            self.trips.record_stage(1, 3, IN_PROGRESS)
        self.assertIn("etapas anteriores", str(context.exception))
        self.assertIsNone(self._stage(1, "111111111", 3).status)

    def test_stages_never_go_back(self):
        with self.assertRaises(ValidationError):
            self.trips.record_stage(1, 1, IN_PROGRESS)
        with self.assertRaises(ValidationError):
            self.trips.record_stage(1, 2, IN_PROGRESS)

    def test_all_or_nothing_for_several_passengers(self):
        self.trips.record_stage(1, 2, COMPLETED, passenger_number=1)
        self.trips.record_stage(1, 3, IN_PROGRESS, passenger_number=1)
        with self.assertRaises(ValidationError):
            self.trips.record_stage(1, 3, COMPLETED)
        self.assertEqual(self._stage(1, "111111111", 3).status, IN_PROGRESS)

    def test_future_or_cancelled_trips_cannot_get_progress(self):
        with self.assertRaises(BusinessRuleError):
            self.trips.record_stage(6, 1, IN_PROGRESS)
        with self.assertRaises(BusinessRuleError):
            self.trips.record_stage(5, 1, IN_PROGRESS)

    def test_invalid_stage_and_passenger_numbers(self):
        for args in [(1, 9, COMPLETED), (1, "dos", COMPLETED), (1, 2, "terminada")]:
            with self.subTest(args=args):
                with self.assertRaises(ValidationError):
                    self.trips.record_stage(*args)
        with self.assertRaises(ValidationError):
            self.trips.record_stage(1, 2, COMPLETED, passenger_number=3)
        with self.assertRaises(NotFoundError):
            self.trips.record_stage(99, 1, COMPLETED)

    def test_client_cannot_use_admin_follow_up(self):
        client = TripService(self.repository, ANA, clock=lambda: NOW)
        for action in [lambda: client.list_reservations(),
                       lambda: client.reservation_detail(1),
                       lambda: client.record_stage(1, 2, COMPLETED),
                       lambda: client.passenger_report()]:
            with self.assertRaises(PermissionDeniedError):
                action()

    def test_client_history_shows_who_recorded_each_change(self):
        self.trips.record_stage(1, 2, COMPLETED)
        _, stages = self.bookings.trip_progress(ANA, 1)
        mendoza = [stage for stage in stages if stage.visit_order == 2]
        self.assertEqual({stage.completed_by for stage in mendoza}, {"Admin Agencia"})
        with self.assertRaises(NotFoundError):
            self.bookings.trip_progress(PEDRO, 1)

    def test_admin_lists_reservations_of_a_departure(self):
        self.assertEqual([item.reservation_id for item in self.trips.list_reservations("2")],
                         [2, 1])
        self.assertEqual(len(self.trips.list_reservations()), 6)

    def test_passenger_report_by_package_period_and_status(self):
        def documents(**filters):
            return [row.document_id for row in self.trips.passenger_report(**filters)]

        self.assertEqual(len(documents()), 7)
        self.assertEqual(documents(package_id="1", date_from="01-01-2026",
                                   date_to="31-01-2026"), ["444444444", "555555555"])
        self.assertEqual(sorted(documents(status="viajando")),
                         ["111111111", "222222222", "333333333"])
        self.assertEqual(documents(package_id=1, status="pendiente"), ["333333333"])
        self.assertEqual(documents(package_id=2, status="finalizado"), ["111111111"])

    def test_report_after_finishing_a_trip(self):
        self.trips.record_stage(1, 2, COMPLETED)
        self.trips.record_stage(1, 3, COMPLETED)
        rows = self.trips.passenger_report(package_id=1, status="finalizado",
                                           date_from="01-11-2026")
        self.assertEqual([row.document_id for row in rows], ["111111111", "222222222"])

    def test_invalid_report_filters(self):
        for filters in [{"status": "perdido"}, {"date_from": "2026/01/01"},
                        {"date_from": "10-02-2026", "date_to": "01-02-2026"},
                        {"package_id": "uno"}]:
            with self.subTest(filters=filters):
                with self.assertRaises(ValidationError):
                    self.trips.passenger_report(**filters)

    def test_progress_survives_a_restart(self):
        self.trips.record_stage(1, 2, COMPLETED)
        again = TripService(ReservationRepository(self.db), ADMIN, clock=lambda: NOW)
        _, _, stages = again.reservation_detail(1)
        self.assertEqual(sum(stage.status == COMPLETED for stage in stages), 4)


class SQLiteTripTest(TripChecks, EngineTestCase):
    ENGINE = "sqlite"


class MySQLTripTest(TripChecks, EngineTestCase):
    ENGINE = "mysql"


class OldDatabaseMigrationTest(EngineTestCase):
    ENGINE = "sqlite"

    def test_completed_by_is_added_and_filled(self):
        self.db.load_seed_data()
        with self.db.connect() as connection:
            connection.execute("ALTER TABLE stage_progress RENAME TO new_progress")
            connection.execute(
                "CREATE TABLE stage_progress (id INTEGER PRIMARY KEY, passenger_id INTEGER, "
                "itinerary_stop_id INTEGER, status TEXT, started_at TEXT, completed_at TEXT, "
                "recorded_by INTEGER)"
            )
            connection.execute(
                "INSERT INTO stage_progress SELECT id, passenger_id, itinerary_stop_id, status, "
                "started_at, completed_at, recorded_by FROM new_progress"
            )
            connection.execute("DROP TABLE new_progress")
        self.db.init_schema()
        with self.db.connect() as connection:
            rows = connection.execute(
                "SELECT COUNT(*), SUM(CASE WHEN completed_by = recorded_by THEN 1 ELSE 0 END) "
                "FROM stage_progress WHERE completed_at IS NOT NULL"
            ).fetchone()
        self.assertEqual(tuple(rows), (11, 11))
        self.db.init_schema()
