"""Client menu: browse packages, book, follow the trip and cancel."""

from domain.exceptions import ValidationError
from domain.reservation import CANCELLED, Reservation
from presentation.catalog_view import browse_offers, print_offer_detail, print_offers
from presentation.console import ConsoleMenu, day, money
from presentation.destination_menu import print_destinations
from presentation.trip_view import print_reservations, print_stages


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
        offer = self._catalog.get_offer(departure_id)  # fails early if it does not exist
        print_offer_detail(self._print, offer)  # what is being bought, before the passengers
        count = self._ask_passenger_count()
        passengers = []
        for number in range(1, count + 1):
            self._print(f"\nPasajero {number}")
            passengers.append((self._input("   Nombre completo: "),
                               self._input("   RUT o pasaporte: ")))
        _, reservation = self._reservations.prepare(self._session, offer.departure_id, passengers)
        self._print(f"\n{offer.package_name} · {day(offer.start_date)} al {day(offer.end_date)}")
        self._print(f"{len(passengers)} pasajero(s) x {money(reservation.unit_price)} = "
                    f"{money(reservation.total_cost)}")
        if not self._confirm("¿Confirmas la reserva?"):
            self._print("Reserva no realizada.")
            return
        summary = self._reservations.book(self._session, offer.departure_id, passengers)
        self._print(f"Reserva N° {summary.reservation_id} confirmada. "
                    f"Total: {money(summary.total_cost)}.")

    def _ask_passenger_count(self):
        text = self._input(f"Cantidad de pasajeros (1 a {Reservation.MAX_PASSENGERS}): ").strip()
        if not text.isdigit() or not 1 <= int(text) <= Reservation.MAX_PASSENGERS:
            raise ValidationError(
                f"La cantidad de pasajeros debe ser un número entre 1 y "
                f"{Reservation.MAX_PASSENGERS}."
            )
        return int(text)

    def _show_my_reservations(self):
        reservations = self._reservations.my_reservations(self._session)
        if not reservations:
            self._print("Todavía no tienes reservas.")
            return
        today = self._catalog.today()
        current = [item for item in reservations
                   if item.status != CANCELLED and item.end_date >= today]
        history = [item for item in reservations if item not in current]
        self._print("Vigentes (próximas y en curso):")
        print_reservations(self._print, current, "   No tienes viajes vigentes.")
        self._print("\nHistorial (viajes terminados y reservas canceladas):")
        print_reservations(self._print, history, "   Sin viajes anteriores.")

    def _show_progress(self):
        reservation, stages = self._reservations.trip_progress(
            self._session, self._input("Número de reserva: ")
        )
        self._print(f"Reserva N° {reservation.reservation_id} · {reservation.package_name} · "
                    f"{day(reservation.start_date)} al {day(reservation.end_date)} · "
                    f"{reservation.status_name}")
        self._print(f"Precio contratado: {money(reservation.unit_price)} por persona, "
                    f"total {money(reservation.total_cost)}")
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
