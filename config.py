import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DB_ENGINE = os.getenv("DB_ENGINE", "sqlite")


def resolve_path(value):
    path = Path(value)
    if not path.is_absolute():
        path = BASE_DIR / path
    return str(path)


SQLITE_PATH = resolve_path(os.getenv("SQLITE_PATH", "viajes_aventura.db"))

MYSQL_SETTINGS = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": os.getenv("MYSQL_PORT", "3306").strip(),
    "user": os.getenv("MYSQL_USER", ""),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "viajes_aventura"),
}

ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")

SEED_PASSWORD = os.getenv("SEED_PASSWORD", "")

APP_TODAY = os.getenv("APP_TODAY", "").strip()

FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "").strip()
