from datetime import timedelta

from business.catalog_service import valid_id
from business.exceptions import BusinessRuleError, DuplicateError, NotFoundError
from business.permissions import require_admin
from domain.package import Departure, Package
from persistence.database import IntegrityViolation

MAX_YEARS_AHEAD = 2


class PackageService:
    def __init__(self, package_repository, destination_repository, session, today):
        self._repository = package_repository
        self._destinations = destination_repository
        self._session = session
        self._today = today

    def create_package(self, name, description, price, destination_ids):
        require_admin(self._session)
        ids = [valid_id(value, "id de destino") for value in destination_ids]
        package = Package(name, description, price, ids)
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

    def package_details(self, package_id):
        require_admin(self._session)
        package = self._repository.details(valid_id(package_id, "id del paquete"))
        if package is None:
            raise NotFoundError(f"No existe un paquete con id {package_id}.")
        return package

    def itinerary_locked(self, package_id):
        return self._repository.has_reservations(self.package_details(package_id).id)

    def update_package(self, package_id, name, description, price, destination_ids):
        current = self.package_details(package_id)
        ids = [valid_id(value, "id de destino") for value in destination_ids]
        package = Package(name, description, price, ids, current.active, current.id)
        new_route = package.destination_ids != current.destination_ids
        if new_route and self._repository.has_reservations(current.id):
            raise BusinessRuleError(
                "El itinerario no se puede cambiar porque el paquete ya tiene reservas. "
                "Sí puedes cambiar el nombre, la descripción y el precio."
            )
        for destination_id in set(package.destination_ids) - set(current.destination_ids):
            destination = self._destinations.get_by_id(destination_id)
            if destination is None:
                raise NotFoundError(f"No existe un destino con id {destination_id}.")
            if not destination.active:
                raise BusinessRuleError(
                    f"El destino {destination.name} está retirado; no se puede usar en un paquete."
                )
        same_name = self._repository.find_by_name(package.name)
        if same_name is not None and same_name != current.id:
            raise DuplicateError(f"Ya existe un paquete llamado {package.name}.")
        try:
            return self._repository.update(package, new_route)
        except IntegrityViolation as error:
            raise DuplicateError(f"Ya existe un paquete llamado {package.name}.") from error

    def schedule_departure(self, package_id, start_date, end_date, total_slots):
        package = self.get_package(package_id)
        if not package.active:
            raise BusinessRuleError(
                f"El paquete {package.name} está retirado; reactívalo para programar salidas."
            )
        departure = Departure(package.package_id, start_date, end_date, total_slots)
        today = self._today()
        if departure.start_date <= today:
            raise BusinessRuleError("La salida debe comenzar después de hoy.")
        if departure.start_date > today + timedelta(days=365 * MAX_YEARS_AHEAD):
            raise BusinessRuleError(
                f"La salida debe comenzar dentro de los próximos {MAX_YEARS_AHEAD} años."
            )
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
