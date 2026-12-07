import re
import unittest
from datetime import datetime

from flask import Blueprint

from business.auth_service import AuthService
from domain.exceptions import ViajesAventuraError
from persistence.database import DatabaseError
from persistence.user_repository import UserRepository
from startup import Application
from tests.engines import EngineTestCase
from web import create_app
from web.auth import admin_required, safe_next

NOW = datetime(2026, 11, 25, 9, 0)
PASSWORD = "Clave2026"
TOKEN = re.compile(r'name="csrf_token" type="hidden" value="([^"]+)"')


def build_app(database):
    auth = AuthService(UserRepository(database), clock=lambda: NOW, bcrypt_rounds=4)
    app = create_app(Application(database, auth, lambda: NOW), secret_key="clave-de-prueba",
                     testing=True)
    return app, auth


class WebChecks:

    def setUp(self):
        super().setUp()
        self.db.load_seed_data()
        self.app, auth = build_app(self.db)
        auth.set_password_for_all(PASSWORD)
        self.client = self.app.test_client()

    def token(self, path="/login"):
        page = self.client.get(path).get_data(as_text=True)
        return TOKEN.search(page).group(1)

    def login(self, email="ana@correo.test", password=PASSWORD, next_path=""):
        return self.client.post("/login", data={
            "csrf_token": self.token(), "email": email, "password": password, "next": next_path})

    def test_login_page_shows_real_departures(self):
        page = self.client.get("/login").get_data(as_text=True)
        self.assertIn("Iniciar sesión", page)
        self.assertIn("Ruta del Vino", page)
        self.assertIn("Mendoza", page)
        self.assertIn("$450.000", page)

    def test_post_without_csrf_token_is_rejected(self):
        response = self.client.post("/login", data={"email": "ana@correo.test",
                                                     "password": PASSWORD})
        self.assertEqual(response.status_code, 400)
        self.assertIn("No pudimos procesar el formulario", response.get_data(as_text=True))
        self.assertNotIn("user_id", self._session())

    def test_successful_login_keeps_only_the_user_id(self):
        response = self.login()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self._session(), {"user_id": 2})
        home = self.client.get("/").get_data(as_text=True)
        self.assertIn("Hola, Ana", home)
        self.assertIn("Ana Rojas", home)

    def test_name_is_read_from_the_database_on_every_request(self):
        self.login()
        with self.db.connect() as connection:
            connection.execute("UPDATE users SET full_name = ? WHERE id = ?", ("Ana María Rojas", 2))
        self.assertIn("Ana María Rojas", self.client.get("/").get_data(as_text=True))

    def test_wrong_login_does_not_say_which_field_failed(self):
        for email, password in (("ana@correo.test", "Otra2026"), ("nadie@correo.test", PASSWORD)):
            with self.subTest(email=email):
                response = self.login(email, password)
                self.assertEqual(response.status_code, 400)
                self.assertIn("Correo o contraseña incorrectos.", response.get_data(as_text=True))

    def test_fourth_attempt_shows_the_lock(self):
        for _ in range(3):
            self.login(password="Otra2026")
        page = self.login().get_data(as_text=True)
        self.assertIn("bloqueada", page)
        self.assertNotIn("user_id", self._session())

    def test_protected_page_asks_to_log_in_and_returns_afterwards(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])
        response = self.login(next_path="/")
        self.assertEqual(response.headers["Location"], "/")

    def test_next_cannot_point_to_another_site(self):
        for target in ("//sitio-falso.test", "https://sitio-falso.test/", "/\\sitio-falso.test"):
            with self.subTest(target=target):
                self.assertIsNone(safe_next(target))
        self.assertEqual(safe_next("/mis-reservas"), "/mis-reservas")
        response = self.login(next_path="//sitio-falso.test")
        self.assertEqual(response.headers["Location"], "/")

    def test_register_creates_a_client_and_rejects_duplicates(self):
        data = {"full_name": "Luis Pérez", "email": "luis@correo.test",
                "password": "Viaje2026", "password_confirmation": "Viaje2026"}
        response = self.client.post("/registro", data=dict(data, csrf_token=self.token("/registro")))
        self.assertEqual(response.status_code, 302)
        user = UserRepository(self.db).get_by_email("luis@correo.test")
        self.assertEqual(user.role, "client")
        self.assertTrue(user.password_hash.startswith("$2b$"))
        again = self.client.post("/registro", data=dict(data, csrf_token=self.token("/registro")))
        self.assertEqual(again.status_code, 400)
        self.assertIn("El correo ya está registrado.", again.get_data(as_text=True))

    def test_register_shows_the_password_rule(self):
        response = self.client.post("/registro", data={
            "csrf_token": self.token("/registro"), "full_name": "Luis Pérez",
            "email": "luis@correo.test", "password": "corta", "password_confirmation": "corta"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("al menos 8 caracteres", response.get_data(as_text=True))

    def test_logout_only_by_post_and_ends_the_session(self):
        self.login()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        response = self.client.post("/logout", data={"csrf_token": self.token("/")})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self._session(), {})
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_admin_pages_answer_403_to_a_client(self):
        extra = Blueprint("extra", __name__)

        @extra.route("/admin/prueba")
        @admin_required
        def admin_page():
            return "ok"

        self.app.register_blueprint(extra)
        self.login()
        response = self.client.get("/admin/prueba")
        self.assertEqual(response.status_code, 403)
        self.assertIn("No tienes permiso para esta acción", response.get_data(as_text=True))

    def test_admin_sees_full_departures_too(self):
        self.login("admin@viajesaventura.test")
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Salidas programadas", page)

    def test_security_headers_and_cookie_flags(self):
        response = self.login()
        cookie = response.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        page = self.client.get("/")
        self.assertEqual(page.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(page.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", page.headers["Content-Security-Policy"])
        self.assertEqual(page.headers["Cache-Control"], "no-store")

    def test_user_text_is_escaped(self):
        with self.db.connect() as connection:
            connection.execute("UPDATE packages SET name = ? WHERE id = ?",
                               ("<script>alert(1)</script>", 3))
        page = self.client.get("/login").get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_unknown_page_is_404_in_spanish(self):
        response = self.client.get("/no-existe")
        self.assertEqual(response.status_code, 404)
        self.assertIn("No encontramos esa página", response.get_data(as_text=True))

    def _session(self):
        with self.client.session_transaction() as session:
            return {key: value for key, value in session.items()
                    if not key.startswith("_") and key != "csrf_token"}


class SQLiteWebTest(WebChecks, EngineTestCase):
    ENGINE = "sqlite"


class MySQLWebTest(WebChecks, EngineTestCase):
    ENGINE = "mysql"


class DownDatabase:

    def connect(self):
        raise DatabaseError("No se pudo conectar con la base de datos.")


class StartupWebTest(unittest.TestCase):

    def test_without_secret_key_the_web_does_not_start(self):
        with self.assertRaises(ViajesAventuraError) as caught:
            create_app(Application(DownDatabase(), None, datetime.now), secret_key="")
        self.assertIn("FLASK_SECRET_KEY", str(caught.exception))

    def test_database_down_gives_503_in_spanish(self):
        app = create_app(Application(DownDatabase(), None, datetime.now), secret_key="x",
                         testing=True)
        response = app.test_client().get("/login")
        self.assertEqual(response.status_code, 503)
        page = response.get_data(as_text=True)
        self.assertIn("La base de datos no está disponible", page)
        self.assertNotIn("Traceback", page)


if __name__ == "__main__":
    unittest.main()
