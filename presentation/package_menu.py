from presentation.console import ConsoleMenu, money
from presentation.destination_menu import print_destinations


def print_packages(output, packages):
    if not packages:
        output("No hay paquetes registrados.")
        return
    for item in packages:
        state = "activo" if item.active else "RETIRADO"
        output(f"\n[{item.package_id}] {item.name} · {money(item.price)} por persona · {state}")
        output(f"   Itinerario: {item.route or '-'}")
        output(f"   Salidas programadas: {item.departures}")


class PackageMenu(ConsoleMenu):
    TITLE = "Viajes Aventura · Paquetes y salidas"

    def __init__(self, packages, destinations, **console):
        super().__init__(**console)
        self._packages = packages
        self._destinations = destinations

    def options(self):
        return [
            ("Registrar paquete", self._create),
            ("Listar paquetes", self._list),
            ("Programar salida de un paquete", self._schedule),
            ("Retirar paquete (deja de venderse)", self._retire),
            ("Reactivar paquete", self._reactivate),
            ("Editar paquete", self._edit),
        ]

    def _create(self):
        self._print("Destinos activos que se pueden usar:")
        print_destinations(self._print, self._destinations.list_destinations())
        name = self._input("\nNombre del paquete: ")
        description = self._input("Descripción (opcional): ")
        price = self._input("Precio por persona (pesos, sin puntos): ")
        route = self._input("Ids de los destinos en orden de visita, separados por coma: ")
        ids = [part for part in route.replace(" ", "").split(",") if part]
        package = self._packages.create_package(name, description, price, ids)
        self._print(f"Paquete registrado con id {package.id}: {package.name}, "
                    f"{money(package.price)} por persona.")
        self._print("Para venderlo, programa una salida (opción 3).")

    def _list(self):
        print_packages(self._print, self._packages.list_packages())

    def _edit(self):
        print_packages(self._print, self._packages.list_packages())
        package_id = self._input("\nId del paquete a editar: ")
        current = self._packages.package_details(package_id)
        summary = self._packages.get_package(current.id)
        self._print("Deja en blanco lo que no quieras cambiar.")
        name = self._input(f"Nombre [{current.name}]: ").strip() or current.name
        description = (self._input(f"Descripción [{current.description or '-'}]: ").strip()
                       or current.description)
        price = (self._input(f"Precio por persona [{money(current.price)}]: ").strip()
                 or current.price)
        ids = list(current.destination_ids)
        if self._packages.itinerary_locked(current.id):
            self._print(f"Itinerario: {summary.route} (no se puede cambiar: ya tiene reservas).")
        else:
            print_destinations(self._print, self._destinations.list_destinations())
            route = self._input(f"Ids de los destinos en orden [{summary.route}]: ")
            ids = [part for part in route.replace(" ", "").split(",") if part] or ids
        package = self._packages.update_package(current.id, name, description, price, ids)
        self._print(f"Paquete {package.name} actualizado. Las reservas existentes "
                    "conservan el precio con que se hicieron.")

    def _schedule(self):
        print_packages(self._print, [item for item in self._packages.list_packages()
                                     if item.active])
        package_id = self._input("\nId del paquete: ")
        package = self._packages.get_package(package_id)
        start = self._input("Fecha de inicio (DD-MM-AAAA): ")
        end = self._input("Fecha de término (DD-MM-AAAA): ")
        slots = self._input("Cupos totales: ")
        departure_id = self._packages.schedule_departure(package.package_id, start, end, slots)
        self._print(f"Salida {departure_id} programada para {package.name}. "
                    "Los clientes ya pueden reservarla.")

    def _retire(self):
        package = self._packages.get_package(self._input("Id del paquete a retirar: "))
        if not self._confirm(f"¿Retirar {package.name}? Las reservas existentes se conservan"):
            self._print("No se hicieron cambios.")
            return
        self._packages.retire_package(package.package_id)
        self._print(f"{package.name} ya no se ofrece a los clientes.")

    def _reactivate(self):
        package = self._packages.reactivate_package(self._input("Id del paquete a reactivar: "))
        self._print(f"{package.name} vuelve a ofrecerse.")
