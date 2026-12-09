from collections import namedtuple

from business.catalog_service import valid_id
from business.exceptions import BusinessRuleError, NoSlotsError, NotFoundError
from business.permissions import require_client
from domain.phone import ContactPhone
from domain.reservation import CANCELLED, Passenger, Reservation

ReservationGroups = namedtuple("ReservationGroups", "current history")


class ReservationService:
    def __init__(self, reservation_repository, catalog_service):
        self._repository = reservation_repository
        self._catalog = catalog_service

    def bookable_offer(self, session, departure_id):
        require_client(session)
        offer = self._catalog.get_offer(departure_id)
        if not offer.package_active:
            raise BusinessRuleError("Este paquete ya no se ofrece.")
        if offer.start_date <= self._catalog.today():
            raise BusinessRuleError("Esta salida ya comenzó; no se puede reservar.")
        if offer.available_slots < 1:
            raise NoSlotsError("Esta salida ya no tiene cupos.")
        return offer

    def prepare(self, session, departure_id, passengers, phone):
        offer = self.bookable_offer(session, departure_id)
        people = [Passenger(name, document) for name, document in passengers]
        country, number = phone
        reservation = Reservation(offer.departure_id, offer.price, people,
                                  ContactPhone(country, number))
        if offer.available_slots < len(people):
            raise NoSlotsError(
                f"No hay cupos suficientes: quedan {offer.available_slots} y pediste "
                f"{len(people)}."
            )
        return offer, reservation

    def book(self, session, departure_id, passengers, phone):
        _, reservation = self.prepare(session, departure_id, passengers, phone)
        reservation_id, available, repeated = self._repository.create(
            session.user_id, reservation
        )
        if repeated:
            raise BusinessRuleError(
                "Ya hay una reserva confirmada en esta salida para el RUT "
                f"{', '.join(repeated)}. Cada persona ocupa un solo cupo por salida."
            )
        if reservation_id is None:
            raise NoSlotsError(
                f"No hay cupos suficientes: quedan {available} y pediste "
                f"{len(reservation.passengers)}."
            )
        return self._repository.get(reservation_id)

    def my_reservations(self, session):
        require_client(session)
        return self._repository.list_by_user(session.user_id)

    def my_reservations_grouped(self, session):
        reservations = self.my_reservations(session)
        today = self._catalog.today()
        current = [item for item in reservations
                   if item.status != CANCELLED and item.end_date >= today]
        history = [item for item in reservations
                   if item.status == CANCELLED or item.end_date < today]
        return ReservationGroups(current, history)

    def get_own(self, session, reservation_id):
        require_client(session)
        reservation = self._repository.get(valid_id(reservation_id, "número de reserva"))
        if reservation is None or reservation.user_id != session.user_id:
            raise NotFoundError(f"No tienes una reserva con el número {reservation_id}.")
        return reservation

    def trip_progress(self, session, reservation_id):
        reservation = self.get_own(session, reservation_id)
        return reservation, self._repository.progress(reservation.reservation_id)

    def cancel(self, session, reservation_id):
        reservation = self.get_own(session, reservation_id)
        if reservation.status == CANCELLED:
            raise BusinessRuleError("La reserva ya estaba cancelada.")
        if reservation.start_date <= self._catalog.today():
            raise BusinessRuleError("No se puede cancelar un viaje que ya comenzó.")
        self._repository.cancel(reservation.reservation_id)
        return reservation
