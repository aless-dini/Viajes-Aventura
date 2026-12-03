"""The agency follows each trip: reservations, stage progress and passenger report (Hito 3)."""

from datetime import datetime

from business.catalog_service import valid_id
from business.exceptions import BusinessRuleError, NotFoundError
from business.permissions import require_admin
from domain.exceptions import ValidationError
from domain.package import Departure
from domain.reservation import (CANCELLED, COMPLETED, TRIP_STATUSES, check_stage_change)


class TripService:
    """Administrator use cases. Every method checks the session first (RF03)."""

    def __init__(self, reservation_repository, session, clock=datetime.now):
        self._repository = reservation_repository
        self._session = session
        self._clock = clock

    def list_reservations(self, departure_id=None):
        require_admin(self._session)
        if departure_id is not None and str(departure_id).strip():
            return self._repository.list_all(valid_id(departure_id, "número de salida"))
        return self._repository.list_all()

    def reservation_detail(self, reservation_id):
        """(reservation, client name, stages) of any reservation."""
        require_admin(self._session)
        reservation = self._repository.get(valid_id(reservation_id, "número de reserva"))
        if reservation is None:
            raise NotFoundError(f"No existe la reserva {reservation_id}.")
        return (reservation, self._repository.client_name(reservation.user_id),
                self._repository.progress(reservation.reservation_id))

    def record_stage(self, reservation_id, visit_order, new_status, passenger_number=None):
        """Record that one passenger (or all, when passenger_number is None) started
        or completed one stop. Every change keeps its date and who recorded it."""
        reservation, _, stages = self.reservation_detail(reservation_id)
        if reservation.status == CANCELLED:
            raise BusinessRuleError("La reserva está cancelada; no tiene avance que registrar.")
        today = self._clock().date()
        if today < reservation.start_date:
            raise BusinessRuleError(
                "El viaje aún no comienza (sale el "
                f"{reservation.start_date.strftime('%d-%m-%Y')}); no se puede registrar avance."
            )
        order = valid_id(visit_order, "número de etapa")
        passengers = list(dict.fromkeys(stage.passenger_id for stage in stages))
        if passenger_number is not None:
            index = valid_id(passenger_number, "número de pasajero")
            if index > len(passengers):
                raise ValidationError(f"La reserva tiene {len(passengers)} pasajero(s).")
            passengers = [passengers[index - 1]]

        now = self._clock()
        changes = []
        for passenger_id in passengers:
            own = [stage for stage in stages if stage.passenger_id == passenger_id]
            stage = next((item for item in own if item.visit_order == order), None)
            if stage is None:
                raise ValidationError(f"El itinerario no tiene la etapa {order}.")
            previous_completed = all(item.status == COMPLETED
                                     for item in own if item.visit_order < order)
            try:
                check_stage_change(stage.status, new_status, previous_completed)
            except ValidationError as error:
                raise ValidationError(f"{stage.passenger_name}: {error}") from None
            if stage.started_at is not None and now < stage.started_at:
                raise ValidationError("La fecha de término no puede ser anterior al inicio.")
            changes.append((passenger_id, stage.stop_id, stage.status, new_status))
        self._repository.record_stages(changes, now, self._session.user_id)
        return len(changes)

    def passenger_report(self, package_id=None, date_from=None, date_to=None, status=None):
        """Passengers by package, period and trip status. Empty filters are ignored."""
        require_admin(self._session)
        package = valid_id(package_id, "id del paquete") if _filled(package_id) else None
        start = Departure.parse_date(date_from, "fecha desde") if _filled(date_from) else None
        end = Departure.parse_date(date_to, "fecha hasta") if _filled(date_to) else None
        if start and end and end < start:
            raise ValidationError("La fecha hasta debe ser igual o posterior a la fecha desde.")
        wanted = str(status or "").strip().lower() or None
        if wanted is not None and wanted not in TRIP_STATUSES:
            raise ValidationError(f"El estado debe ser: {', '.join(TRIP_STATUSES)}.")
        rows = self._repository.passenger_report(package, start, end)
        return [row for row in rows if wanted is None or row.trip_status == wanted]


def _filled(value):
    return value is not None and str(value).strip() != ""
