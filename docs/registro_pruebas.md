# Registro de pruebas y correcciones – Sprints 3 y 4

Laboratorio de pruebas y correcciones: ejecutar un caso correcto, provocar una entrada inválida, corregir, repetir la prueba y verificar ambos motores.
Datos ficticios de `persistence/seed_data.sql`. Fecha de las pruebas: 03-12-2026.

## P1 · Una persona reservada dos veces en la misma salida (fallo corregido)

**Regla:** cada pasajero ocupa un cupo (supuesto de requerimientos v2). Una persona que ocupa dos cupos de la misma salida deja a otro cliente sin lugar.

| Paso | Caso | Resultado esperado | Resultado observado |
|---|---|---|---|
| 1. Caso correcto | Ana reserva la salida 5 (*Andes Express*, 6 cupos) para `11111111-1`. | Reserva confirmada; quedan 5 cupos. | Reserva 7 confirmada; quedan 5 cupos. ✔ |
| 2. Entrada inválida | Pedro reserva la misma salida para `11.111.111-1` (el mismo RUT escrito con puntos). | Rechazo: esa persona ya tiene reserva en la salida. | **Fallo:** reserva 8 aceptada; quedan 4 cupos de 6, con la misma persona en dos cupos. ✘ |
| 3. Corrección y repetición | Se repite el paso 2 después de corregir. | Rechazo y nada guardado. | `Ya hay una reserva confirmada en esta salida para el documento 11111111-1. Cada persona ocupa un solo cupo por salida.` Siguen 5 cupos. ✔ |
| 4. Ambos motores | `python -m unittest tests.test_trips -v` con SQLite y MySQL. | Las pruebas pasan en los dos. | `SQLiteTripTest` y `MySQLTripTest`: OK. ✔ |

**Corrección aplicada** (`persistence/reservation_repository.py` → `create`, y `business/reservation_service.py` → `book`): dentro de la misma transacción que bloquea la salida y cuenta los cupos, se buscan los documentos de la reserva entre las reservas **confirmadas** de esa salida. Si alguno ya está, no se guarda nada y el servicio muestra el mensaje.
El documento se compara ya normalizado (`Passenger.normalize_document`), por eso `11.111.111-1` y `11111111-1` cuentan como el mismo.

**Por qué no un `UNIQUE` en la base:** `passengers` no tiene la salida (está en `reservations`) y una reserva cancelada debe liberar el documento. Las pruebas `test_cancelled_reservation_frees_the_document` y `test_same_document_on_another_departure_is_allowed` comprueban que la corrección no bloquea casos válidos.

## P2 · Paquete con un solo destino (fallo corregido)

| Caso | Esperado (RF08) | Observado en la primera versión | Corrección |
|---|---|---|---|
| Registrar un paquete con un solo destino. | Rechazo: un paquete necesita al menos dos destinos. | Se aceptaba (la validación pedía solo uno). Se detectó al contrastar el código con los requerimientos. | `Package.MIN_STOPS = 2`; prueba `test_invalid_packages_are_rejected` con `[1]`. |

## P3 · Responsable del inicio de una etapa (fallo de diseño corregido)

| Caso | Esperado | Observado con el modelo v2 | Corrección |
|---|---|---|---|
| Completar la etapa Mendoza de la reserva 1, que otro administrador había iniciado. | Se conserva quién y cuándo la inició, y se agrega quién y cuándo la terminó. | `stage_progress` tenía un solo `recorded_by`: registrar el término reemplazaba al responsable del inicio. | Columna `completed_by`, migración automática para bases del Sprint 2 y prueba `test_complete_current_stage_for_all_passengers_keeps_date_and_person`. |

## Comprobaciones mínimas de calidad

Cada fila se ejecuta con `python -m unittest -v` en **SQLite y MySQL** (203 pruebas, OK en ambos).

| # | Comprobación | Caso | Resultado | Prueba |
|---|---|---|---|---|
| C1 | Entrada inválida: mensaje claro y el menú continúa | Estado de etapa `9` y opción de menú `9` | `Error: El estado debe ser 1 (en curso) o 2 (completada).` y `Opción no válida.`; luego cierra sesión normal. | `test_invalid_input_shows_message_and_menu_continues` |
| C2 | Permisos en los servicios | Un cliente llama directo a `TripService` y `PackageService` | `No tienes permiso para esta acción.` | `test_client_cannot_use_admin_follow_up`, `test_client_cannot_prepare_the_offer` |
| C3 | Filtrar reservas del cliente | Pedro pide el avance de la reserva 1 (de Ana) | `No tienes una reserva con el número 1.` | `test_client_history_shows_who_recorded_each_change` |
| C4 | Cupos coherentes | Mini desafío: salida de 3 cupos, reservas de 2 + 2 | La segunda se rechaza: `quedan 1`. | `test_mini_challenge_three_slots` |
| C5 | Etapas en orden | Iniciar Buenos Aires (etapa 3) con Mendoza en curso | `Primero hay que completar las etapas anteriores del itinerario.` | `test_stages_follow_the_itinerary_order` |
| C6 | Todo o nada | Completar la etapa 3 para los dos pasajeros cuando solo uno la empezó | Rechazo; el pasajero que la había empezado no cambia. | `test_all_or_nothing_for_several_passengers` |
| C7 | Historial con fecha y responsable | Completar Mendoza | Inicio 22-11-2026 19:00 se conserva; término con fecha y "Admin Agencia". | `test_complete_current_stage_for_all_passengers_keeps_date_and_person` |
| C8 | Reinicio | Recorrido completo: el administrador prepara la oferta → Ana reserva para 2 → el administrador registra una etapa → Ana ve su historial; cada paso es una ejecución nueva del programa | Todo se recupera después de cada reinicio. | `test_complete_journey_of_slide_six_survives_a_restart`, `test_progress_survives_a_restart` |
| C9 | Base del Sprint 2 | Iniciar el programa con una base sin `completed_by` | La columna se agrega y las 11 etapas terminadas quedan con su responsable. | `OldDatabaseMigrationTest` (SQLite) y comprobación manual en la base de prueba de MySQL |
| C10 | Informe de pasajeros | *Ruta del Vino*, enero de 2026 / estado *viajando* | 2 pasajeros (Pedro y Marta Soto) / 3 pasajeros | `test_passenger_report_by_package_period_and_status` |

## Sprint 4 · Interfaz web

Pruebas de `tests/test_web.py` con `app.test_client()`, en **SQLite y MySQL** (304 pruebas en total, OK en ambos). Fecha: 07-12-2026.

### P4 · Rol repetido en la barra (fallo corregido)

| Caso | Esperado | Observado en la primera versión | Corrección |
|---|---|---|---|
| Iniciar sesión como *Administrador* (cuenta del `.env`). | La barra muestra el nombre y el rol una sola vez. | "Administrador administrador". | El rol se muestra solo si el nombre no lo incluye. Comprobado en Chrome. |

### P5 · Opción nueva en el menú de paquetes (fallo corregido)

| Caso | Esperado | Observado | Corrección |
|---|---|---|---|
| Registrar un paquete en la consola después de agregar "Editar paquete". | El aviso "programa una salida (opción 3)" lleva a Programar salida. | La opción 3 pasó a ser Editar paquete y la prueba del menú falló. | "Editar paquete" va al final del menú; la prueba vuelve a pasar. |

### Comprobaciones de la web

| # | Comprobación | Caso | Resultado | Prueba |
|---|---|---|---|---|
| W1 | CSRF (RNF11) | POST sin token en el login, al cancelar una reserva y en las acciones del administrador | 400 en español y no se cambia nada. | `test_post_without_csrf_token_is_rejected`, `test_cancel_needs_post_with_token`, `test_admin_changes_need_post_with_token` |
| W2 | Sesión | Login correcto | La cookie guarda solo `user_id`, es `HttpOnly` y `SameSite=Lax`. | `test_successful_login_keeps_only_the_user_id`, `test_security_headers_and_cookie_flags` |
| W3 | Login | Contraseña incorrecta y cuarto intento | Mensaje que no dice qué dato falló; luego "Cuenta bloqueada temporalmente". | `test_wrong_login_does_not_say_which_field_failed`, `test_fourth_attempt_shows_the_lock` |
| W4 | Permisos por rol (RF03) | Un cliente entra a `/admin/...` | 403 en español. | `test_admin_pages_answer_403_to_a_client`, `test_client_gets_403_on_admin_pages` |
| W5 | Reservas ajenas | Ana abre `/mis-reservas/6`, de Carla | 404: la reserva no existe para ella. | `test_client_cannot_open_another_clients_reservation` |
| W6 | XSS | Un paquete llamado `<script>alert(1)</script>` | Se muestra como texto (`&lt;script&gt;`), no se ejecuta. | `test_user_text_is_escaped` |
| W7 | Redirección abierta | `/login?next=//sitio-falso.test` | Después del login vuelve al inicio, no al otro sitio. | `test_next_cannot_point_to_another_site` |
| W8 | Reserva en dos pasos | Preparar una reserva y no confirmarla | No se guarda nada hasta confirmar; el total lo calcula el servicio. | `test_booking_reviews_first_and_saves_only_on_confirm` |
| W9 | Errores con los datos escritos | Confirmar con un RUT de un carácter; volver a corregir | Mensaje en español y los cupos no cambian; al corregir, los datos escritos siguen en el formulario. | `test_booking_errors_are_shown_and_nothing_is_saved`, `test_correcting_keeps_the_typed_data` |
| W10 | Cancelación | Carla cancela su reserva 6 | Pide confirmar y después libera los cupos. | `test_cancel_asks_first_and_frees_the_slots` |
| W11 | Editar paquete con reservas | Cambiar el itinerario y el precio de *Ruta del Vino* | El itinerario no cambia, el precio nuevo es $480.000 y las reservas existentes conservan $450.000. | `test_editing_a_package_with_reservations_keeps_its_route`, `test_package_with_reservations_keeps_its_itinerary` |
| W12 | Avance desde la web | Registrar una etapa para todos o para un pasajero, y un estado inválido | Se guarda con fecha y responsable; el error se muestra en español. | `test_admin_records_progress_for_everyone_or_one_passenger`, `test_progress_errors_are_shown` |
| W13 | Informe de pasajeros | Filtros por paquete, período y estado | Coincide con el servicio de la consola. | `test_passenger_report_matches_the_service` |
| W14 | Base caída y clave faltante | Base no disponible / sin `FLASK_SECRET_KEY` | Página 503 en español / la web no arranca y explica cómo generar la clave. | `test_database_down_gives_503_in_spanish`, `test_without_secret_key_the_web_does_not_start` |
| W15 | Formato del RUT (RF11) | `11.111.111-1`, `11111111-1`, 7 o 10 dígitos, verificador incorrecto (`111111112`), letras; y `10000013k` | Se rechazan con el mensaje del formato o del verificador; `10000013k` se acepta y se guarda como `10000013K`. | `test_rut_accepts_only_eight_digits_and_check_digit`, `test_booking_errors_are_shown_and_nothing_is_saved` |
| W16 | Teléfono de contacto (RF11) | Chile con 8 o 10 dígitos, con `+56`, espacios o guiones, que empieza con 0, vacío, país fuera de la lista | Se rechaza con un mensaje que dice cuántos dígitos lleva el número de ese país, y lo escrito sigue en el formulario. | `test_chile_needs_exactly_nine_digits`, `test_booking_rejects_a_bad_phone_and_keeps_the_data`, `test_console_booking_rejects_a_short_chilean_phone` |
| W17 | Cupos antes de revisar | Pedir 7 pasajeros en una salida con menos cupos | Se avisa en el formulario, antes de la página de revisión. | `test_booking_more_people_than_slots_is_stopped_before_the_review` |
| W18 | Acción repetida | Enviar dos veces el mismo formulario (por ejemplo cancelar una reserva ya cancelada) | Se vuelve a la página anterior con el mensaje en español, sin página de error. | `test_repeated_action_shows_a_message_instead_of_failing` |
| W19 | Identificadores en la dirección | `/paquetes/0`, `/mis-reservas/99999999999999999999` | 404, sin error interno. | `test_huge_or_zero_ids_in_the_address_give_404`, `test_huge_id_is_not_found_instead_of_crashing` |

### P6 · Revisión de todas las entradas (fallos corregidos)

Después del fallo del RUT se revisaron una por una todas las entradas del sistema. Cada fallo tiene su prueba en `tests/test_input_validation.py` o en la prueba indicada.

| Entrada | Observado antes | Corrección |
|---|---|---|
| Números (ids, cupos, cantidad de pasajeros, opción del menú) | Se aceptaban `²`, `٣` (dígito árabe), `1_0` o `+5`; en la consola, `²` en el menú cerraba el programa. | Solo se aceptan dígitos 0-9. |
| Id enorme en la dirección | `/mis-reservas/99999999999999999999` daba error interno en MySQL. | Un id mayor que el máximo de la base responde 404. |
| Precio | Se aceptaban `1.5` y `45.0000`. | Solo pesos enteros, con o sin puntos de miles (`450000` o `450.000`). |
| Fechas | Se aceptaban `20270315`, `2027-W11-1` y el año 0001; una salida podía empezar el año 9999. | Solo DD-MM-AAAA o AAAA-MM-DD, y la salida empieza dentro de los próximos 2 años. |
| Nombres | Se aceptaban `...` o `-'-`; el nombre completo podía ser una sola palabra. | Deben empezar con letra; el nombre completo y el del pasajero llevan nombre y apellido. |
| Correo | Se aceptaban `.a@b.co`, `a..b@c.com` y `a@-b.com`. | Formato de correo estricto. |
| Descripciones | Se aceptaban caracteres de control invisibles. | Se rechazan, salvo los saltos de línea. |
| Cupos al reservar | Faltaban cupos y recién se avisaba al confirmar. | Se avisa antes de la revisión. |
| Puerto de MySQL en `.env` | Un valor no numérico daba un error poco claro. | Mensaje que dice que debe ser un número entre 1 y 65535. |

## Pendientes

- Repetir C8 a mano en la consola con MySQL (`DB_ENGINE=mysql`) durante la demostración. Para registrar avance en una salida futura recién creada, usar la fecha simulada `APP_TODAY` (ver README).
