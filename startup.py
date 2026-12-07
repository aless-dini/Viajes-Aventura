"""Shared start of the program, used by the console (main.py) and the web.

It reads .env through config, opens the database, creates or updates the tables
and makes sure there is an administrator.
"""

from collections import namedtuple
from datetime import date, datetime

import config
from business.service_factory import build_auth_service
from domain.exceptions import ViajesAventuraError
from persistence.database import create_database

Application = namedtuple("Application", "database auth clock")

NO_ADMIN = "No existe un administrador. Define ADMIN_EMAIL y ADMIN_PASSWORD en el archivo .env"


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


def prepare_admin(auth, output=print):
    """Create the administrator of the .env file if that account does not exist yet.

    Raises ViajesAventuraError when there is no administrator at all.
    """
    if config.ADMIN_EMAIL and config.ADMIN_PASSWORD:
        admin = auth.ensure_admin("Administrador", config.ADMIN_EMAIL, config.ADMIN_PASSWORD)
        if admin is not None:
            output(f"Cuenta de administrador creada: {admin.email}")
        return
    if not auth.has_admin():
        raise ViajesAventuraError(NO_ADMIN)


def start_application(output=print):
    """Everything both interfaces need before the first screen.

    Raises DatabaseError or ViajesAventuraError with a message in Spanish.
    """
    clock = build_clock()
    database = create_database()
    database.init_schema()
    auth = build_auth_service(database)
    prepare_admin(auth, output)
    return Application(database, auth, clock)
