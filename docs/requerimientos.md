# Requerimientos – Viajes Aventura (v5)

Proyecto ES4 · TI3021 Programación Orientada a Objeto Seguro · Sprint 4 (interfaz web)

**Cambios de v5:** RF11 pide un teléfono de contacto con el prefijo del país; RF01 exige nombre y apellido; RF09 limita las salidas a los próximos 2 años; RNF02 detalla los formatos aceptados. El detalle está en "Cambios respecto de v4", al final.

**Cambios de v4:** RF13 incluye la edición de paquetes; RF11 fija el formato del RUT; RNF10 y RNF11 quedan implementados con la interfaz web; se agrega RNF12 (protección de datos personales). El detalle está en "Cambios respecto de v3".

Cada requerimiento tiene identificador, prioridad y criterio de aceptación (una forma de comprobarlo).

**Prioridad:** Alta = lo pide el encargo o sin él el sistema no funciona · Media = mejora la gestión · Baja = deseable.

## Requerimientos funcionales

| ID | Nombre | Descripción | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF01 | Registrar cliente | El sistema debe permitir que una persona se registre como cliente con nombre completo (nombre y apellido), correo y contraseña. | Alta | Con datos válidos se crea la cuenta con rol cliente; si el correo ya existe se muestra "El correo ya está registrado". |
| RF02 | Iniciar sesión | El sistema debe permitir que un usuario registrado ingrese con correo y contraseña. | Alta | Con datos correctos accede al menú de su rol; con datos incorrectos se muestra "Correo o contraseña incorrectos", sin indicar cuál falló. |
| RF03 | Controlar acceso por rol | El sistema debe distinguir administrador y cliente, y solo el administrador gestiona destinos y paquetes. | Alta | Un cliente que intenta entrar a una opción de administración recibe "No tienes permiso para esta acción". |
| RF04 | Registrar destino | El administrador debe poder registrar un destino con nombre, país y descripción. Los destinos no tienen precio porque no se venden sueltos. | Alta | El destino aparece en el listado; no se acepta nombre o país vacío, con caracteres no permitidos, ni un destino repetido (mismo nombre y país, sin importar mayúsculas). |
| RF05 | Modificar destino | El administrador debe poder cambiar los datos de un destino. | Alta | Los cambios se ven en el listado, con las validaciones de RF04. |
| RF06 | Eliminar o retirar destino | El administrador debe poder eliminar un destino. Si está incluido en algún paquete, se retira en vez de borrarse. | Alta | Un destino nunca usado desaparece; uno usado en un paquete queda "Retirado", deja de listarse como disponible y los paquetes y reservas anteriores lo conservan. Un destino retirado se puede reactivar. |
| RF07 | Listar destinos | El sistema debe mostrar los destinos activos y, a pedido, también los retirados. | Alta | Se listan id, nombre, país, estado y descripción de cada destino. |
| RF08 | Crear paquete turístico | El administrador debe poder crear un paquete con nombre, precio fijo por persona y al menos dos destinos activos en un orden de visita. | Alta | El paquete queda guardado con su itinerario ordenado; no se acepta con menos de dos destinos, con un destino retirado ni con precio menor o igual a 0. |
| RF09 | Programar salidas | El administrador debe poder ofrecer un paquete activo en distintas fechas, cada una con sus propios cupos. | Alta | Cada salida tiene fecha de inicio posterior a hoy y dentro de los próximos 2 años, término posterior al inicio (máximo 60 días) y entre 1 y 60 cupos; no se repite la fecha de inicio para el mismo paquete. |
| RF10 | Consultar disponibilidad | El sistema debe mostrar las salidas con fecha de inicio futura, su precio y sus cupos disponibles. | Alta | Los cupos disponibles se calculan como cupos totales menos pasajeros de reservas confirmadas; una salida sin cupos o ya iniciada no aparece como disponible. |
| RF11 | Reservar salida | Un cliente con sesión iniciada debe poder reservar una salida para uno o varios pasajeros (nombre y RUT), con un teléfono de contacto. | Alta | La reserva guarda el precio contratado, sus pasajeros y el teléfono de contacto; el teléfono se elige con el país de una lista (que pone el prefijo, por ejemplo +56) y se escribe solo con dígitos: en Chile deben ser 9; el RUT se escribe con 8 dígitos y el dígito verificador, sin puntos ni guion (por ejemplo `123456785`), y se rechaza cualquier otro formato o un verificador incorrecto; si los cupos no alcanzan se muestra "No hay cupos suficientes" y no se guarda nada. Un mismo documento no puede tener dos reservas confirmadas en la misma salida. |
| RF12 | Consultar reservas e historial | El cliente debe poder ver sus reservas y el historial de cada viaje. | Alta | El cliente ve solo sus reservas, separadas en vigentes e historial, con paquete, fechas, personas, costo y estado; en cada reserva ve el avance de sus pasajeros con la fecha y el responsable de cada cambio. |
| RF13 | Modificar, retirar y reactivar paquete | El administrador debe poder editar el nombre, la descripción, el precio y el itinerario de un paquete, dejar de venderlo y volver a ofrecerlo. El itinerario no se puede cambiar si el paquete ya tiene reservas, y cada reserva conserva el precio con que se hizo. | Media | Editar un paquete con reservas mantiene su itinerario y el total de esas reservas; un paquete retirado no aparece en la oferta ni acepta salidas nuevas, y sus reservas se conservan. |
| RF14 | Cancelar reserva | El cliente debe poder cancelar una reserva propia. | Baja | La reserva queda "cancelada" (no se borra) y sus pasajeros dejan de ocupar cupos. |
| RF15 | Cerrar sesión | El usuario debe poder terminar su sesión. | Baja | Tras cerrar sesión, una opción protegida pide iniciar sesión de nuevo. |
| RF16 | Registrar avance del viaje | El administrador debe registrar, para un pasajero o para todos los de una reserva, el inicio y el término de cada etapa del itinerario. | Media | Cada cambio guarda su fecha y el administrador que lo registró (inicio y término por separado). Las etapas solo avanzan (pendiente → en curso → completada) y en el orden del itinerario; no se registra avance en reservas canceladas ni antes de que empiece el viaje. |
| RF17 | Consultar pasajeros | La agencia debe consultar pasajeros por paquete, período y estado (pendiente, viajando o finalizado). | Media | La consulta del período de 2026 de "Ruta del Vino" con los datos de ejemplo devuelve 5 pasajeros. Los filtros vacíos no se aplican. |
| RF18 | Consultar reservas (administrador) | El administrador debe poder ver todas las reservas, o las de una salida, con su cliente, pasajeros y avance. | Media | Con los datos de ejemplo, la salida 2 muestra las reservas 2 y 1. |

## Requerimientos no funcionales

| ID | Nombre | Tipo | Descripción | Prioridad | Criterio de aceptación |
|---|---|---|---|---|---|
| RNF01 | Contraseñas con hash | Seguridad | Las contraseñas se almacenan como hash con la librería oficial `bcrypt`, nunca en texto plano. | Alta | El registro de prueba en `users` contiene un hash que empieza con `$2b$` y la clave original no aparece almacenada. |
| RNF02 | Validación de datos | Seguridad / Calidad | Todo dato ingresado se valida antes de guardarse: campos obligatorios, formato de correo, números positivos y fechas coherentes. Los números se aceptan solo con dígitos 0-9, las fechas solo como DD-MM-AAAA o AAAA-MM-DD, los nombres deben empezar con letra y las descripciones no admiten caracteres de control. | Alta | Un dato inválido no se guarda y se muestra qué corregir. |
| RNF03 | Consultas parametrizadas | Seguridad | Todas las consultas usan parámetros para prevenir inyección SQL. | Alta | Ingresar `' OR '1'='1` en el inicio de sesión no da acceso. |
| RNF04 | Doble motor de base de datos | Persistencia | El sistema funciona con SQLite y MySQL; el motor se elige en `.env` sin cambiar el código. SQLite en el Hito 1; MySQL se incorpora en el primer flujo del Hito 2. | Alta | Con `DB_ENGINE=sqlite` y `DB_ENGINE=mysql` las funcionalidades operan igual. |
| RNF05 | Manejo de errores | Confiabilidad | Los errores se capturan y se muestran con mensajes claros, sin que el sistema se caiga. | Media | Si la base de datos no está disponible se muestra un mensaje de error en español. |
| RNF06 | Idioma | Usabilidad | Los mensajes al usuario están en español; el código Python y SQL, en inglés. | Media | No aparecen mensajes al usuario en otro idioma. |
| RNF07 | Arquitectura por capas | Mantenibilidad | El código se separa en presentación, lógica de negocio y persistencia, con POO y PEP 8. | Media | La conexión a la base de datos solo existe en la capa de persistencia. |
| RNF08 | Bloqueo por intentos fallidos | Seguridad | Tras 3 intentos fallidos de inicio de sesión la cuenta se bloquea 5 minutos. | Media | El cuarto intento dentro del plazo muestra "Cuenta bloqueada temporalmente". |
| RNF09 | Credenciales fuera del código | Seguridad | La configuración y las credenciales están en un `.env` local que no se versiona; se versiona `.env.example`. | Alta | El repositorio no contiene `.env` ni contraseñas escritas en el código. |
| RNF10 | Interfaz gráfica | Usabilidad | El sistema ofrece una interfaz gráfica que reutiliza las capas del proyecto (Desafío Experto). | Media | Las mismas funciones de negocio se usan desde la interfaz sin duplicar lógica. **Implementado** en el Sprint 4: la web (`web/`) llama a los mismos servicios que la consola. |
| RNF11 | Formularios y sesiones seguros | Seguridad | Si la interfaz es web, los formularios tienen protección CSRF y la sesión se firma con una clave secreta. | Media | Un formulario enviado sin token CSRF es rechazado. **Implementado** en el Sprint 4: Flask-WTF y `FLASK_SECRET_KEY`; prueba `test_post_without_csrf_token_is_rejected`. |
| RNF12 | Protección de datos personales | Seguridad | Los nombres y RUT de los pasajeros solo los ven el cliente que hizo la reserva y el administrador; las páginas con sesión no quedan guardadas en el navegador y los mensajes de error no muestran datos internos. | Alta | Un cliente que abre la reserva de otro recibe "No existe" (404); las respuestas con sesión llevan `Cache-Control: no-store`; la contraseña de la base nunca aparece en un mensaje. Pruebas `test_client_cannot_open_another_clients_reservation`, `test_security_headers_and_cookie_flags` y `test_describe_never_shows_the_password`. |

## Supuestos de esta versión

- Una reserva puede ser para varios pasajeros; cada pasajero ocupa un cupo.
- El precio es por persona, fijo para cada paquete, y la reserva guarda el precio contratado.
- Los destinos no se venden sueltos, por eso no tienen precio.
- El administrador se crea desde `.env` al iniciar el programa, porque el registro público solo crea clientes.
- Un paquete tiene al menos dos destinos y no repite destinos en su itinerario.
- Los montos se guardan en pesos chilenos enteros, sin decimales.

## Cambios respecto de v4

| Requerimiento | Cambio | Motivo |
|---|---|---|
| RF11 | La reserva pide un teléfono de contacto: el país se elige de una lista que pone el prefijo y el número se escribe solo con dígitos (9 en Chile). | Pedido del Product Owner: la agencia necesita a quién llamar por cada reserva. |
| RF01 | El nombre completo debe tener nombre y apellido. | Un nombre de una sola palabra o de puros signos no identifica al cliente. |
| RF09 | La salida debe empezar dentro de los próximos 2 años. | Una fecha como el año 9999 era aceptada y es un error de digitación. |
| RNF02 | Se fijan los formatos aceptados de números, fechas, nombres y descripciones. | En la revisión de validaciones se encontraron entradas que pasaban sin serlo (por ejemplo dígitos de otros alfabetos, `²` o el año 0001). |

## Cambios respecto de v3

| Requerimiento | Cambio | Motivo |
|---|---|---|
| RF13 | "Retirar y reactivar" pasa a "modificar, retirar y reactivar". | Se pidió el CRUD completo de paquetes. El historial se protege igual: el itinerario se bloquea si hay reservas y cada reserva guarda su precio. |
| RNF10 | Implementado. | Interfaz web con Flask sobre las mismas capas de negocio y persistencia. |
| RNF11 | Implementado. | Formularios con token CSRF y cookie de sesión firmada con `FLASK_SECRET_KEY`. |
| RF11 | El RUT se escribe con 8 dígitos y el dígito verificador, sin puntos ni guion, y se comprueba el verificador. | Un solo formato evita que la misma persona se registre de dos formas distintas, y el verificador detecta errores de digitación. Reemplaza al documento libre de 5 a 20 caracteres. |
| RNF12 | Nuevo. | La guía menciona los riesgos en la gestión de datos sensibles de clientes; los RUT de los pasajeros son datos personales. |

## Cambios respecto de v2

| Requerimiento | Cambio | Motivo |
|---|---|---|
| RF09 | La salida debe empezar después de hoy; límites de duración y cupos. | No tiene sentido ofrecer una fecha que ya pasó; los límites evitan errores de digitación. |
| RF11 | Un documento no puede repetirse en la misma salida. | Fallo encontrado en Sprint 3: la misma persona ocupaba dos cupos (ver [registro de pruebas](registro_pruebas.md), caso P1). |
| RF12 | Vigentes e historial; avance con fecha y responsable. | La guía del Sprint 3 pide que el cliente consulte sus reservas y su historial. |
| RF13 | "Modificar y eliminar" pasa a "retirar y reactivar". | El precio es fijo y las reservas dependen del itinerario; retirar conserva el historial, igual que con los destinos. |
| RF16 | Se separa quién registró el inicio y quién el término. | "Cada actualización conserva fecha y responsable": en v2 el término sobrescribía al responsable del inicio. |
| RF18 | Nuevo. | La guía del Sprint 3: el administrador consulta reservas y registra avances. |
