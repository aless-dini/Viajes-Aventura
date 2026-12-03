"""Whole console flows: start screen -> login -> menu of the role (SQLite)."""

from datetime import datetime

from business.auth_service import AuthService
from persistence.user_repository import UserRepository
from presentation.start_menu import StartMenu
from tests.engines import EngineTestCase

PASSWORD = "Viajes2026"


class MenuFlowTest(EngineTestCase):
    ENGINE = "sqlite"

    def setUp(self):
        super().setUp()
        self.db.load_seed_data()
        self.auth = AuthService(UserRepository(self.db), bcrypt_rounds=4)
        self.auth.set_password_for_all(PASSWORD)

    def run_start_menu(self, answers, passwords, clock=datetime.now):
        answers, passwords, output = iter(answers), iter(passwords), []
        StartMenu(
            self.db, self.auth, clock=clock,
            input_func=lambda _: next(answers), output_func=output.append,
            clear_func=lambda: None, pause=False, password_func=lambda _: next(passwords),
        ).run()
        return "\n".join(output)

    def test_client_logs_in_sees_packages_and_cannot_see_admin_options(self):
        text = self.run_start_menu(
            ["1", "ana@correo.test", "1", "", "3", "0", "0"], [PASSWORD]
        )
        self.assertIn("Sesión: Ana Rojas (cliente)", text)
        self.assertIn("Ver paquetes disponibles", text)
        self.assertNotIn("Gestionar destinos", text)
        self.assertIn("Ruta del Vino", text)       # list of offers / my reservations
        self.assertIn("Confirmada", text)          # my reservations
        self.assertIn("Sesión cerrada. Hasta pronto, Ana Rojas.", text)

    def test_admin_logs_in_and_opens_destination_crud(self):
        text = self.run_start_menu(
            ["1", "admin@viajesaventura.test", "1", "2", "0", "0", "0"], [PASSWORD]
        )
        self.assertIn("Sesión: Admin Agencia (administrador)", text)
        self.assertIn("Gestionar destinos", text)
        self.assertNotIn("Reservar un paquete", text)
        self.assertIn("Buenos Aires", text)        # active destinations listed

    def test_wrong_password_shows_generic_error(self):
        text = self.run_start_menu(["1", "ana@correo.test", "0"], ["Mala12345"])
        self.assertIn("Error: Correo o contraseña incorrectos.", text)

    def test_register_then_login_as_new_client(self):
        text = self.run_start_menu(
            ["2", "Sofía Pérez", "sofia@correo.cl",
             "1", "sofia@correo.cl", "0", "0"],
            [PASSWORD, PASSWORD, PASSWORD],
        )
        self.assertIn("Cuenta creada para sofia@correo.cl", text)
        self.assertIn("Sesión: Sofía Pérez (cliente)", text)

    def test_client_books_from_the_menu(self):
        text = self.run_start_menu(
            ["1", "carla@correo.test",
             "2", "5", "1", "Carla Díaz", "33333333-3", "s",
             "0", "0"],
            [PASSWORD],
        )
        self.assertIn("1 pasajero(s) x $250.000 = $250.000", text)
        self.assertIn("Reserva N° 7 confirmada. Total: $250.000.", text)

    def test_complete_journey_of_slide_six_survives_a_restart(self):
        """Admin prepares the offer, Ana books for two, admin records a stage,
        Ana sees her history. Every step is a new run of the program (restart)."""
        before_trip = lambda: datetime(2026, 12, 3, 10, 0)  # noqa: E731
        during_trip = lambda: datetime(2027, 1, 11, 18, 0)  # noqa: E731

        # 01 The administrator prepares the offer: package + departure.
        text = self.run_start_menu(
            ["1", "admin@viajesaventura.test", "2",
             "1", "Capitales del Sur", "Montevideo y Buenos Aires.", "380000", "5, 2",
             "3", "4", "10-01-2027", "14-01-2027", "6",
             "0", "0", "0"], [PASSWORD], clock=before_trip)
        self.assertIn("Paquete registrado con id 4", text)
        self.assertIn("Salida 6 programada para Capitales del Sur", text)

        # 02 Ana books the new departure for two passengers.
        text = self.run_start_menu(
            ["1", "ana@correo.test",
             "2", "6", "2", "Ana Rojas", "11111111-1", "Luis Rojas", "22222222-2", "s",
             "0", "0"], [PASSWORD], clock=before_trip)
        self.assertIn("2 pasajero(s) x $380.000 = $760.000", text)
        self.assertIn("Reserva N° 7 confirmada.", text)

        # 03 During the trip the administrator records the first stage for both.
        text = self.run_start_menu(
            ["1", "admin@viajesaventura.test",
             "6", "7", "", "1", "2",
             "0", "0"], [PASSWORD], clock=during_trip)
        self.assertIn("Avance registrado para 2 pasajero(s)", text)

        # 04 Ana sees her reservation and the history of the trip.
        text = self.run_start_menu(
            ["1", "ana@correo.test", "4", "7", "3", "0", "0"], [PASSWORD], clock=during_trip)
        self.assertIn("Etapa 1. Montevideo      [x] completada", text)
        self.assertIn("término: 11-01-2027 18:00 · registró Admin Agencia", text)
        self.assertIn("Etapa 2. Buenos Aires    [ ] pendiente", text)
        self.assertIn("Vigentes (próximas y en curso):", text)

    def test_admin_passenger_report_from_the_menu(self):
        text = self.run_start_menu(
            ["1", "admin@viajesaventura.test", "7", "1", "", "", "viajando", "0", "0"],
            [PASSWORD])
        self.assertIn("Luis Rojas", text)
        self.assertIn("Total: 3 pasajero(s).", text)

    def test_invalid_input_shows_message_and_menu_continues(self):
        text = self.run_start_menu(
            ["1", "admin@viajesaventura.test", "6", "1", "", "2", "9",
             "9", "0", "0"], [PASSWORD])
        self.assertIn("Error: El estado debe ser 1 (en curso) o 2 (completada).", text)
        self.assertIn("Opción no válida.", text)
        self.assertIn("Sesión cerrada", text)

    def test_client_sees_table_then_detail_of_one_departure(self):
        text = self.run_start_menu(["1", "ana@correo.test", "1", "3", "0", "0"], [PASSWORD])
        self.assertIn("     3  Ruta del Vino      05-02-2027 al 12-02-2027   $450.000  11 de 12",
                      text)
        self.assertIn("   2. Mendoza (Argentina)", text)   # detail: itinerary with countries
        self.assertNotIn("Ver detalle de una salida", text)
