# Informe técnico – Viajes Aventura

*Borrador. Lo que está entre corchetes lo completa el equipo.*

## Portada

| | |
|---|---|
| Asignatura | TI3021 Programación Orientada a Objeto Seguro · Unidad 4 |
| Proyecto | Viajes Aventura: gestión de destinos, paquetes y reservas con seguimiento del viaje |
| Integrantes | [nombre – rol] · [nombre – rol] · [nombre – rol] |
| Repositorio | https://github.com/aless-dini/Viajes-Aventura |
| Jira | [enlace al tablero del proyecto SCRUM] |
| Commit final | [hash del commit entregado en `main`] |
| Fecha | [fecha de entrega] |

Cada sección sigue la regla de la guía: **necesidad de la agencia + decisión del equipo + evidencia del proyecto + resultado comprobado.**

---

## 1. Problema y requerimientos

**Necesidad.** La agencia vende paquetes turísticos (no destinos sueltos), cada uno con un recorrido ordenado de destinos y varias fechas de salida con cupos limitados. Necesita que sus clientes reserven para varios pasajeros, seguir el avance de cada viaje y consultar después quién viajó, cuándo y en qué estado, aunque se cierre el programa.

**Objetivo.** Un sistema de consola por capas, con inicio de sesión por rol, que integre los tres hitos sobre una base de datos persistente (SQLite o MySQL).

**Alcance.**

| Incluye | No incluye |
|---|---|
| Destinos, paquetes con itinerario, salidas con cupos, reservas con pasajeros, avance por etapa con historial, informes para la agencia, dos roles. | Pagos, interfaz gráfica o web (RNF10 y RNF11 quedan como desafío), cambio de precio de un paquete. |

**Requerimientos priorizados** (detalle y criterios de aceptación en [requerimientos.md](requerimientos.md), v3):

| Prioridad | Requerimientos |
|---|---|
| Alta | RF01–RF12 (registro, login, roles, destinos, paquetes, salidas, disponibilidad, reserva, historial del cliente); RNF01–RNF04, RNF07, RNF09 |
| Media | RF13 (retirar paquete), RF16 (avance), RF17 (pasajeros por paquete, período y estado), RF18 (reservas para el administrador); RNF05, RNF06, RNF08 |
| Baja | RF14 (cancelar), RF15 (cerrar sesión) |

**Decisiones del equipo sobre el negocio.** Los destinos no tienen precio porque no se venden solos; el precio es fijo por paquete y la reserva guarda el precio contratado; un destino o paquete usado no se borra, se retira, para conservar el historial.

## 2. Modelos de la solución

| Modelo | Dónde está | Qué muestra |
|---|---|---|
| BPMN 1 · Gestión de destinos | [diseno_integrado.md](diseno_integrado.md#bpmn-1--gestión-de-destinos) | Registrar, modificar y la decisión eliminar o retirar. |
| BPMN 2 · Preparación de paquetes | [diseno_integrado.md](diseno_integrado.md#bpmn-2--preparación-de-paquetes) | Itinerario con destinos activos y programación de salidas. |
| BPMN 3 · Reserva y seguimiento | [diseno_integrado.md](diseno_integrado.md#bpmn-3--reserva-y-seguimiento-del-viaje) | Cupos, documento repetido, registro de etapas e historial. |
| UML de casos de uso | [diseno_integrado.md](diseno_integrado.md#uml-de-casos-de-uso) | 16 casos de uso por rol y en qué sprint se implementaron. |
| UML de clases | [diseno_integrado.md](diseno_integrado.md#uml-de-clases-dominio) | Entidades del dominio y servicios, con los nombres del código. |
| Modelo físico de BD | [modelo_fisico_v2.md](modelo_fisico_v2.md) | 8 tablas, restricciones y cambios de Sprint 3. |

**Una regla en todos los modelos** (ejemplo para la defensa): *un destino usado en un paquete se retira, no se borra.* Aparece en el BPMN 1 (decisión), en el caso de uso "Eliminar o retirar", en `Destination.retire()`, en `ON DELETE RESTRICT` y en la prueba `test_used_destination_is_retired_not_deleted`.

## 3. Arquitectura y seguridad

**Capas.** Presentación (`presentation/`) → servicio (`business/`) → dominio (`domain/`) → persistencia (`persistence/`). El SQL existe solo en persistencia; las entidades validan sus propios datos; los servicios aplican las reglas y los permisos. *Por qué:* cada clase tiene una responsabilidad y se puede probar sola (203 pruebas).

**SQLite y MySQL.** El motor se elige en `.env` (`DB_ENGINE`). El código siempre escribe `?` y la conexión lo traduce a `%s` en MySQL; los errores del motor se convierten en `DatabaseError` con mensajes en español. Una base creada en el Sprint 2 se actualiza sola al iniciar. *Evidencia:* todas las pruebas corren en los dos motores; `validate_db.py` da las mismas diez respuestas en ambos.

**Autenticación.** Contraseñas con `bcrypt`; mensaje genérico "Correo o contraseña incorrectos" (también cuando el correo no existe, comparando contra un hash de relleno); bloqueo de 5 minutos tras 3 intentos fallidos. El registro público solo crea clientes; el administrador se define en `.env`.

**Permisos.** Cada servicio comprueba la sesión y el rol antes de actuar (`require_admin`, `require_client`), no solo el menú. Un cliente ve únicamente sus reservas: una reserva ajena se responde como inexistente.

**Validaciones.** Datos obligatorios, largos, caracteres permitidos, fechas en formato DD-MM-AAAA, cupos y precios dentro de rangos, documentos normalizados. Consultas siempre parametrizadas (la prueba con `' OR '1'='1` no da acceso).

**Integridad de los cupos.** La reserva bloquea la salida mientras cuenta cupos, revisa documentos repetidos e inserta (`BEGIN IMMEDIATE` en SQLite, `SELECT … FOR UPDATE` en MySQL). Los cupos libres se calculan, nunca se guardan.

## 4. Gestión del proyecto

| Tema | Contenido |
|---|---|
| Roles | [Product Owner, Scrum Master y equipo de desarrollo, con nombres] |
| Backlog | Historias del proyecto SCRUM en Jira, con criterio de aceptación por tarjeta. [enlace] |
| Sprints | Sprint 1: Hito 1 y base por capas (PR #1 y #2). Sprint 2: CRUD de destinos, diseño integrado y login por roles (PR #3). Sprint 3: paquetes, avance, historial, pruebas y documentación (PR [número]). |
| Ramas y PR | Una rama por tarjeta; integración a `main` solo por Pull Request revisado (ver README → Flujo de trabajo con Git). |
| Revisión entre compañeros | [quién revisó cada PR y qué observó] |

## 5. Pruebas y uso de IA

**Pruebas.** `python -m unittest -v`: 203 pruebas, OK en SQLite y MySQL 8.0.

| Tema | Caso | Resultado |
|---|---|---|
| Cupos | Mini desafío: salida de 3 cupos, reservas de 2 + 2 | La segunda se rechaza ("quedan 1"). |
| Cupos | La misma persona en dos reservas de la misma salida | Fallo encontrado y corregido (P1). |
| Permisos | Un cliente llama a funciones del administrador | "No tienes permiso para esta acción." |
| Permisos | Un cliente pide la reserva de otro | "No tienes una reserva con el número …" |
| Historial | Completar una etapa iniciada antes | Se conservan fecha y responsable del inicio y del término. |
| Reinicio | Recorrido completo con un reinicio entre cada paso | La reserva y el avance se recuperan. |

Casos con resultado esperado, observado y corrección: [registro_pruebas.md](registro_pruebas.md).

**Uso de IA.** Detalle en [uso_IA.md](uso_IA.md): 15 casos de validación crítica y la revisión de una regla con un caso límite (sección 4), en la que la IA propuso el caso, se comprobó con datos ficticios, se encontró el fallo y se corrigió. Sugerencias descartadas o modificadas: guardar el estado del pasajero en una columna (descartada), tabla aparte para el historial (reemplazada por `completed_by`).

## 6. Entrega técnica

- Repositorio y commit final: ver portada.
- README con dependencias (`requirements.txt`: `bcrypt`, `python-dotenv`, `mysql-connector-python`), configuración de `.env`, creación de la base, uso de cada menú, demostración del recorrido completo y ejecución de pruebas.
- [Captura o enlace al tablero de Jira con el Sprint 3 cerrado.]
