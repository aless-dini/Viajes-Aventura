import re
import unittest
from datetime import datetime

from flask import Blueprint

from business.auth_service import AuthService
from domain.user import Session
from domain.exceptions import ViajesAventuraError
from persistence.database import DatabaseError
from persistence.user_repository import UserRepository
from startup import Application
from tests.engines import EngineTestCase
from web import create_app
from web.auth import admin_required, safe_next

NOW = datetime(2026, 11, 25, 9, 0)
PASSWORD = "Clave2026"
ADMIN_SESSION = Session(1, "Admin Agencia", "admin")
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

    def book(self, step_path, passengers, extra=None):
        data = {"csrf_token": self.token("/salidas/3/reservar"), "pasajeros": len(passengers),
                "pais": "CL", "telefono": "912345678"}
        for number, (name, document) in enumerate(passengers, start=1):
            data[f"nombre_{number}"] = name
            data[f"documento_{number}"] = document
        data.update(extra or {})
        return self.client.post(step_path, data=data)

    def free_slots(self, departure_id=3):
        return next(
            offer.available_slots for offer in self._catalog().upcoming_departures()
            if offer.departure_id == departure_id)

    def _catalog(self):
        from business.catalog_service import CatalogService
        from persistence.package_repository import PackageRepository
        return CatalogService(PackageRepository(self.db), today=lambda: NOW.date())

    def test_client_sees_menu_and_book_buttons(self):
        self.login()
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Mis reservas", page)
        self.assertIn("/salidas/3/reservar", page)
        self.assertIn("Tus viajes vigentes", page)

    def test_booking_reviews_first_and_saves_only_on_confirm(self):
        self.login()
        before = self.free_slots()
        people = [("Ana Rojas", "111111111"), ("Luis Rojas", "222222222")]
        review = self.book("/salidas/3/reservar", people)
        self.assertEqual(review.status_code, 200)
        page = review.get_data(as_text=True)
        self.assertIn("$900.000", page)
        self.assertIn("111111111", page)
        self.assertEqual(self.free_slots(), before)
        done = self.book("/salidas/3/confirmar", people, {"total": "1"})
        self.assertEqual(done.status_code, 302)
        self.assertIn("/mis-reservas/", done.headers["Location"])
        self.assertEqual(self.free_slots(), before - 2)
        detail = self.client.get(done.headers["Location"]).get_data(as_text=True)
        self.assertIn("confirmada", detail)
        self.assertIn("$900.000", detail)
        self.assertIn("Luis Rojas", detail)
        self.assertIn("+56 912345678", detail)

    def test_booking_errors_are_shown_and_nothing_is_saved(self):
        self.login()
        before = self.free_slots()
        response = self.book("/salidas/3/confirmar", [("Ana Rojas", "x")])
        self.assertEqual(response.status_code, 400)
        self.assertIn("El RUT debe tener 8 dígitos", response.get_data(as_text=True))
        self.assertEqual(self.free_slots(), before)

    def test_correcting_keeps_the_typed_data(self):
        self.login()
        page = self.book("/salidas/3/reservar", [("Ana Rojas", "111111111")],
                         {"paso": "corregir"}).get_data(as_text=True)
        self.assertIn('value="Ana Rojas"', page)

    def test_started_departure_cannot_be_booked(self):
        self.login()
        page = self.client.get("/salidas/2/reservar").get_data(as_text=True)
        self.assertIn("ya comenzó", page)
        self.assertNotIn("Revisar la reserva", page)

    def test_client_cannot_open_another_clients_reservation(self):
        self.login()
        self.assertEqual(self.client.get("/mis-reservas/6").status_code, 404)
        self.assertEqual(self.client.get("/mis-reservas/6/cancelar").status_code, 404)

    def test_my_reservations_and_progress(self):
        self.login()
        page = self.client.get("/mis-reservas").get_data(as_text=True)
        self.assertIn("Vigentes", page)
        self.assertIn("Historial", page)
        detail = self.client.get("/mis-reservas/1").get_data(as_text=True)
        self.assertIn("Luis Rojas", detail)
        self.assertIn("Viajando", detail)
        self.assertNotIn("Cancelar reserva", detail)

    def test_cancel_asks_first_and_frees_the_slots(self):
        self.login("carla@correo.test")
        before = self.free_slots()
        confirm = self.client.get("/mis-reservas/6/cancelar").get_data(as_text=True)
        self.assertIn("¿Cancelar la reserva N°&nbsp;6?", confirm)
        self.assertEqual(self.free_slots(), before)
        response = self.client.post("/mis-reservas/6/cancelar",
                                    data={"csrf_token": self.token("/mis-reservas/6/cancelar")})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.free_slots(), before + 1)
        self.assertIn("Cancelada", self.client.get("/mis-reservas/6").get_data(as_text=True))

    def test_cancel_needs_post_with_token(self):
        self.login("carla@correo.test")
        self.assertEqual(self.client.post("/mis-reservas/6/cancelar").status_code, 400)
        self.assertIn("Confirmada", self.client.get("/mis-reservas/6").get_data(as_text=True))

    def test_admin_cannot_book(self):
        self.login("admin@viajesaventura.test")
        self.assertEqual(self.client.get("/salidas/3/reservar").status_code, 403)
        self.assertEqual(self.client.get("/mis-reservas").status_code, 403)

    def test_destinations_and_departure_detail(self):
        self.login()
        self.assertIn("Mendoza", self.client.get("/destinos").get_data(as_text=True))
        page = self.client.get("/salidas/3").get_data(as_text=True)
        self.assertIn("¿Cuántas personas viajan?", page)
        self.assertEqual(self.client.get("/salidas/999").status_code, 404)

    def admin_post(self, path, data=None, token_path="/admin/destinos"):
        return self.client.post(path, data=dict(data or {}, csrf_token=self.token(token_path)))

    def test_client_gets_403_on_admin_pages(self):
        self.login()
        for path in ("/admin/destinos", "/admin/paquetes", "/admin/salidas",
                     "/admin/paquetes/1/salidas", "/admin/destinos/nuevo"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 403)

    def test_admin_creates_and_edits_a_destination(self):
        self.login("admin@viajesaventura.test")
        response = self.admin_post("/admin/destinos/nuevo",
                                   {"name": "Lima", "country": "Perú", "description": ""})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/admin/destinos").get_data(as_text=True)
        self.assertIn("Lima", page)
        again = self.admin_post("/admin/destinos/nuevo",
                                {"name": "lima", "country": "perú", "description": "Otra"})
        self.assertEqual(again.status_code, 400)
        self.assertIn("Ya existe el destino", again.get_data(as_text=True))
        self.assertIn('value="lima"', again.get_data(as_text=True))
        edited = self.admin_post("/admin/destinos/1/editar",
                                 {"name": "Santiago de Chile", "country": "Chile",
                                  "description": "Capital."})
        self.assertEqual(edited.status_code, 302)
        self.assertIn("Santiago de Chile", self.client.get("/admin/destinos").get_data(as_text=True))

    def test_removing_a_destination_deletes_or_retires(self):
        self.login("admin@viajesaventura.test")
        self.assertEqual(self.client.get("/admin/destinos/5/eliminar").status_code, 200)
        self.admin_post("/admin/destinos/5/eliminar")
        self.assertNotIn("/admin/destinos/5/editar",
                         self.client.get("/admin/destinos").get_data(as_text=True))
        response = self.admin_post("/admin/destinos/1/eliminar")
        self.assertEqual(response.status_code, 302)
        with self.db.connect() as connection:
            active = connection.execute("SELECT active FROM destinations WHERE id = 1").fetchone()[0]
        self.assertEqual(int(active), 0)
        self.admin_post("/admin/destinos/1/reactivar")
        with self.db.connect() as connection:
            active = connection.execute("SELECT active FROM destinations WHERE id = 1").fetchone()[0]
        self.assertEqual(int(active), 1)

    def test_repeated_action_shows_a_message_instead_of_failing(self):
        self.login("admin@viajesaventura.test")
        response = self.admin_post("/admin/destinos/1/reactivar")
        self.assertEqual(response.status_code, 302)
        page = self.client.get(response.headers["Location"]).get_data(as_text=True)
        self.assertIn("El destino ya está activo.", page)

    def test_huge_or_zero_ids_in_the_address_give_404(self):
        self.login("admin@viajesaventura.test")
        for path in ("/salidas/99999999999999999999", "/admin/destinos/0/editar",
                     "/admin/reservas/99999999999999999999"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_booking_rejects_a_bad_phone_and_keeps_the_data(self):
        self.login()
        before = self.free_slots()
        page = self.book("/salidas/3/reservar", [("Ana Rojas", "111111111")],
                         {"telefono": "56912345678"})
        self.assertEqual(page.status_code, 400)
        text = page.get_data(as_text=True)
        self.assertIn("Un teléfono de Chile tiene 9 dígitos", text)
        self.assertIn('value="56912345678"', text)
        self.assertEqual(self.free_slots(), before)

    def test_booking_more_people_than_slots_is_stopped_before_the_review(self):
        self.login()
        people = [
            ("Ana Rojas", "111111111"), ("Luis Rojas", "222222222"), ("Carla Díaz", "333333333"),
            ("Pedro Soto", "444444444"), ("Marta Soto", "555555555"), ("Sofía Pérez", "123456785"),
            ("Juan Pérez", "100000016")]
        self.assertLess(self.free_slots(5), len(people))
        page = self.book("/salidas/5/reservar", people)
        self.assertEqual(page.status_code, 400)
        self.assertIn("No hay cupos suficientes", page.get_data(as_text=True))

    def test_admin_changes_need_post_with_token(self):
        self.login("admin@viajesaventura.test")
        self.assertEqual(self.client.get("/admin/destinos/4/reactivar").status_code, 405)
        self.assertEqual(self.client.get("/admin/paquetes/1/retirar").status_code, 405)
        self.assertEqual(self.client.post("/admin/paquetes/1/retirar").status_code, 400)
        self.assertEqual(self.client.post("/admin/destinos/5/eliminar").status_code, 400)
        self.assertIn("Montevideo", self.client.get("/admin/destinos").get_data(as_text=True))

    def test_admin_creates_a_package_in_the_chosen_order(self):
        self.login("admin@viajesaventura.test")
        response = self.admin_post("/admin/paquetes/nuevo", {
            "name": "Río de la Plata", "description": "", "price": "380.000",
            "destino": ["2", "5"], "orden_2": "2", "orden_5": "1"})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/admin/paquetes").get_data(as_text=True)
        self.assertIn("Montevideo, Buenos Aires", page)

    def test_package_form_errors_keep_the_data(self):
        self.login("admin@viajesaventura.test")
        response = self.admin_post("/admin/paquetes/nuevo", {
            "name": "Solo uno", "description": "", "price": "100000",
            "destino": ["2"], "orden_2": "1"})
        self.assertEqual(response.status_code, 400)
        page = response.get_data(as_text=True)
        self.assertIn("al menos 2 destinos", page)
        self.assertIn('value="Solo uno"', page)
        repeated = self.admin_post("/admin/paquetes/nuevo", {
            "name": "Doble", "description": "", "price": "100000",
            "destino": ["2", "5"], "orden_2": "1", "orden_5": "1"})
        self.assertIn("mismo número de orden", repeated.get_data(as_text=True))

    def test_editing_a_package_with_reservations_keeps_its_route(self):
        self.login("admin@viajesaventura.test")
        form = self.client.get("/admin/paquetes/1/editar").get_data(as_text=True)
        self.assertIn("ya tiene reservas", form)
        response = self.admin_post("/admin/paquetes/1/editar", {
            "name": "Ruta del Vino", "description": "Tres ciudades.", "price": "480000",
            "destino": ["1", "2"], "orden_1": "1", "orden_2": "2"})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/admin/paquetes").get_data(as_text=True)
        self.assertIn("$480.000", page)
        self.assertIn("Santiago, Mendoza, Buenos Aires", page)

    def test_retire_reactivate_and_schedule(self):
        self.login("admin@viajesaventura.test")
        self.admin_post("/admin/paquetes/3/retirar")
        self.assertNotIn("Andes Express", self._catalog_names())
        self.admin_post("/admin/paquetes/3/reactivar")
        response = self.admin_post("/admin/paquetes/3/salidas",
                                   {"start": "2027-01-10", "end": "2027-01-15", "slots": "4"})
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/admin/paquetes/3/salidas").get_data(as_text=True)
        self.assertIn("10-01-2027", page)
        bad = self.admin_post("/admin/paquetes/3/salidas",
                              {"start": "2027-01-10", "end": "2027-01-05", "slots": "4"})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("posterior a la de inicio", bad.get_data(as_text=True))

    def test_admin_lists_and_filters_reservations(self):
        self.login("admin@viajesaventura.test")
        page = self.client.get("/admin/reservas").get_data(as_text=True)
        self.assertIn("6 reservas", page)
        filtered = self.client.get("/admin/reservas?salida=2").get_data(as_text=True)
        self.assertIn("2 reservas", filtered)
        detail = self.client.get("/admin/reservas/1").get_data(as_text=True)
        self.assertIn("Ana Rojas", detail)
        self.assertIn("Registrar avance", detail)
        self.assertEqual(self.client.get("/admin/reservas/999").status_code, 404)

    def test_admin_records_progress_for_everyone_or_one_passenger(self):
        self.login("admin@viajesaventura.test")
        token_path = "/admin/reservas/1"
        done = self.admin_post("/admin/reservas/1/avance",
                               {"pasajero": "", "etapa": "2", "estado": "completada"}, token_path)
        self.assertEqual(done.status_code, 302)
        page = self.client.get("/admin/reservas/1").get_data(as_text=True)
        self.assertIn("Avance registrado para 2 pasajeros.", page)
        self.assertIn("(Admin Agencia)", page)
        one = self.admin_post("/admin/reservas/1/avance",
                              {"pasajero": "2", "etapa": "3", "estado": "en_curso"}, token_path)
        self.assertEqual(one.status_code, 302)
        with self.db.connect() as connection:
            started = connection.execute(
                "SELECT COUNT(*) FROM stage_progress sp JOIN itinerary_stops s "
                "ON s.id = sp.itinerary_stop_id WHERE s.visit_order = 3 "
                "AND sp.passenger_id IN (1, 2)").fetchone()[0]
        self.assertEqual(int(started), 1)

    def test_progress_errors_are_shown(self):
        self.login("admin@viajesaventura.test")
        early = self.admin_post("/admin/reservas/6/avance",
                                {"pasajero": "", "etapa": "1", "estado": "en_curso"},
                                "/admin/reservas/6")
        self.assertEqual(early.status_code, 400)
        self.assertIn("aún no comienza", early.get_data(as_text=True))
        skip = self.admin_post("/admin/reservas/1/avance",
                               {"pasajero": "", "etapa": "3", "estado": "completada"},
                               "/admin/reservas/1")
        self.assertEqual(skip.status_code, 400)
        self.assertIn("etapas anteriores", skip.get_data(as_text=True))
        self.assertEqual(self.client.post("/admin/reservas/1/avance").status_code, 400)

    def test_passenger_report_matches_the_service(self):
        from business.service_factory import build_services
        self.login("admin@viajesaventura.test")
        trips = build_services(self.db, ADMIN_SESSION, lambda: NOW).trips
        for query, args in (("", ()), ("?paquete=1", ("1",)),
                            ("?estado=viajando", (None, None, None, "viajando")),
                            ("?desde=2026-11-01&hasta=2026-12-31",
                             (None, "2026-11-01", "2026-12-31"))):
            with self.subTest(query=query):
                expected = len(trips.passenger_report(*args))
                page = self.client.get("/admin/informe-pasajeros" + query).get_data(as_text=True)
                if expected:
                    label = "pasajero" if expected == 1 else "pasajeros"
                    self.assertIn(f"{expected} {label}", page)
                else:
                    self.assertIn("No hay pasajeros con esos filtros.", page)
        bad = self.client.get("/admin/informe-pasajeros?desde=2027-01-10&hasta=2027-01-01")
        self.assertEqual(bad.status_code, 400)

    def _catalog_names(self):
        return " ".join(offer.package_name for offer in self._catalog().available_departures())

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
