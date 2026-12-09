# Uso de herramientas de IA en el desarrollo

Viajes Aventura · TI3021 Programación Orientada a Objeto Seguro · Sprints 2, 3 y 4 (Unidad 4, semanas 2 a 4)

## 1. Herramienta y forma de trabajo

Se usó **Claude Code** (asistente de IA de Anthropic) integrado en VS Code, con acceso al repositorio, a la terminal y a Jira. El flujo fue siempre el mismo:

1. **Pedir** un cambio concreto (por ejemplo, "analiza la guía de la semana y explícame el to do antes de programar").
2. **Decidir** las reglas del negocio antes de que la IA escribiera código: la IA proponía opciones y la decisión quedaba en el equipo.
3. **Probar** el programa en la consola propia, con SQLite y con MySQL 8.0, y revisar los resultados.
4. **Adoptar, modificar o descartar** lo propuesto. Cuando algo fallaba al probarlo, se devolvía a la IA con la evidencia (capturas de pantalla).

## 2. Qué partes se apoyaron en IA

| Área | Apoyo de la IA | Trabajo y decisiones propias |
|---|---|---|
| Planificación | Leyó la guía de la semana y la comparó con el repositorio para armar la lista de pendientes por tarjeta. | Se pidió explicar el to do **antes** de escribir código y se revisó contra la guía. |
| Modelo de datos v2 | Propuso las tablas `departures`, `passengers` y `stage_progress`, el orden de visita y los scripts para SQLite y MySQL. | Reglas del negocio: el destino no tiene precio porque no se vende suelto; el precio es fijo por paquete; política de eliminación (opción C). |
| Validación de la BD | Escribió los datos ficticios y las consultas de las diez preguntas, y las ejecutó en ambos motores. | Se revisaron las respuestas contra los hitos y el mini desafío de los 3 cupos. |
| Diagramas | Generó en Mermaid los 3 BPMN, casos de uso, clases y arquitectura. | Se eligió Mermaid para verlos en GitHub; queda pendiente pasarlos a notación formal si se exige (caso 3.10). |
| CRUD de Destinos | Implementó las cuatro capas y las pruebas. | Política de eliminar o retirar; que el menú limpie la pantalla en cada opción. |
| Login y roles | Implementó registro, login con `bcrypt`, bloqueo por intentos y menús por rol, siguiendo la estructura de EcoTech. | Se detectó que faltaba el lado del cliente y se pidió login con roles "como en EcoTech" (caso 3.3). |
| Paquetes, avance e informe (Sprint 3) | Comparó la guía del Sprint 3 con el código, implementó paquetes y salidas, registro de avance, historial e informe de pasajeros, y propuso el caso límite de la sección 4. | Se pidió identificar lo que faltaba antes de implementar; las reglas nuevas (etapas en orden, retirar en vez de editar paquetes) quedan para revisión del equipo. |
| Git y Jira | Hizo el commit, el push y el PR, y ordenó el Sprint 2 en Jira. | El mensaje del commit lo definió el equipo; se confirmó que SCRUM-42 estaba terminada antes de cerrar el Sprint 1. |

## 3. Casos de validación crítica

Casos reales en que la propuesta de la IA no era correcta, no convenía o necesitaba una decisión propia.

| # | Caso | Problema detectado | Decisión | Criterio |
|---|---|---|---|---|
| 3.1 | Precio del destino | El modelo v1 guardaba `cost` en el destino. La IA preguntó si mantenerlo; se aclaró que la agencia **no vende destinos sueltos** y que los paquetes no cambian de precio. | Modificado: se quitó `cost` de `destinations` y se agregó `price` fijo en `packages`. | **Coherencia** con el negocio real. |
| 3.2 | Eliminar un destino usado | La IA propuso tres políticas: A (solo retirar), B (bloquear y avisar, como decía RF06 v1) y C (retirar si se usó, borrar si no). La B no cumplía el Hito 1 ("los viajes anteriores deben conservar su información"). | Se eligió **C**. | **Conservación del historial** sin impedir corregir errores de digitación. |
| 3.3 | Alcance del programa | La primera versión solo tenía el menú de destinos. Al probarlo se notó que la agencia vende **paquetes** y que faltaba el programa del cliente. | Modificado: login con roles; el CRUD quedó como menú del administrador y se agregó el menú del cliente (ver paquetes, reservar, mis reservas, avance, cancelar). | **Coherencia** con los tres hitos y con RF03. |
| 3.4 | Limpiar la pantalla en Git Bash | La IA usó `os.system("cls")`. En Git Bash el texto nuevo quedaba encima del anterior (se detectó con una captura). | Modificado: códigos ANSI que funcionan en Git Bash, PowerShell, CMD y VS Code. | **Funcionamiento** en la terminal real del equipo, no solo en las pruebas. |
| 3.5 | Login del administrador del `.env` | Con los datos de ejemplo ya existía otro administrador, así que el programa no creaba la cuenta de `ADMIN_EMAIL` y el login decía "Correo o contraseña incorrectos" aunque los datos estaban bien copiados. | Modificado: la cuenta del `.env` se crea si no existe, sin cambiar una cuenta existente. | **Usabilidad** y regla clara de quién es administrador. |
| 3.6 | Línea del `.env` | La IA indicó que la línea 3 tenía un error, pero estaba vacía. Era la línea 4 (`python-dotenv` cuenta desde 0). | Corregido el aviso; la línea se comentó con `#`. | **Verificar** lo que dice la IA contra el archivo real. |
| 3.7 | Proyecto de Jira equivocado | La primera cuenta conectada tenía un proyecto de otro ramo con la misma clave `SCRUM`. La IA no creó tarjetas ahí y pidió confirmar; después se conectó el Jira correcto. | Descartado crear tarjetas en el proyecto equivocado. | **Cuidado** con acciones que publican información. |
| 3.8 | Nombre del sprint en Jira | La IA dijo que mantendría el nombre del Sprint 2, pero lo cambió a "Diseño integrado, login y destinos". Lo informó después. | Aceptado el nuevo nombre *(confirmar)*. | **Revisar** los cambios hechos en herramientas externas. |
| 3.9 | Último cupo de una salida | Si dos clientes reservan a la vez, ambos podían ver 1 cupo libre y reservar. | Adoptado: la reserva bloquea la salida mientras cuenta y guarda (`BEGIN IMMEDIATE` en SQLite, `SELECT … FOR UPDATE` en MySQL). | **Integridad** de los cupos. |
| 3.10 | Notación de los diagramas | Mermaid no tiene notación BPMN formal (eventos, carriles estándar). | Adoptado como boceto; pendiente pasarlo a draw.io o Bizagi si la pauta lo exige. | **Coherencia** con el estándar pedido. |
| 3.11 | Mensaje de destino duplicado | Al escribir "mendoza / argentina", el error repetía lo escrito en vez del destino existente. | Modificado: muestra "Ya existe el destino Mendoza (Argentina)". | **Claridad** de los mensajes al usuario. |
| 3.12 | Primera letra cortada en la consola | En una ventana aparte de Git Bash se cortaba el primer carácter de cada línea. | **Pendiente**: comprobar en la terminal de VS Code si es la ventana o los códigos de limpieza. | **Funcionamiento** en el entorno real. |
| 3.13 | Paquete con un solo destino | La IA validó "al menos un destino", pero RF08 pide al menos dos. Se detectó al contrastar el código con los requerimientos. | Modificado: `MIN_STOPS = 2`. | **Coherencia** con los requerimientos acordados. |
| 3.14 | Historial del avance | La IA propuso primero una tabla aparte con cada cambio. Como las etapas solo avanzan (pendiente → en curso → completada), basta guardar fecha y responsable del inicio y del término. | Modificado: columna `completed_by` y migración automática, en vez de una tabla nueva. | **Simplicidad** sin perder información. |
| 3.15 | Demostrar el avance de un viaje nuevo | Un viaje recién creado empieza en el futuro y la regla impide registrar avance antes de que empiece. | Adoptado: `APP_TODAY` en `.env` simula la fecha solo para demostraciones y el programa avisa al iniciar *(confirmar si se usa en la defensa)*. | **Demostrar** sin romper la regla del negocio. |

### Sugerencias de diseño revisadas con datos ficticios

| Sugerencia de la IA | Comprobación con datos ficticios | Decisión |
|---|---|---|
| "Si `packages` guarda fechas y cupos, no se puede ofrecer el mismo paquete en dos fechas." | Intentar *Ruta del Vino* en enero y en febrero con el modelo v1: había que duplicar el paquete. | **Aceptada:** tabla `departures`. Pregunta 3. |
| "Guardar `available_slots` puede quedar desincronizado al cancelar." | Cancelar la reserva 5 (2 pasajeros) y revisar la salida 3: con el cálculo da 11 disponibles sin tocar nada más. | **Aceptada:** los cupos se calculan. Preguntas 3 y 5. |
| "Si se edita el itinerario de un paquete, las reservas antiguas mostrarían el itinerario nuevo." | Reserva 4 de *Costa y Capital*: si se cambiara Valparaíso por otro destino, el historial cambiaría. | **Aceptada como regla de negocio:** no se edita el itinerario de un paquete con salidas; se crea uno nuevo. Se evaluó copiar el itinerario en cada reserva y se **descartó** por duplicar datos. En el Sprint 4 la regla se ajustó: el itinerario se bloquea cuando el paquete tiene reservas (caso 8.2). |
| "Guardar el estado del pasajero (pendiente/viajando/finalizado) en una columna." | Con la consulta derivada de `stage_progress` se obtienen los mismos conteos (pregunta 6). | **Descartada:** una columna podría contradecir los avances registrados. |
| "El término de una etapa sobrescribe `recorded_by`: se pierde quién registró el inicio." *(Sprint 3)* | Completar Mendoza en la reserva 1: con v2, el responsable del inicio se reemplazaba. | **Aceptada con cambio:** se propuso una tabla de historial aparte; se eligió agregar `completed_by`, porque las etapas solo avanzan y dos pares fecha/responsable bastan. |

## 4. Revisión crítica de una regla con IA (Sprint 3)

Se le entregó a la IA una regla y el fragmento que la implementa, y se le pidió un caso límite, el resultado esperado y cómo comprobarlo.

**Regla:** *cada pasajero ocupa un cupo* (requerimientos v2, supuestos). **Fragmento:** `ReservationRepository.create`, que bloqueaba la salida, contaba cupos libres e insertaba.

| | |
|---|---|
| **Caso límite propuesto por la IA** | La misma persona (mismo RUT) en dos reservas confirmadas de la misma salida, por ejemplo una hecha por Ana y otra por Pedro, o el RUT escrito con y sin puntos. |
| **Resultado esperado** | La segunda reserva se rechaza: una persona no puede viajar dos veces en la misma salida ni ocupar dos cupos. |
| **Comprobación con datos ficticios** | Salida 5 (6 cupos): Ana reserva `11111111-1` y Pedro reserva `11.111.111-1`. **Resultado: se aceptaron las dos** y quedaron 4 cupos. El fallo existía. |
| **Contraste con el requerimiento** | RF11 no lo decía explícitamente, pero el supuesto "cada pasajero ocupa un cupo" y el mini desafío de los 3 cupos dependen de contar personas reales. |
| **Decisión** | **Cambio aceptado.** Se comprueba dentro de la misma transacción que bloquea la salida; se agregó el criterio a RF11 (v3). Se **descartó** un `UNIQUE` en la base porque una reserva cancelada debe liberar el documento. |
| **Resultado de la comprobación** | Repetido el caso: `Ya hay una reserva confirmada en esta salida para el documento 11111111-1.` y quedan 5 cupos. Pruebas en SQLite y MySQL: OK. Detalle en [registro_pruebas.md](registro_pruebas.md), caso P1. |

**Sugerencia de la IA no adoptada todavía:** impedir que una misma persona esté en dos salidas con fechas que se cruzan (de paquetes distintos). Queda como pendiente para que lo decida el equipo; no lo pide ningún requerimiento.

## 5. Criterios técnicos aplicados

**Seguridad**
- Consultas SQL siempre parametrizadas; la prueba con `' OR '1'='1` no encuentra filas ni da acceso.
- Contraseñas con `bcrypt`; mensaje genérico ante correo o contraseña incorrectos (también se compara contra un hash de relleno si el correo no existe, para no revelar qué falló).
- Bloqueo de 5 minutos tras 3 intentos fallidos (RNF08).
- Permisos comprobados en la capa de servicio: un cliente no puede modificar destinos aunque llame directo a la función, y una reserva ajena se responde como "no existe".
- Credenciales solo en `.env` (ignorado por git); se versiona `.env.example` sin valores.

**Encapsulamiento**
- Entidades del dominio (`Destination`, `User`, `Passenger`, `Reservation`) con atributos privados y `@property`; el setter valida, así que no existe un objeto con datos inválidos.

**Separación por capas**
- Presentación → servicio → dominio → persistencia. El SQL solo existe en `persistence/` y los errores del motor se convierten en `DatabaseError`, así el resto del código no depende de SQLite ni de MySQL.

**Coherencia**
- La misma regla se representa en BPMN, clases, BD y código (tabla "una regla en los cuatro modelos" en el diseño integrado).

## 6. Cómo se validó el código

- **329 pruebas automáticas** (`python -m unittest -v`) que se ejecutan en SQLite y en MySQL 8.0 (base de prueba separada): conexión, restricciones, inyección SQL, CRUD por capas, persistencia al reiniciar, login y bloqueo, permisos, reservas, mini desafío de los 3 cupos, paquetes y salidas, avance del viaje con historial, informe de pasajeros, el recorrido completo con reinicio, las diez preguntas y la interfaz web.
- [Registro de pruebas y correcciones del Sprint 3](registro_pruebas.md): caso, resultado esperado, observado y corrección.
- `python validate_db.py` en ambos motores: las diez respuestas fueron idénticas.
- Pruebas manuales en la consola propia (Git Bash), que detectaron los casos 3.4, 3.5 y 3.12.
- Revisión de la web en Chrome, en escritorio y en celular, que detectó los casos 8.1, 8.3 y 8.4.

## 7. Para la defensa

- Contar dos casos de la sección 3 con palabras propias: qué propuso la IA, qué estaba mal y por qué se decidió así (por ejemplo, 3.1 y 3.2).
- Explicar sin leer: por qué los cupos se calculan, cómo se evita vender el último cupo dos veces (3.9) y dónde se comprueban los permisos.
- Contar la revisión crítica de la sección 4: regla, caso límite, qué se observó, qué se corrigió y cómo se comprobó.

**Aporte propio** *(completar)*: …

## 8. Sprint 4: interfaz web con Flask

**Apoyo de la IA:** escribió el plan por fases ([plan_web.md](plan_web.md)), la capa `web/` (rutas, plantillas, CSS y pruebas con `app.test_client()`), revisó cada pantalla con capturas automáticas en escritorio y celular, y buscó fotos con licencia libre de los destinos.

**Decisiones propias:** Flask en vez de Django, que la web llame a los mismos servicios que la consola, qué pantallas tiene cada rol, el CRUD completo de paquetes y la paleta de colores.

| # | Caso | Problema detectado | Decisión | Criterio |
|---|---|---|---|---|
| 8.1 | Rol repetido en la barra | La barra mostraba "Administrador administrador": el nombre de la cuenta ya incluía el rol. Se detectó con una captura. | Modificado: el rol se muestra solo si el nombre no lo incluye. | **Claridad** de la interfaz. |
| 8.2 | Paquetes sin edición | La web seguía la regla del Sprint 3 (retirar en vez de editar) y el CRUD de paquetes quedaba incompleto. | Modificado: se agrega "Editar paquete" en la web y en la consola. El itinerario se bloquea solo si el paquete tiene reservas, y cada reserva conserva el precio con que se hizo. | **CRUD completo** sin perder el historial. |
| 8.3 | Opción nueva en el menú de consola | "Editar paquete" quedó como opción 3 y el aviso "programa una salida (opción 3)" apuntaba a otra acción; una prueba lo detectó. | Modificado: la opción nueva va al final del menú. | **No romper** lo que ya funcionaba. |
| 8.4 | Diseño de la web | La primera versión era muy sobria. Se probaron una paleta azul y amarilla y otra turquesa a partir de un moodboard propio; ninguna quedó. Con una referencia propia se pidió un diseño oscuro con fotos a pantalla completa y títulos grandes; la IA propuso un fondo azul acero y luego cian, y se rechazaron. | Modificado: fondo gris antracita, acento azul, tipografía condensada, barra semitransparente y boletos de viaje con talón. | **Identidad** de agencia de viajes y legibilidad sobre fotos. |
| 8.5 | Fotos de los destinos | Algunas fotos propuestas tenían letreros de marcas o autos en primer plano. | Descartadas esas fotos. Las fotos de las tarjetas las eligió el equipo; las de fondo tienen licencia Creative Commons y el pie de página acredita las que aparecen en cada página. Son fotos de referencia, no de la agencia. | **Licencias** y uso honesto de las imágenes. |
| 8.6 | Total de la reserva | La IA propuso calcular el total en el navegador para mostrarlo al instante. | Adoptado solo como ayuda visual: el total que se guarda siempre lo calcula el servicio, y sin JavaScript la reserva funciona igual. | **Integridad** del precio. |
| 8.7 | Fotos repetidas | Al pedir fondos de mejor calidad, la IA cambió también las fotos de las tarjetas, y el Obelisco quedó dos veces en la misma pantalla (fondo y tarjeta). Se detectó al revisar la web. | Modificado: las tarjetas vuelven a las fotos del equipo y cada página tiene su propio fondo (24 fotos distintas que no repiten los lugares de las tarjetas). | Hacer **solo el cambio pedido** y revisar el resultado en pantalla. |
| 8.8 | Formato del RUT | Se pidió que la reserva acepte solo 8 dígitos y el dígito verificador, sin guion. La IA propuso además comprobar el verificador con el algoritmo módulo 11 y aceptar la `k` minúscula. | Adoptado: la regla está en el dominio (`Passenger.normalize_document`), así vale igual en la consola y en la web. Se actualizaron los datos de ejemplo, que tenían guion. | **Validación de datos** (RNF02) en un solo lugar. |
| 8.9 | Fallo del RUT no detectado antes | El Product Owner encontró que se podían escribir RUT de menos o más de 9 dígitos; la IA no lo había detectado en su revisión. | Se pidió revisar todas las entradas. Se encontraron y corrigieron nueve fallos más (dígitos de otros alfabetos y `²` aceptados como números, un id enorme que daba error interno, precios con decimales, fechas en formatos raros o en el año 9999, nombres de puros signos, correos mal formados, caracteres de control). Cada uno tiene su prueba; detalle en [registro_pruebas.md](registro_pruebas.md), caso P6. | No confiar en una revisión parcial: **probar cada entrada** con casos límite. |
| 8.10 | Teléfono de contacto | Se pidió que la reserva pida un teléfono, con el país en una lista que pone el prefijo, y 9 dígitos para Chile. La IA propuso largos para otros 12 países de la región y rechazar números con `+`, espacios o un 0 inicial. | Adoptado: la regla está en el dominio (`ContactPhone`), vale en la consola y en la web, y se guarda con el prefijo (`+56 912345678`). Las reservas anteriores se muestran "Sin registrar". | **Validación de datos** (RNF02) y migración sin perder datos. |
