import sqlite3
from contextlib import contextmanager
from pathlib import Path

PERSISTENCE_DIR = Path(__file__).parent
SCHEMA_FILES = {
    "sqlite": PERSISTENCE_DIR / "schema_sqlite.sql",
    "mysql": PERSISTENCE_DIR / "schema_mysql.sql",
}
SEED_FILE = PERSISTENCE_DIR / "seed_data.sql"

TABLES_DROP_ORDER = [
    "stage_progress",
    "passengers",
    "reservations",
    "departures",
    "itinerary_stops",
    "packages",
    "destinations",
    "users",
]

MYSQL_INTEGRITY_ERRNOS = {1048, 1062, 1451, 1452, 3819}


class DatabaseError(Exception):
    pass


class IntegrityViolation(DatabaseError):
    pass


def _load_mysql_driver():
    try:
        import mysql.connector
    except ImportError as error:
        raise DatabaseError(
            "Falta el conector de MySQL. Instálalo con: pip install -r requirements.txt"
        ) from error
    return mysql.connector


def split_sql_script(script):
    lines = [line for line in script.splitlines() if not line.strip().startswith("--")]
    statements = "\n".join(lines).split(";")
    return [statement.strip() for statement in statements if statement.strip()]


class Connection:
    def __init__(self, raw_connection, engine):
        self._raw = raw_connection
        self._engine = engine

    def execute(self, sql, params=()):
        if self._engine == "mysql":
            cursor = self._raw.cursor(buffered=True)
            cursor.execute(sql.replace("?", "%s"), tuple(params))
            return cursor
        return self._raw.execute(sql, tuple(params))

    def lock_for_update(self, table, row_id):
        if self._engine == "mysql":
            self.execute(f"SELECT id FROM {table} WHERE id = ? FOR UPDATE", (row_id,))
        else:
            self._raw.execute("BEGIN IMMEDIATE")


class Database:
    SUPPORTED_ENGINES = ("sqlite", "mysql")

    def __init__(self, engine, sqlite_path=None, mysql_settings=None):
        if engine not in self.SUPPORTED_ENGINES:
            raise DatabaseError(f"Motor de base de datos no soportado: {engine}")
        if engine == "mysql" and not mysql_settings:
            raise DatabaseError("Faltan los datos de conexión a MySQL en el archivo .env.")
        self.engine = engine
        self.sqlite_path = sqlite_path
        self.mysql_settings = mysql_settings or {}

    def describe(self):
        if self.engine == "mysql":
            settings = self.mysql_settings
            return f"mysql: {settings.get('database')}@{settings.get('host')}"
        return f"sqlite: {self.sqlite_path}"

    def _open(self):
        if self.engine == "mysql":
            settings = dict(self.mysql_settings)
            port = str(settings.get("port", "3306"))
            if not (port.isascii() and port.isdigit() and 0 < int(port) < 65536):
                raise DatabaseError(
                    "MYSQL_PORT del archivo .env debe ser un número entre 1 y 65535."
                )
            settings["port"] = int(port)
            driver = _load_mysql_driver()
            try:
                return driver.connect(**settings), driver.Error
            except driver.Error as error:
                raise DatabaseError(
                    "No se pudo conectar a MySQL. Revisa que el servicio esté iniciado "
                    "y los datos del archivo .env."
                ) from error
        try:
            raw = sqlite3.connect(self.sqlite_path)
        except sqlite3.Error as error:
            raise DatabaseError("No se pudo conectar a la base de datos.") from error
        try:
            raw.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error as error:
            raw.close()
            raise DatabaseError("No se pudo conectar a la base de datos.") from error
        return raw, sqlite3.Error

    def _is_integrity_error(self, error):
        if isinstance(error, sqlite3.IntegrityError):
            return True
        return getattr(error, "errno", None) in MYSQL_INTEGRITY_ERRNOS

    @contextmanager
    def connect(self):
        raw, engine_error = self._open()
        try:
            yield Connection(raw, self.engine)
            raw.commit()
        except engine_error as error:
            raw.rollback()
            if self._is_integrity_error(error):
                raise IntegrityViolation(
                    "Los datos no cumplen las reglas de la base de datos."
                ) from error
            raise DatabaseError("Ocurrió un error al usar la base de datos.") from error
        except Exception:
            raw.rollback()
            raise
        finally:
            raw.close()

    def run_script(self, path):
        try:
            script = Path(path).read_text(encoding="utf-8")
        except OSError as error:
            raise DatabaseError("No se pudo leer el script de la base de datos.") from error
        with self.connect() as connection:
            for statement in split_sql_script(script):
                connection.execute(statement)

    def init_schema(self):
        self.run_script(SCHEMA_FILES[self.engine])
        self._add_completed_by()
        self._add_contact_phone()

    def _add_contact_phone(self):
        with self.connect() as connection:
            if "contact_phone" in self._column_names(connection, "reservations"):
                return
            column_type = "VARCHAR(20)" if self.engine == "mysql" else "TEXT"
            connection.execute(
                f"ALTER TABLE reservations ADD COLUMN contact_phone {column_type} "
                "NOT NULL DEFAULT ''"
            )

    def _column_names(self, connection, table):
        if self.engine == "mysql":
            rows = connection.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = DATABASE() AND table_name = ?", (table,)
            ).fetchall()
            return {row[0] for row in rows}
        return {row[1] for row in connection.execute(f"PRAGMA table_info({table})").fetchall()}

    def _add_completed_by(self):
        with self.connect() as connection:
            if "completed_by" in self._column_names(connection, "stage_progress"):
                return
            if self.engine == "mysql":
                connection.execute(
                    "ALTER TABLE stage_progress ADD COLUMN completed_by INT NULL, "
                    "ADD CONSTRAINT fk_progress_completed_by FOREIGN KEY (completed_by) "
                    "REFERENCES users (id) ON DELETE RESTRICT"
                )
            else:
                connection.execute(
                    "ALTER TABLE stage_progress ADD COLUMN completed_by INTEGER "
                    "REFERENCES users (id) ON DELETE RESTRICT"
                )
            connection.execute(
                "UPDATE stage_progress SET completed_by = recorded_by "
                "WHERE completed_at IS NOT NULL AND completed_by IS NULL"
            )

    def drop_all_tables(self):
        with self.connect() as connection:
            for table in TABLES_DROP_ORDER:
                connection.execute(f"DROP TABLE IF EXISTS {table}")

    def is_empty(self):
        with self.connect() as connection:
            row = connection.execute(
                "SELECT (SELECT COUNT(*) FROM users) + (SELECT COUNT(*) FROM destinations)"
            ).fetchone()
        return row[0] == 0

    def load_seed_data(self):
        if not self.is_empty():
            raise DatabaseError(
                "La base ya tiene datos; los datos de ejemplo solo se cargan en una base vacía."
            )
        self.run_script(SEED_FILE)

    def list_tables(self):
        if self.engine == "mysql":
            query = (
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = DATABASE() ORDER BY table_name"
            )
        else:
            query = (
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        with self.connect() as connection:
            rows = connection.execute(query).fetchall()
        return [row[0] for row in rows]


def create_database():
    import config

    return Database(
        config.DB_ENGINE,
        sqlite_path=config.SQLITE_PATH,
        mysql_settings=config.MYSQL_SETTINGS,
    )
