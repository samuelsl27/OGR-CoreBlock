# Spec 017 — Automatización común: mensajes, llamadas, trabajos, canal con la ventana y servidor MCP

> Estado: **completada** (2026-12-14). Publicada en la `v0.1.7`; la propietaria la cerró el 2026-12-14,
> con la serie de tiempos en verde. La demostración manual del diálogo (R14) la hizo la propietaria el
> mismo día en OGR SupraBlock, al adoptarla (su spec 019), y todo salió correcto. Aprobada (2026-12-13) y reevaluada el mismo día (regla 10). La propietaria
> delegó las dudas de la reevaluación («evalúalas tú… lo que tú evalúes está bien»); quedan resueltas con
> su evidencia en «Decisiones de la reevaluación» (R1 a R20), que aprobó el mismo día.
>
> Nace de la petición de OGR SupraBlock del 2026-12-13
> (`../../Promps/2026_12_13_suprablock_pide_coreblock_canal_trabajos_y_mcp.md` desde la carpeta del
> repositorio). Decisiones de la propietaria en la entrevista del mismo día, al final («Decisiones de
> la entrevista», E1 a E5).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`). Si una dependencia **dura** no está hecha, no se empieza: se
> avisa a la propietaria. Una **blanda** no bloquea. Antes del plan, la spec se
> reevalúa contra el estado actual (`/sdd-clarify`).

Fase 7 del roadmap de Block (`../../00_ROADMAP.md`), «Automatización». Hoy esa fila no tiene pieza del
núcleo («—»): hay que añadir C-017 allí (no se versiona; se avisa a la propietaria).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto, runner de tests y reglas | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y el roadmap la marca «Hecho» |
| OGR-GUI: tarea de fondo con su diálogo de progreso y Cancelar, el hilo de la tarea visible en la ventana, `tr()` | OGR-GUI, la etiqueta que fija el extra `[gui]` | **dura** (solo para la parte de interfaz, RF-48 a RF-53) | la etiqueta fijada lo incluye (`v0.2.1` lo incluye: `run_task`, `TaskCancelled`, `task_worker`, `tr`) |
| SDK de MCP 2.x (`mcp`, licencia MIT) | PyPI, extra `[mcp]` nuevo | **dura** (solo para la parte de MCP, RF-32 a RF-47) | la propietaria aprueba la dependencia (E1, 2026-12-13: aprobada); se instala en el `.venv` y en la integración continua al implementar (R18) |

La necesitan: ninguna como dura. Como blanda, S-017 de OGR SupraBlock e I-015 de OGR InfraBlock, ya
terminadas con su copia: cada programa la adopta cuando quiera, en un commit suyo (E4).

Última reevaluación: 2026-12-13, con `/sdd-clarify`. Dependencias duras: C-001 hecha (`spec/completed/`,
«Hecho» en el roadmap); OGR-GUI `v0.2.1`, la que fija `[gui]`, tiene `run_task`, `TaskCancelled` (deriva
de `BaseException`), `runs_inline`, `task_worker` y `tr`; el SDK de MCP, aprobado (no instalado aún en el
`.venv` del núcleo). Contrastada con el código de las dos copias (`api/bridge.py`, `api/jobs.py`,
`api/errors.py` o `api/language.py`, `api/ops/__init__.py`, `api/catalog.py`, `mcp_server/server.py`,
`mcp_server/cli.py`, `gui/agent_bridge.py`, `gui/single_instance.py` y `core/messages.py` de cada
programa) y con sus tests (`test_bridge.py`, `test_api_jobs.py`, `test_mcp_server.py`,
`test_api_catalog.py`, `test_messages.py`, `test_mcp_timing.py`); con los tipos del SDK de MCP instalado
en OGR InfraBlock (anotaciones de herramienta y sus valores por omisión); con `multiprocessing.connection`
de Python 3.12 (resumen HMAC); con la especificación MCP y con RFC 6151. Las 31 dudas se resolvieron en
R1 a R20.

## Contexto y objetivo

OGR InfraBlock (I-015, 2026-12-12) y OGR SupraBlock (S-017, 2026-12-13) han escrito la misma
infraestructura para que un agente los maneje: el canal local entre la ventana y el servidor MCP, los
trabajos largos con avance y cancelación, la llamada a una operación por nombre que no deja escapar
excepciones, el error como campo, valor y motivo, el generador de herramientas MCP a partir de la
tabla de operaciones y su catálogo, y el lado de la ventana que atiende las llamadas en su hilo. La
segunda adapta la primera casi línea a línea, y debajo de todo está la misma maquinaria de mensajes
(código, plantilla en inglés y campos), también copiada. Las copias ya se separan: los mensajes
anidados y los términos los tiene uno y no el otro, uno rechaza un canal con dirección de red y el
otro no, uno limita las rutas a la carpeta de trabajo y el otro no, uno traduce los ficheros que
escribe el servidor y el otro no, uno declara sus herramientas de mundo cerrado y el otro no.

Esto no es mecánica de bloques, pero es igual en los dos programas, y el principio 4 («lo común, una
vez») dice que vive aquí. La propietaria amplió la misión del núcleo para ello (E1). OGR Slip2D
resuelve lo mismo de otra manera (TCP local con testigo) y OGR-GUI no admite `mcp`: el sitio es este
repositorio y no un paquete de toda la suite.

Lo que ya tienen los dos programas y esta spec da por supuesto: una sola instancia de la ventana por
usuario (`gui/single_instance.py`, por `QLocalServer`), un catálogo que da una clase a cada operación
(su test lo exige) y, en OGR SupraBlock, un test de tiempos que pide arrancar el servidor MCP en menos
de 2 s (`test_mcp_timing.py`). Construir las herramientas cuesta hoy 0,35 s con 81 operaciones
(SupraBlock) y 0,31 s con 102 (InfraBlock), medido el 2026-12-13 en el PC de desarrollo.

No hay fórmulas: la regla 1 (referencia numérica externa) no aplica. La evidencia son tests de
protocolo, de seguridad y de contrato; los de las dos specs de los programas son el punto de partida.

## Usuarios / actores

- **La sesión de cada programa de Block**, que hoy mantiene su copia y la cambiará por la del núcleo.
- **Un agente** (por MCP) que maneja un programa, con su ventana abierta o sin ella.
- **El usuario del programa**, que ve en su ventana lo que hace el agente y puede deshacerlo o
  cancelarlo.

## Historias de usuario

- H1: Como sesión de un programa de Block quiero recibir del núcleo el canal, los trabajos, la llamada
  y el generador de herramientas, dándole mi tabla de operaciones, mi catálogo y mis mensajes, para no
  mantener una copia que se separa de la del otro programa.
- H2: Como agente quiero que los dos programas se comporten igual (mismos códigos de error con los
  mismos campos, mismos trabajos, mismas reglas de rutas) para usarlos con las mismas instrucciones.
- H3: Como usuario quiero que lo que hace un agente con mi programa abierto pase en mi ventana, con
  deshacer y Cancelar, que nunca pare un cálculo que lancé yo, y que nunca pueda escribir fuera de la
  carpeta que le di.
- H4: Como sesión de un programa quiero comprobar que mis herramientas MCP son las mismas antes y
  después de adoptar el núcleo, para no romper a los agentes que ya las usan.

## Requisitos funcionales (EARS)

### Generales

- **RF-1** (ubicuo): EL SISTEMA ofrecerá la automatización en tres partes: una sin Qt, VTK, `ogr_ui`
  ni el SDK de MCP (mensajes, llamadas, trabajos y canal, RF-5 a RF-31); una con el SDK de MCP, que
  solo existe con un extra nuevo `[mcp]` (RF-32 a RF-47); y una de interfaz, que solo existe con el
  extra `[gui]` (RF-48 a RF-53).
- **RF-2** (ubicuo): EL SISTEMA comprobará en su test de capas que la parte sin Qt no importa Qt, VTK,
  `ogr_ui`, el SDK de MCP ni pydantic, que la parte de MCP no importa Qt, VTK ni `ogr_ui`, y que ningún
  módulo de cálculo del núcleo importa ninguna de las tres.
- **RF-3** (ubicuo): EL SISTEMA tratará la automatización como interfaz estable para los repositorios
  que fijan el núcleo, fuera de la regla 3 (por lotes), como ya lo es `ogr_coreblock.testing`; lo
  estable se lista en `CHANGELOG.md` y lo exige un test (R17).
- **RF-4** (ubicuo): EL SISTEMA no contendrá ningún texto de mensaje de la automatización: dará
  códigos y campos, y el programa pondrá las plantillas en inglés y su traducción (regla 2, E2).

### Mensajes

- **RF-5** (ubicuo): EL SISTEMA representará un mensaje como un código y sus campos, donde un campo
  puede ser un valor, un término (texto de interfaz que la ventana traduce) u otro mensaje, y lo
  escribirá con el catálogo de plantillas en inglés que le dé el programa.
- **RF-6** (evento): CUANDO se escriba un mensaje con un traductor, EL SISTEMA traducirá su plantilla,
  sus términos y sus mensajes anidados con ese traductor; sin traductor, lo escribirá en inglés.
- **RF-7** (ubicuo): EL SISTEMA convertirá un mensaje en la forma que da la API (código, su inglés, los
  campos como texto, qué campos son términos y los mensajes anidados) y de esa forma otra vez en
  mensaje, sin perder términos ni anidados.
- **RF-8** (no deseado): SI se forma un mensaje con un código que no está en el catálogo del programa,
  ENTONCES EL SISTEMA lanzará un error que nombra el código.
- **RF-9** (ubicuo): EL SISTEMA tendrá un error del proyecto que lleva su mensaje y un error de campo
  que además lleva la ruta del dato rechazado (`model.slope.face.dip`).
- **RF-10** (ubicuo): EL SISTEMA emitirá solo estos códigos, con los nombres que ya usan los dos
  programas y estos campos: `api.internal` (operation, kind, detail), `api.unknown_operation` (name),
  `api.argument_unknown` (operation, argument, arguments), `api.argument_missing` (operation,
  argument), `api.project_needed` (count), `job.unknown` (job_id), `mcp.outside_workdir` (path,
  workdir) y `compute.cancelled` (ninguno); publicará esa lista y una comprobación que el programa corre
  en su suite: cada código está en su catálogo y su plantilla no usa campos que el núcleo no da (R7).

### Llamadas

- **RF-11** (ubicuo): EL SISTEMA llamará por su nombre a una operación de la tabla que le dé el
  programa, con el espacio de trabajo del programa delante y los argumentos con nombre; la ventana, el
  servidor MCP y el canal pasan todos por esa llamada.
- **RF-12** (no deseado): SI el nombre no está en la tabla, o sobra un argumento que la operación no
  toma, o falta uno que necesita, ENTONCES EL SISTEMA lo dirá con su código (operación desconocida;
  argumento desconocido, con la lista de los que toma; argumento que falta) antes de ejecutar nada,
  salvo que la operación acepte campos abiertos.
- **RF-13** (no deseado): SI una operación lanza algo que no es un error del proyecto ni la
  cancelación que el programa declara, ENTONCES EL SISTEMA lo convertirá en el error interno con la
  operación, el tipo y el detalle; los errores del proyecto y la cancelación suben tal cual.
- **RF-14** (ubicuo): EL SISTEMA dará un error como `{code, message, field, value, reason, said}`:
  `field`, la ruta del error de campo o, si no, su campo `path` o `argument`; `value`, su campo
  `found`; `reason`, el mensaje sin el campo delante; `said`, el mensaje en la forma de la API; todo
  escrito con un traductor opcional (inglés por defecto).
- **RF-15** (evento): CUANDO se pida un resultado con un traductor, EL SISTEMA escribirá con él cada
  mensaje que haya dentro del resultado, a cualquier profundidad, y dejará igual lo demás.

### Trabajos

- **RF-16** (ubicuo): EL SISTEMA lanzará un trabajo en un hilo con un identificador `j1`, `j2`…, y le
  dará a su función una pregunta «¿cancelado?» y un aviso de avance (hecho de total).
- **RF-17** (ubicuo): EL SISTEMA dará de cada trabajo su identificador, su operación, su estado
  («running», «done», «failed», «cancelled»), su avance (nulo si no se conoce), sus segundos y, al
  acabar, su resultado o su error (RF-14).
- **RF-18** (evento): CUANDO se cancele un trabajo en marcha, EL SISTEMA marcará su cancelación y
  llamará a lo que el trabajo declaró para cancelar fuera de él (el Cancelar de la ventana); un trabajo
  que ya acabó queda como acabó.
- **RF-19** (evento): CUANDO se lance un trabajo, EL SISTEMA esperará un tiempo corto que el programa
  puede fijar (2 s por defecto) y dará su resultado si acabó en ese tiempo, o el trabajo si no.
- **RF-20** (no deseado): SI la función de un trabajo lanza la cancelación del programa, o acaba tras
  pedirle parar con un resultado que dice que paró, ENTONCES EL SISTEMA lo dará como «cancelled»
  conservando ese resultado; si lanza otra cosa, como «failed» con su error (RF-13).
- **RF-21** (no deseado): SI se pide un trabajo que no existe, o uno terminado que ya se olvidó
  (RF-56), ENTONCES EL SISTEMA lo dirá con su código y el identificador pedido.

### Canal con la ventana

- **RF-22** (ubicuo): EL SISTEMA comunicará la ventana y el servidor MCP del mismo programa solo por
  una tubería con nombre (Windows) o un socket Unix, sin abrir ningún puerto ni hacer ninguna llamada
  de red (principio 9).
- **RF-23** (ubicuo): EL SISTEMA exigirá a quien se conecta que pruebe una clave aleatoria de 32 bytes
  nueva en cada arranque de la ventana; quien no la conoce es rechazado y el canal sigue atendiendo a
  los demás (R16).
- **RF-24** (evento): CUANDO la ventana abra su canal, EL SISTEMA escribirá un fichero de descubrimiento
  en la carpeta de ajustes del programa (la de `OGR_SETTINGS_DIR` si está dada) con el protocolo, la
  dirección, la familia, la clave, el proceso, la versión y el título, legible solo por el usuario donde
  el sistema de ficheros lo permite; el nombre del programa fija la dirección, el fichero y la carpeta.
- **RF-25** (evento): CUANDO la ventana cierre su canal, EL SISTEMA borrará el fichero de descubrimiento
  solo si es el de su proceso.
- **RF-26** (no deseado): SI el fichero de descubrimiento no se puede leer, es de otro protocolo, nombra
  una familia que no es tubería ni socket Unix, o la ventana no responde al saludo, ENTONCES EL SISTEMA
  considerará que no hay ventana.
- **RF-27** (ubicuo): EL SISTEMA aceptará por el canal tres peticiones: una operación con sus
  argumentos, cancelar (un proyecto o todos) y el saludo, que responde con el protocolo, el proceso, la
  versión y el título.
- **RF-28** (ubicuo): EL SISTEMA llevará por el canal los resultados con sus bytes, rutas y números no
  finitos, y los errores en la forma de la API (RF-7) con su ruta, y el otro lado los reconstruirá como
  el mismo error (de campo si traía ruta); uno con un código que no está en su catálogo lo reconstruirá
  como `api.internal` con `operation` «bridge», `kind` el código recibido y `detail` su inglés (R1).
- **RF-29** (opcional): DONDE el programa dé un tamaño máximo de mensaje, EL SISTEMA lo aplicará a los
  dos lados del canal; sin él, 256 MiB (R8).
- **RF-30** (ubicuo): EL SISTEMA dirigirá cada llamada del servidor a la ventana si responde (salvo que
  se arranque sin ventana) o, si no, al espacio de trabajo propio del servidor, una llamada a la vez, y
  dirá a cuál irá la siguiente.
- **RF-31** (no deseado): SI el que atiende en la ventana lanza cualquier excepción, ENTONCES EL SISTEMA
  la devolverá como error por el canal (RF-28) y el canal seguirá atendiendo.

### Servidor MCP (extra `[mcp]`)

- **RF-32** (ubicuo): EL SISTEMA generará una herramienta MCP por operación de la tabla del programa,
  con sus parámetros (sin el espacio de trabajo ni los que el catálogo oculta), sus tipos (una ruta
  como texto), sus valores por defecto y la descripción de cada parámetro que dé el catálogo, y el
  proyecto opcional.
- **RF-33** (ubicuo): EL SISTEMA describirá cada herramienta con el texto de su operación, la línea de
  unidades que dé el programa y el primer ejemplo del catálogo, si lo hay.
- **RF-34** (ubicuo): EL SISTEMA anotará cada herramienta, generada o propia, según la clase que le dé
  el catálogo: la de lectura, de solo lectura e idempotente; las demás, no; las que el catálogo marca
  destructivas, como destructivas; y todas, de mundo cerrado (`openWorldHint` falso, explícito) (R3).
- **RF-35** (ubicuo): EL SISTEMA dará a una operación de campos abiertos un único parámetro diccionario
  con el nombre y la descripción que dé el programa para esa operación, y pasará sus claves como
  argumentos (R9).
- **RF-36** (no deseado): SI una operación tiene el proyecto como argumento obligatorio y no se da,
  ENTONCES EL SISTEMA usará el único proyecto abierto o, si hay cero o más de uno, lo dirá con su código
  y la cuenta; un proyecto opcional que no se da queda sin dar (R10).
- **RF-37** (ubicuo): EL SISTEMA resolverá la carpeta de trabajo (la actual si no se da), tomará de ella
  las rutas relativas y las resolverá antes de pasarlas a la operación (R13).
- **RF-38** (no deseado): SI una ruta que el catálogo declara de escritura para esa operación cae fuera
  de la carpeta de trabajo una vez resuelta, o una operación que el catálogo declara que escribe en el
  fichero de origen del proyecto se llama sin ruta y ese fichero está fuera, ENTONCES EL SISTEMA la
  rechazará con su código, la ruta y la carpeta (E5, R11).
- **RF-39** (ubicuo): EL SISTEMA aceptará en cualquier carpeta las rutas que el catálogo declara de
  lectura (E5).
- **RF-40** (estado): MIENTRAS una operación que el catálogo declara larga esté en marcha, EL SISTEMA la
  llevará como trabajo (RF-16 a RF-20); si va a la ventana, cancelar el trabajo cancela su cálculo en la
  ventana, y el Cancelar de la ventana deja el trabajo «cancelled».
- **RF-41** (ubicuo): EL SISTEMA dará siempre las herramientas `server_info` (servidor, versión, a dónde
  van las llamadas, la ventana, la carpeta de trabajo, las unidades, los proyectos abiertos, cuántas
  herramientas hay, la guía, el código fuente y la licencia, con los datos que dé el programa),
  `job_get`, `job_cancel` (que espera a que pare hasta 10 s) y `job_list`, y la guía del programa como
  recurso `ogr-<programa>://guide`.
- **RF-42** (opcional): DONDE el programa añada herramientas propias o datos propios a `server_info`, EL
  SISTEMA los registrará con sus anotaciones (RF-34) junto a las generadas.
- **RF-43** (ubicuo): EL SISTEMA dará los resultados en JSON válido: infinito como `"inf"` o `"-inf"`,
  NaN como nulo, bytes como `"<n bytes>"` y números de NumPy como números.
- **RF-44** (no deseado): SI una herramienta falla, ENTONCES EL SISTEMA dará un error de herramienta
  `[código] mensaje; field: …; value: …` con lo de RF-14, y uno que no es del proyecto como el error
  interno, sin perderlo en el registro.
- **RF-45** (opcional): DONDE el programa dé un traductor al servidor, EL SISTEMA escribirá con él los
  mensajes de los resultados y de los errores (RF-14, RF-15), y lo cambiará en marcha cuando una
  herramienta propia lo pida (el idioma de OGR InfraBlock) (R2).
- **RF-46** (ubicuo): EL SISTEMA dará el contrato de las herramientas que genera (nombre, esquema de
  entrada, descripción y anotaciones de cada una, y los recursos) en una forma que se puede guardar y
  comparar, para que un programa compruebe que no cambia al adoptar el núcleo (E3).
- **RF-47** (ubicuo): EL SISTEMA dará la orden de línea del servidor con `--workdir`, `--no-window`,
  `--log-file` y `--version`, más los argumentos propios del programa; sin el SDK instalado dirá qué
  extra instalar y saldrá con código 3, y con una `--workdir` que no es carpeta saldrá con código 2.

### Lado de la ventana (extra `[gui]`)

- **RF-48** (ubicuo): EL SISTEMA atenderá las peticiones del canal en el hilo de la ventana, una a una
  y en el orden en que llegan, con la misma llamada que usan las acciones de la ventana, de modo que
  cada cambio es un paso de su historia que Ctrl+Z deshace.
- **RF-49** (evento): CUANDO llegue una petición de cancelar, EL SISTEMA, sin esperar la cola, parará el
  cálculo que el canal lanzó en la ventana de ese proyecto (o en todas si no lo nombra) y quitará de la
  cola las peticiones de ese proyecto que aún no empezaron, que responden `compute.cancelled`; un
  cálculo que lanzó el usuario no se para (R4).
- **RF-50** (evento): CUANDO llegue una operación larga que admite avance y su proyecto tiene ventana,
  EL SISTEMA la calculará con el diálogo de progreso de OGR-GUI con Cancelar, le pasará el traductor de
  la ventana en el argumento que diga el programa, y dará el Cancelar del usuario como la cancelación.
- **RF-51** (evento): CUANDO termine una operación, EL SISTEMA enseñará lo que cambió con lo que el
  programa le dé para ello: tras una operación que el programa declara que crea o abre un proyecto, ese
  proyecto en su ventana (abierta o activada); tras una que declara que lo cierra, cerrando su ventana
  sin preguntar; tras un cambio o un paso de la historia, como un cambio de la ventana; tras un cálculo,
  un fichero o una operación larga, refrescándola (R12).
- **RF-52** (opcional): DONDE el programa atienda él mismo una operación en la ventana (la imagen de una
  vista) o calcule una larga a su manera (un lote cancelable), EL SISTEMA se la pasará en lugar de
  hacerlo él.
- **RF-53** (ubicuo): EL SISTEMA pasará por `tr()` de `ogr_ui` todo texto visible que ponga (el título
  del diálogo de progreso), con su español (regla 2).

### Añadidos de la reevaluación

- **RF-54** (no deseado): SI la tabla del programa no tiene la operación que da los proyectos abiertos
  con su identificador y su fichero (`project_list`), o el catálogo deja una operación sin clase
  (lectura, cambio, historia, cálculo, fichero o proyecto), ENTONCES EL SISTEMA no construirá el
  servidor ni el lado de la ventana y dirá qué falta (R6, R12).
- **RF-55** (opcional): DONDE el servidor tenga traductor y una operación tome el argumento de
  traductor que nombra el programa, EL SISTEMA se lo pasará cuando la llamada vaya al espacio propio del
  servidor y no cuando vaya a la ventana, que escribe en su idioma (RF-50) (R2).
- **RF-56** (ubicuo): EL SISTEMA conservará los trabajos en marcha y los 50 últimos terminados, y
  olvidará primero el terminado más antiguo; el programa puede fijar otra cuenta (R5).
- **RF-57** (ubicuo): EL SISTEMA dará una comprobación del catálogo que el programa corre en su suite:
  toda operación de clase fichero declara una ruta de escritura o que escribe en el fichero de origen, y
  toda ruta declarada es un parámetro de esa operación o una clave de sus campos abiertos (R11).
- **RF-58** (estado): MIENTRAS el lado de la ventana atiende una operación larga para un proyecto que no
  tiene ventana, EL SISTEMA la calculará sin diálogo en el hilo de la ventana, como hoy, y lo anotará en
  el registro (R14).

## Requisitos no funcionales

- **Sin red ni telemetría** (principio 9): ningún puerto, ninguna dirección de red; el único transporte
  del servidor es el propio protocolo MCP por stdio.
- **Seguridad del canal** (R16): la protección es la clave de 256 bits, que solo está en el fichero de
  descubrimiento de la carpeta de datos del usuario. Con Python 3.11 la prueba es HMAC-MD5 (lo único que
  admite esa versión); desde 3.12, HMAC-SHA256 con HMAC-MD5 solo para un extremo antiguo. RFC 6151
  (Turner y Chen 2011) no ve un ataque práctico a HMAC-MD5 como código de autenticación de mensajes;
  como los dos extremos son el mismo programa en el mismo entorno, no se añade nada.
- **Tiempo**: construir el servidor con una tabla de 150 operaciones tarda menos de 1 s en el PC de
  desarrollo (test de tiempos, `TIMED`), para que el test de arranque de 2 s de OGR SupraBlock siga
  cabiendo (hoy 0,31–0,35 s con 81–102 operaciones) (R15).
- **Dependencias**: el SDK de MCP 2.x (MIT) solo en el extra `[mcp]`; nada nuevo en el núcleo sin
  extras ni en `[gui]`. La integración continua instala `[gui]` y `[mcp]` y prueba las tres partes; sin
  un extra, sus tests se omiten con su motivo, como los de interfaz hoy (R18).
- **Sin referencia numérica** (regla 1): no hay fórmulas. La evidencia son tests de protocolo, de
  seguridad (clave, familias, rutas), de contrato (RF-46) y de capas (RF-2), y que cada parámetro mueve
  lo que dice (regla 7: tamaño máximo, espera corta, cuenta de trabajos, traductor, carpeta, sin
  ventana).
- **Compatibilidad**: solo se añade; nada de lo publicado cambia. El `CHANGELOG.md` dice a cada programa
  qué pieza suya sustituye cada parte del núcleo y qué cambia para sus agentes al adoptarla (E3, E5,
  R3, R13), y recomienda las mismas plantillas en inglés para los ocho códigos de RF-10 (R7).
- **Idiomas**: el núcleo no escribe mensajes (RF-4); la parte de interfaz, en inglés y español.

## UX

La única pieza visible es el diálogo de progreso de un cálculo largo pedido por un agente (RF-50), que
es el de OGR-GUI, y lo que cambia en la ventana (RF-51). Reglas de la
[guía de interfaz](../../constitution/guia-de-interfaz.md) que aplican: **B2** (lo que tarda va con
progreso y Cancelar que para de verdad), **B9** (deshacer antes que confirmar: lo que hace un agente es
un paso de la historia), **B5** (el resultado a la vista en su ventana) y, de Humane by Design, el
control de la persona (un agente no para lo que lanzó el usuario, RF-49). B6 no aplica: la pieza no
deshabilita órdenes. De la «Lista por pieza» de la guía, las que aplican:

- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).

Las demás de la lista (menú y buscador de órdenes, colores, unidades, entradas numéricas) no aplican:
la pieza no añade órdenes, vistas ni campos.

## Casos límite

- **Fichero de descubrimiento huérfano** (la ventana murió sin cerrar su canal): el saludo falla y las
  llamadas van al espacio propio del servidor (RF-26, RF-30).
- **Dos procesos de ventana del mismo programa**: los dos programas tienen instancia única, así que solo
  pasa si esta falla; entonces el canal anunciado es el del último que lo abrió, y al cerrarse el primero
  no borra el fichero del segundo (RF-25).
- **La ventana se cierra a mitad de una llamada**: el servidor recibe un error de conexión, que da como
  error de herramienta, y la siguiente llamada va al espacio propio.
- **Un mensaje mayor que el máximo**: se rechaza como error, y el canal sigue atendiendo (RF-29, RF-31).
- **Cancelar un trabajo que ya acabó**: queda como acabó (RF-18).
- **Un trabajo de la ventana cancelado desde la ventana**: el servidor lo da «cancelled», no «failed»
  (RF-40).
- **El agente cancela mientras la ventana calcula algo que lanzó el usuario**: el cálculo del usuario
  sigue; las peticiones del agente en cola para ese proyecto se quitan (RF-49).
- **Una ruta de escritura con `..` o un enlace simbólico que sale de la carpeta**: se compara la ruta
  resuelta y se rechaza (RF-38).
- **Guardar sin ruta un proyecto abierto desde fuera de la carpeta**: se rechaza (RF-38); abrirlo, no
  (RF-39).
- **Un parámetro de ruta que una operación lee y otra escribe** (`path`): manda lo que el catálogo
  declara para cada operación (RF-38, RF-39).
- **Una ruta dentro de los campos abiertos** (la imagen de una anotación de OGR InfraBlock): sus claves
  pasan a ser argumentos (RF-35) y cuentan si el catálogo las declara (RF-57).
- **Un error que llega por el canal con un código que el servidor no conoce** (ventana y servidor de
  versiones distintas): `api.internal` con el código recibido y su inglés (RF-28).
- **Una operación larga para un proyecto sin ventana**: no pasa por el flujo normal (un proyecto creado
  o abierto por el canal se abre en su ventana, RF-51); si pasa, se calcula sin diálogo (RF-58).
- **Un agente que lanza más de 50 trabajos**: los terminados más antiguos se olvidan y `job_get` los da
  como desconocidos (RF-56, RF-21).
- **Permisos del fichero de descubrimiento en Windows**: el modo «solo el usuario» no se aplica como en
  Unix; vale la carpeta de datos del usuario (RF-24, R16).

## Fuera de alcance

- Las operaciones, el espacio de trabajo, el contenido del catálogo, la guía y los mensajes propios de
  cada programa.
- El cálculo por lotes, sus ficheros y su orden de línea (S-017 RF-12 a RF-18; I-015).
- El cliente Python de cada programa (`api/client.py` y sus tests): sigue en cada programa (R19).
- Las herramientas propias de cada programa: el idioma y las imágenes de vistas de OGR InfraBlock, entre
  otras (se registran por RF-42 y RF-52, pero las escribe cada programa).
- La adopción en los programas: cada uno cambia su copia cuando quiera, en un commit suyo (E4).
- OGR Slip2D, OGR FEM2D y el resto de la suite, y cualquier cambio en OGR-GUI.
- Transportes del servidor MCP distintos de stdio (HTTP, autenticación).

## Criterios de finalización

- Todos los RF con su test en verde y la suite entera en verde, con `[gui]` y `[mcp]` instalados.
- Los tests de las dos specs de los programas que prueban estas piezas, adaptados al núcleo, en verde.
- RF-49 a RF-52 probados en la suite con el ejecutor de tareas sustituido por uno que simula avance y el
  Cancelar del usuario (con la plataforma `offscreen`, `run_task` calcula sin diálogo), y un test que
  comprueba que por defecto se usa el de OGR-GUI. La demostración manual del diálogo queda pendiente
  hasta que el primer programa adopte el núcleo, y se apunta en el roadmap (R14).
- `CHANGELOG.md` con lo estable (RF-3), los códigos (RF-10) y la guía de adopción de cada programa.
- `AGENTS.md` y la constitución al día: la estructura y la separación de capas (la excepción de la regla
  3 ya está, R17).
- Una etiqueta publicada; la adopción en los programas no cuenta para cerrar la spec (E4).

## Decisiones de la entrevista (2026-12-13)

- **E1** — Alcance: las cinco piezas que pide OGR SupraBlock, con `[mcp]` como extra y la misión del
  núcleo ampliada a la automatización común de los programas de Block (`mission.md`, `tech-stack.md`).
  Descartadas: solo las piezas sin `mcp` (el generador quedaría duplicado) y no hacer nada.
- **E2** — Mensajes: la maquinaria de mensajes (código, campos, términos, anidados, errores) pasa
  también al núcleo, sin catálogo, partiendo de la versión de OGR InfraBlock, que es la más completa.
  Cada programa da su catálogo; el núcleo publica los códigos que emite y la comprobación (RF-10).
  Descartadas: una forma mínima de error que cada programa adapta (dejaría dos copias de la maquinaria)
  y plantillas en inglés en el núcleo (rompe la regla 2).
- **E3** — Contrato con los agentes: lo que ve un agente de cada programa (herramientas, parámetros,
  esquemas, descripciones, forma de los resultados) se mantiene; solo se añade. En seguridad gana lo más
  estricto (familias del canal); lo demás que difiere es un parámetro (tamaño máximo, traductor,
  argumento del traductor de la ventana). RF-46 da el contrato para el test de cada programa.
- **E4** — Final: la spec queda hecha con los tests del núcleo y su etiqueta; la adopción es de cada
  programa, después. Descartadas: exigir la adopción de los dos con `--dev-core` antes de etiquetar, o
  de uno.
- **E5** — Rutas: el mismo criterio en los dos programas, aceptando todo lo que no sea un problema de
  seguridad: leer en cualquier carpeta; escribir solo dentro de la carpeta de trabajo; cada programa
  declara en su catálogo qué parámetros de ruta lee y cuáles escribe cada operación. Para los agentes,
  OGR SupraBlock pasa a aceptar lecturas fuera (un añadido) y OGR InfraBlock a rechazar escrituras fuera
  (un cambio de su contrato, que anunciará su `CHANGELOG.md` al adoptar).

## Decisiones de la reevaluación (2026-12-13)

Delegadas por la propietaria. Criterio: lo que ya hacen los dos programas se conserva (E3); donde
difieren, gana lo que es correcto según la especificación o la documentación de la pieza, y si no hay
fuente, lo que protege al usuario o a sus ficheros.

- **R1** — Código desconocido por el canal (RF-28). Reproducido con el `.venv` de cada programa
  (SupraBlock `e96fc6b`, InfraBlock `3583e74`): las dos copias lanzan `KeyError` al escribir un error cuyo
  código no está en su catálogo (SupraBlock cambia el código a `api.internal` pero conserva los
  campos del original, y la plantilla pide `{operation}`; InfraBlock busca la plantilla
  de un código que no existe). El núcleo lo reconstruye como `api.internal` con campos propios
  y el inglés recibido en `detail`, que siempre viaja (RF-7). Aviso a los dos programas
  (regla 6): `../../Promps/2026_12_13_coreblock_avisa_infrablock_y_suprablock_codigo_desconocido_por_el_canal.md`.
- **R2** — Traductor del servidor (RF-45, RF-55). OGR InfraBlock pasa el traductor de su idioma al
  argumento `tr` de las operaciones que escriben ficheros cuando calcula el servidor, y lo quita cuando
  la llamada va a la ventana (que escribe en el suyo); y `language_set` lo cambia en marcha. Se conserva
  (E3). OGR SupraBlock no da traductor y no cambia nada.
- **R3** — Mundo cerrado (RF-34). Según los tipos del SDK de MCP instalado y la especificación MCP, sin
  `openWorldHint` una herramienta se tiene por de mundo abierto (valor por omisión verdadero), y sin
  `destructiveHint` una que no es de lectura se tiene por destructiva. OGR InfraBlock no da
  `openWorldHint`: hoy dice de sus herramientas algo falso (ninguna sale a entidades externas, principio
  9). Fijarlo falso para todas es una corrección que se añade como campo, no un cambio de forma; se
  anuncia en la guía de adopción.
- **R4** — Cancelar (RF-49). Hoy un «cancelar» del agente llama al Cancelar de la ventana y para
  también un cálculo que lanzó el usuario, sin aviso. Choca con el control de la persona (Humane by
  Design) y con B2 («Cancelar que para de verdad» lo que uno lanzó). Solo se para lo que lanzó el
  canal; lo del agente que espera en cola se quita.
- **R5** — Trabajos terminados (RF-56). Sin límite, un servidor que vive horas guarda todos los
  resultados (uno probabilístico puede ocupar cientos de MiB). Sin fuente para la cifra: 50 terminados
  cubren de sobra una sesión de agente (los recorridos de ejemplo de los dos catálogos lanzan 4 y 6
  trabajos) y acotan la memoria; es parámetro y se prueba que mueve el resultado (regla 7).
- **R6** — `project_list` (RF-54). La elección del proyecto (RF-36), el fichero de origen (RF-38) y
  `server_info` (RF-41) la usan en los dos programas con la misma forma (`projects`, cada uno con
  `project_id` y `path`). Se exige y se comprueba al construir, en vez de fallar en la primera llamada.
- **R7** — Códigos (RF-10). Los ocho códigos y sus campos son los que ya usan los dos programas, con el
  mismo nombre (E3). Sus plantillas difieren en dos (`api.argument_unknown`, `api.project_needed`): los
  textos son de cada programa (regla 2, E2), pero la guía de adopción recomienda los mismos para H2.
  OGR InfraBlock no tiene `mcp.outside_workdir` y la plantilla de OGR SupraBlock dice que el servidor
  solo abre y escribe en la carpeta, que deja de ser cierto con E5: los dos lo ajustan al adoptar, y la
  comprobación de RF-10 se lo dice.
- **R8** — Tamaño máximo (RF-29). 256 MiB por defecto, el mayor de los dos: el límite protege la memoria
  frente a un extremo que conoce la clave (el mismo usuario) y un resultado probabilístico cabe; OGR
  InfraBlock da 64 MiB si quiere conservar el suyo.
- **R9** — Campos abiertos (RF-35). OGR SupraBlock llama siempre `fields` al parámetro; OGR InfraBlock
  le da un nombre por operación (`options` o `fields`) con un texto por nombre. El nombre y el texto los
  da el programa por operación: los dos conservan su contrato.
- **R10** — Proyecto (RF-36). OGR SupraBlock rellena el proyecto solo si es obligatorio; OGR InfraBlock
  siempre que la operación lo tenga, pero ninguna de las suyas lo tiene opcional, así que la regla de
  SupraBlock no le cambia nada y conserva `units_convert(project_id=None)` de SupraBlock, donde «sin
  proyecto» tiene sentido.
- **R11** — Escritura (RF-38, RF-57). Qué operaciones escriben en el fichero de origen lo declara el
  catálogo (hoy SupraBlock lo tiene escrito a mano para `project_save`). Las claves de los campos
  abiertos pasan a ser argumentos antes de comprobar las rutas (así lo hacen ya las dos copias), así que
  una ruta en ellos se declara igual; una ruta en una estructura más honda no se declara, y RF-57 obliga
  a que toda operación de clase fichero declare la suya, para que ninguna escritura quede sin comprobar.
- **R12** — Clases y ventana (RF-51, RF-54). Los dos catálogos dan clase a todas sus operaciones (su
  test lo exige), pero el servidor supone «edit» y la ventana «read» para una que falte; el núcleo exige
  la clase en vez de suponer. Qué operaciones crean, abren o cierran un proyecto lo declara el programa
  (la clase «project» incluye guardar; OGR InfraBlock abre ventana también con `probabilistic_model`).
- **R13** — Carpeta resuelta (RF-37). OGR InfraBlock no resuelve la carpeta de trabajo. Resolverla es
  necesario para comparar rutas (E5); `server_info` dará la carpeta absoluta, lo que la guía de adopción
  anuncia.
- **R14** — Ventana y pruebas (RF-50, RF-58). Con la plataforma `offscreen`, `run_task` de OGR-GUI
  calcula sin diálogo (`runs_inline`), así que el diálogo y el Cancelar del usuario no se ven en la
  suite: se prueban con el ejecutor sustituido, y la demostración manual espera a la primera adopción
  (como quedó la de la vista 3D en la spec 015). Una operación larga sin ventana del proyecto es hoy un
  cálculo sin diálogo; casi no pasa (RF-51 abre la ventana de todo proyecto creado o abierto por el
  canal) y no merece otra pieza: se conserva y se anota.
- **R15** — Tiempo (requisitos no funcionales). Medido el 2026-12-13: construir las herramientas cuesta
  0,35 s (SupraBlock, 81 operaciones) y 0,31 s (InfraBlock, 102); importar, 3,7–4,4 s en frío. El
  límite de 1 s para 150 operaciones deja margen a que crezcan las tablas sin romper el test de arranque
  de SupraBlock.
- **R16** — Seguridad del canal (RF-23, RF-24). `multiprocessing.connection` en Python ≤ 3.11 solo
  prueba la clave con HMAC-MD5; desde 3.12 usa HMAC-SHA256 y acepta MD5 de un extremo antiguo (código de
  Python 3.12). RFC 6151 (Turner y Chen 2011) no ve un ataque práctico a HMAC-MD5 como código de
  autenticación. En Windows, la tubería con nombre y el fichero no se protegen con el modo de Unix: la
  protección es la clave, que solo está en la carpeta de datos del usuario. Suficiente para un canal
  local entre procesos del mismo usuario.
- **R17** — Regla 3 (RF-3). `AGENTS.md` decía que toda función pública es por lotes, salvo `testing`.
  Se añade ya la excepción de la automatización a la regla 3 (con la cita de esta spec), para que la
  spec no contradiga el contrato de trabajo mientras se implementa. El principio 6 habla del cálculo y
  la automatización no calcula: no cambia.
- **R18** — Instalación. E1 aprobó la dependencia; se instala en el `.venv` (`pip install -e
  ".[gui,mcp]"`) y en la integración continua al implementar, en la tarea que la necesite.
- **R19** — Cliente Python. No estaba en la petición, no comparte el canal (usa la API en el mismo
  proceso) y lo tiene cada programa: queda fuera.
- **R20** — Contexto. Se añaden la instancia única de los dos programas, el test de arranque de OGR
  SupraBlock, la traducción de ficheros de OGR InfraBlock y las anotaciones, que la spec no decía.

## Dudas abiertas

- Ninguna para la propietaria. El rango del SDK de MCP (los dos programas fijan `mcp>=2.1,<3`) y los
  nombres de los módulos (la petición propone `ogr_coreblock.automation.*` y
  `ogr_coreblock.ui.agent_bridge`) se deciden en el plan.
