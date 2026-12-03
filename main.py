"""Entry point: log in and use the menu of your role, with the engine chosen in .env."""

from datetime import date, datetime

import config
from business.auth_service import AuthService
from domain.exceptions import ViajesAventuraError
from persistence.database import DatabaseError, create_database
from persistence.user_repository import UserRepository
from presentation.start_menu import StartMenu


def prepare_admin(auth):
    """Create the administrator of the .env file if that account does not exist yet."""
    if config.ADMIN_EMAIL and config.ADMIN_PASSWORD:
        admin = auth.ensure_admin("Administrador", config.ADMIN_EMAIL, config.ADMIN_PASSWORD)
        if admin is not None:
            print(f"Cuenta de administrador creada: {admin.email}")
        return True
    if auth.has_admin():
        return True
    print("No existe un administrador. Define ADMIN_EMAIL y ADMIN_PASSWORD en el archivo .env")
    return False


def build_clock():
    """Real clock, or the demonstration date of APP_TODAY with the current time."""
    if not config.APP_TODAY:
        return datetime.now
    try:
        fixed_day = date.fromisoformat(config.APP_TODAY)
    except ValueError:
        raise ViajesAventuraError(
            "APP_TODAY debe tener el formato AAAA-MM-DD (o quedar vacío)."
        ) from None
    return lambda: datetime.combine(fixed_day, datetime.now().time())


def main():
    try:
        clock = build_clock()
        db = create_database()
        db.init_schema()
        auth = AuthService(UserRepository(db))
        if not prepare_admin(auth):
            return
    except (DatabaseError, ViajesAventuraError) as error:
        print(f"Error: {error}")
        return
    print(f"Base de datos en uso -> {db.describe()}")
    if config.APP_TODAY:
        print(f"ATENCIÓN: fecha simulada para demostración -> {config.APP_TODAY}")
    input("Presiona Enter para comenzar...")
    try:
        StartMenu(db, auth, clock=clock).run()
        print("Hasta pronto.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma cerrado.")


if __name__ == "__main__":
    main()
