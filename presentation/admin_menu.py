from domain.reservation import IN_PROGRESS, COMPLETED
from domain.exceptions import ValidationError
from presentation.catalog_view import browse_offers
from presentation.console import ConsoleMenu, day, money
from presentation.destination_menu import DestinationMenu
from presentation.package_menu import PackageMenu
from presentation.trip_view import print_reservations, print_stages


class AdminMenu(ConsoleMenu):
    TITLE = "Viajes Aventura · Administración"
    EXIT_LABEL = "Cerrar sesión"

    def __init__(self, session, catalog, destinations, packages, trips, **console):
        super().__init__(**console)
        self._session = session
        self._catalog = catalog
        self._destinations = destinations
        self._packages = packages
        self._trips = trips

    def header(self):
        return f"Sesión: {self._session.full_name} ({self._session.role_name})"

    def options(self):
        return [
            ("Gestionar destinos", self._manage_destinations, False),
            ("Gestionar paquetes y salidas", self._manage_packages, False),
            ("Ver próximas salidas de paquetes", self._show_departures),
            ("Consultar reservas", self._show_reservations),
            ("Ver pasajeros y avance de una reserva", self._show_reservation),
            ("Registrar avance del viaje", self._record_stage),
            ("Pasajeros por paquete, período y estado", self._passenger_report),
        ]

    def _manage_destinations(self):
        DestinationMenu(self._destinations, **self._submenu_settings()).run()

    def _manage_packages(self):
        PackageMenu(self._packages, self._destinations, **self._submenu_settings()).run()

    def _show_departures(self):
        browse_offers(self._print, self._input, self._catalog,
                      self._catalog.upcoming_departures(), "No hay salidas programadas.")

    def _show_reservations(self):
        departure = self._input("Número de salida (Enter = todas): ")
        print_reservations(self._print, self._trips.list_reservations(departure))

    def _show_reservation(self):
        reservation, client, stages = self._trips.reservation_detail(
            self._input("Número de reserva: "))
        self._print(f"Reserva N° {reservation.reservation_id} · Cliente: {client} · "
                    f"{reservation.package_name} · {day(reservation.start_date)} al "
                    f"{day(reservation.end_date)} · {reservation.status_name}")
        self._print(f"Precio contratado: {money(reservation.unit_price)} por persona, "
                    f"total {money(reservation.total_cost)}")
        self._print(f"Teléfono de contacto: {reservation.contact_phone or 'sin registrar'}")
        print_stages(self._print, stages, numbered=True)

    def _record_stage(self):
        reservation_id = self._input("Número de reserva: ")
        reservation, client, stages = self._trips.reservation_detail(reservation_id)
        self._print(f"Reserva N° {reservation.reservation_id} · {client} · "
                    f"{reservation.package_name}")
        print_stages(self._print, stages, numbered=True)
        passenger = self._input("\nNúmero de pasajero (Enter = todos los pasajeros): ").strip()
        order = self._input("Número de etapa (orden en el itinerario): ")
        choice = self._input("Nuevo estado: 1 = en curso, 2 = completada: ").strip()
        statuses = {"1": IN_PROGRESS, "2": COMPLETED}
        if choice not in statuses:
            raise ValidationError("El estado debe ser 1 (en curso) o 2 (completada).")
        count = self._trips.record_stage(reservation.reservation_id, order, statuses[choice],
                                         passenger or None)
        self._print(f"Avance registrado para {count} pasajero(s), con fecha y responsable "
                    f"({self._session.full_name}).")

    def _passenger_report(self):
        self._print("Deja en blanco (Enter) los filtros que no quieras usar.")
        package = self._input("Id del paquete: ")
        date_from = self._input("Desde (DD-MM-AAAA): ")
        date_to = self._input("Hasta (DD-MM-AAAA): ")
        status = self._input("Estado (pendiente, viajando, finalizado): ")
        rows = self._trips.passenger_report(package, date_from, date_to, status)
        if not rows:
            self._print("No hay pasajeros con esos filtros.")
            return
        self._print(f"\n{'Pasajero':<18} {'RUT':<12} {'Res.':>4}  {'Cliente':<14} "
                    f"{'Paquete':<16} {'Inicio':<11} Estado")
        for row in rows:
            self._print(f"{row.passenger_name:<18} {row.document_id:<12} {row.reservation_id:>4}  "
                        f"{row.client_name:<14} {row.package_name:<16} "
                        f"{day(row.start_date):<11} {row.trip_status}")
        self._print(f"\nTotal: {len(rows)} pasajero(s).")
