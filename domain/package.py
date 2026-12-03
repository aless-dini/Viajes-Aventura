"""Package and departure entities (Hito 2: packages with destinations and dates)."""

from datetime import date

from domain.exceptions import ValidationError
from domain.validation import clean_text


class Package:
    """A route of destinations in a fixed order, sold at a fixed price per person.

    The price never changes after the package is created (business rule), so
    it has no setter. A package is never deleted: it is retired (active = False).
    """

    NAME_MAX = 80
    DESCRIPTION_MAX = 500
    PRICE_MAX = 50_000_000
    MIN_STOPS = 2  # RF08: a package is a route, at least two destinations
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
        """Destinations in visit order (the first one is visited first)."""
        return tuple(self.__destination_ids)

    @property
    def active(self):
        return self.__active

    @classmethod
    def _valid_description(cls, value):
        text = (value or "").strip()
        if len(text) > cls.DESCRIPTION_MAX:
            raise ValidationError(
                f"La descripción no puede superar los {cls.DESCRIPTION_MAX} caracteres."
            )
        return text or None

    @classmethod
    def _valid_price(cls, value):
        text = str(value).strip().replace(".", "").replace("$", "")
        if not text.isdigit() or not 0 < int(text) <= cls.PRICE_MAX:
            raise ValidationError(
                "El precio debe ser un número entero de pesos mayor que 0 "
                f"y menor o igual a {cls.PRICE_MAX:,}.".replace(",", ".")
            )
        return int(text)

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
    """One date on which a package is offered, with its own slots."""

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
        if not text.isdigit() or not 1 <= int(text) <= self.MAX_SLOTS:
            raise ValidationError(
                f"Los cupos deben ser un número entre 1 y {self.MAX_SLOTS}."
            )
        self.total_slots = int(text)

    @staticmethod
    def parse_date(value, field):
        """Accept a date or text as DD-MM-AAAA (as shown on screen) or AAAA-MM-DD."""
        if isinstance(value, date):
            return value
        text = str(value or "").strip()
        try:
            if len(text) == 10 and text[2] == "-" and text[5] == "-":
                day_, month, year = text.split("-")
                return date(int(year), int(month), int(day_))
            return date.fromisoformat(text)
        except (ValueError, IndexError):
            raise ValidationError(
                f"La {field} no es válida. Usa el formato DD-MM-AAAA, por ejemplo 15-03-2027."
            ) from None
