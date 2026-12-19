# Plan 017 — Automatización común: mensajes, llamadas, trabajos, canal con la ventana y servidor MCP

> Estado: aprobado por la propietaria (2026-12-13). Sin código. Cada apartado dice qué
> RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-13):

- **Dependencias duras:**
  - C-001: hecha (`spec/completed/`, «Hecho» en el roadmap).
  - OGR-GUI `v0.2.1`, la etiqueta que fija `[gui]`: trae `run_task`, `TaskCancelled`, `runs_inline`,
    `task_worker` y `tr`.
  - SDK de MCP: aprobado (E1). No está en el `.venv` del núcleo; se instala en la tarea que lo necesite
    (R18). Los dos programas fijan `mcp>=2.1,<3` y SupraBlock tiene la 2.3.0, con pydantic 2.14.4.
- **Reevaluación:** «Última reevaluación» es 2026-12-13 y ninguna dependencia ha cambiado desde entonces.
- **Blandas:** S-017 e I-015, que adoptan cuando quieran (E4).

Antes del plan se leyó de nuevo el código de las dos copias (`core/messages.py`, `api/ops/__init__.py`,
`api/jobs.py`, `api/language.py` o `api/errors.py`, `api/bridge.py`, `api/catalog.py`,
`mcp_server/server.py`, `mcp_server/cli.py` y `gui/agent_bridge.py`) y `ogr_ui.background`. De esa
lectura salen dos anomalías que la reevaluación no vio y que el plan resuelve (regla 6). Están avisadas
en `../../Promps/2026_12_13_coreblock_avisa_infrablock_y_suprablock_agente_durante_un_calculo_y_traductor.md`:

- **A1 — Una petición del agente se ejecuta dentro de un cálculo del usuario.** `run_task` espera con un
  `QEventLoop` que atiende las señales en cola, y el `_drain` de las dos copias no mira si la ventana está
  calculando. Una edición del agente cambia entonces el modelo mientras el hilo del cálculo lo lee.
  Reproducido con `ogr_ui` 0.2.1: la señal se atiende con `window.task_worker` puesto.
- **A2 — OGR InfraBlock manda su traductor por el canal.** Con el idioma del servidor en español y la
  ventana abierta, una operación corta que toma `tr` (`wedges_export`, `workbook_export`,
  `report_generate`) lo pasa a la ventana. JSON lo escribe como texto (`"<function …>"`, reproducido con
  su `.venv`) y la operación recibe un texto donde esperaba una función. RF-55 ya lo evita: el traductor
  solo va a las llamadas propias del servidor.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Paquete `ogr_coreblock.automation`**, sin Qt, con `messages`, `program`, `calls`, `jobs` y `bridge`. Su `__init__` reexporta lo público de los cinco (solo biblioteca estándar). | Repartirlo entre `ogr_coreblock.messages`, `ogr_coreblock.api`…: mezclaría la automatización con los paquetes de cálculo y el test de capas no podría separarlas. | RF-1, RF-3 |
| **El servidor MCP en `ogr_coreblock.automation.mcp`**: `__init__` sin el SDK; `server.py` y `contract.py`, con el SDK; `cli.py`, que no lo importa hasta comprobar que está. Es como el `mcp_server/` de los programas: importar el paquete no importa el SDK. | Que `__init__` lance `ImportError` sin el extra, como `ui`: la orden de línea no podría decir qué extra instalar ni salir con código 3 (RF-47). | RF-1, RF-47 |
| **El lado de la ventana en `ogr_coreblock.ui.agent_bridge`**, el nombre que propone la petición. | `automation/window.py`: pondría Qt fuera de `ui`, contra la capa de `AGENTS.md`. | RF-1, RF-48 |
| **Un programa se describe con dos datos que el núcleo pide en cada pieza**. `Program(name, title, version, operations, messages, catalog, cancelled=(), translator_argument=None)`. `Catalog(kinds, destructive=(), long=(), parameters={}, hidden=(), examples=(), read_paths={}, write_paths={}, writes_origin=(), open_ended={}, opens_project=(), closes_project=())`. `open_ended` va de operación a (nombre del parámetro, descripción); `read_paths` y `write_paths`, de operación a nombres de parámetro. Son la forma de hoy de `api.catalog` de cada programa, más lo que la spec manda declarar. | Que el núcleo importe un módulo de nombre fijo de cada programa (`<paquete>.api.catalog`): ataría el núcleo a una estructura de carpetas y no se podría probar con un programa de juguete. | RF-11, RF-32–RF-39, RF-51, RF-54, RF-57 |
| **Mensajes con su catálogo dentro**. `Messages(templates)` es el catálogo del programa y `Messages.say(code, **fields)` lanza `KeyError` con el código si falta. `Said(code, fields, catalogue)` guarda su catálogo, que no cuenta al comparar. `said_of(dict, catalogue)` reconstruye. `Term`, `ProjectError(said)` y `FieldError(said, path)` como en OGR InfraBlock. Cada programa conserva su `say` y su `FieldError(code, path, **fields)` como envoltorios finos sobre estos. | Un catálogo global que el programa rellena al importar: dos programas (o un test) en el mismo proceso se pisarían, y el test de un programa de juguete ensuciaría el estado (regla 5). | RF-4–RF-9 |
| **Los códigos del núcleo, como datos**. `CODES` lleva cada uno de los ocho códigos con sus campos (RF-10). `check_messages(messages)` da la lista de problemas: un código que falta, o una plantilla con un campo que el núcleo no da (leído con `string.Formatter`). | Plantillas en inglés en el núcleo: rompería la regla 2 y E2. | RF-4, RF-10 |
| **`check_program(program)` comprueba el catálogo al construir.** Lanza `ValueError` con la lista de lo que falta: `project_list` en la tabla, una clase válida para cada operación, ruta de escritura (u origen) en toda operación de clase fichero, y cada ruta declarada como parámetro o clave abierta de su operación. El servidor y el lado de la ventana la llaman al construirse; el programa la corre también en su suite. | Comprobar en la primera llamada: el agente vería el fallo, no la sesión del programa. | RF-54, RF-57 |
| **`call(program, workspace, name, **arguments)`** comprueba los argumentos contra la firma (sin el espacio de trabajo; un `**` deja pasar cualquiera). Deja subir `ProjectError` y los tipos de `program.cancelled`, y convierte lo demás en `api.internal`. El error lleva el `ApiError` del programa si este lo da; si no, `ProjectError`. | Que cada programa envuelva su `call` como hoy: es justo la copia que la spec quita. | RF-11–RF-13 |
| **`error_info(error, words=same)` y `translate(value, words=same)`**, los de OGR InfraBlock, con `is_message` contra el catálogo del programa. | La versión sin traductor de OGR SupraBlock: no cubre RF-14 ni RF-15. | RF-14, RF-15 |
| **`Jobs(messages, cancelled=(), wait_seconds=2.0, keep_finished=50)`**. Es el de OGR InfraBlock más un límite: al terminar un trabajo, si hay más terminados que `keep_finished`, se olvida el que terminó antes. Un trabajo en marcha no se olvida nunca. El hilo se llama `ogr-automation-<id>`. | Olvidar por antigüedad (minutos): depende del reloj, y un agente lento perdería un resultado que aún no leyó. | RF-16–RF-21, RF-56 |
| **El canal es el de OGR SupraBlock**, con su lista de familias (RF-26), y con el nombre del programa como parámetro. De él salen la dirección (`ogr-<programa>-<usuario>-<pid>`), el fichero (`ogr-<programa>-bridge.json`) y la carpeta (el título en Windows y macOS, el nombre en Linux): son los de hoy. | Un nombre de canal común a la suite: dos programas abiertos se pisarían el fichero. | RF-22–RF-26 |
| **El protocolo no cambia: `PROTOCOL = 1`, las mismas formas** (`{"hello": 1}`, `{"op", "kwargs"}`, `{"cancel": id}`, `{"ok", "result" \| "error"}`, `{"__bytes__": base64}`). Una ventana de una versión y un servidor de otra se siguen entendiendo. | Un protocolo 2 con identificadores de petición: cancelaría una petición concreta, pero rompería una ventana y un servidor de versiones distintas, y RF-27 no lo pide. | RF-27, RF-28 |
| **Un error que llega con un código desconocido** se reconstruye como `api.internal`, con `operation` «bridge», `kind` el código y `detail` el inglés recibido. Uno con ruta, como `FieldError`. | El `KeyError` de las dos copias (R1). | RF-28 |
| **`max_bytes`** es un parámetro de `BridgeServer` y `BridgeClient`, 256 MiB por defecto. Un mensaje mayor, al recibir, cierra esa conexión con un error y el canal sigue. | Un límite fijo: OGR InfraBlock no podría conservar sus 64 MiB (R8). | RF-29, RF-31 |
| **`Router(program, workspace, window=True, local=None, words=None)`** es el de las dos copias. Con `words`, pone el traductor en el argumento del programa solo cuando llama a su espacio propio, nunca por el canal. | Ponerlo antes de decidir a dónde va, como OGR InfraBlock: es la anomalía A2. | RF-30, RF-55 |
| **Servidor MCP: `build_server(program, description, router=None, workdir=None, window=True, words=None, info=None)`**. `description` es `ServerDescription(text, instructions, guide, source_url, units_line, units, workspace)`, donde `workspace` es la fábrica del espacio propio; `info` es una función que añade campos a `server_info`. Devuelve el `MCPServer` con `server.state` (llamadas, trabajos, carpeta y traductor) y `server.state.own(name, read_only)`, el decorador para las herramientas propias. | Una clase que el programa hereda: la herencia obliga a conocer el interior; con un decorador y una función de datos basta (RF-42). | RF-32, RF-33, RF-41, RF-42, RF-45 |
| **Herramientas generadas como las de las dos copias.** La firma sale de la operación; `Path` se da como texto; `project_id` siempre opcional; una tupla por defecto, como lista; la descripción del parámetro, la del catálogo o «see the description of the tool» si el texto de la operación lo nombra; `structured_output=False`. | Escribir el esquema JSON a mano: se separaría de la firma, que es lo que las copias evitan. | RF-32, RF-33 |
| **Anotaciones**: lectura, `readOnlyHint` e `idempotentHint`; las demás, `readOnlyHint=False` y `destructiveHint` según el catálogo; todas, `openWorldHint=False`. Las propias, por `read_only`. | Dejar `openWorldHint` sin dar: el SDK lo supone verdadero (R3). | RF-34 |
| **Rutas**: la carpeta de trabajo se resuelve una vez. Una ruta declarada (de lectura o de escritura) se toma de esa carpeta si es relativa y se resuelve; una de escritura fuera, o el fichero de origen fuera cuando la operación lo declara y no recibe ruta, da `mcp.outside_workdir`. Las claves abiertas se pasan a argumentos antes de comprobar. | Comprobar la ruta sin resolverla: `..` y un enlace simbólico saldrían de la carpeta. | RF-35–RF-39 |
| **Un trabajo largo que va a la ventana** pasa por el canal en el hilo del trabajo. `compute.cancelled` lo deja «cancelled». Cancelar el trabajo manda `{"cancel": project_id}` (RF-49). | Avance desde la ventana: el protocolo 1 no lo lleva, y el avance de un trabajo de la ventana es nulo, como hoy (RF-17). | RF-40 |
| **JSON de los resultados**: infinito como `"inf"` o `"-inf"`, NaN como nulo, bytes como `"<n bytes>"`, y los números de NumPy pasados a número de Python (`numpy.generic.item()`, sin importar NumPy si no está cargado). | Dejar los de NumPy al SDK: pydantic los serializa a veces y otras no. | RF-43 |
| **El contrato es `contract(server)`**: herramientas ordenadas por nombre (nombre, `inputSchema`, descripción y anotaciones como diccionario) y recursos (URI, nombre, tipo y descripción), en JSON. Se lee de lo que da `list_tools` y `list_resources` del SDK. | Comparar los objetos del SDK: cambian de forma entre versiones menores; el JSON de lo que ve el agente, no. | RF-46 |
| **La orden de línea es `cli.main(program, description, argv, prog, extra=None, build=None)`**. Trae `--workdir`, `--no-window`, `--log-file` y `--version`; `extra(parser)` añade los argumentos del programa (el `--language` de OGR InfraBlock) y `build(args)` hace el servidor si hacen falta. Sin el SDK, escribe `pip install "<distribución>[mcp]"` y sale con 3; con una `--workdir` que no es carpeta, sale con 2. | Que cada programa conserve su `cli.py` entero: es la copia que se quita, y los códigos de salida se separarían. | RF-47 |
| **Lado de la ventana: `AgentBridge(host, program, run_task=None, handlers=None, runners=None, translator=None)`**. `host` adapta la aplicación: `workspace`, `windows()` (cada una con `project_id` y `task_worker`), `show_project(project_id)`, `close_quietly(window)`, `changed(window)` y `refresh(window)`. `handlers` lleva las operaciones que atiende el programa (la imagen de una vista). `runners` lleva los cálculos largos a su manera (el lote cancelable), con su Cancelar. `run_task` es por defecto el de OGR-GUI y los tests lo sustituyen. `translator` es por defecto el `tr` de OGR-GUI. | Llamar a los métodos privados de la aplicación de cada programa (`app._show`), como hoy: el núcleo no puede conocerlos. | RF-48, RF-50–RF-52 |
| **Las peticiones esperan mientras la ventana calcula algo que no lanzó el canal.** Si una ventana tiene `task_worker` y no es un cálculo del canal, `_drain` deja la cola como está y vuelve a mirar a los 100 ms (`QTimer.singleShot`). El orden de llegada se conserva. | Contestar «ocupado» al agente, como OGR Slip2D: es un código que RF-10 no tiene, y el agente tendría que reintentar. Ejecutarla dentro del cálculo es la anomalía A1. | RF-48, RF-49 |
| **Cancelar** se atiende en el hilo del canal, sin cola. Si el cálculo en marcha es del canal y de ese proyecto (o el pedido no nombra proyecto), se pone su `task_worker.stop`, o se llama a la cancelación del `runner` del programa. Las peticiones en cola de ese proyecto (todas, si no lo nombra) salen con `compute.cancelled`. Un cálculo del usuario no se toca. | Llamar al Cancelar de la ventana, como hoy: para también lo del usuario (R4). | RF-49 |
| **Operación larga sin ventana del proyecto**: se calcula sin diálogo con `call` y se anota con `logging`. | Abrir antes su ventana: sería otra pieza que la spec descarta (R14). | RF-58 |
| **Lo estable se declara como en `testing`**: una tabla de nombres y parámetros en `tests/test_automation_stable.py`, y la lista en `CHANGELOG.md`. `public.py` no cambia, porque es la tabla de cálculo por lotes. | Entradas `type` en `public.py`: su test comprueba lotes y ejemplos que aquí no hay. | RF-3 |

## Capas y archivos

`test_layers.py` amplía sus reglas (RF-2):

- **`automation`, sin `mcp`:** no importa Qt, VTK, `ogr_ui`, `ui`, `mcp` ni `pydantic`.
- **`automation.mcp`:** no importa Qt, VTK, `ogr_ui` ni `ui`.
- **Fuera de `automation`, `ui` y `testing`:** nada importa `ogr_coreblock.automation`.
- **Medida en ejecución:** carga todos los módulos que no son `ui` ni `automation.mcp.server` o
  `automation.mcp.contract`; esos dos se cargan aparte, solo si el SDK está.

Archivos:

- `ogr_coreblock/automation/__init__.py`: lo público de las cinco piezas sin SDK.
- `ogr_coreblock/automation/messages.py`: `Term`, `Said`, `Messages`, `said_of`, `ProjectError`,
  `FieldError`, `CODES` y `check_messages` (RF-4 a RF-10).
- `ogr_coreblock/automation/program.py`: `Program`, `Catalog`, `check_program`, `KINDS` y
  `first_example` (RF-54, RF-57).
- `ogr_coreblock/automation/calls.py`: `call`, `error_info`, `translate`, `is_message`, `Words` y `same`
  (RF-11 a RF-15).
- `ogr_coreblock/automation/jobs.py`: `Job` y `Jobs` (RF-16 a RF-21, RF-56).
- `ogr_coreblock/automation/bridge.py`: `encode`, `decode`, `error_to_wire`, `error_from_wire`,
  `settings_folder`, `discovery_path`, `BridgeServer`, `BridgeClient`, `find_window` y `Router`
  (RF-22 a RF-31).
- `ogr_coreblock/automation/mcp/__init__.py`: solo documentación.
- `ogr_coreblock/automation/mcp/server.py`: `ServerDescription`, `build_server`, `tool_parameters`,
  `tool_description` y `json_safe` (RF-32 a RF-45, RF-55).
- `ogr_coreblock/automation/mcp/contract.py`: `contract` (RF-46).
- `ogr_coreblock/automation/mcp/cli.py`: `main` (RF-47).
- `ogr_coreblock/ui/agent_bridge.py`: `AgentBridge` (RF-48 a RF-53, RF-58).
- `ogr_coreblock/ui/i18n/es.py`: «Computing» → «Calculando» (RF-53).
- `pyproject.toml`: el extra `mcp = ["mcp>=2.1,<3"]`, el rango de los dos programas; sin orden de línea
  propia (cada programa tiene la suya). Cambio del 2026-12-19 (decisión de la propietaria, `v0.1.19`):
  `mcp>=2.1,<2.4`, dentro del rango de los dos programas. La 2.4.0 ya no escribe las claves `title` en el
  esquema de entrada de una herramienta, y el contrato (RF-46) cambia con ella. Que el contrato no dependa de
  esas claves sería un cambio de la spec, pendiente.
- `.github/workflows/tests.yml` y `tests/test_ci.py`: la suite instala `.[gui,mcp]`. El trabajo sin
  extras sigue igual, y allí los tests del SDK se omiten con su motivo.
- `AGENTS.md`: una fila `ogr_coreblock/automation/` en «Estructura», la de `ui/` cita `agent_bridge` y
  las capas dicen lo de RF-2.
- `spec/constitution/tech-stack.md`: la fila del SDK pasa de «se instala al implementar» a instalada.
- `CHANGELOG.md`, en «Sin publicar»:
  - lo estable;
  - los ocho códigos con sus campos y las plantillas recomendadas (R7);
  - la guía de adopción de cada programa: qué copia sustituye cada pieza; qué cambia para sus agentes
    (E5, R3, R13 y la descripción de `server_info`, que ya no dice que solo abre ficheros de la carpeta);
    y que el `FieldError` reconstruido es el del núcleo.

**Interfaz pública:** solo se añade. Compatible, `v0.1.7`. Ningún programa la usa hasta que adopte
(E4).

## Modelo de datos

No cambia ningún formato de proyecto ni ninguna tabla. Lo que se escribe:

- **Fichero de descubrimiento**, el de hoy:
  `{"protocol": 1, "address": "\\\\.\\pipe\\ogr-suprablock-<usuario>-<pid>", "family": "AF_PIPE",
  "authkey": "<64 hex>", "pid": 1234, "version": "0.6.0", "title": "OGR SupraBlock"}`.
- **Mensajes del canal**, los de hoy (ver «Decisiones»). Un error viaja como
  `{"said": {"code", "message", "fields", "said"?, "terms"?}, "path": …}`.
- **Contrato** (RF-46): `{"tools": [{"name", "description", "inputSchema", "annotations"}],
  "resources": [{"uri", "name", "mimeType", "description"}]}`, con las claves ordenadas, para guardarlo y
  compararlo.

## Validación numérica

No hay fórmulas (regla 1). La evidencia es de protocolo y de contrato, contra estas fuentes externas:

| Qué | Referencia | Cómo se prueba |
|---|---|---|
| Valores por omisión de las anotaciones (`openWorldHint` y `destructiveHint` verdaderos) | Especificación MCP, `ToolAnnotations`, y los tipos del SDK instalado | Test: las herramientas generadas los dan explícitos |
| Familias del canal y prueba de la clave | Documentación de `multiprocessing.connection` (Python 3.11 a 3.13) | Test: `AF_INET` en el fichero, ninguna ventana; clave equivocada, rechazada y el canal sigue |
| Seguridad de HMAC-MD5 en Python 3.11 | RFC 6151 (Turner y Chen 2011) | Sin test: es la justificación de R16 |
| JSON sin infinito ni NaN | RFC 8259, §6 (no hay literales para infinito ni NaN) | Test: `json.loads(..., parse_constant=<falla>)` de un resultado con ±inf y NaN |
| Contrato de las herramientas igual al de los programas | Las herramientas de hoy de cada programa, construidas con su `.venv` | Comprobación en seco al implementar (ver «Estrategia de tests»), no en la suite |

## Estrategia de tests

**Un programa de juguete**, `tests/_automation.py` (no es archivo de tests). Tiene unas diez operaciones:

- una de cada clase;
- `project_list`, `project_new`, `project_open`, `project_save` y `project_close`;
- una larga con `progress`, `cancelled` y argumento de traductor;
- una de campos abiertos;
- una que lee y otra que escribe ruta;
- una con `project_id` opcional.

Trae también su catálogo, sus mensajes con los ocho códigos, su espacio de trabajo y su cancelación.
Todos los tests lo usan, y ninguno depende de los repositorios de los programas.

**Núcleo, sin Qt ni SDK:**

- `test_automation_messages.py`:
  - escribir, traducir, términos y anidados (RF-5, RF-6);
  - ida y vuelta por `as_dict` y `said_of` (RF-7);
  - código que falta (RF-8);
  - `FieldError` (RF-9);
  - `check_messages` con un código que falta y con un campo de más (RF-10).
- `test_automation_program.py`: `check_program` con cada falta (RF-54, RF-57) y con el programa de
  juguete limpio.
- `test_automation_calls.py`:
  - operación desconocida, argumento de más y argumento que falta, sin ejecutar nada (RF-11, RF-12);
  - la operación abierta (RF-12);
  - error del proyecto y cancelación tal cual; otra excepción como `api.internal` (RF-13);
  - `error_info` con ruta, `path`, `argument` y `found` (RF-14);
  - `translate` a cualquier profundidad (RF-15).
- `test_automation_jobs.py`:
  - identificadores y avance (RF-16, RF-17);
  - cancelar y su `on_cancel`; un trabajo terminado no cambia (RF-18);
  - espera corta: con 0,05 s y con 2 s, el mismo trabajo da trabajo o resultado (RF-19, regla 7);
  - «cancelled» con resultado (RF-20);
  - desconocido (RF-21);
  - el 51.º terminado olvida el primero, y con `keep_finished=3` el cuarto (RF-56, regla 7).
- `test_automation_bridge.py`, con un canal real (tubería en Windows, socket en Linux y macOS) y
  `OGR_SETTINGS_DIR` en una carpeta temporal que se restaura (regla 5):
  - ningún puerto: la familia es `AF_PIPE` o `AF_UNIX` (RF-22);
  - clave equivocada, rechazada, y el canal atiende después a la buena (RF-23);
  - el fichero, con sus campos y con modo 0o600 fuera de Windows (RF-24);
  - solo borra el suyo (RF-25);
  - fichero ilegible, de otro protocolo, `AF_INET` o ventana muda: ninguna ventana (RF-26);
  - las tres peticiones (RF-27);
  - bytes, rutas, ±inf y NaN; error de campo; código desconocido (RF-28);
  - `max_bytes` pequeño rechaza un mensaje que con el valor por defecto pasa (RF-29, regla 7);
  - a dónde va la llamada, con `window=False` como parámetro que mueve el destino (RF-30);
  - el que atiende lanza y el canal sigue (RF-31);
  - el traductor va a la llamada propia y no a la ventana (RF-55).

**Servidor MCP** (`test_automation_mcp.py`, `test_automation_mcp_cli.py`; sin el SDK, cada archivo lanza
`unittest.SkipTest` al cargarse y el runner los omite con su motivo). Usa el cliente en memoria del SDK,
como los tests de los programas:

- herramientas, parámetros, tipos, ocultos y descripciones (RF-32, RF-33);
- anotaciones (RF-34);
- campos abiertos con dos nombres (RF-35);
- proyecto obligatorio y opcional, con 0, 1 y 2 abiertos (RF-36);
- carpeta y rutas: relativa, `..`, un enlace simbólico donde el sistema lo permite, lectura fuera,
  escritura fuera y origen fuera (RF-37 a RF-39);
- trabajo largo local y hacia una ventana de prueba (un `BridgeServer` con un atendedor que simula el
  cálculo y su cancelación) (RF-40);
- `server_info`, `job_*` y el recurso de la guía (RF-41);
- herramienta propia y campos propios (RF-42);
- JSON (RF-43);
- errores (RF-44);
- traductor y su cambio en marcha (RF-45);
- contrato (RF-46);
- orden de línea en un subproceso (RF-47): sin el SDK (simulado con `sys.modules["mcp"] = None`) sale
  con 3, con una carpeta que no existe con 2, y `--version`.

**Tiempos** (`test_automation_mcp_timing.py`, en `TIMED`): construir el servidor con 150 operaciones
sintéticas tarda menos de 1 s (requisito no funcional).

**Ventana**, offscreen (`test_ui_agent_bridge.py`). Usa un `host` de prueba con ventanas falsas y un
`run_task` sustituido que avanza y puede simular el Cancelar del usuario:

- en el hilo de la ventana, en orden, con la misma `call`: un cambio llama a `changed`, y deshacerlo es
  otro paso (RF-48);
- cancelar el cálculo del canal; uno del usuario (`task_worker` puesto sin ser del canal) no se para, y
  las peticiones en cola de su proyecto salen con `compute.cancelled` (RF-49);
- mientras calcula el usuario, una petición espera y se atiende al acabar (A1, RF-48);
- larga con diálogo: el traductor va en el argumento del programa y el Cancelar del usuario da
  `compute.cancelled` (RF-50);
- lo que enseña cada clase y cada operación de proyecto (RF-51);
- `handlers` y `runners` (RF-52);
- sin ventana del proyecto, sin diálogo y anotado (RF-58);
- por defecto, `run_task` es el de OGR-GUI y `translator` su `tr`.

**Idioma y tema.** El título «Computing» sale en español con el idioma cambiado y lo cuenta el censo de
`test_ui_texts.py` (RF-53). La pieza no pinta nada propio: el diálogo es el de OGR-GUI y el tema no
aplica. La demostración manual del diálogo queda para la primera adopción (R14) y se apunta en el
roadmap.

**Capas y estabilidad:**

- `test_layers.py`: las reglas nuevas (RF-2), con un caso sintético de cada una que debe fallar.
- `test_automation_stable.py`: los nombres y parámetros estables (RF-3).
- `test_ci.py`: el extra `[mcp]` en la integración continua.

**Comprobación en seco de la adopción** (al terminar, fuera de la suite y sin tocar los programas):

- Con el `.venv` de cada programa y un adaptador en la carpeta temporal, se construyen sus herramientas
  con el núcleo y se compara su `contract` con el de su servidor de hoy.
- Las únicas diferencias permitidas son las anunciadas (E5, R3, R13 y la descripción de
  `server_info`).
- El resultado va al informe de validación y a la guía de adopción del `CHANGELOG.md` (H4, E3).

## Riesgos

- **El SDK cambia dentro de 2.x** (`mcp.server.mcpserver` es la ruta de 2.x). El rango es el de los dos
  programas; la integración continua instala la última 2.x y lo vería, y `contract` lee lo que ve el
  agente, no los objetos del SDK.
- **`FieldError` reconstruido.** El que llega por el canal es el del núcleo, no la subclase del programa.
  Si un programa captura su propia subclase en un camino que recibe errores del canal, no lo verá. Hoy
  ninguno lo hace (los dos usan `error_info`). La guía de adopción lo dice.
- **Esperar al cálculo del usuario (A1).** La llamada corta de un agente espera lo que dure ese cálculo, y
  el canal no tiene plazo. Un cliente MCP con plazo corto daría error, y el agente puede reintentar.
  Las largas son trabajos y no esperan. Es mejor que cambiar el modelo a mitad de un cálculo.
- **`{"cancel": null}` de un trabajo sin proyecto** (`batch_run`) quita de la cola todas las peticiones
  del agente, no solo las de ese trabajo. El protocolo 1 no distingue peticiones (ver «Decisiones»); se
  apunta en la guía.
- **Permisos en Windows.** El modo 0o600 no protege el fichero; la protección es la clave en la carpeta
  de datos del usuario (R16).
- **Tiempo de importación.** El SDK y pydantic tardan 3,7–4,4 s en frío (R15). No es del núcleo, pero
  cuenta en el arranque de 2 s de OGR SupraBlock si su test lo mide en frío; hoy ya pasa.
- **Diálogo de progreso sin demostración en la suite** (R14): se prueba con el ejecutor sustituido, y la
  demostración manual espera a la primera adopción.
