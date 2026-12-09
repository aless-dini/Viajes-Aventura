import re
from datetime import date

from business.exceptions import NotFoundError
from domain.exceptions import ValidationError

ID_PATTERN = re.compile(r"^[0-9]+$")
MAX_ID = 2_147_483_647


class CatalogService:
    def __init__(self, package_repository, today=date.today):
        self._repository = package_repository
        self._today = today

    def available_departures(self):
        return [
            offer for offer in self._repository.list_departures_after(self._today())
            if offer.package_active and offer.available_slots > 0
        ]

    def upcoming_departures(self):
        return self._repository.list_departures_after(self._today())

    def get_offer(self, departure_id):
        offer = self._repository.get_departure(valid_id(departure_id, "número de salida"))
        if offer is None:
            raise NotFoundError(f"No existe la salida {departure_id}.")
        return offer

    def today(self):
        return self._today()


def valid_id(value, field="id"):
    text = str(value if value is not None else "").strip()
    if not ID_PATTERN.match(text):
        raise ValidationError(f"El {field} debe ser un número entero, escrito solo con dígitos.")
    number = int(text)
    if number < 1:
        raise ValidationError(f"El {field} debe ser un número mayor que 0.")
    if number > MAX_ID:
        raise NotFoundError(f"No existe el {field} {number}.")
    return number
