# Plan del Sprint 4: interfaz web con Flask (RNF10 y RNF11)

**Idea central.** Flask es una segunda capa de presentación, al lado del menú de consola. Las dos llaman a los mismos servicios, que ya revisan permisos, validan datos y entregan los errores en español. Así se cumple RNF10: las mismas funciones de negocio, sin duplicar lógica.

**Tarjetas de Jira.** SCRUM-54 a SCRUM-60, en el Sprint 4 y bajo la épica SCRUM-8, asignadas a Alessandro Dini (proyecto individual, autorrevisión). SCRUM-22 (RNF11) se resuelve con las tarjetas 2 y 7.

## Estructura

```
web/                        # nueva capa de presentación (la consola sigue funcionando)
├── __init__.py             # create_app(app): configuración, CSRF, blueprints, errores, cabeceras
├── auth.py                 # login, registro, logout
├── client.py               # rutas del cliente
├── admin.py                # rutas del administrador
├── forms.py                # formularios Flask-WTF (solo capturan; las reglas están en los servicios)
├── templates/              # Jinja2: base.html + una plantilla por pantalla
└── static/css/style.css
business/service_factory.py # arma los servicios de una sesión (consola y web)
startup.py                  # arranque común: reloj, base, esquema, administrador
run_web.py                  # punto de entrada web, equivalente a main.py
```

## Fases, tarjetas y ramas

Son 7 tarjetas agrupadas en 4 ramas, cada una con su PR:

| Rama | Tarjetas | Contenido |
|---|---|---|
| `feature/sprint4-refactor-servicios` | SCRUM-54 | Fase 0 |
| `feature/sprint4-web-base` | SCRUM-55, SCRUM-56 | Fases 1 y 2 |
| `feature/sprint4-web-pantallas` | SCRUM-57, SCRUM-58, SCRUM-59 | Fases 3 y 4 |
| `feature/sprint4-web-seguridad` | SCRUM-60 | Fases 5 y 6 |

### Fase 0 · Refactor (SCRUM-54)

- `business/service_factory.py`: `build_services(db, session, clock)` arma todos los servicios. Antes esto estaba en `StartMenu.menu_for`.
- `ReservationService.my_reservations_grouped`: separa las reservas en vigentes e historial. Antes esa regla estaba en el menú del cliente.
- `startup.py`: contiene `build_clock`, `prepare_admin` y `start_application`, que antes estaban en `main.py`.
- **Comprobado:** `Database.connect()` abre una conexión por operación y no comparte conexiones entre hilos, así que sirve para el servidor Flask, que atiende varias peticiones a la vez.
- **Criterio:** la consola se comporta igual y todas las pruebas pasan en SQLite y MySQL.

### Fase 1 · Base Flask (SCRUM-55)

- **Dependencias:** `Flask` y `Flask-WTF`, que trae la protección CSRF.
- **Clave secreta:** `FLASK_SECRET_KEY` va en `.env`. Si falta, la app no arranca y muestra un mensaje en español. En `.env.example` se explica cómo generarla: `python -c "import secrets; print(secrets.token_hex(32))"`.
- **Cookie de sesión:** `HttpOnly`, `SameSite=Lax` y una duración de 30 minutos.
- **Errores:**

  | Excepción | Respuesta | Dónde se maneja |
  |---|---|---|
  | `ValidationError`, `BusinessRuleError`, `DuplicateError` | Se vuelve a mostrar el formulario con el mensaje y los datos ingresados (400). | En cada ruta con formulario, con una función común. Un manejador global no sabe qué formulario mostrar. |
  | `AuthenticationError`, `AccountLockedError` | Se vuelve a mostrar el login con el mensaje. | En la ruta de login. |
  | `PermissionDeniedError` | Página 403: «No tienes permiso para esta acción.» | Manejador global. |
  | `NotFoundError` | Página 404. | Manejador global. |
  | `DatabaseError` | Página 503 en español, sin traceback (RNF05). | Manejador global. |

- **`base.html`:** muestra el menú según el rol, los mensajes flash y el nombre del usuario conectado.

### Fase 2 · Autenticación (SCRUM-56) · RF01, RF02, RF03, RF15, RNF08

- **Rutas:** `GET/POST /login`, `GET/POST /registro` y `POST /logout`.
- **Al iniciar sesión:** se ejecuta `session.clear()` y luego se guarda **solo `user_id`**. El nombre y el rol se leen desde la base en cada petición, así un cambio en la base se nota de inmediato.
- **Decoradores:** `login_required` y `admin_required` sirven para la navegación. La seguridad real sigue en los servicios.
- **`?next=`:** solo se aceptan rutas internas, para evitar redirecciones abiertas.
- **Bloqueo por intentos (RNF08):** ya está en `AuthService`, así que la web lo hereda.

### Fase 3 · Cliente (SCRUM-57)

| Ruta | Método | Servicio | Req. |
|---|---|---|---|
| `/paquetes` | GET | `catalog.available_departures` | RF10 |
| `/salidas/<id>` | GET | `catalog.get_offer` | RF10 |
| `/salidas/<id>/reservar` | GET/POST | `reservations.prepare` | RF11 |
| `/salidas/<id>/confirmar` | POST | `reservations.book` | RF11 |
| `/mis-reservas` | GET | `reservations.my_reservations_grouped` | RF12 |
| `/mis-reservas/<id>` | GET | `reservations.trip_progress` | RF12 |
| `/mis-reservas/<id>/cancelar` | POST | `reservations.cancel` | RF14 |
| `/destinos` | GET | `destinations.list_destinations` | RF07 |

**Reserva en dos pasos:**
1. `prepare` valida los datos sin guardar nada.
2. Una página de confirmación muestra el total. Los pasajeros viajan en campos ocultos y `book` vuelve a validar todo.

El total siempre lo calcula el servicio; nunca se toma del formulario. Para los pasajeros, primero se elige la cantidad y luego se muestran esos campos.

### Fase 4 · Administrador (SCRUM-58 y SCRUM-59)

| Ruta | Servicio | Req. |
|---|---|---|
| `/admin/destinos` (listar, crear, editar, retirar, reactivar) | `destinations` | RF04–RF07 |
| `/admin/paquetes` (crear con itinerario, retirar, reactivar) | `packages` | RF08, RF13 |
| `/admin/paquetes/<id>/salidas` | `packages.schedule_departure` | RF09 |
| `/admin/salidas` | `catalog.upcoming_departures` | RF10 |
| `/admin/reservas` (filtro por salida) y `/admin/reservas/<id>` | `trips` | RF18 |
| `/admin/reservas/<id>/avance` (POST) | `trips.record_stage` | RF16 |
| `/admin/informe-pasajeros` (filtros por GET) | `trips.passenger_report` | RF17 |

**Itinerario de un paquete:** una casilla por destino, con un campo numérico de orden. Con eso se arma `destination_ids` en el orden indicado.

### Fase 5 · Seguridad y pruebas (SCRUM-60)

**Seguridad:**
- Todo cambio se hace por POST con token CSRF, incluidos cancelar, retirar y registrar avance. Ningún enlace GET modifica datos.
- **XSS:** el autoescape de Jinja queda activo y nunca se usa `|safe` con datos del usuario.
- **Reservas ajenas (IDOR):** `get_own` responde «no existe» a las reservas de otros. Una prueba web lo confirma.
- **Cabeceras:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Content-Security-Policy: default-src 'self'`. El CSS va en archivos locales.
- **Servidor:** `debug=False` y `host=127.0.0.1` en `run_web.py`.

**Pruebas** en `tests/test_web.py`, con `app.test_client()` y en SQLite y MySQL:
- un POST sin token CSRF es rechazado (criterio de RNF11);
- un cliente que entra a `/admin/...` recibe 403 (RF03);
- un login incorrecto no indica qué dato falló, y el cuarto intento muestra el bloqueo;
- el flujo completo de reserva y cancelación funciona y deja los cupos correctos;
- un cliente no puede ver la reserva de otro;
- con la base caída se muestra la página 503 en español.

### Fase 6 · Documentación (SCRUM-60)

- **README:** cómo ejecutar la web (`python run_web.py`) y configurar `FLASK_SECRET_KEY`.
- **`requerimientos.md`:** RNF10 y RNF11 quedan como implementados.
- **`informe_tecnico.md`:** actualizar el alcance y agregar la justificación de Flask frente a Django.
- **`diseno_integrado.md`:** el diagrama de arquitectura muestra dos presentaciones (consola y web) sobre la misma capa de negocio.
- **`registro_pruebas.md` y `uso_IA.md`:** agregar las pruebas nuevas y el uso de IA de este sprint.
