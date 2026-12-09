import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from domain.exceptions import ValidationError
from domain.phone import ContactPhone
from domain.validation import clean_name

RUT_PATTERN = re.compile(r"^[0-9]{8}[0-9K]$")
RUT_FORMAT_ERROR = (
    "El RUT debe tener 8 dígitos seguidos del dígito verificador, sin puntos ni guion "
    "(por ejemplo 123456785)."
)

CONFIRMED = "confirmed"
CANCELLED = "cancelled"
STATUS_NAMES = {CONFIRMED: "Confirmada", CANCELLED: "Cancelada"}

PENDING = None
IN_PROGRESS = "in_progress"
COMPLETED = "completed"
STAGE_NAMES = {PENDING: "pendiente", IN_PROGRESS: "en curso", COMPLETED: "completada"}

TRIP_PENDING = "pendiente"
TRIP_TRAVELLING = "viajando"
TRIP_FINISHED = "finalizado"
TRIP_STATUSES = (TRIP_PENDING, TRIP_TRAVELLING, TRIP_FINISHED)


def check_stage_change(current, new, previous_completed):
    if new not in (IN_PROGRESS, COMPLETED):
        raise ValidationError("El estado de la etapa debe ser en curso o completada.")
    if current == COMPLETED:
        raise ValidationError("La etapa ya está completada.")
    if current == new:
        raise ValidationError("La etapa ya está en curso.")
    if current == PENDING and not previous_completed:
        raise ValidationError("Primero hay que completar las etapas anteriores del itinerario.")


def trip_status(completed_stages, started_stages, total_stages):
    if started_stages == 0:
        return TRIP_PENDING
    if completed_stages == total_stages:
        return TRIP_FINISHED
    return TRIP_TRAVELLING


class Passenger:
    def __init__(self, full_name, document_id):
        self.full_name = clean_name(full_name, "nombre del pasajero")
        self.document_id = self.normalize_document(document_id)

    @staticmethod
    def normalize_document(value):
        text = str(value or "").strip().upper()
        if not RUT_PATTERN.match(text):
            raise ValidationError(RUT_FORMAT_ERROR)
        if text[-1] != rut_check_digit(text[:-1]):
            raise ValidationError(f"El dígito verificador del RUT {text} no es correcto.")
        return text


def rut_check_digit(digits):
    total = sum(int(digit) * (2 + index % 6) for index, digit in enumerate(reversed(digits)))
    rest = 11 - total % 11
    return {11: "0", 10: "K"}.get(rest, str(rest))


class Reservation:
    MAX_PASSENGERS = 10

    def __init__(self, departure_id, unit_price, passengers, contact_phone):
        if not isinstance(contact_phone, ContactPhone):
            raise ValidationError("La reserva necesita un teléfono de contacto.")
        if not passengers:
            raise ValidationError("La reserva debe tener al menos un pasajero.")
        if len(passengers) > self.MAX_PASSENGERS:
            raise ValidationError(
                f"Una reserva admite como máximo {self.MAX_PASSENGERS} pasajeros."
            )
        documents = [passenger.document_id for passenger in passengers]
        if len(set(documents)) != len(documents):
            raise ValidationError("Hay dos pasajeros con el mismo RUT.")
        if not isinstance(unit_price, int) or unit_price <= 0:
            raise ValidationError("El precio de la reserva no es válido.")
        self.departure_id = departure_id
        self.unit_price = unit_price
        self.passengers = list(passengers)
        self.contact_phone = contact_phone

    @property
    def total_cost(self):
        return self.unit_price * len(self.passengers)


@dataclass(frozen=True)
class ReservationSummary:
    reservation_id: int
    user_id: int
    departure_id: int
    package_name: str
    start_date: date
    end_date: date
    passengers: int
    unit_price: int
    total_cost: int
    status: str
    created_at: datetime
    contact_phone: str = ""

    @property
    def status_name(self):
        return STATUS_NAMES[self.status]


@dataclass(frozen=True)
class StageStatus:
    passenger_name: str
    document_id: str
    visit_order: int
    destination: str
    status: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    started_by: Optional[str] = None
    completed_by: Optional[str] = None
    passenger_id: Optional[int] = None
    stop_id: Optional[int] = None

    @property
    def status_name(self):
        return STAGE_NAMES[self.status]


@dataclass(frozen=True)
class PassengerReportRow:
    passenger_name: str
    document_id: str
    reservation_id: int
    client_name: str
    package_name: str
    start_date: date
    end_date: date
    trip_status: str
