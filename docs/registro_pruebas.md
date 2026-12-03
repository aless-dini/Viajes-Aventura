# Registro de pruebas y correcciones – Sprint 3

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

## Pendientes

- Repetir C8 a mano en la consola con MySQL (`DB_ENGINE=mysql`) durante la demostración. Para registrar avance en una salida futura recién creada, usar la fecha simulada `APP_TODAY` (ver README).
