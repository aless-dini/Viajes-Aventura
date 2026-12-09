# Informe técnico – Viajes Aventura

## Portada

| | |
|---|---|
| Asignatura | TI3021 Programación Orientada a Objeto Seguro · Unidad 4 |
| Proyecto | Viajes Aventura: gestión de destinos, paquetes y reservas con seguimiento del viaje |
| Integrante | Alessandro Dini – Líder de Proyecto, Product Owner, Scrum Master y desarrollo (proyecto individual autorizado por el docente) |
| Repositorio | https://github.com/aless-dini/Viajes-Aventura |
| Jira | https://proyecto-viaje-aventura.atlassian.net (proyecto SCRUM) |
| Commit final | [hash del commit entregado en `main`] |
| Fecha | [fecha de entrega] |

Las secciones siguen el orden de la guía: requerimientos, diagramas UML y BPMN, planificación ágil, justificación técnica, código fuente y aplicación funcional. En cada una se indica la necesidad de la agencia, la decisión tomada, la evidencia en el proyecto y el resultado comprobado.

---

## 1. Requerimientos

**Necesidad.** La agencia vende paquetes turísticos, no destinos sueltos. Cada paquete tiene un recorrido ordenado de destinos y varias fechas de salida con cupos limitados. Hoy todo se lleva a mano, lo que genera:
- falta de control de los destinos disponibles;
- dificultades para gestionar los paquetes;
- problemas para registrar y seguir las reservas;
- riesgos con los datos sensibles de los clientes.

La agencia necesita que sus clientes reserven para varios pasajeros, seguir el avance de cada viaje y consultar después quién viajó, cuándo y en qué estado, aunque el programa se haya cerrado.

**Objetivo.** Un sistema por capas, con inicio de sesión por rol, sobre una base de datos persistente (SQLite o MySQL). Se usa desde la consola y desde una interfaz web, y las dos comparten la misma lógica de negocio.

**Alcance.**

| Incluye | No incluye |
|---|---|
| Destinos, paquetes con itinerario, salidas con cupos, reservas con pasajeros, avance por etapa con historial, informes para la agencia, dos roles, consola e interfaz web. | Pagos en línea y precios por destino. |

**Documento de requerimientos.** El detalle está en [requerimientos.md](requerimientos.md) (versión 4): 18 requerimientos funcionales y 12 no funcionales. Cada uno tiene identificador, descripción, prioridad y un criterio de aceptación que se puede comprobar.

**Clasificación y prioridad.**

| Prioridad | Funcionales | No funcionales |
|---|---|---|
| Alta | RF01–RF12: registro, login, roles, destinos, paquetes, salidas, disponibilidad, reserva e historial del cliente | RNF01 (bcrypt), RNF02 (validación), RNF03 (SQL parametrizado), RNF04 (dos motores), RNF09 (credenciales en `.env`), RNF12 (datos personales) |
| Media | RF13 (modificar, retirar y reactivar paquete), RF16 (avance del viaje), RF17 (pasajeros por paquete, período y estado), RF18 (reservas para el administrador) | RNF05 (errores), RNF06 (idioma), RNF07 (capas), RNF08 (bloqueo por intentos), RNF10 (interfaz gráfica), RNF11 (CSRF y sesión) |
| Baja | RF14 (cancelar reserva), RF15 (cerrar sesión) | — |

**Criterio de prioridad.**
- **Alta:** lo pide el encargo o, sin ello, el sistema no funciona.
- **Media:** mejora la gestión de la agencia.
- **Baja:** es deseable.

**Respuesta a la problemática.** Cada requisito de la guía tiene al menos un requerimiento que lo cubre:

| Requisito de la guía | Requerimientos |
|---|---|
| Registrar, modificar, eliminar y listar destinos | RF04, RF05, RF06, RF07 |
| Crear paquetes combinando múltiples destinos | RF08 |
| Definir fechas y costos asociados | RF08 (precio), RF09 (salidas con fechas y cupos) |
| Consultar disponibilidad de paquetes | RF10 |
| Calcular costos en base a los destinos seleccionados | RF08 y RF11 (ver la decisión siguiente) |
| Registrarse y autenticarse | RF01, RF02, RF15 |
| Realizar reservas y almacenarlas en una base de datos | RF11, RF14, RNF04 |
| Consultar historial de reservas | RF12, RF18 |
| Seguimiento de reservas (contexto del problema) | RF16, RF17, RF18 |
| Implementar autenticación de usuarios | RF02, RF03, RNF01, RNF08 |
| Validar datos ingresados por el usuario | RNF02, RNF03, RF11 (formato del RUT y del teléfono) |
| Proteger credenciales y datos sensibles | RNF01, RNF09, RNF11, RNF12 |

**Decisiones sobre el negocio.**
- **Costo por paquete.** El costo se calcula a partir de los destinos elegidos, pero no se arma sumando un precio por destino:
  - la agencia fija un precio por persona para cada combinación de destinos (el paquete), porque incluye traslados entre ciudades y no vende destinos sueltos;
  - el costo de una reserva es `precio por persona × número de pasajeros`, y se guarda en la reserva;
  - otra combinación de destinos es otro paquete, con su propio precio;
  - así, un cambio de precio posterior no altera lo que ya pagó un cliente.
- **Historial.** Un destino o paquete que ya se usó no se borra: se retira, para conservar el historial.
- **RUT de los pasajeros.** Se escribe con 8 dígitos y el dígito verificador, sin puntos ni guion (por ejemplo `123456785`), y se comprueba el verificador. Un solo formato evita que la misma persona aparezca escrita de dos maneras.

---

## 2. Diagramas UML y BPMN

Todos los diagramas están en [diagramas/diseno_integrado.drawio](diagramas/diseno_integrado.drawio), una pestaña por diagrama. Se abren en app.diagrams.net; cada pestaña se exporta como imagen para el PDF (*Archivo → Exportar como → PNG*).

| Diagrama | Qué muestra |
|---|---|
| BPMN 1 · Destinos | Registrar y modificar destinos, y la decisión de eliminar o retirar. Carriles: Administrador y Sistema. |
| BPMN 2 · Paquetes | Itinerario con destinos activos y programación de salidas con fecha, precio y cupos. Carriles: Administrador y Sistema. |
| BPMN 3 · Reserva y viaje | Revisión de cupos y de documento repetido, confirmación, registro de etapas e historial. Carriles: Cliente, Sistema y Administrador. |
| UML de casos de uso | 16 casos de uso del Administrador y el Cliente, con sus «include». |
| UML de clases (dominio) | 9 clases (`Destination`, `Package`, `Departure`, `DepartureOffer`, `Passenger`, `Reservation`, `StageStatus`, `User`, `Session`) con atributos, métodos, relaciones y multiplicidades, con los mismos nombres del código. |
| Modelo entidad-relación | 8 tablas con tipos, restricciones, PK, FK y cardinalidades ([modelo_fisico_v2.md](modelo_fisico_v2.md)). |

*[Insertar aquí la imagen de cada pestaña.]*

**Coherencia y trazabilidad.** Cada requerimiento se puede seguir desde el modelo hasta una prueba automática:

| Requerimiento | Caso de uso | BPMN | Clase | Tabla | Prueba |
|---|---|---|---|---|---|
| RF01 Registrar cliente | Registrarse como cliente | — | `User` | `users` | `test_register_creates_a_client_with_hashed_password` |
| RF02 Iniciar sesión | Iniciar sesión | — | `User`, `Session` | `users` | `test_login_returns_session_with_role` |
| RF03 Acceso por rol | Todos, según el actor | Carriles | `Session` | `users.role` | `test_client_can_read_but_not_change_destinations` |
| RF04 Registrar destino | Registrar destino | 1 | `Destination` | `destinations` | `test_create_and_read` |
| RF05 Modificar destino | Modificar destino | 1 | `Destination` | `destinations` | `test_update` |
| RF06 Eliminar o retirar destino | Eliminar o retirar destino | 1 (decisión) | `Destination.retire()` | `itinerary_stops` (`ON DELETE RESTRICT`) | `test_used_destination_is_retired_not_deleted` |
| RF07 Listar destinos | Consultar destinos | — | `Destination` | `destinations` | `test_list_three_fictitious_destinations` |
| RF08 Crear paquete | Preparar paquete e itinerario | 2 | `Package` | `packages`, `itinerary_stops` | `test_create_package_keeps_route_in_order` |
| RF09 Programar salidas | Programar salida | 2 | `Departure` | `departures` | `test_schedule_departure_appears_in_the_catalog` |
| RF10 Disponibilidad | Consultar paquetes disponibles | 3 | `DepartureOffer` | `departures`, `passengers` | `test_catalog_shows_only_future_departures_with_slots` |
| RF11 Reservar | Reservar con pasajeros | 3 | `Reservation`, `Passenger`, `ContactPhone` | `reservations`, `passengers` | `test_book_stores_price_total_and_passengers`, `test_rut_accepts_only_eight_digits_and_check_digit`, `test_chile_needs_exactly_nine_digits` |
| RF12 Reservas e historial | Consultar mis reservas e historial | 3 | `Reservation`, `StageStatus` | `reservations`, `stage_progress` | `test_reservations_are_split_into_current_and_history` |
| RF13 Modificar, retirar y reactivar paquete | Retirar o reactivar paquete | 2 | `Package` | `packages` | `test_package_with_reservations_keeps_its_itinerary` |
| RF14 Cancelar reserva | Cancelar reserva | 3 | `Reservation` | `reservations.status` | `test_cancel_frees_the_slots` |
| RF15 Cerrar sesión | Iniciar sesión | — | `Session` | — | `test_logout_only_by_post_and_ends_the_session` |
| RF16 Avance del viaje | Registrar avance de etapa | 3 | `StageStatus` | `stage_progress` | `test_complete_current_stage_for_all_passengers_keeps_date_and_person` |
| RF17 Pasajeros por paquete, período y estado | Consultar pasajeros por paquete, período y estado | — | `Passenger`, `StageStatus` | `passengers`, `stage_progress` | `test_passenger_report_by_package_period_and_status` |
| RF18 Reservas (administrador) | Consultar reservas y su avance | 3 | `Reservation` | `reservations` | `test_admin_lists_reservations_of_a_departure` |

**Ejemplo de una regla en todos los modelos.** *Un destino usado en un paquete se retira, no se borra.* La regla aparece en:
- el BPMN 1, como decisión;
- el caso de uso "Eliminar o retirar destino";
- el método `Destination.retire()`;
- la restricción `ON DELETE RESTRICT` de `itinerary_stops`;
- la prueba `test_used_destination_is_retired_not_deleted`.

---

## 3. Planificación ágil

**Marco de trabajo.** Scrum adaptado a un proyecto individual (autorizado por el docente).
- Los sprints duran una semana y coinciden con las 4 semanas de la Unidad 4.
- El backlog y los sprints se gestionan en Jira (proyecto SCRUM).
- El código se integra en GitHub: cada sprint trabaja en su rama, que entra a `main` solo mediante un Pull Request.

### 3.1 Roles y responsabilidades

| Rol | Responsable | Responsabilidades |
|---|---|---|
| Líder de Proyecto | Alessandro Dini | Coordinar las actividades, hacer el seguimiento de cada sprint, supervisar que se cumplan las tarjetas y mantener la comunicación con el docente. |
| Product Owner | Alessandro Dini | Traducir la guía en requerimientos, priorizar el Product Backlog y aceptar cada tarjeta según su criterio de aceptación. |
| Scrum Master | Alessandro Dini | Planificar cada sprint, mantener el tablero al día y detectar bloqueos. |
| Desarrollo | Alessandro Dini | Diseñar, programar, probar y documentar. |
| Revisión | Alessandro Dini (autorrevisión) | Revisar cada PR contra los criterios de aceptación antes de integrarlo. |

### 3.2 Product Backlog

El backlog se organiza en **4 épicas, una por sprint**, con **52 tarjetas**:
- **Historias:** una por requerimiento; por ejemplo, *RF11 · Reservar paquete*.
- **Tareas:** diseño, pruebas, documentación y entrega.

| Épica | Contenido | Tarjetas |
|---|---|---|
| SCRUM-5 · Sprint 1 | Requerimientos, modelo físico v1 y proyecto base | 8 |
| SCRUM-6 · Sprint 2 | Diseño integrado, MySQL, autenticación y destinos | 15 |
| SCRUM-7 · Sprint 3 | Paquetes, reservas, seguimiento del viaje y consultas | 15 |
| SCRUM-8 · Sprint 4 | Interfaz web, calidad, informe y entrega | 14 |

**Criterio de priorización.**
- La prioridad de cada historia es la misma de su requerimiento:
  - **Muy alta:** sin ella no hay entrega (cierre del Hito 1, base para la web, informe y subida al AAI).
  - **Alta:** lo que pide el encargo o lo que necesita el resto para funcionar. Por ejemplo, el login va antes que las reservas.
  - **Media:** lo que mejora la gestión.
  - **Baja:** lo deseable.
- El orden de los sprints sigue las dependencias: primero los datos y el acceso, después los destinos, luego los paquetes y las reservas, y al final la interfaz y la entrega.
- Dos historias de prioridad media y baja (RNF08 y RF14) se adelantaron porque se terminaron antes de lo planificado.

**Product Backlog priorizado** (estado en Jira al 08-12-2026, ordenado por prioridad y luego por sprint):

| # | Prioridad | Tarjeta | Tipo | Historia o tarea | Sprint | Estado |
|---|---|---|---|---|---|---|
| 1 | Muy alta | SCRUM-42 | Tarea | Tarea 5 · Probar SQLite y cerrar el hito | 1 | Finalizado |
| 2 | Muy alta | SCRUM-38 | Tarea | Informe técnico completo | 4 | Finalizado |
| 3 | Muy alta | SCRUM-40 | Tarea | Subir la entrega al AAI (con un día de margen) | 4 | Finalizado |
| 4 | Muy alta | SCRUM-54 | Tarea | Web 1 · Refactor: fábrica de servicios y lógica fuera de los menús | 4 | Finalizado |
| 5 | Alta | SCRUM-9 | Tarea | Definir roles y orden de trabajo (proyecto individual) | 1 | Finalizado |
| 6 | Alta | SCRUM-10 | Tarea | Tarea 1 · Redactar requerimientos | 1 | Finalizado |
| 7 | Alta | SCRUM-11 | Tarea | Revisar y ajustar el Product Backlog | 1 | Finalizado |
| 8 | Alta | SCRUM-15 | Tarea | Tarea 2 · Bocetar la base de datos | 1 | Finalizado |
| 9 | Alta | SCRUM-16 | Tarea | Tarea 4 · Preparar el proyecto base | 1 | Finalizado |
| 10 | Alta | SCRUM-41 | Tarea | Tarea 3 · Revisar y subir el diseño | 1 | Finalizado |
| 11 | Alta | SCRUM-12 | Tarea | Tarjeta 3 · Elaborar el UML de casos de uso | 2 | Finalizado |
| 12 | Alta | SCRUM-13 | Tarea | Tarjeta 4 · Elaborar el UML de clases y definir la arquitectura | 2 | Finalizado |
| 13 | Alta | SCRUM-14 | Tarea | Tarjeta 2 · Modelar los tres procesos BPMN | 2 | Finalizado |
| 14 | Alta | SCRUM-18 | Historia | RNF04 · Doble motor de base de datos (SQLite y MySQL) | 2 | Finalizado |
| 15 | Alta | SCRUM-19 | Historia | RF01 · Registrar cliente | 2 | Finalizado |
| 16 | Alta | SCRUM-20 | Historia | RF02 · Iniciar sesión | 2 | Finalizado |
| 17 | Alta | SCRUM-21 | Historia | RF03 · Controlar acceso por rol | 2 | Finalizado |
| 18 | Alta | SCRUM-23 | Historia | RF04 · Registrar destino | 2 | Finalizado |
| 19 | Alta | SCRUM-24 | Historia | RF05 · Modificar destino | 2 | Finalizado |
| 20 | Alta | SCRUM-25 | Historia | RF06 · Eliminar destino | 2 | Finalizado |
| 21 | Alta | SCRUM-26 | Historia | RF07 · Listar destinos | 2 | Finalizado |
| 22 | Alta | SCRUM-28 | Historia | RF08 · Crear paquete turístico | 3 | Finalizado |
| 23 | Alta | SCRUM-29 | Historia | RF09 · Programar salidas | 3 | Finalizado |
| 24 | Alta | SCRUM-30 | Historia | RF10 · Consultar disponibilidad | 3 | Finalizado |
| 25 | Alta | SCRUM-31 | Historia | RF11 · Reservar paquete | 3 | Finalizado |
| 26 | Alta | SCRUM-32 | Historia | RF12 · Consultar historial de reservas | 3 | Finalizado |
| 27 | Alta | SCRUM-48 | Historia | RF12 · Reservas vigentes e historial del viaje para el cliente | 3 | Finalizado |
| 28 | Alta | SCRUM-49 | Tarea | Error · Una persona podía reservar dos veces la misma salida con el mismo RUT | 3 | Finalizado |
| 29 | Alta | SCRUM-50 | Tarea | Laboratorio de pruebas y correcciones (ambos motores) | 3 | Finalizado |
| 30 | Alta | SCRUM-39 | Tarea | Ensayo de la defensa individual | 4 | Finalizado |
| 31 | Alta | SCRUM-55 | Tarea | Web 2 · Base Flask: configuración, CSRF, errores y plantilla base | 4 | Finalizado |
| 32 | Alta | SCRUM-56 | Tarea | Web 3 · Login, registro y cierre de sesión | 4 | Finalizado |
| 33 | Alta | SCRUM-57 | Tarea | Web 4 · Cliente: catálogo, reserva y mis reservas | 4 | Finalizado |
| 34 | Alta | SCRUM-60 | Tarea | Web 7 · Seguridad, pruebas web y documentación | 4 | Finalizado |
| 35 | Media | SCRUM-17 | Tarea | Sprint Review y Retrospectiva del Sprint 0 + secciones del informe | 1 | Finalizado |
| 36 | Media | SCRUM-22 | Historia | RNF11 · Formularios y sesiones seguros | 2 | Finalizado |
| 37 | Media | SCRUM-43 | Tarea | Tarjeta 1 · Finalizar y validar la base de datos (modelo físico v2) | 2 | Finalizado |
| 38 | Media | SCRUM-44 | Tarea | Tarjeta 5 · Implementar el CRUD de Destinos por capas (SQLite y MySQL) | 2 | Finalizado |
| 39 | Media | SCRUM-33 | Historia | RF13 · Retirar y reactivar paquete | 3 | Finalizado |
| 40 | Media | SCRUM-45 | Historia | RF16 · Registrar avance del viaje con fecha y responsable | 3 | Finalizado |
| 41 | Media | SCRUM-46 | Historia | RF17 · Consultar pasajeros por paquete, período y estado | 3 | Finalizado |
| 42 | Media | SCRUM-47 | Historia | RF18 · Consultar reservas y su avance (administrador) | 3 | Finalizado |
| 43 | Media | SCRUM-51 | Tarea | Revisión crítica de una regla | 3 | Finalizado |
| 44 | Media | SCRUM-52 | Tarea | Actualizar modelos y documentación con el código del Sprint 3 | 3 | Finalizado |
| 45 | Media | SCRUM-34 | Historia | RNF08 · Bloqueo por intentos fallidos | 4 | Finalizado |
| 46 | Media | SCRUM-35 | Historia | RNF05 · Manejo de errores | 4 | Finalizado |
| 47 | Media | SCRUM-36 | Historia | RNF04 · Prueba completa en MySQL desde cero | 4 | Finalizado |
| 48 | Media | SCRUM-58 | Tarea | Web 5 · Admin: destinos, paquetes y salidas | 4 | Finalizado |
| 49 | Media | SCRUM-59 | Tarea | Web 6 · Admin: reservas, avance del viaje e informe de pasajeros | 4 | Finalizado |
| 50 | Baja | SCRUM-27 | Historia | RF15 · Cerrar sesión | 2 | Finalizado |
| 51 | Baja | SCRUM-53 | Tarea | Unificar «Ver paquetes» y «Ver detalle de una salida» en el menú del cliente | 3 | Finalizado |
| 52 | Baja | SCRUM-37 | Historia | RF14 · Cancelar reserva | 4 | Finalizado |

### 3.3 Sprint Backlog, tiempos y entregables

| Sprint | Fechas | Objetivo | Tarjetas principales | Entregable | Integración |
|---|---|---|---|---|---|
| **1 · Hito 1** (semana 15) | 18 al 22 de nov. | Requerimientos priorizados, modelo físico v1, proyecto base por capas y prueba de SQLite | SCRUM-9, 10, 11, 15, 16, 41, 42 | `requerimientos.md` v1, `modelo_fisico_v1.md`, estructura de capas, prueba de SQLite | PR #1 y #2 (19-11) |
| **2 · Diseño integrado, login y destinos** (semana 16) | 23 al 29 de nov. | Diseñar los tres hitos y demostrar un CRUD por capas con SQLite y MySQL | SCRUM-12, 13, 14, 18–21, 23–27, 43, 44 | Modelo v2, 3 BPMN, casos de uso, clases, CRUD de destinos, login con roles y bcrypt | PR #3 (25-11) |
| **3 · Paquetes y reservas** (semana 17) | 30 de nov. al 6 de dic. | Paquetes con itinerario, salidas, reservas con pasajeros, avance del viaje e historial | SCRUM-28–33, 45–53 | Sistema completo en consola, 203 pruebas en ambos motores, registro de pruebas | PR #4 (03-12) |
| **4 · Interfaz web e informe** (semana 18) | 7 al 13 de dic. | Interfaz web con Flask sobre las mismas capas, informe final, defensa y entrega | SCRUM-54–60, 22, 38, 39, 40 | Versión web para los dos roles, diagramas en draw.io, 329 pruebas, informe técnico, entrega en el AAI | PR #5, #6 y #7 (07-12) y PR final |

**Definición de terminado.** Una tarjeta pasa a *Finalizado* cuando se cumplen estas condiciones:
1. cumple su criterio de aceptación;
2. todas las pruebas pasan en SQLite y en MySQL;
3. la documentación afectada está actualizada;
4. su PR está integrado en `main`.

**Seguimiento.**
- **Al inicio de cada sprint:** se compara la guía de la semana con el repositorio y se arma la lista de pendientes.
- **Durante el sprint:** cada tarjeta avanza por Por hacer, En curso, En revisión y Finalizado.
- **Al cierre:** el PR resume lo entregado y la tarjeta queda en revisión hasta que el PR entra a `main`.

### 3.4 Revisión y retrospectiva de cada sprint

| Sprint | Qué funcionó | Qué se cambió |
|---|---|---|
| 1 | Escribir los requerimientos y el modelo antes del código dio una base estable para los sprints siguientes. | La revisión del hito dejó observaciones que se corrigieron en un segundo PR (#2) el mismo día. |
| 2 | El CRUD de destinos por capas funcionó igual en SQLite y en MySQL con las mismas pruebas. | Se agregó el login con roles del lado del cliente, que faltaba, y se definió la política de eliminar o retirar destinos. |
| 3 | El laboratorio de pruebas encontró que una persona podía reservar dos veces la misma salida (SCRUM-49); se corrigió y se documentó. | "Modificar paquete" pasó a "retirar y reactivar" para no perder el historial, y se unificaron dos opciones del menú del cliente (SCRUM-53). |
| 4 | Hacer primero el refactor (SCRUM-54) permitió que la web llamara a los mismos servicios que la consola, sin duplicar reglas. | Se agregó la edición de paquetes para completar el CRUD (RF13), el diseño se ajustó en varias revisiones del Product Owner, se fijó el formato del RUT (RF11), se agregó el teléfono de contacto a la reserva y se revisaron todas las entradas (registro de pruebas, P6). |

*[Insertar capturas de Jira: backlog y tablero de cada sprint.]*

---

## 4. Justificación técnica

**Arquitectura por capas** (presentación, negocio, dominio y persistencia).
- Cada clase tiene una sola responsabilidad y se puede probar por separado.
- La consola y la web usan los mismos servicios, sin duplicar reglas (RNF07 y RNF10).
- Las reglas de datos viven en el dominio. Por ejemplo, el formato del RUT está en `Passenger`, así que vale igual en los dos programas.

**Persistencia.**
- **SQLite** no necesita servidor y sirve para desarrollar y probar.
- **MySQL** es el motor adecuado para una agencia con varios usuarios.
- El motor se elige en `.env` sin tocar el código (RNF04).
- Se usó **SQL parametrizado en vez de un ORM**, para tener control del SQL y evitar la inyección (RNF03).

**Modelo de datos.**
- Las **salidas** están separadas del paquete y los **cupos se calculan**, en vez de guardarse.
- Cada reserva guarda el precio contratado.
- Los destinos y paquetes usados se **retiran** en vez de borrarse, para conservar el historial.
- La reserva bloquea la salida mientras cuenta los cupos, para que dos clientes no tomen el mismo último cupo.

**Acceso seguro.**
- **Contraseñas.** Se guardan con **bcrypt**, que agrega una sal y es lento a propósito, a diferencia de SHA-256 (RNF01).
- **Login.** Responde con un mensaje genérico y bloquea la cuenta 5 minutos tras 3 intentos fallidos (RNF08).
- **Permisos.** Se revisan en los servicios y no solo en el menú o en la página; un cliente que pide la reserva de otro recibe un 404.
- **Validación.** Las entidades validan sus datos al crearse (RNF02).
- **Credenciales.** Viven en un `.env` que no se versiona (RNF09).

**Interfaz web.** Se eligió **Flask** en vez de Django, porque es liviano y se monta sobre las capas existentes sin traer un ORM propio. Las protecciones de la web son:

| Protección | Cómo se aplica |
|---|---|
| Formularios | Token CSRF con Flask-WTF en todos los formularios (RNF11). |
| Sesión | Cookie firmada con `FLASK_SECRET_KEY`, `HttpOnly` y `SameSite=Lax`, que vence a los 30 minutos y guarda solo el id del usuario. |
| Cerrar sesión | Solo por POST. |
| Contenido | Jinja escapa todo el texto; `Content-Security-Policy: default-src 'self'` y `X-Frame-Options: DENY`. |
| Datos personales | `Cache-Control: no-store` en las páginas con sesión, para que no queden guardadas en el navegador (RNF12). |
| Redirección | Después del login solo se vuelve a páginas del mismo sitio. |
| Errores | Las páginas 403, 404 y 503 están en español y no muestran datos internos (RNF05). |

**Librerías.** Todas las externas se instalan desde **PyPI**, el repositorio oficial: `bcrypt`, `python-dotenv`, `mysql-connector-python`, `Flask` y `Flask-WTF`. Cada decisión se comprobó con pruebas automáticas que corren en los dos motores.

---

## 5. Código fuente

- **Repositorio y commit final:** ver la portada.
- **Estructura:**

| Carpeta | Contenido |
|---|---|
| `domain/` | Entidades y sus validaciones: destino, paquete, salida, reserva, pasajero (RUT), usuario y sesión. |
| `business/` | Servicios con las reglas del negocio y los permisos: autenticación, catálogo, destinos, paquetes, reservas y seguimiento del viaje. |
| `persistence/` | Conexión a SQLite y MySQL, repositorios con SQL parametrizado, esquemas y datos de ejemplo. |
| `presentation/` | Menús de consola por rol. |
| `web/` | Interfaz web con Flask: rutas por rol (`auth`, `client`, `admin`), plantillas, CSS y fotos. |
| `tests/` | 329 pruebas automáticas, en SQLite y en MySQL. |

- **Puntos de entrada:** `main.py` (consola) y `run_web.py` (web). Los dos usan el arranque común de `startup.py`, que lee `.env`, prepara la base y crea el administrador.
- **CRUD operativo:** destinos (crear, modificar, eliminar o retirar, listar), paquetes (crear, modificar, retirar y reactivar), salidas, reservas (crear, consultar y cancelar) y avance del viaje.
- **README:** dependencias (`requirements.txt`), configuración de `.env`, creación de la base, uso de cada menú, qué pantalla de la web corresponde a cada opción de la consola, demostración del recorrido completo y ejecución de las pruebas.

---

## 6. Aplicación funcional

### 6.1 Autenticación

- Registro de clientes con contraseña validada y guardada con bcrypt.
- Inicio de sesión con mensaje genérico ante un error, y bloqueo tras 3 intentos fallidos.
- Menús y páginas según el rol, y cierre de sesión.
- El administrador se crea desde `.env` al iniciar, porque el registro público solo crea clientes.

![Inicio de sesión](capturas/01-login.png)

![Error genérico al iniciar sesión](capturas/02-login-error.png)

### 6.2 Persistencia de datos

Destinos, paquetes, salidas, reservas, pasajeros y avance del viaje se guardan en SQLite o MySQL y se recuperan después de reiniciar el programa. La consola y la web leen la misma base: una reserva hecha en la web aparece en "Mis reservas" de la consola, y al revés.

![Paquetes con salidas y cupos disponibles](capturas/03-paquetes.png)

![Reserva: pasajeros con nombre y RUT, y teléfono de contacto con el prefijo del país](capturas/04-reservar.png)

![RUT con puntos y guion rechazado](capturas/05-reservar-rut-invalido.png)

![Revisión antes de confirmar: pasajeros, teléfono y total](capturas/11-reservar-revisar.png)

![Teléfono de Chile con menos de 9 dígitos rechazado](capturas/12-reservar-telefono-invalido.png)

![El cliente ve el avance de su viaje con fecha y responsable](capturas/06-mis-reservas-avance.png)

![El administrador registra el avance de una etapa](capturas/07-admin-avance.png)

![Informe de pasajeros por paquete, período y estado](capturas/08-admin-informe.png)

![Gestión de paquetes del administrador](capturas/09-admin-paquetes.png)

![Vista en celular](capturas/10-celular-inicio-admin.png)

*[Insertar capturas de la consola: login, reserva, historial y avance.]*

### 6.3 Pruebas

`python -m unittest discover -s tests`: **329 pruebas, OK** en SQLite y en MySQL 8.0.

| Tema | Caso | Resultado |
|---|---|---|
| Cupos | Mini desafío: salida de 3 cupos, reservas de 2 + 2 | La segunda se rechaza ("quedan 1"). |
| Cupos | La misma persona en dos reservas de la misma salida | Fallo encontrado y corregido (P1). |
| RUT | `11.111.111-1`, `11111111-1`, 7 o 10 dígitos, verificador incorrecto | Se rechazan; `10000013k` se acepta como `10000013K` (W15). |
| Permisos | Un cliente llama a funciones del administrador | "No tienes permiso para esta acción." / 403 en la web. |
| Permisos | Un cliente pide la reserva de otro | "No tienes una reserva con el número …" / 404 en la web. |
| Web | Formulario sin token CSRF | Rechazado (W2). |
| Web | Texto `<script>` en un paquete | Se muestra como texto, no se ejecuta (W6). |
| Historial | Completar una etapa iniciada antes | Se conservan la fecha y el responsable del inicio y del término. |
| Reinicio | Recorrido completo con un reinicio entre cada paso | La reserva y el avance se recuperan. |
| Errores | Base de datos no disponible | Mensaje en español en la consola y página 503 en la web. |

Los casos con resultado esperado, resultado observado y corrección están en [registro_pruebas.md](registro_pruebas.md).

---

## 7. Uso de herramientas de IA

El detalle está en [uso_IA.md](uso_IA.md):
- los casos de validación crítica de los Sprints 2 a 4: qué se propuso, qué problema tenía y qué se decidió (adoptar, modificar o descartar), con el criterio técnico de cada decisión;
- la revisión de una regla con un caso límite (sección 4 de ese documento): la IA propuso el caso, se comprobó con datos ficticios, se encontró el fallo y se corrigió.

Ejemplos de sugerencias descartadas o modificadas:
- guardar el estado del pasajero en una columna se descartó;
- la tabla aparte para el historial se reemplazó por la columna `completed_by`;
- en la web, la IA cambió también las fotos de las tarjetas cuando solo se pidieron fondos nuevos, y se revirtió (caso 8.7);
- para el RUT se adoptó la propuesta de comprobar el dígito verificador, dejando la regla en el dominio para que valga en la consola y en la web (caso 8.8).

La versión final del código se probó con las 329 pruebas automáticas y con pruebas manuales en la consola y en el navegador, en escritorio y en celular.
