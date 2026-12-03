"""The administrator prepares packages and departures (Sprint 3), on both engines."""

from datetime import date

from business.exceptions import (BusinessRuleError, DuplicateError, NotFoundError,
                                 PermissionDeniedError)
from business.package_service import PackageService
from domain.exceptions import ValidationError
from domain.user import Session
from persistence.destination_repository import DestinationRepository
from persistence.package_repository import PackageAdminRepository, PackageRepository
from tests.engines import EngineTestCase

TODAY = date(2026, 12, 3)
ADMIN = Session(1, "Admin Agencia", "admin")
ANA = Session(2, "Ana Rojas", "client")


class PackageChecks:

    def setUp(self):
        super().setUp()
        self.db.load_seed_data()
        self.service = self._service(ADMIN)

    def _service(self, session):
        return PackageService(PackageAdminRepository(self.db), DestinationRepository(self.db),
                              session, lambda: TODAY)

    def test_create_package_keeps_route_in_order(self):
        package = self.service.create_package("Río de la Plata", "Dos capitales.", "380.000",
                                              ["5", "2"])
        item = self.service.get_package(package.id)
        self.assertEqual((item.price, item.route, item.departures),
                         (380000, "Montevideo -> Buenos Aires", 0))

    def test_invalid_packages_are_rejected(self):
        cases = [("", "", 100, [1, 2]), ("Viaje", "", 0, [1, 2]), ("Viaje", "", "abc", [1, 2]),
                 ("Viaje", "", 100, []), ("Viaje", "", 100, [1]), ("Viaje", "", 100, [1, 1]),
                 ("Viaje", "", 100, ["uno", 2])]
        for name, description, price, route in cases:
            with self.subTest(name=name, price=price, route=route):
                with self.assertRaises(ValidationError):
                    self.service.create_package(name, description, price, route)

    def test_retired_or_missing_destination_cannot_be_used(self):
        with self.assertRaises(BusinessRuleError):  # Valparaíso is retired
            self.service.create_package("Puerto", "", 100000, [1, 4])
        with self.assertRaises(NotFoundError):
            self.service.create_package("Puerto", "", 100000, [1, 99])
        self.assertEqual(len(self.service.list_packages()), 3)  # nothing stored

    def test_duplicate_name_ignoring_case(self):
        with self.assertRaises(DuplicateError):
            self.service.create_package("ruta del vino", "", 100000, [1, 2])

    def test_schedule_departure_appears_in_the_catalog(self):
        departure_id = self.service.schedule_departure(3, "10-01-2027", "15-01-2027", "4")
        offer = PackageRepository(self.db).get_departure(departure_id)
        self.assertEqual((offer.start_date, offer.total_slots, offer.available_slots),
                         (date(2027, 1, 10), 4, 4))

    def test_departure_rules(self):
        cases = [("03-12-2026", "08-12-2026", 5, BusinessRuleError),   # starts today
                 ("10-01-2027", "09-01-2027", 5, ValidationError),     # ends before start
                 ("10-01-2027", "15-01-2027", 0, ValidationError),     # no slots
                 ("31-02-2027", "05-03-2027", 5, ValidationError),     # invalid date
                 ("10-03-2027", "15-03-2027", 5, DuplicateError)]      # seed: package 3
        for start, end, slots, error in cases:
            with self.subTest(start=start, end=end, slots=slots):
                with self.assertRaises(error):
                    self.service.schedule_departure(3, start, end, slots)

    def test_retired_package_cannot_get_departures_until_reactivated(self):
        self.service.retire_package(1)
        with self.assertRaises(BusinessRuleError):
            self.service.schedule_departure(1, "10-01-2027", "15-01-2027", 5)
        with self.assertRaises(BusinessRuleError):
            self.service.retire_package(1)
        self.service.reactivate_package(1)
        self.assertTrue(self.service.get_package(1).active)

    def test_client_cannot_prepare_the_offer(self):
        client = self._service(ANA)
        with self.assertRaises(PermissionDeniedError):
            client.create_package("Pirata", "", 1000, [1, 2])
        with self.assertRaises(PermissionDeniedError):
            client.schedule_departure(3, "10-01-2027", "15-01-2027", 5)
        with self.assertRaises(PermissionDeniedError):
            client.retire_package(1)


class SQLitePackageTest(PackageChecks, EngineTestCase):
    ENGINE = "sqlite"


class MySQLPackageTest(PackageChecks, EngineTestCase):
    ENGINE = "mysql"
