"""SQL for reservations, passengers and trip progress (Hito 3)."""

from domain.reservation import (CANCELLED, COMPLETED, CONFIRMED, IN_PROGRESS,
                                PassengerReportRow, ReservationSummary, StageStatus, trip_status)
from persistence.converters import to_date, to_datetime, to_db_datetime
from persistence.database import IntegrityViolation
from persistence.package_repository import AVAILABLE_SLOTS

SUMMARY_SELECT = """
    SELECT r.id, r.user_id, r.departure_id, pk.name, d.start_date, d.end_date,
           (SELECT COUNT(*) FROM passengers p WHERE p.reservation_id = r.id),
           r.unit_price, r.total_cost, r.status, r.created_at
    FROM reservations r
    JOIN departures d ON d.id = r.departure_id
    JOIN packages pk ON pk.id = d.package_id
"""


class ReservationRepository:

    def __init__(self, database):
        self._db = database

    def create(self, user_id, reservation):
        """Store the reservation and its passengers in one transaction.

        The departure is locked while the free slots and the passengers already
        booked are checked, so the checks and the insert cannot be split by
        another booking.
        Returns (reservation_id, free_slots, repeated_documents). reservation_id
        is None when the booking breaks a rule, and then nothing is stored.
        """
        documents = [passenger.document_id for passenger in reservation.passengers]
        with self._db.connect() as connection:
            connection.lock_for_update("departures", reservation.departure_id)
            row = connection.execute(
                f"SELECT {AVAILABLE_SLOTS} FROM departures d WHERE d.id = ?",
                (reservation.departure_id,),
            ).fetchone()
            available = int(row[0]) if row else 0
            # A person can travel only once on the same departure (Sprint 3 fix).
            placeholders = ", ".join("?" for _ in documents)
            repeated = [found for (found,) in connection.execute(
                "SELECT p.document_id FROM passengers p "
                "JOIN reservations r ON r.id = p.reservation_id "
                f"WHERE r.departure_id = ? AND r.status = ? AND p.document_id IN ({placeholders}) "
                "ORDER BY p.document_id",
                (reservation.departure_id, CONFIRMED, *documents),
            ).fetchall()]
            if repeated or available < len(reservation.passengers):
                return None, available, repeated
            cursor = connection.execute(
                "INSERT INTO reservations (user_id, departure_id, unit_price, total_cost, status) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, reservation.departure_id, reservation.unit_price,
                 reservation.total_cost, CONFIRMED),
            )
            reservation_id = cursor.lastrowid
            for passenger in reservation.passengers:
                connection.execute(
                    "INSERT INTO passengers (reservation_id, full_name, document_id) "
                    "VALUES (?, ?, ?)",
                    (reservation_id, passenger.full_name, passenger.document_id),
                )
        return reservation_id, available, []

    def get(self, reservation_id):
        with self._db.connect() as connection:
            row = connection.execute(
                SUMMARY_SELECT + " WHERE r.id = ?", (reservation_id,)
            ).fetchone()
        return self._to_summary(row) if row else None

    def list_by_user(self, user_id):
        with self._db.connect() as connection:
            rows = connection.execute(
                SUMMARY_SELECT + " WHERE r.user_id = ? ORDER BY d.start_date DESC, r.id DESC",
                (user_id,),
            ).fetchall()
        return [self._to_summary(row) for row in rows]

    def list_all(self, departure_id=None):
        """Every reservation (administrator), optionally of one departure."""
        sql, params = SUMMARY_SELECT, ()
        if departure_id is not None:
            sql, params = sql + " WHERE r.departure_id = ?", (departure_id,)
        with self._db.connect() as connection:
            rows = connection.execute(
                sql + " ORDER BY d.start_date DESC, r.id DESC", params
            ).fetchall()
        return [self._to_summary(row) for row in rows]

    def client_name(self, user_id):
        with self._db.connect() as connection:
            row = connection.execute(
                "SELECT full_name FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return row[0] if row else "-"

    def cancel(self, reservation_id):
        with self._db.connect() as connection:
            connection.execute(
                "UPDATE reservations SET status = ? WHERE id = ? AND status = ?",
                (CANCELLED, reservation_id, CONFIRMED),
            )

    def progress(self, reservation_id):
        """Every passenger of the reservation crossed with every stop of the itinerary,
        with the date and the person of each recorded change."""
        with self._db.connect() as connection:
            rows = connection.execute(
                "SELECT p.full_name, p.document_id, s.visit_order, ds.name, "
                "       sp.status, sp.started_at, sp.completed_at, "
                "       us.full_name, uc.full_name, p.id, s.id "
                "FROM passengers p "
                "JOIN reservations r ON r.id = p.reservation_id "
                "JOIN departures d ON d.id = r.departure_id "
                "JOIN itinerary_stops s ON s.package_id = d.package_id "
                "JOIN destinations ds ON ds.id = s.destination_id "
                "LEFT JOIN stage_progress sp "
                "       ON sp.passenger_id = p.id AND sp.itinerary_stop_id = s.id "
                "LEFT JOIN users us ON us.id = sp.recorded_by "
                "LEFT JOIN users uc ON uc.id = sp.completed_by "
                "WHERE r.id = ? ORDER BY p.id, s.visit_order",
                (reservation_id,),
            ).fetchall()
        return [
            StageStatus(name, document, int(order), destination, status,
                        to_datetime(started), to_datetime(completed),
                        started_by, completed_by, int(passenger_id), int(stop_id))
            for (name, document, order, destination, status, started, completed,
                 started_by, completed_by, passenger_id, stop_id) in rows
        ]

    def record_stages(self, changes, now, user_id):
        """Store several stage changes at once (all or nothing).

        Each change is (passenger_id, stop_id, current_status, new_status).
        """
        moment = to_db_datetime(now)
        with self._db.connect() as connection:
            for passenger_id, stop_id, current, new in changes:
                if current is None:
                    connection.execute(
                        "INSERT INTO stage_progress (passenger_id, itinerary_stop_id, status, "
                        "started_at, completed_at, recorded_by, completed_by) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (passenger_id, stop_id, new, moment,
                         moment if new == COMPLETED else None,
                         user_id, user_id if new == COMPLETED else None),
                    )
                else:
                    cursor = connection.execute(
                        "UPDATE stage_progress SET status = ?, completed_at = ?, completed_by = ? "
                        "WHERE passenger_id = ? AND itinerary_stop_id = ? AND status = ?",
                        (COMPLETED, moment, user_id, passenger_id, stop_id, IN_PROGRESS),
                    )
                    if cursor.rowcount != 1:  # someone changed it meanwhile
                        raise IntegrityViolation("La etapa cambió mientras se registraba.")

    def passenger_report(self, package_id=None, date_from=None, date_to=None):
        """Passengers of confirmed reservations, with the counts that give their trip status.

        The period keeps every trip that overlaps it. Filters are fixed SQL pieces;
        the values always go as parameters.
        """
        conditions, params = ["r.status = ?"], [CONFIRMED]
        if package_id is not None:
            conditions.append("d.package_id = ?")
            params.append(package_id)
        if date_from is not None:
            conditions.append("d.end_date >= ?")
            params.append(date_from.isoformat())
        if date_to is not None:
            conditions.append("d.start_date <= ?")
            params.append(date_to.isoformat())
        with self._db.connect() as connection:
            rows = connection.execute(
                "SELECT p.full_name, p.document_id, r.id, u.full_name, pk.name, "
                "       d.start_date, d.end_date, "
                "       (SELECT COUNT(*) FROM itinerary_stops s WHERE s.package_id = d.package_id), "
                "       (SELECT COUNT(*) FROM stage_progress sp WHERE sp.passenger_id = p.id), "
                "       (SELECT COUNT(*) FROM stage_progress sp "
                "        WHERE sp.passenger_id = p.id AND sp.status = 'completed') "
                "FROM passengers p "
                "JOIN reservations r ON r.id = p.reservation_id "
                "JOIN users u ON u.id = r.user_id "
                "JOIN departures d ON d.id = r.departure_id "
                "JOIN packages pk ON pk.id = d.package_id "
                f"WHERE {' AND '.join(conditions)} "
                "ORDER BY d.start_date, pk.name, r.id, p.id",
                tuple(params),
            ).fetchall()
        return [
            PassengerReportRow(name, document, int(rid), client, package,
                               to_date(start), to_date(end),
                               trip_status(int(completed), int(started), int(total)))
            for name, document, rid, client, package, start, end, total, started, completed in rows
        ]

    @staticmethod
    def _to_summary(row):
        (reservation_id, user_id, departure_id, name, start, end, passengers,
         unit_price, total, status, created_at) = row
        return ReservationSummary(
            reservation_id, user_id, departure_id, name, to_date(start), to_date(end),
            int(passengers), int(unit_price), int(total), status, to_datetime(created_at),
        )
