"""Entry point: log in and use the menu of your role, with the engine chosen in .env."""

import config
from domain.exceptions import ViajesAventuraError
from persistence.database import DatabaseError
from presentation.start_menu import StartMenu
from startup import start_application


def main():
    try:
        app = start_application()
    except (DatabaseError, ViajesAventuraError) as error:
        print(f"Error: {error}")
        return
    print(f"Base de datos en uso -> {app.database.describe()}")
    if config.APP_TODAY:
        print(f"ATENCIÓN: fecha simulada para demostración -> {config.APP_TODAY}")
    input("Presiona Enter para comenzar...")
    try:
        StartMenu(app.database, app.auth, clock=app.clock).run()
        print("Hasta pronto.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma cerrado.")


if __name__ == "__main__":
    main()
