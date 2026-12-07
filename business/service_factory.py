"""Builds the services for one logged-in user.

The console and the web create their services here, so the way the pieces are
connected (which repository goes to which service, which clock they use) lives
in a single place (RNF10: same business functions, no duplicated logic).
"""

from dataclasses import dataclass
from datetime import datetime

from business.auth_service import AuthService
from business.catalog_service import CatalogService
from business.destination_service import DestinationService
from business.package_service import PackageService
from business.reservation_service import ReservationService
from business.trip_service import TripService
from persistence.destination_repository import DestinationRepository
from persistence.package_repository import PackageAdminRepository, PackageRepository
from persistence.reservation_repository import ReservationRepository
from persistence.user_repository import UserRepository


@dataclass(frozen=True)
class Services:
    """Everything one user can call. Each service still checks the role itself."""

    session: object
    catalog: CatalogService
    destinations: DestinationService
    reservations: ReservationService
    packages: PackageService
    trips: TripService


def build_auth_service(database):
    return AuthService(UserRepository(database))


def build_services(database, session, clock=datetime.now):
    """Services for `session`, all using the same `clock` (real or APP_TODAY)."""
    today = lambda: clock().date()  # noqa: E731
    catalog = CatalogService(PackageRepository(database), today=today)
    destination_repository = DestinationRepository(database)
    reservation_repository = ReservationRepository(database)
    return Services(
        session=session,
        catalog=catalog,
        destinations=DestinationService(destination_repository, session),
        reservations=ReservationService(reservation_repository, catalog),
        packages=PackageService(PackageAdminRepository(database), destination_repository,
                                session, today),
        trips=TripService(reservation_repository, session, clock),
    )
