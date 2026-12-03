"""First screen: log in or register. After login it opens the menu of the user's role."""

from datetime import datetime

from business.catalog_service import CatalogService
from business.destination_service import DestinationService
from business.package_service import PackageService
from business.reservation_service import ReservationService
from business.trip_service import TripService
from persistence.destination_repository import DestinationRepository
from persistence.package_repository import PackageAdminRepository, PackageRepository
from persistence.reservation_repository import ReservationRepository
from presentation.admin_menu import AdminMenu
from presentation.client_menu import ClientMenu
from presentation.console import ConsoleMenu


class StartMenu(ConsoleMenu):

    TITLE = "Bienvenido a Viajes Aventura"
    EXIT_LABEL = "Salir"

    def __init__(self, database, auth_service, clock=datetime.now, **console):
        super().__init__(**console)
        self._db = database
        self._auth = auth_service
        self._clock = clock

    def options(self):
        return [
            ("Iniciar sesión", self._login),
            ("Registrarme como cliente", self._register),
        ]

    def _login(self):
        email = self._input("Correo: ")
        password = self._read_password("Contraseña: ")
        session = self._auth.login(email, password)
        self.menu_for(session).run()
        self._clear()
        self._print(f"Sesión cerrada. Hasta pronto, {session.full_name}.")

    def _register(self):
        full_name = self._input("Nombre completo: ")
        email = self._input("Correo: ")
        self._print("La contraseña debe tener al menos 8 caracteres, con letras y números.")
        password = self._read_password("Contraseña: ")
        confirmation = self._read_password("Repite la contraseña: ")
        user = self._auth.register_client(full_name, email, password, confirmation)
        self._print(f"Cuenta creada para {user.email}. Ya puedes iniciar sesión.")

    def menu_for(self, session):
        """Build the menu of the role, with services that know who is logged in."""
        today = lambda: self._clock().date()  # noqa: E731
        catalog = CatalogService(PackageRepository(self._db), today=today)
        destination_repository = DestinationRepository(self._db)
        destinations = DestinationService(destination_repository, session)
        reservation_repository = ReservationRepository(self._db)
        settings = self._submenu_settings()
        if session.is_admin:
            packages = PackageService(PackageAdminRepository(self._db), destination_repository,
                                      session, today)
            trips = TripService(reservation_repository, session, self._clock)
            return AdminMenu(session, catalog, destinations, packages, trips, **settings)
        reservations = ReservationService(reservation_repository, catalog)
        return ClientMenu(session, catalog, reservations, destinations, **settings)
