"""The administrator prepares the offer: packages with their route and departures (Hito 2)."""

from business.catalog_service import valid_id
from business.exceptions import BusinessRuleError, DuplicateError, NotFoundError
from business.permissions import require_admin
from domain.package import Departure, Package
from persistence.database import IntegrityViolation


class PackageService:
    """Every action needs an administrator session (RF03)."""

    def __init__(self, package_repository, destination_repository, session, today):
        self._repository = package_repository
        self._destinations = destination_repository
        self._session = session
        self._today = today

    def create_package(self, name, description, price, destination_ids):
        """destination_ids: ids in visit order. Only active destinations can be used."""
        require_admin(self._session)
        ids = [valid_id(value, "id de destino") for value in destination_ids]
        package = Package(name, description, price, ids)  # validates
        for destination_id in package.destination_ids:
            destination = self._destinations.get_by_id(destination_id)
            if destination is None:
                raise NotFoundError(f"No existe un destino con id {destination_id}.")
            if not destination.active:
                raise BusinessRuleError(
                    f"El destino {destination.name} está retirado; no se puede usar en un paquete."
                )
        if self._repository.find_by_name(package.name) is not None:
            raise DuplicateError(f"Ya existe un paquete llamado {package.name}.")
        try:
            return self._repository.add(package)
        except IntegrityViolation as error:
            raise DuplicateError(f"Ya existe un paquete llamado {package.name}.") from error

    def list_packages(self):
        require_admin(self._session)
        return self._repository.list_all()

    def get_package(self, package_id):
        require_admin(self._session)
        package = self._repository.get(valid_id(package_id, "id del paquete"))
        if package is None:
            raise NotFoundError(f"No existe un paquete con id {package_id}.")
        return package

    def schedule_departure(self, package_id, start_date, end_date, total_slots):
        """A new date for an active package. It must start after today."""
        package = self.get_package(package_id)
        if not package.active:
            raise BusinessRuleError(
                f"El paquete {package.name} está retirado; reactívalo para programar salidas."
            )
        departure = Departure(package.package_id, start_date, end_date, total_slots)
        if departure.start_date <= self._today():
            raise BusinessRuleError("La salida debe comenzar después de hoy.")
        if self._repository.departure_on(package.package_id, departure.start_date) is not None:
            raise DuplicateError(
                f"El paquete {package.name} ya tiene una salida que comienza ese día."
            )
        try:
            return self._repository.add_departure(departure)
        except IntegrityViolation as error:
            raise DuplicateError(
                f"El paquete {package.name} ya tiene una salida que comienza ese día."
            ) from error

    def retire_package(self, package_id):
        """Stop selling the package. Its reservations and history are kept."""
        package = self.get_package(package_id)
        if not package.active:
            raise BusinessRuleError("El paquete ya está retirado.")
        self._repository.set_active(package.package_id, False)
        return package

    def reactivate_package(self, package_id):
        package = self.get_package(package_id)
        if package.active:
            raise BusinessRuleError("El paquete ya está activo.")
        self._repository.set_active(package.package_id, True)
        return package
