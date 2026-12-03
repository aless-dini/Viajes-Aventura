"""Reservation, its passengers and the read models used to show them (Hito 3)."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from domain.exceptions import ValidationError
from domain.validation import clean_text

DOCUMENT_PATTERN = re.compile(r"^[0-9A-Z\-]+$")

CONFIRMED = "confirmed"
CANCELLED = "cancelled"
STATUS_NAMES = {CONFIRMED: "Confirmada", CANCELLED: "Cancelada"}

# Stage of one passenger in one stop. Pending has no row in the database.
PENDING = None
IN_PROGRESS = "in_progress"
COMPLETED = "completed"
STAGE_NAMES = {PENDING: "pendiente", IN_PROGRESS: "en curso", COMPLETED: "completada"}

# Trip status of a passenger, computed from the stages.
TRIP_PENDING = "pendiente"
TRIP_TRAVELLING = "viajando"
TRIP_FINISHED = "finalizado"
TRIP_STATUSES = (TRIP_PENDING, TRIP_TRAVELLING, TRIP_FINISHED)


def check_stage_change(current, new, previous_completed):
    """Rule of the trip progress: stages only move forward and in visit order.

    pending -> in progress -> completed (pending -> completed is allowed too,
    for a short stop). A stage cannot start while an earlier stop is not completed.
    """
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
    """A person who travels. Each passenger uses one slot."""

    def __init__(self, full_name, document_id):
        self.full_name = clean_text(full_name, "nombre del pasajero", 120, min_length=3)
        self.document_id = self.normalize_document(document_id)

    @staticmethod
    def normalize_document(value):
        """RUT or passport: dots removed, letters in upper case (12.345.678-k -> 12345678-K)."""
        text = str(value or "").strip().upper().replace(".", "").replace(" ", "")
        if not 5 <= len(text) <= 20 or not DOCUMENT_PATTERN.match(text):
            raise ValidationError(
                "El documento debe tener entre 5 y 20 caracteres (números, letras y guion)."
            )
        return text


class Reservation:
    """A booking of one departure for one or more passengers.

    unit_price is copied from the package when booking, so the contracted
    conditions never change afterwards.
    """

    MAX_PASSENGERS = 10

    def __init__(self, departure_id, unit_price, passengers):
        if not passengers:
            raise ValidationError("La reserva debe tener al menos un pasajero.")
        if len(passengers) > self.MAX_PASSENGERS:
            raise ValidationError(
                f"Una reserva admite como máximo {self.MAX_PASSENGERS} pasajeros."
            )
        documents = [passenger.document_id for passenger in passengers]
        if len(set(documents)) != len(documents):
            raise ValidationError("Hay pasajeros con el mismo documento.")
        if not isinstance(unit_price, int) or unit_price <= 0:
            raise ValidationError("El precio de la reserva no es válido.")
        self.departure_id = departure_id
        self.unit_price = unit_price
        self.passengers = list(passengers)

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

    @property
    def status_name(self):
        return STATUS_NAMES[self.status]


@dataclass(frozen=True)
class StageStatus:
    """Where one passenger is in one stop of the itinerary, with its history:
    when each change happened and who recorded it."""

    passenger_name: str
    document_id: str
    visit_order: int
    destination: str
    status: Optional[str]  # None = pending, 'in_progress', 'completed'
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
    """One passenger of a confirmed reservation, for the agency report."""

    passenger_name: str
    document_id: str
    reservation_id: int
    client_name: str
    package_name: str
    start_date: date
    end_date: date
    trip_status: str
