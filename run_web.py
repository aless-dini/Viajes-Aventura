import config
from domain.exceptions import ViajesAventuraError
from persistence.database import DatabaseError
from startup import start_application
from web import create_app

HOST = "127.0.0.1"
PORT = 5000


def main():
    try:
        app = create_app(start_application())
    except (DatabaseError, ViajesAventuraError) as error:
        print(f"Error: {error}")
        return
    if config.APP_TODAY:
        print(f"ATENCIÓN: fecha simulada para demostración -> {config.APP_TODAY}")
    print(f"Viajes Aventura en http://{HOST}:{PORT}  (Ctrl+C para detener)")
    app.run(host=HOST, port=PORT, debug=False)


if __name__ == "__main__":
    main()
