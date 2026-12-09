# Viajes Aventura

Sistema de gestión de destinos, paquetes turísticos y reservas para la agencia Viajes Aventura.
Proyecto ES4 · TI3021 Programación Orientada a Objeto Seguro.

**Sprint 2:** diseño integrado de los tres hitos, CRUD de Destinos por capas con SQLite y MySQL, e inicio de sesión con roles.

**Sprint 3 (integración):** el **administrador** gestiona destinos, prepara paquetes con sus salidas, consulta reservas, registra el avance del viaje y revisa pasajeros por paquete, período y estado; el **cliente** se registra, reserva para sus pasajeros y consulta sus reservas y el historial de su viaje.

**Sprint 4 (Desafío Experto):** interfaz web con Flask que usa los mismos servicios que la consola, con formularios protegidos contra CSRF y sesión firmada (RNF10 y RNF11).

## Estructura por capas

```
Viajes-Aventura/
├── presentation/                 # Presentación: pide datos y muestra resultados
│   ├── console.py                # Base de los menús, limpieza de pantalla y formatos
│   ├── start_menu.py             # Iniciar sesión / registrarse
│   ├── admin_menu.py             # Menú del administrador
│   ├── client_menu.py            # Menú del cliente
│   ├── destination_menu.py       # CRUD de Destinos
│   ├── package_menu.py           # Paquetes y salidas (administrador)
│   ├── trip_view.py              # Reservas y avance con historial
│   └── catalog_view.py
├── business/                     # Servicio / negocio: reglas de cada caso de uso
│   ├── auth_service.py           # Registro, login, bcrypt y bloqueo
│   ├── permissions.py            # Control de acceso por rol
│   ├── destination_service.py
│   ├── package_service.py        # Paquetes y salidas
│   ├── catalog_service.py
│   ├── reservation_service.py
│   ├── trip_service.py           # Reservas, avance e informe (administrador)
│   ├── service_factory.py        # Arma los servicios de una sesión (consola y web)
│   └── exceptions.py
├── domain/                       # Dominio: entidades que validan sus propios datos
│   ├── destination.py
│   ├── user.py                   # User y Session
│   ├── package.py                # Package y Departure
│   ├── reservation.py            # Reservation, Passenger y regla de avance
│   ├── catalog.py
│   ├── validation.py
│   └── exceptions.py
├── persistence/                  # Persistencia: conexión y SQL (único lugar con SQL)
│   ├── database.py               # SQLite y MySQL con la misma interfaz
│   ├── destination_repository.py
│   ├── user_repository.py
│   ├── package_repository.py
│   ├── reservation_repository.py
│   ├── schema_sqlite.sql         # Modelo físico v2
│   ├── schema_mysql.sql          # Modelo físico v2 para MySQL 8
│   ├── seed_data.sql             # Datos ficticios (ambos motores)
│   └── validation_queries.py     # Las diez preguntas de validación
├── web/                          # Presentación web (Flask): usa los mismos servicios
│   ├── __init__.py               # create_app: configuración, CSRF, cabeceras y errores
│   ├── auth.py                   # Login, registro, cierre de sesión y decoradores por rol
│   ├── client.py                 # Pantallas del cliente
│   ├── admin.py                  # Pantallas del administrador
│   ├── forms.py                  # Formularios Flask-WTF
│   ├── photos.py                 # Fotos de los destinos y sus créditos
│   ├── templates/                # Plantillas Jinja2
│   └── static/                   # CSS, JavaScript e imágenes locales
├── tests/                        # Pruebas automáticas (ambos motores)
├── docs/                         # Requerimientos, modelos y validación
├── main.py                       # Programa de consola: inicio de sesión y menú según el rol
├── run_web.py                    # Programa web: http://127.0.0.1:5000
├── startup.py                    # Arranque común: reloj, base, tablas y administrador
├── init_db.py                    # Crea la base y carga los datos de ejemplo
├── validate_db.py                # Responde las diez preguntas
├── config.py                     # Lee la configuración desde .env
├── .env.example
└── requirements.txt
```

Convención: código Python y SQL en inglés; mensajes al usuario en español.

## Preparar el entorno

Requisitos: Python 3.10 o superior. Para MySQL: MySQL Server 8.0.16 o superior.

1. Clonar el repositorio y entrar a la carpeta del proyecto.
2. Crear y activar un entorno virtual:
   - Windows: `python -m venv .venv` y luego `.venv\Scripts\activate`
   - macOS / Linux: `python3 -m venv .venv` y luego `source .venv/bin/activate`
3. Instalar las dependencias: `pip install -r requirements.txt` (`bcrypt`, `python-dotenv`, `mysql-connector-python`, `Flask` y `Flask-WTF`).
4. Copiar la configuración de ejemplo y completarla:
   - Windows: `copy .env.example .env`
   - macOS / Linux: `cp .env.example .env`

## Elegir el motor de base de datos

El motor se elige en `.env` con `DB_ENGINE`; el código no cambia.

**SQLite** (no requiere instalar nada):

```
DB_ENGINE=sqlite
SQLITE_PATH=viajes_aventura.db
```

**MySQL:** crear la base una vez (MySQL Workbench o consola) y poner las credenciales en `.env`:

```sql
CREATE DATABASE viajes_aventura CHARACTER SET utf8mb4;
```

```
DB_ENGINE=mysql
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=tu_clave
MYSQL_DATABASE=viajes_aventura
```

## Cuentas de usuario

Agregar en `.env` (contraseñas de al menos 8 caracteres, con letras y números):

```
ADMIN_EMAIL=admin@viajesaventura.cl
ADMIN_PASSWORD=una_clave_segura1
SEED_PASSWORD=otra_clave_segura2
```

- **ADMIN_EMAIL / ADMIN_PASSWORD:** al iniciar, el programa crea esa cuenta de administrador si no existe (si ya existe, no la modifica). El registro público solo crea clientes.
- **APP_TODAY** (opcional, solo para demostrar): fecha simulada `AAAA-MM-DD`. El programa la muestra al iniciar. Dejarla comentada en el uso normal.
- **SEED_PASSWORD:** contraseña de todos los usuarios de los datos de ejemplo: `admin@viajesaventura.test` (administrador), `ana@correo.test`, `pedro@correo.test` y `carla@correo.test` (clientes).

Las contraseñas se guardan con hash `bcrypt`, nunca en texto. Tras 3 intentos fallidos la cuenta se bloquea 5 minutos.

## Crear la base y cargar los datos de ejemplo

```
python init_db.py            # crea las tablas si no existen
python init_db.py --seed     # además carga los datos ficticios (solo en una base vacía)
python init_db.py --reset    # BORRA todo, recrea las tablas y carga los datos (pide confirmación)
```

## Usar el programa

```
python main.py
```

Pantalla de inicio: **1. Iniciar sesión**, **2. Registrarme como cliente**, **0. Salir**. Cada vez que se elige una opción la pantalla se limpia; para limpiarla a mano: `clear` o Ctrl + L en Git Bash, `cls` en PowerShell o CMD.

**Menú del cliente**

```
1. Ver paquetes disponibles        (tabla con fechas, precio y cupos; luego el detalle de una salida, opcional)
2. Reservar un paquete             (muestra el detalle, pide pasajeros con nombre y RUT, el teléfono de contacto y el total antes de confirmar)
3. Mis reservas                    (vigentes e historial)
4. Ver pasajeros, avance e historial ([x] completada, [>] en curso, [ ] pendiente; fecha y responsable de cada cambio)
5. Cancelar una reserva            (solo propias y antes de que empiece el viaje)
6. Ver destinos
0. Cerrar sesión
```

Reglas: solo se reservan salidas futuras de paquetes activos; si los cupos no alcanzan se muestra "No hay cupos suficientes" y no se guarda nada; una persona (mismo documento) no puede estar dos veces en la misma salida; la reserva guarda el precio contratado; un cliente no puede ver ni cancelar reservas de otra persona.

**Menú del administrador**

```
1. Gestionar destinos                      (CRUD, ver más abajo)
2. Gestionar paquetes y salidas
3. Ver próximas salidas de paquetes        (tabla y detalle opcional)
4. Consultar reservas                      (todas o las de una salida)
5. Ver pasajeros y avance de una reserva
6. Registrar avance del viaje              (un pasajero o todos; en curso o completada)
7. Pasajeros por paquete, período y estado (pendiente, viajando, finalizado)
0. Cerrar sesión
```

**Paquetes y salidas:** 1. Registrar paquete (nombre, descripción, precio fijo por persona y de 2 a 10 destinos activos en orden de visita) · 2. Listar paquetes · 3. Programar salida (fechas DD-MM-AAAA posteriores a hoy y cupos) · 4. Retirar paquete · 5. Reactivar paquete. El precio y el itinerario no se modifican: un paquete que ya no sirve se retira y sus reservas se conservan.

**Avance del viaje:** las etapas avanzan en el orden del itinerario y solo hacia adelante (pendiente → en curso → completada). No se registra avance antes de que empiece el viaje ni en reservas canceladas. Cada cambio guarda su fecha y el administrador que lo registró, y el cliente lo ve en su historial.

### CRUD de Destinos (administrador)

```
=== Viajes Aventura · Gestión de destinos ===
1. Registrar destino
2. Listar destinos activos
3. Listar todos los destinos (incluye retirados)
4. Buscar destino por id
5. Modificar destino
6. Eliminar o retirar destino
7. Reactivar destino retirado
0. Volver
```

**Política de eliminación acordada:**
- Un destino que **nunca** se usó en un paquete se **elimina**.
- Un destino incluido en algún paquete se **retira** (`active = 0`): deja de ofrecerse, pero los paquetes, reservas y viajes anteriores conservan su información. Se puede reactivar.

**Validaciones:** nombre y país obligatorios (2 a 100 / 60 caracteres, solo letras, espacios, `.`, `'` y `-`), descripción de hasta 500 caracteres, sin destinos repetidos (mismo nombre y país, sin importar mayúsculas) e id numérico. Los errores se muestran en español y el programa no se cae.

### Demostración con tres destinos ficticios

Con una base vacía, en `python main.py`, iniciar sesión como administrador y elegir **Gestionar destinos**:

1. Opción 1: registrar *Santiago / Chile*, *Buenos Aires / Argentina* y *Mendoza / Argentina*.
2. Opción 1 otra vez con *mendoza / argentina* → `Error: Ya existe el destino Mendoza (Argentina).`
3. Opción 5: modificar la descripción de Mendoza.
4. Salir del programa, volver a ejecutar `python main.py` → opción 2: los tres destinos siguen ahí (persistencia al reiniciar).
5. Opción 6 sobre un destino sin paquetes → se elimina.
6. Con los datos de ejemplo (`--seed`), opción 6 sobre *Santiago* → se retira, porque está en paquetes.
7. Cambiar `DB_ENGINE` en `.env` y repetir los pasos con el otro motor.

## Demostración del recorrido completo (Sprint 3)

El administrador prepara la oferta → el cliente reserva → el administrador registra una etapa → el cliente consulta su historial. Cerrar el programa entre cada paso demuestra que todo se conserva al reiniciar.

Con los datos de ejemplo (`python init_db.py --reset`):

1. **Administrador** → 2. Gestionar paquetes y salidas → 1. Registrar paquete: *Capitales del Sur*, precio `380000`, destinos `5, 2` (Montevideo y Buenos Aires). Luego 3. Programar salida: `10-01-2027` al `14-01-2027`, 6 cupos.
2. Cerrar el programa. **Ana** (`ana@correo.test`) → 2. Reservar un paquete → la salida nueva, 2 pasajeros: *Ana Rojas 111111111* y *Luis Rojas 222222222* → país Enter (Chile, +56) y teléfono `912345678` → confirma $760.000.
3. Probar entradas inválidas: el RUT `11.111.111-1` se rechaza porque debe ir con 8 dígitos y el verificador, sin puntos ni guion; el teléfono `91234567` se rechaza porque en Chile son 9 dígitos; reservar de nuevo la misma salida para `111111111` → `Ya hay una reserva confirmada en esta salida para el RUT 111111111`.
4. Para registrar el avance hace falta que el viaje haya empezado. Agregar en `.env` la fecha simulada `APP_TODAY=2027-01-11`, reiniciar, entrar como **administrador** → 6. Registrar avance del viaje → la reserva nueva → Enter (todos) → etapa `1` → `2` (completada).
5. Reiniciar. **Ana** → 3. Mis reservas y 4. Ver pasajeros, avance e historial: Montevideo completada, con la fecha y el nombre del administrador que la registró.
6. Quitar `APP_TODAY` del `.env` al terminar. Sin fecha simulada también se puede usar la reserva 1 de los datos de ejemplo (viaje de Ana ya iniciado: Santiago completada, Mendoza en curso).

El mismo recorrido está automatizado en `tests/test_menus.py` → `test_complete_journey_of_slide_six_survives_a_restart`. Los casos probados, con resultado esperado, observado y corrección, están en [docs/registro_pruebas.md](docs/registro_pruebas.md).

## Usar la versión web

La web usa la misma base, las mismas cuentas y las mismas reglas que la consola.

1. Generar una clave secreta y pegarla en `.env` como `FLASK_SECRET_KEY`:

   ```
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   ```
   FLASK_SECRET_KEY=la_clave_generada
   ```

   La clave firma la cookie de sesión. Si falta, la web no arranca y explica cómo generarla. No se comparte ni se sube al repositorio.
2. Iniciar el servidor:

   ```
   python run_web.py
   ```
3. Abrir **http://127.0.0.1:5000** en el navegador. Para detenerlo: Ctrl + C.

El servidor escucha solo en el propio computador (`127.0.0.1`) y sin modo de depuración.

**Cliente:** Inicio, Paquetes (cada salida con su ruta, fechas, precio y cupos), reserva en dos pasos (primero revisa pasajeros y total, después confirma), Mis reservas con el avance de cada pasajero y cancelación, y Destinos.

**Administrador:** Salidas, Paquetes (crear, editar, retirar, reactivar y programar salidas), Destinos (crear, editar, eliminar o retirar y reactivar), Reservas con registro del avance, e Informe de pasajeros por paquete, período y estado.

**Seguridad de la web:**
- Todo cambio de datos se hace por POST con token CSRF; un formulario sin token se rechaza (RNF11).
- La sesión guarda solo el id del usuario, en una cookie firmada `HttpOnly` y `SameSite=Lax` que vence a los 30 minutos.
- Los permisos se comprueban en los servicios: un cliente recibe 403 en las páginas del administrador y una reserva ajena responde 404.
- Jinja escapa todo el texto ingresado por usuarios; no se usa `|safe`.
- Cabeceras `Content-Security-Policy`, `X-Frame-Options` y `X-Content-Type-Options`; CSS, JavaScript e imágenes son archivos locales.
- Si la base no está disponible se muestra una página 503 en español, sin detalles técnicos.

Las fotos de los destinos son de Wikimedia Commons; los autores y licencias aparecen en el pie de cada página.

## Validar el diseño de la base de datos

```
python init_db.py --seed
python validate_db.py
```

Responde las diez preguntas de validación con los datos de ejemplo. Las respuestas explicadas están en [docs/validacion_bd.md](docs/validacion_bd.md).

## Pruebas automáticas

```
python -m unittest -v
```

- **SQLite:** siempre se ejecutan, con una base temporal.
- **MySQL:** se ejecutan si se define `MYSQL_TEST_DATABASE` en `.env` con una base **aparte y vacía**, porque las pruebas borran sus tablas:

  ```sql
  CREATE DATABASE viajes_aventura_test CHARACTER SET utf8mb4;
  ```
  ```
  MYSQL_TEST_DATABASE=viajes_aventura_test
  ```

  Sin esa variable, las pruebas de MySQL aparecen como `skipped`.

Resultado esperado con ambos motores: `Ran 304 tests` y `OK`. Las pruebas comprueban:

- conexión, creación de las 8 tablas, claves foráneas, `CHECK`, `UNIQUE` y `rollback`;
- consultas parametrizadas: `' OR '1'='1` no encuentra filas y un valor malicioso se guarda como texto;
- errores del motor convertidos en `DatabaseError`; contraseña de MySQL incorrecta → mensaje en español;
- el CRUD completo de Destinos por capas, incluida la política de eliminar o retirar;
- que los datos se conservan al reiniciar (una conexión nueva los encuentra);
- el menú de consola de principio a fin (cliente y administrador);
- registro, login con bcrypt, mensaje genérico ante datos incorrectos y bloqueo tras 3 intentos;
- permisos por rol: un cliente no puede modificar destinos ni ver reservas ajenas;
- catálogo, reserva con pasajeros, mini desafío de los 3 cupos, cancelación y avance del viaje;
- una persona no puede ocupar dos cupos de la misma salida;
- paquetes y salidas del administrador, registro de avance con fecha y responsable, etapas en orden, informe de pasajeros;
- el recorrido completo administrador → cliente → administrador → cliente con reinicio entre cada paso;
- la web: CSRF, cookies y cabeceras, 403 para el cliente en páginas del administrador, reservas ajenas, texto escapado, redirecciones solo internas, reserva y cancelación, CRUD del administrador, avance, informe y página 503;
- la actualización automática de una base creada en el Sprint 2;
- las diez respuestas de validación con los datos de ejemplo.

## Documentación

- [Requerimientos v3](docs/requerimientos.md)
- [Diseño integrado: BPMN, casos de uso, clases, arquitectura y revisión con IA](docs/diseno_integrado.md)
- [Modelo físico v2](docs/modelo_fisico_v2.md)
- [Validación de la BD: las diez preguntas y el mini desafío](docs/validacion_bd.md)
- [Registro de pruebas y correcciones (Sprints 3 y 4)](docs/registro_pruebas.md)
- [Plan del Sprint 4: interfaz web con Flask](docs/plan_web.md)
- [Informe técnico (borrador)](docs/informe_tecnico.md)
- [Uso de herramientas de IA](docs/uso_IA.md)
- [Modelo físico v1](docs/modelo_fisico_v1.md) (histórico)

## Flujo de trabajo con Git

Toda integración a `main` pasa por un Pull Request revisado; el push directo a `main` está prohibido.

1. Crear una rama por tarjeta de Jira, por ejemplo `feature/sprint2-crud-destinos`.
2. Hacer commit y publicar la rama.
3. Abrir un Pull Request hacia `main` con la clave de la tarjeta en el título.
4. Revisar el PR con la lista de control y dejar el resultado como comentario:
   - las pruebas pasan (`python -m unittest -v`) con SQLite y MySQL;
   - no se sube `.env` ni ninguna contraseña;
   - el código está en inglés y los mensajes al usuario en español;
   - el cambio cumple el criterio de aceptación de la tarjeta.
5. Integrar el PR y enlazarlo en la tarjeta de Jira.
