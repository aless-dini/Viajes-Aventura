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
    session: object
    catalog: CatalogService
    destinations: DestinationService
    reservations: ReservationService
    packages: PackageService
    trips: TripService


def build_auth_service(database):
    return AuthService(UserRepository(database))


def build_services(database, session, clock=datetime.now):
    today = lambda: clock().date()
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
