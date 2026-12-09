from domain.exceptions import ValidationError
from domain.phone import COUNTRIES, COUNTRIES_BY_CODE, DEFAULT_COUNTRY
from domain.reservation import Reservation
from presentation.catalog_view import browse_offers, print_offer_detail, print_offers
from presentation.console import ConsoleMenu, day, money
from presentation.destination_menu import print_destinations
from presentation.trip_view import print_reservations, print_stages

RUT_PROMPT = "   RUT (8 dígitos y verificador, sin puntos ni guion): "


class ClientMenu(ConsoleMenu):
    TITLE = "Viajes Aventura · Cliente"
    EXIT_LABEL = "Cerrar sesión"

    def __init__(self, session, catalog, reservations, destinations, **console):
        super().__init__(**console)
        self._session = session
        self._catalog = catalog
        self._reservations = reservations
        self._destinations = destinations

    def header(self):
        return f"Sesión: {self._session.full_name} ({self._session.role_name})"

    def options(self):
        return [
            ("Ver paquetes disponibles", self._show_offers),
            ("Reservar un paquete", self._book),
            ("Mis reservas", self._show_my_reservations),
            ("Ver pasajeros, avance e historial de una reserva", self._show_progress),
            ("Cancelar una reserva", self._cancel),
            ("Ver destinos", self._show_destinations),
        ]

    def _show_offers(self):
        browse_offers(self._print, self._input, self._catalog,
                      self._catalog.available_departures())

    def _book(self):
        if not print_offers(self._print, self._catalog.available_departures()):
            return
        departure_id = self._input("\nNúmero de salida a reservar: ")
        offer = self._reservations.bookable_offer(self._session, departure_id)
        print_offer_detail(self._print, offer)
        count = self._ask_passenger_count(offer.available_slots)
        passengers = []
        for number in range(1, count + 1):
            self._print(f"\nPasajero {number}")
            passengers.append((self._input("   Nombre completo: "),
                               self._input(RUT_PROMPT)))
        phone = self._ask_phone()
        _, reservation = self._reservations.prepare(self._session, offer.departure_id,
                                                    passengers, phone)
        self._print(f"\n{offer.package_name} · {day(offer.start_date)} al {day(offer.end_date)}")
        self._print(f"{len(passengers)} pasajero(s) x {money(reservation.unit_price)} = "
                    f"{money(reservation.total_cost)}")
        self._print(f"Teléfono de contacto: {reservation.contact_phone}")
        if not self._confirm("¿Confirmas la reserva?"):
            self._print("Reserva no realizada.")
            return
        summary = self._reservations.book(self._session, offer.departure_id, passengers, phone)
        self._print(f"Reserva N° {summary.reservation_id} confirmada. "
                    f"Total: {money(summary.total_cost)}.")

    def _ask_passenger_count(self, available):
        upper = max(1, min(Reservation.MAX_PASSENGERS, available))
        text = self._input(f"Cantidad de pasajeros (1 a {upper}): ").strip()
        if text not in {str(number) for number in range(1, upper + 1)}:
            raise ValidationError(f"La cantidad de pasajeros debe ser un número entre 1 y {upper}.")
        return int(text)

    def _ask_phone(self):
        self._print("\nTeléfono de contacto")
        for number, country in enumerate(COUNTRIES, start=1):
            self._print(f"   {number:>2}. {country.name} (+{country.prefix})")
        choice = self._input("   País (Enter = Chile): ").strip()
        if not choice:
            country = COUNTRIES_BY_CODE[DEFAULT_COUNTRY]
        elif choice in {str(number) for number in range(1, len(COUNTRIES) + 1)}:
            country = COUNTRIES[int(choice) - 1]
        else:
            raise ValidationError(f"El país debe ser un número entre 1 y {len(COUNTRIES)}.")
        number = self._input(f"   Número, sin el +{country.prefix} (solo dígitos): ")
        return country.code, number

    def _show_my_reservations(self):
        groups = self._reservations.my_reservations_grouped(self._session)
        if not groups.current and not groups.history:
            self._print("Todavía no tienes reservas.")
            return
        self._print("Vigentes (próximas y en curso):")
        print_reservations(self._print, groups.current, "   No tienes viajes vigentes.")
        self._print("\nHistorial (viajes terminados y reservas canceladas):")
        print_reservations(self._print, groups.history, "   Sin viajes anteriores.")

    def _show_progress(self):
        reservation, stages = self._reservations.trip_progress(
            self._session, self._input("Número de reserva: ")
        )
        self._print(f"Reserva N° {reservation.reservation_id} · {reservation.package_name} · "
                    f"{day(reservation.start_date)} al {day(reservation.end_date)} · "
                    f"{reservation.status_name}")
        self._print(f"Precio contratado: {money(reservation.unit_price)} por persona, "
                    f"total {money(reservation.total_cost)}")
        self._print(f"Teléfono de contacto: {reservation.contact_phone or 'sin registrar'}")
        print_stages(self._print, stages)

    def _cancel(self):
        reservation = self._reservations.get_own(self._session, self._input("Número de reserva: "))
        if not self._confirm(f"¿Cancelar la reserva N° {reservation.reservation_id} "
                             f"({reservation.package_name})?"):
            self._print("La reserva sigue vigente.")
            return
        self._reservations.cancel(self._session, reservation.reservation_id)
        self._print("Reserva cancelada. Sus cupos quedaron libres.")

    def _show_destinations(self):
        print_destinations(self._print, self._destinations.list_destinations())
