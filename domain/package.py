import re
from datetime import date

from domain.exceptions import ValidationError
from domain.validation import clean_description, clean_text

PLAIN_NUMBER = re.compile(r"^[0-9]+$")
GROUPED_NUMBER = re.compile(r"^[0-9]{1,3}(?:\.[0-9]{3})+$")
DAY_FIRST = re.compile(r"^([0-9]{2})-([0-9]{2})-([0-9]{4})$")
YEAR_FIRST = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})$")


class Package:
    NAME_MAX = 80
    DESCRIPTION_MAX = 500
    PRICE_MAX = 50_000_000
    MIN_STOPS = 2
    MAX_STOPS = 10

    def __init__(self, name, description, price, destination_ids, active=True, package_id=None):
        self.__id = package_id
        self.__name = clean_text(name, "nombre del paquete", self.NAME_MAX, min_length=3)
        self.__description = self._valid_description(description)
        self.__price = self._valid_price(price)
        self.__destination_ids = self._valid_route(destination_ids)
        self.__active = bool(active)

    @property
    def id(self):
        return self.__id

    def assign_id(self, package_id):
        if self.__id is not None:
            raise ValidationError("El paquete ya tiene un identificador.")
        self.__id = package_id

    @property
    def name(self):
        return self.__name

    @property
    def description(self):
        return self.__description

    @property
    def price(self):
        return self.__price

    @property
    def destination_ids(self):
        return tuple(self.__destination_ids)

    @property
    def active(self):
        return self.__active

    @classmethod
    def _valid_description(cls, value):
        return clean_description(value, cls.DESCRIPTION_MAX)

    @classmethod
    def _valid_price(cls, value):
        text = str(value).strip()
        if text.startswith("$"):
            text = text[1:].strip()
        valid = PLAIN_NUMBER.match(text) or GROUPED_NUMBER.match(text)
        number = int(text.replace(".", "")) if valid else 0
        if not 0 < number <= cls.PRICE_MAX:
            raise ValidationError(
                "El precio debe ser un número entero de pesos mayor que 0 "
                f"y menor o igual a {cls.PRICE_MAX:,}, sin decimales "
                "(por ejemplo 450000 o 450.000).".replace(",", ".")
            )
        return number

    @classmethod
    def _valid_route(cls, destination_ids):
        ids = list(destination_ids)
        if len(ids) < cls.MIN_STOPS:
            raise ValidationError(
                f"El paquete debe tener al menos {cls.MIN_STOPS} destinos en su itinerario."
            )
        if len(ids) > cls.MAX_STOPS:
            raise ValidationError(f"Un paquete admite como máximo {cls.MAX_STOPS} destinos.")
        if len(set(ids)) != len(ids):
            raise ValidationError("El itinerario no puede repetir un destino.")
        return ids


class Departure:
    MAX_SLOTS = 60
    MAX_DAYS = 60

    def __init__(self, package_id, start_date, end_date, total_slots):
        self.package_id = package_id
        self.start_date = self.parse_date(start_date, "fecha de inicio")
        self.end_date = self.parse_date(end_date, "fecha de término")
        if self.end_date <= self.start_date:
            raise ValidationError("La fecha de término debe ser posterior a la de inicio.")
        if (self.end_date - self.start_date).days > self.MAX_DAYS:
            raise ValidationError(f"Un viaje no puede durar más de {self.MAX_DAYS} días.")
        text = str(total_slots).strip()
        if not PLAIN_NUMBER.match(text) or not 1 <= int(text) <= self.MAX_SLOTS:
            raise ValidationError(
                f"Los cupos deben ser un número entre 1 y {self.MAX_SLOTS}."
            )
        self.total_slots = int(text)

    @staticmethod
    def parse_date(value, field):
        if isinstance(value, date):
            return value
        text = str(value or "").strip()
        day_first = DAY_FIRST.match(text)
        year_first = YEAR_FIRST.match(text)
        try:
            if day_first:
                day_, month, year = day_first.groups()
            elif year_first:
                year, month, day_ = year_first.groups()
            else:
                raise ValueError(text)
            if int(year) < 1900:
                raise ValueError(text)
            return date(int(year), int(month), int(day_))
        except ValueError:
            raise ValidationError(
                f"La {field} no es válida. Usa el formato DD-MM-AAAA, por ejemplo 15-03-2027."
            ) from None
