"""Shared start-up (startup.py) and the service factory used by the console and the web."""

import unittest
from datetime import date, datetime
from unittest import mock

import config
from business.exceptions import PermissionDeniedError
from business.service_factory import build_services
from domain.exceptions import ViajesAventuraError
from domain.user import Session
from startup import NO_ADMIN, build_clock, prepare_admin
from tests.engines import EngineTestCase

ADMIN = Session(1, "Admin Agencia", "admin")
ANA = Session(2, "Ana Rojas", "client")


class ClockTest(unittest.TestCase):

    def test_without_app_today_the_real_clock_is_used(self):
        with mock.patch.object(config, "APP_TODAY", ""):
            self.assertEqual(build_clock(), datetime.now)

    def test_app_today_fixes_the_date(self):
        with mock.patch.object(config, "APP_TODAY", "2027-01-11"):
            self.assertEqual(build_clock()().date(), date(2027, 1, 11))

    def test_invalid_app_today_gives_a_clear_message(self):
        with mock.patch.object(config, "APP_TODAY", "11-01-2027"):
            with self.assertRaises(ViajesAventuraError) as caught:
                build_clock()
        self.assertIn("AAAA-MM-DD", str(caught.exception))


class FakeAuth:
    def __init__(self, has_admin, created=None):
        self._has_admin = has_admin
        self._created = created

    def has_admin(self):
        return self._has_admin

    def ensure_admin(self, full_name, email, password):
        return self._created


class PrepareAdminTest(unittest.TestCase):

    def test_admin_of_env_is_created_and_reported(self):
        created = mock.Mock(email="admin@agencia.test")
        messages = []
        with mock.patch.multiple(config, ADMIN_EMAIL="admin@agencia.test",
                                 ADMIN_PASSWORD="Clave2026"):
            prepare_admin(FakeAuth(False, created), messages.append)
        self.assertEqual(messages, ["Cuenta de administrador creada: admin@agencia.test"])

    def test_without_env_admin_an_existing_admin_is_enough(self):
        with mock.patch.multiple(config, ADMIN_EMAIL="", ADMIN_PASSWORD=""):
            prepare_admin(FakeAuth(True), print)  # no error

    def test_without_any_admin_the_program_does_not_start(self):
        with mock.patch.multiple(config, ADMIN_EMAIL="", ADMIN_PASSWORD=""):
            with self.assertRaises(ViajesAventuraError) as caught:
                prepare_admin(FakeAuth(False), print)
        self.assertEqual(str(caught.exception), NO_ADMIN)


class ServiceFactoryTest(EngineTestCase):
    ENGINE = "sqlite"

    def setUp(self):
        super().setUp()
        self.db.load_seed_data()

    def test_all_services_share_the_given_clock(self):
        services = build_services(self.db, ANA, clock=lambda: datetime(2026, 11, 25, 9, 0))
        self.assertEqual(services.catalog.today(), date(2026, 11, 25))
        # Same rule as the console: Ana's trip of 20-27 Nov is still current that day.
        groups = services.reservations.my_reservations_grouped(ANA)
        self.assertEqual([item.reservation_id for item in groups.current], [1])

    def test_services_still_check_the_role(self):
        services = build_services(self.db, ANA)
        with self.assertRaises(PermissionDeniedError):
            services.trips.list_reservations()
        admin_services = build_services(self.db, ADMIN)
        self.assertTrue(admin_services.trips.list_reservations())


if __name__ == "__main__":
    unittest.main()
