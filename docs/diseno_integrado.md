# Diseño integrado – Sprints 2 y 3

*Actualizado en Sprint 3 para reflejar el código: BPMN 3, casos de uso, clases y arquitectura.*

Cuatro perspectivas de la misma solución: procesos (BPMN), casos de uso, clases y base de datos ([modelo físico v2](modelo_fisico_v2.md)).
Los diagramas están en Mermaid; GitHub los dibuja automáticamente.

## Una regla vista en los cuatro modelos

**Regla R2:** *un destino usado en un paquete no se borra: se retira y conserva su historial.*

| Modelo | Cómo aparece |
|---|---|
| BPMN 1 | Decisión "¿Está en algún paquete?" → *Retirar destino* o *Eliminar destino* |
| Casos de uso | *Eliminar o retirar destino* (Administrador) |
| Clases | `Destination.active`, `Destination.retire()`; `DestinationService.remove()` decide |
| BD | `destinations.active`; `itinerary_stops.destination_id ON DELETE RESTRICT` |
| Código | `business/destination_service.py` → `remove()`; prueba `test_used_destination_is_retired_not_deleted` |

---

## BPMN 1 · Gestión de destinos

```mermaid
flowchart LR
    subgraph ADM[Administrador]
        A0((Inicio)) --> A1[Elegir acción]
        A1 -->|Registrar o modificar| A2[Ingresar nombre, país y descripción]
        A1 -->|Eliminar| A3[Elegir destino y confirmar]
    end
    subgraph SIS[Sistema]
        A2 --> S1[Validar datos]
        S1 --> G1{¿Datos válidos y sin duplicado?}
        G1 -->|No| S2[Mostrar mensaje de corrección]
        S2 --> A2
        G1 -->|Sí| S3[Guardar destino]
        S3 --> E1((Destino guardado))
        A3 --> G2{¿Está en algún paquete?}
        G2 -->|No| S4[Eliminar destino]
        S4 --> E2((Destino eliminado))
        G2 -->|Sí| S5[Retirar destino: active = 0]
        S5 --> E3((Destino retirado, historial conservado))
    end
```

## BPMN 2 · Preparación de paquetes

```mermaid
flowchart LR
    subgraph ADM[Administrador]
        P0((Inicio)) --> P1[Ingresar nombre, descripción y precio]
        P1 --> P2[Agregar destinos activos en orden de visita]
        P5 --> P6[Programar salida: fechas y cupos]
    end
    subgraph SIS[Sistema]
        P2 --> P3{¿Al menos 2 destinos activos y orden sin repetir?}
        P3 -->|No| P4[Mostrar qué falta]
        P4 --> P2
        P3 -->|Sí| P5[Guardar paquete e itinerario]
        P6 --> P7{¿Término posterior al inicio, cupos ≥ 1 y fecha no repetida?}
        P7 -->|No| P8[Mostrar error de la salida]
        P8 --> P6
        P7 -->|Sí| P9[Guardar salida]
        P9 --> P10((Paquete ofrecido con fecha, precio y cupos))
    end
```

## BPMN 3 · Reserva y seguimiento del viaje

```mermaid
flowchart LR
    subgraph CLI[Cliente]
        R0((Inicio)) --> R1[Elegir paquete y salida]
        R1 --> R2[Ingresar pasajeros: nombre y documento]
        R8 --> H1[Consultar reserva e historial del viaje]
    end
    subgraph SIS[Sistema]
        R2 --> R3[Bloquear la salida y calcular cupos]
        R3 --> R3b{¿Algún documento ya reservado en esta salida?}
        R3b -->|Sí| R5b[Mostrar: ya hay una reserva para ese documento]
        R5b --> R6((Reserva rechazada))
        R3b -->|No| R4{¿Cupos ≥ pasajeros?}
        R4 -->|No| R5[Mostrar: No hay cupos suficientes]
        R5 --> R6
        R4 -->|Sí| R7[Guardar reserva, precio contratado y pasajeros]
        R7 --> R8[Mostrar confirmación]
        T1 --> T2{¿Viaje iniciado, reserva confirmada, etapas anteriores completadas?}
        T2 -->|No| T3[Mostrar el motivo]
        T2 -->|Sí| T4[Guardar estado, fecha y responsable]
        T4 --> H1
    end
    subgraph ADM[Administrador]
        R8 --> T1[Registrar inicio o término de una etapa]
        T4 --> T5{¿Quedan etapas?}
        T5 -->|Sí| T1
        T5 -->|No| T6((Viaje finalizado))
    end
```

---

## UML de casos de uso

```mermaid
flowchart LR
    ADMIN([👤 Administrador])
    CLIENT([👤 Cliente])
    subgraph SYS[Sistema Viajes Aventura]
        direction TB
        UC1([Registrar destino])
        UC2([Consultar destinos])
        UC3([Modificar destino])
        UC4([Eliminar o retirar destino])
        UC5([Preparar paquete e itinerario])
        UC6([Programar salida])
        UC7([Consultar paquetes disponibles])
        UC8([Reservar con pasajeros])
        UC9([Consultar mis reservas e historial])
        UC10([Cancelar reserva])
        UC11([Registrar avance de etapa])
        UC12([Consultar pasajeros por paquete, período y estado])
        UC13([Iniciar sesión])
        UC14([Registrarse como cliente])
        UC15([Consultar reservas y su avance])
        UC16([Retirar o reactivar paquete])
    end
    ADMIN --- UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC16 & UC15 & UC11 & UC12 & UC13
    CLIENT --- UC14 & UC13 & UC2 & UC7 & UC8 & UC9 & UC10
    UC8 -. include .-> UC7
    UC11 -. include .-> UC15
```

| Hito | Casos de uso | Sprint en que se implementó |
|---|---|---|
| 1 · Destinos | UC1–UC4 | Sprint 2 |
| 2 · Paquetes | UC5, UC6, UC16 · UC7 | Sprint 3 · Sprint 2 |
| 3 · Reservas y viaje | UC8, UC9, UC10 · UC11, UC12, UC15 | Sprint 2 · Sprint 3 |
| Transversal | UC13, UC14 | Sprint 2 |

---

## UML de clases (dominio)

Nombres y operaciones iguales a los del código (`domain/`). Las clases de solo lectura (`DepartureOffer`, `ReservationSummary`, `StageStatus`) muestran datos calculados por las consultas.

```mermaid
classDiagram
    class Destination {
        -id: int
        -name: str
        -country: str
        -description: str
        -active: bool
        +retire() None
        +reactivate() None
    }
    class Package {
        -id: int
        -name: str
        -description: str
        -price: int
        -destination_ids: tuple
        -active: bool
    }
    class Departure {
        +package_id: int
        +start_date: date
        +end_date: date
        +total_slots: int
        +parse_date(value, field)$
    }
    class DepartureOffer {
        departure_id: int
        price: int
        available_slots: int
        itinerary: tuple
        +route() str
    }
    class Reservation {
        +departure_id: int
        +unit_price: int
        +passengers: list
        +total_cost() int
    }
    class Passenger {
        +full_name: str
        +document_id: str
        +normalize_document(value)$
    }
    class StageStatus {
        status: str
        started_at: datetime
        started_by: str
        completed_at: datetime
        completed_by: str
    }
    class User {
        -id: int
        -full_name: str
        -email: str
        -role: str
        +register_failed_login(now) None
        +is_locked(now) bool
    }
    class Session {
        user_id: int
        full_name: str
        role: str
        +is_admin() bool
    }

    Package "1" o-- "2..10" Destination : itinerario ordenado
    Package "1" <-- "0..*" Departure : se ofrece en
    Departure "1" <-- "0..*" Reservation : reserva
    DepartureOffer ..> Departure : muestra
    Reservation "1" *-- "1..10" Passenger : incluye
    Passenger "1" -- "0..*" StageStatus : avanza
    User "1" <-- "0..*" Reservation : realiza
    User "1" <-- "0..*" StageStatus : registra inicio y término
    User ..> Session : inicia
```

### Servicios (capa de negocio)

```mermaid
classDiagram
    class AuthService {
        +register_client()
        +login() Session
        +ensure_admin()
    }
    class DestinationService {
        +create()
        +update()
        +remove()
        +reactivate()
    }
    class PackageService {
        +create_package()
        +schedule_departure()
        +retire_package()
        +reactivate_package()
    }
    class CatalogService {
        +available_departures()
        +upcoming_departures()
        +get_offer()
    }
    class ReservationService {
        +prepare()
        +book()
        +my_reservations()
        +trip_progress()
        +cancel()
    }
    class TripService {
        +list_reservations()
        +reservation_detail()
        +record_stage()
        +passenger_report()
    }
    ReservationService --> CatalogService
```

| Servicio | Rol que exige | Reglas que aplica |
|---|---|---|
| `DestinationService` | administrador para cambiar | duplicados; eliminar o retirar |
| `PackageService` | administrador | 2 a 10 destinos activos sin repetir; precio fijo; salida futura y sin fecha repetida |
| `ReservationService` | cliente | salida futura de paquete activo; cupos; documento no repetido en la salida; solo reservas propias |
| `TripService` | administrador | viaje iniciado; reserva confirmada; etapas en orden y solo hacia adelante; todo o nada |

### Justificación de las relaciones

| Relación | Multiplicidad | Por qué |
|---|---|---|
| Package – Destination | 1 a 2..10 (agregación, tabla `itinerary_stops`) | Un destino existe sin el paquete y se reutiliza en muchos (Hito 1); el orden de visita está en `visit_order`. |
| Package – Departure | 1 a 0..* | El mismo paquete se ofrece en distintas fechas con cupos propios (Hito 2). |
| Departure – Reservation | 1 a 0..* | Las reservas de dos fechas distintas quedan separadas. |
| Reservation – Passenger | 1 a 1..10 (composición) | Una reserva es para uno o varios pasajeros; cada uno ocupa un cupo. |
| Passenger – StageStatus | 1 a 0..* | Permite saber qué etapas completó y cuál cursa (Hito 3). |
| User – StageStatus | 1 a 0..* | Guarda qué administrador registró el inicio y cuál el término. |

---

## Arquitectura por capas

```mermaid
flowchart TB
    M["main.py<br/>lee .env, crea la base y abre el inicio"]
    P["Presentación · presentation/<br/>start_menu · admin_menu · client_menu<br/>destination_menu · package_menu · trip_view"]
    S["Servicio / Negocio · business/<br/>auth · permissions · destination · package<br/>catalog · reservation · trip"]
    D["Dominio · domain/<br/>Destination · Package · Departure · Reservation<br/>Passenger · User · Session"]
    R["Persistencia · persistence/<br/>repositorios + database.py<br/>SQL parametrizado · SQLite / MySQL"]
    M --> P
    P --> S
    S --> D
    S --> R
    R --> D
```

| Capa | Hace | No hace |
|---|---|---|
| Presentación | `input()` / `print()`, arma los menús por rol, captura errores y los muestra | No valida reglas ni usa SQL |
| Servicio | Comprueba la sesión y el rol, coordina el caso de uso y aplica reglas | No conoce el motor de BD |
| Dominio | Las entidades validan sus propios datos; regla de avance de etapas (`check_stage_change`) | No sabe guardar |
| Persistencia | SQL con parámetros `?`; traduce a `%s` en MySQL; bloquea la salida al reservar; convierte errores del motor en `DatabaseError`; migra bases antiguas | No decide reglas del negocio |

---

## Revisión del diseño con IA

| Sugerencia de la IA | Comprobación con datos ficticios | Decisión |
|---|---|---|
| "Si `packages` guarda fechas y cupos, no se puede ofrecer el mismo paquete en dos fechas." | Intentar *Ruta del Vino* en enero y en febrero con el modelo v1: había que duplicar el paquete. | **Aceptada:** tabla `departures`. Pregunta 3. |
| "Guardar `available_slots` puede quedar desincronizado al cancelar." | Cancelar la reserva 5 (2 pasajeros) y revisar la salida 3: con el cálculo da 11 disponibles sin tocar nada más. | **Aceptada:** los cupos se calculan. Preguntas 3 y 5. |
| "Si se edita el itinerario de un paquete, las reservas antiguas mostrarían el itinerario nuevo." | Reserva 4 de *Costa y Capital*: si se cambiara Valparaíso por otro destino, el historial cambiaría. | **Aceptada como regla de negocio:** no se edita el itinerario de un paquete con salidas; se crea uno nuevo. Se evaluó copiar el itinerario en cada reserva y se **descartó** por duplicar datos. |
| "Guardar el estado del pasajero (pendiente/viajando/finalizado) en una columna." | Con la consulta derivada de `stage_progress` se obtienen los mismos conteos (pregunta 6). | **Descartada:** una columna podría contradecir los avances registrados. |
| "El término de una etapa sobrescribe `recorded_by`: se pierde quién registró el inicio." *(Sprint 3)* | Completar Mendoza en la reserva 1: con v2, el responsable del inicio se reemplazaba. | **Aceptada con cambio:** se propuso una tabla de historial aparte; se eligió agregar `completed_by`, porque las etapas solo avanzan y dos pares fecha/responsable bastan. |
