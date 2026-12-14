# Tareas 017 — Automatización común: mensajes, llamadas, trabajos, canal con la ventana y servidor MCP

> Estado: aprobadas por la propietaria (2026-12-13).

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-13): C-001 está hecha; OGR-GUI `v0.2.1` trae lo
que se usa; el SDK de MCP está aprobado (E1) y se instala en T13 (R18). Nada ha cambiado desde la
reevaluación de hoy.

**Lo que vale para todas las tareas** (plan, «Decisiones», «Capas y archivos» y «Estrategia de tests»):

- Los tests se escriben antes que el código y se ven en rojo. Usan el programa de juguete
  (`tests/_automation.py`, desde T4) y nunca los repositorios de los programas. Restauran
  `OGR_SETTINGS_DIR`, idioma, registro y canales abiertos (regla 5). No nombran el programa de
  referencia (regla 9).
- Los tests del SDK (`test_automation_mcp*.py`) lanzan `unittest.SkipTest` al cargarse si falta el
  SDK. Los de la ventana son `test_ui_*.py`.
- Todo parámetro nuevo lleva el test que demuestra que mueve el resultado (regla 7).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Esqueleto y capas: `ogr_coreblock/automation/__init__.py` y
  `ogr_coreblock/automation/mcp/__init__.py`, vacíos salvo la documentación; las reglas nuevas de
  `tests/test_layers.py`. — RF-1, RF-2
  - Hecho cuando: en `test_layers.py` están en verde un caso sintético que falla por cada regla nueva
    (`automation` que importa `mcp`, `pydantic` o Qt; `automation.mcp` que importa Qt; un módulo de
    cálculo que importa `automation`) y los tests sobre el árbol real, con la medida en ejecución que
    deja aparte `automation.mcp.server` y `automation.mcp.contract`.

- [x] **T2** Mensajes: `Term`, `Said` (con su catálogo, que no cuenta al comparar), `Messages` y su
  `say`, `said_of`, `ProjectError` y `FieldError`, en `automation/messages.py`. — RF-5 a RF-9
  - Hecho cuando: están en verde en `tests/test_automation_messages.py`:
    - un mensaje en inglés, y con un traductor, con sus términos y un anidado;
    - la ida y vuelta por `as_dict` y `said_of` conserva términos y anidados;
    - `say` con un código que falta lanza `KeyError` y lo nombra;
    - `FieldError` lleva su ruta;
    - dos catálogos en el mismo proceso no se pisan.

- [x] **T3** Los códigos del núcleo: `CODES` (los ocho, con sus campos) y `check_messages`. — RF-4, RF-10
  - Hecho cuando: en `test_automation_messages.py` están en verde:
    - un catálogo con los ocho códigos no da problemas;
    - uno sin `job.unknown` da ese problema;
    - uno cuya plantilla de `api.project_needed` usa `{name}` da ese problema;
    - un test que lee el código de `automation` no encuentra ninguna plantilla en inglés (RF-4).

- [x] **T4** El programa: `Program`, `Catalog`, `KINDS`, `first_example` y `check_program` en
  `automation/program.py`, y el programa de juguete en `tests/_automation.py`. — RF-54, RF-57
  - Hecho cuando: en `tests/test_automation_program.py` están en verde:
    - el juguete, sin problemas;
    - cada falta, con su texto: sin `project_list`, una operación sin clase, una clase que no existe, una
      operación de clase fichero sin ruta de escritura ni origen, y una ruta declarada que no es
      parámetro ni clave abierta.

- [x] **T5** La llamada: `call(program, workspace, name, **arguments)` en `automation/calls.py`.
  — RF-11 a RF-13
  - Hecho cuando: en `tests/test_automation_calls.py` están en verde:
    - una operación desconocida, un argumento de más (con la lista de los que toma) y uno que falta, sin
      que la operación se ejecute;
    - la operación abierta acepta cualquier clave;
    - un `ProjectError` y la cancelación del programa suben tal cual;
    - un `ZeroDivisionError` sale como `api.internal` con la operación, el tipo y el detalle;
    - se usa el `ApiError` del programa cuando lo da.

- [x] **T6** `error_info`, `translate`, `is_message`, `Words` y `same`. — RF-14, RF-15
  - Hecho cuando: en `test_automation_calls.py` están en verde:
    - `error_info` de un `FieldError`, de un error con campo `path`, con `argument` y con `found`, y la
      razón sin el campo delante, en inglés y traducida;
    - `translate` de un resultado con mensajes a tres niveles, que deja igual lo demás y devuelve lo
      mismo sin traductor.

- [x] **T7** Trabajos: `Job` y `Jobs(messages, cancelled, wait_seconds)` en `automation/jobs.py`.
  — RF-16 a RF-21
  - Hecho cuando: en `tests/test_automation_jobs.py` están en verde:
    - `j1`, `j2` y el avance;
    - los estados y los segundos;
    - cancelar llama a `on_cancel`, y un trabajo terminado queda como acabó;
    - con `wait_seconds` de 0,05 s y de 2 s, el mismo trabajo de 0,3 s da el trabajo o el resultado
      (regla 7);
    - «cancelled» por la excepción del programa y por un resultado con `cancelled`;
    - «failed» con `api.internal`;
    - `job.unknown` con el identificador.

- [x] **T8** Límite de trabajos terminados: `keep_finished=50`. — RF-56, RF-21
  - Hecho cuando: en `test_automation_jobs.py` están en verde:
    - con 51 terminados, el primero da `job.unknown` y los demás siguen;
    - con `keep_finished=3`, lo da el cuarto (regla 7);
    - un trabajo en marcha no se olvida aunque haya más terminados que el límite.

- [x] **T9** El formato del canal: `encode`, `decode`, `error_to_wire` y `error_from_wire` en
  `automation/bridge.py`. — RF-28
  - Hecho cuando: en `tests/test_automation_bridge.py` están en verde:
    - la ida y vuelta de bytes, rutas, ±inf y NaN;
    - un `FieldError` vuelve como `FieldError` con su ruta, y un `ProjectError` sin ella;
    - otra excepción va como `api.internal` con `operation` «bridge»;
    - un código desconocido vuelve como `api.internal` con `kind` el código y `detail` su inglés, sin
      `KeyError` (R1);
    - un mensaje de la forma de hoy de los dos programas se lee igual (protocolo 1).

- [x] **T10** El canal: `settings_folder`, `discovery_path`, `BridgeServer`, `BridgeClient` y
  `find_window`, con el nombre y el título del programa. — RF-22 a RF-27
  - Hecho cuando: en `test_automation_bridge.py`, con un canal real, están en verde:
    - la familia es `AF_PIPE` o `AF_UNIX`, y la dirección y el fichero llevan el nombre del programa;
    - una clave equivocada se rechaza y después la buena se atiende;
    - el fichero tiene sus siete campos y, fuera de Windows, el modo 0o600;
    - cerrar borra el fichero solo si es de su proceso;
    - un fichero ilegible, de otro protocolo, con `AF_INET` o de una ventana muda no da ventana;
    - el saludo, una operación y cancelar.

- [x] **T11** El tamaño máximo y los fallos del que atiende: `max_bytes` (256 MiB por defecto) en los
  dos lados. — RF-29, RF-31
  - Hecho cuando: en `test_automation_bridge.py` están en verde:
    - con `max_bytes` de 1 KiB, un resultado de 2 KiB se rechaza como error, y con el valor por defecto
      pasa (regla 7);
    - después del rechazo, el canal atiende la siguiente;
    - un atendedor que lanza `RuntimeError` devuelve el error y el canal sigue.

- [x] **T12** `Router(program, workspace, window, local, words)`. — RF-30, RF-55
  - Hecho cuando: en `test_automation_bridge.py` están en verde:
    - con una ventana que responde, la llamada va a ella; sin ventana, o con `window=False`, al espacio
      propio (regla 7);
    - `status()` dice a dónde va la siguiente;
    - las llamadas propias van de una en una;
    - con `words`, la operación propia recibe el traductor en el argumento del programa y la ventana
      no lo recibe (A2).

- [x] **T13** Instalar el SDK: el extra `mcp = ["mcp>=2.1,<3"]` en `pyproject.toml`,
  `pip install -e ".[gui,mcp]"` en el `.venv`, la integración continua con `.[gui,mcp]` y
  `tests/test_ci.py`. — R18, requisito no funcional «Dependencias»
  - Hecho cuando:
    - `test_ci.py` exige el extra en la suite y no en el trabajo sin extras, y está en verde;
    - `import mcp` funciona en el `.venv`;
    - la suite pasa.

- [x] **T14** Las herramientas, sin registrarlas: `tool_parameters`, `tool_description` y `json_safe`
  en `automation/mcp/server.py`. — RF-32, RF-33, RF-43
  - Hecho cuando: en `tests/test_automation_mcp.py` están en verde:
    - los parámetros sin el espacio de trabajo ni los ocultos;
    - `Path` como texto, una tupla por defecto como lista y `project_id` opcional;
    - la descripción del catálogo, o la del texto de la operación cuando este nombra el parámetro;
    - la descripción con el texto, la línea de unidades y el primer ejemplo;
    - el JSON: con `parse_constant` que falla ante `Infinity` y `NaN`, un resultado con ±inf, NaN,
      bytes, `numpy.float64` y `numpy.int64` se lee (RFC 8259).

- [x] **T15** `ServerDescription` y `build_server`: las herramientas registradas con sus anotaciones,
  `state.own`, `server_info`, `job_get`, `job_cancel`, `job_list` y la guía, con `check_program` al
  construir. — RF-34, RF-41, RF-42, RF-54
  - Hecho cuando: en `test_automation_mcp.py`, con el cliente en memoria del SDK, están en verde:
    - una herramienta por operación;
    - lectura con solo lectura e idempotente, y las destructivas; `openWorldHint` falso explícito en
      todas, también en una propia;
    - `server_info` con sus campos y los propios del programa, y la cuenta de herramientas con la
      propia;
    - el recurso `ogr-<programa>://guide`;
    - un programa sin `project_list` no se construye y dice qué falta.

- [x] **T16** Los argumentos: campos abiertos, el proyecto, la carpeta y las rutas. — RF-35 a RF-39
  - Hecho cuando: en `test_automation_mcp.py` están en verde:
    - dos operaciones abiertas con dos nombres y su texto;
    - el proyecto obligatorio con 0, 1 y 2 abiertos, y el opcional sin dar;
    - la carpeta resuelta, y una ruta relativa tomada de ella;
    - una escritura con `..` fuera, y un enlace simbólico fuera donde el sistema deja crearlo, dan
      `mcp.outside_workdir` con la ruta y la carpeta;
    - una lectura fuera pasa;
    - guardar sin ruta un proyecto abierto desde fuera se rechaza, y abrirlo no.

- [x] **T17** Errores y traductor del servidor. — RF-44, RF-45, RF-55
  - Hecho cuando: en `test_automation_mcp.py` están en verde:
    - un error del proyecto da `[código] mensaje; field: …; value: …`;
    - una excepción de otro tipo da `[api.internal] …` y queda en el registro (capturado y restaurado);
    - con un traductor, los mensajes de un resultado y de un error salen traducidos;
    - una herramienta propia que cambia `state.words` cambia la siguiente respuesta;
    - una operación propia con argumento de traductor lo recibe.

- [x] **T18** Operaciones largas como trabajos, propias y hacia la ventana. — RF-40
  - Hecho cuando: en `test_automation_mcp.py` están en verde:
    - una larga propia que acaba dentro de la espera da su resultado, y una más lenta da su trabajo, con
      el avance;
    - `job_cancel` la para;
    - con un `BridgeServer` de prueba como ventana, la llamada va por el canal y cancelar manda
      `{"cancel": project_id}`;
    - el `compute.cancelled` de la ventana deja el trabajo «cancelled», no «failed».

- [x] **T19** El contrato: `contract(server)` en `automation/mcp/contract.py`. — RF-46
  - Hecho cuando: en `test_automation_mcp.py` están en verde:
    - el contrato del juguete es JSON, con las claves ordenadas, y se guarda y relee igual;
    - nombre, esquema, descripción y anotaciones de dos herramientas son los escritos a mano en el
      test;
    - cambiar la descripción de una operación cambia el contrato (regla 7).

- [x] **T20** La orden de línea: `cli.main(program, description, argv, prog, extra, build)`. — RF-47
  - Hecho cuando: en `tests/test_automation_mcp_cli.py`, con subprocesos, están en verde:
    - `--version` escribe la versión en el error estándar y sale con 0;
    - sin el SDK (`sys.modules["mcp"] = None`) dice el extra y sale con 3, también sin el SDK
      instalado;
    - una `--workdir` que no es carpeta sale con 2;
    - un argumento de `extra` llega a `build`;
    - `--no-window` y `--log-file` llegan al servidor y al registro.

- [x] **T21** El tiempo de construcción. — requisito no funcional «Tiempo»
  - Hecho cuando: `tests/test_automation_mcp_timing.py`, declarado en `TIMED`, construye el servidor
    con 150 operaciones sintéticas en menos de 1 s en el PC de desarrollo, y está en verde.

- [x] **T22** Lado de la ventana, básico: `AgentBridge(host, program, …)`: cola, hilo de la ventana,
  `call` y lo que cambia en la ventana; `check_program` al construir. — RF-48, RF-51, RF-54
  - Hecho cuando: en `tests/test_ui_agent_bridge.py`, con un `host` de prueba, están en verde:
    - tres peticiones desde el hilo del canal se ejecutan en el de la ventana y en su orden;
    - un cambio llama a `changed` y deshacerlo es otro paso;
    - crear o abrir un proyecto llama a `show_project`, y cerrarlo a `close_quietly`;
    - un cálculo o un fichero llama a `refresh`, y una lectura a nada;
    - un programa sin clase para una operación no construye el lado de la ventana.

- [x] **T23** Esperar al cálculo del usuario, y cancelar. — RF-49, RF-48 (A1)
  - Hecho cuando: en `test_ui_agent_bridge.py` están en verde:
    - con el `task_worker` de una ventana puesto sin ser del canal, una petición espera y se atiende al
      quitarlo;
    - cancelar ese proyecto no toca ese `task_worker` y saca de la cola sus peticiones con
      `compute.cancelled`, y las de otro proyecto siguen;
    - cancelar un cálculo del canal pone su `stop`;
    - cancelar sin proyecto saca todas las de la cola.

- [x] **T24** Operaciones largas en la ventana: el diálogo de progreso, el traductor, `handlers`,
  `runners`, sin ventana, y el texto en español. — RF-50, RF-52, RF-53, RF-58
  - Hecho cuando: en `test_ui_agent_bridge.py`, con un `run_task` sustituido, están en verde:
    - la larga pasa por él con el título «Computing» («Calculando» en español) y el traductor en el
      argumento del programa;
    - el Cancelar del usuario da `compute.cancelled`;
    - una operación de `handlers` la atiende el programa;
    - un `runner` calcula a su manera y su cancelación se usa;
    - un proyecto sin ventana calcula sin diálogo y queda en el registro;
    - por defecto, el `run_task` es el de OGR-GUI y el traductor su `tr`;
    - «Computing» está en `ui/i18n/es.py` y lo cuenta `test_ui_texts.py`.

- [x] **T25** Lo estable y el registro de cambios: `tests/test_automation_stable.py`, y en
  `CHANGELOG.md` («Sin publicar») lo estable, los ocho códigos con las plantillas recomendadas y la guía
  de adopción de cada programa. — RF-3, RF-10 (R7)
  - Hecho cuando: `test_automation_stable.py` comprueba los nombres y parámetros estables, con un caso
    sintético que falla, y está en verde; `test_release.py` sigue en verde.

- [x] **T26** Documentación del repositorio. — criterios de finalización
  - Hecho cuando:
    - `AGENTS.md` tiene la fila `ogr_coreblock/automation/`, la de `ui/` cita `agent_bridge` y las capas
      dicen RF-2;
    - la fila del SDK de `tech-stack.md` dice «instalado»;
    - el roadmap apunta la demostración manual pendiente (R14);
    - la suite pasa (`test_rule9.py`, `test_license.py`).

- [x] **T27** Comprobación en seco de la adopción, fuera de la suite y sin tocar los programas. — H4, E3
  - Hecho cuando: con el `.venv` de cada programa y un adaptador en la carpeta temporal, el `contract`
    de sus herramientas construidas con el núcleo se compara con el de su servidor de hoy, y las únicas
    diferencias son las anunciadas (E5, R3, R13 y la descripción de `server_info`). El resultado, con
    los commits de cada programa, queda en la guía de adopción del `CHANGELOG.md`.

- [x] **T28** Validación final — todos los RF
  - Hecho cuando:
    - cada RF tiene su test en verde;
    - la lista UX de la spec está marcada, salvo la demostración manual, que queda pendiente (R14);
    - la suite entera pasa con `[gui]` y `[mcp]`, y también sin extras (los tests del SDK y de interfaz,
      omitidos con su motivo).

Cobertura: RF-1 a RF-58 están todos en alguna tarea. RF-54 se prueba en tres sitios (T4, T15 y T22) y
RF-55 en dos (T12 y T17).

## Validación (`/sdd-validate`, 2026-12-13)

Dependencias duras: C-001 hecha; OGR-GUI `v0.2.1` (la de `[gui]`) trae lo que se usa; el SDK de MCP
2.3.0 está instalado en el `.venv` y la integración continua lo instala (T13).

**Suite:**

- Con `[gui]` y `[mcp]`, sin tiempos: `Passed: 1169  Failed: 0  Skipped: 33` (los 33 son los de tiempos).
- Sin extras, en un entorno limpio con `pip install .` (como el trabajo `core` de la integración
  continua): `Passed: 841  Failed: 0  Skipped: 361`. Los de interfaz y los del SDK se omiten con su
  motivo; la orden de línea sin el SDK sale con 3.
- Con tiempos: el nuevo de la spec (`test_automation_mcp_timing.py`, 150 operaciones) pasa, con 189 ms
  de 1000. Fallan 8 o 9 de tiempos de otras specs (geometría, resistencia, sostenimiento, regla 9,
  estereográfica, editores), que este cambio no toca. Uno a uno superan su límite entre 1,3 y 1,5 veces,
  con el procesador al 35–80 % por trabajos de otras sesiones (OGR Slip2D). Queda pendiente repetir la
  serie de tiempos con la máquina libre.

**RF → test** (todos en verde):

| RF | Tests |
|---|---|
| RF-1 | `test_layers.py::test_the_automation_has_its_two_packages`, `test_ui_package.py`, `test_automation_mcp_cli.py::test_without_the_sdk_it_says_which_extra_to_install_and_ends_with_3` |
| RF-2 | `test_layers.py`: `test_reading_finds_each_import_that_crosses_the_parts_of_the_automation`, `test_the_parts_of_the_automation_do_not_cross_when_read`, `test_without_its_sdk_modules_the_core_does_not_load_the_sdk_when_run`, `test_the_mcp_part_does_not_load_the_interface_when_run`, `test_the_core_does_not_import_the_interface_when_read` |
| RF-3 | `test_automation_stable.py` (los cinco) |
| RF-4 | `test_automation_messages.py::test_the_automation_has_no_english_template_in_its_code` |
| RF-5, RF-6 | `test_automation_messages.py::test_a_message_is_written_in_english_…`, `…with_a_translator_…` |
| RF-7 | `test_automation_messages.py::test_the_form_of_the_api_carries_…`, `…comes_back_from_the_form_of_the_api_…` |
| RF-8 | `test_automation_messages.py::test_a_code_outside_the_catalogue_is_refused_by_its_name` |
| RF-9 | `test_automation_messages.py::test_an_error_of_the_project_carries_its_message_…`, `…two_catalogues_…` |
| RF-10 | `test_automation_messages.py::test_the_core_publishes_its_eight_codes_…`, `…with_the_eight_codes_…`, `…a_field_the_core_does_not_give_…` |
| RF-11, RF-12 | `test_automation_calls.py`: `…called_by_its_name_…`, `…unknown_operation_…`, `…wrong_argument_…`, `…open_ended_fields_…`, `…without_parameters_…` |
| RF-13 | `test_automation_calls.py`: `…go_up_as_they_are`, `…becomes_the_internal_error_…`, `…without_an_error_of_its_own_…` |
| RF-14 | `test_automation_calls.py`: `…gives_its_path_value_and_reason`, `…the_path_or_the_argument_…` |
| RF-15 | `test_automation_calls.py`: `…at_any_depth`, `…nested_messages_and_terms_…` |
| RF-16, RF-17 | `test_automation_jobs.py`: `…numbered_…`, `…fails_gives_its_error_…`, `…internal_error_with_its_operation` |
| RF-18, RF-20 | `test_automation_jobs.py`: `…cancelling_a_running_job_…`, `…ended_stays_as_it_ended…`, `…stopped_and_said_so_…`, `…without_the_cancellation_declared_…` |
| RF-19 | `test_automation_jobs.py::test_the_short_wait_moves_…` |
| RF-21 | `test_automation_jobs.py::test_an_unknown_job_is_said_with_its_id`, `test_automation_mcp.py::…job_get…` |
| RF-22 | `test_automation_bridge.py::test_the_channel_is_a_pipe_or_a_unix_socket_named_after_the_program` |
| RF-23 | `test_automation_bridge.py::test_who_does_not_know_the_key_is_refused_and_the_channel_goes_on`, `…its_seven_fields_…` (clave nueva) |
| RF-24 | `test_automation_bridge.py`: `…its_seven_fields_and_is_the_users_alone`, `…settings_folder_without_the_variable_…` |
| RF-25 | `test_automation_bridge.py::test_closing_removes_the_discovery_file_only_when_it_is_its_own` |
| RF-26 | `test_automation_bridge.py::test_a_file_that_is_unreadable_of_another_protocol_of_a_network_family_or_mute_…` |
| RF-27 | `test_automation_bridge.py::test_the_three_requests_hello_an_operation_and_cancel` |
| RF-28 | `test_automation_bridge.py`: `…bytes_paths_and_non_finite_numbers`, `…field_comes_back_…`, `…terms_and_nested_…`, `…internal_error_of_the_bridge`, `…code_this_side_does_not_know_…`, `…of_today_of_the_two_programs_…`, `…error_of_the_window_comes_back_…` |
| RF-29 | `test_automation_bridge.py::test_the_largest_message_is_a_parameter_that_refuses_a_larger_one` |
| RF-30 | `test_automation_bridge.py`: `…goes_to_the_window_when_it_answers_…`, `…one_at_a_time` |
| RF-31 | `test_automation_bridge.py::test_a_handler_that_raises_anything_…` |
| RF-32 | `test_automation_mcp.py`: `…parameters_of_a_tool_…`, `…tuple_by_default_…`, `…a_tool_per_operation_…` |
| RF-33 | `test_automation_mcp.py::test_the_description_is_the_text_the_units_and_the_first_example` |
| RF-34 | `test_automation_mcp.py::test_the_annotations_follow_the_kind_and_every_tool_is_of_a_closed_world`, `…own_fields_and_tools` |
| RF-35 | `test_automation_mcp.py::test_an_open_ended_operation_has_one_parameter_named_by_the_program` |
| RF-36 | `test_automation_mcp.py::test_the_project_is_the_only_open_one_when_it_is_needed_and_not_given` |
| RF-37 | `test_automation_mcp.py`: `…resolved_working_folder`, `…current_one_when_not_given` |
| RF-38, RF-39 | `test_automation_mcp.py`: `…written_outside_…_one_read_is_not`, `…symbolic_link_…`, `…saving_without_a_path_…` |
| RF-40 | `test_automation_mcp.py`: `…long_operation_answers_…`, `…that_fails_is_a_failed_job…`, `…goes_to_the_window_and_cancelling_…`, `…cancel_of_the_window_leaves_the_job_cancelled` |
| RF-41, RF-42 | `test_automation_mcp.py`: `…server_info_says_…`, `…guide_is_a_resource_…`, `…long_operation_answers_…` (`job_*`) |
| RF-43 | `test_automation_mcp.py::test_the_results_are_valid_json` |
| RF-44 | `test_automation_mcp.py`: `…error_of_the_project_is_said_…`, `…another_exception_…_stays_in_the_log` |
| RF-45 | `test_automation_mcp.py::test_with_a_translator_…_and_it_can_change` |
| RF-46 | `test_automation_mcp.py`: `…contract_is_json_…`, `…two_tools_of_the_contract_…`, `…changing_the_text_…` |
| RF-47 | `test_automation_mcp_cli.py` (los cinco) |
| RF-48 | `test_ui_agent_bridge.py`: `…windows_thread_in_their_order…`, `…undoing_it_is_another_step`, `…error_of_an_operation_goes_back…`, `…through_the_channel_itself`, `…waits_while_the_user_computes…` |
| RF-49 | `test_ui_agent_bridge.py`: `…leaves_the_users_calculation_…`, `…without_a_project_drops_…`, `…stops_the_calculation_the_channel_started` |
| RF-50 | `test_ui_agent_bridge.py`: `…titled_computing_and_the_translator_…`, `…users_cancel_of_the_dialog_…`, `…by_default_…_ogr_gui` |
| RF-51 | `test_ui_agent_bridge.py::test_what_the_window_shows_after_each_kind_of_operation`, `…another_step` |
| RF-52 | `test_ui_agent_bridge.py::test_an_operation_the_program_attends_itself_and_a_long_one_it_computes_its_way` |
| RF-53 | `test_ui_agent_bridge.py::…titled_computing…` («Calculando»), `test_ui_texts.py` (censo y español) |
| RF-54 | `test_automation_program.py::…without_project_list…`, `…without_a_kind…`, `test_automation_mcp.py::…without_project_list…`, `test_ui_agent_bridge.py::…without_a_kind…` |
| RF-55 | `test_automation_bridge.py::test_the_translator_goes_to_the_own_calls_and_never_to_the_window`, `test_automation_mcp.py::…translator…` |
| RF-56 | `test_automation_jobs.py`: `…fifty_finished_jobs_…`, `…count_kept_is_a_parameter_…` |
| RF-57 | `test_automation_program.py`: `…file_operation_must_declare…`, `…declared_path_must_be_a_parameter…`, `…not_operations_are_problems`, `…does_not_name_keeps_its_fields_…` |
| RF-58 | `test_ui_agent_bridge.py::test_a_long_operation_of_a_project_without_a_window_is_computed_without_the_dialog_and_logged` |
| Tiempo | `test_automation_mcp_timing.py` (189 ms con 150 operaciones) |

**Lista UX de la spec:**

- [x] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar). Una operación larga del
  agente va con el diálogo de OGR-GUI y su Cancelar (RF-50), probado con el ejecutor sustituido. Lo que
  cambia se enseña en su ventana (RF-51).
- [x] Escape cierra solo el editor activo; todo se deshace. La pieza no abre editores; cada cambio del
  agente es un paso de la historia que se deshace (RF-48).
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro. El título sale en los dos
  idiomas (test) y el diálogo es el de OGR-GUI. La demostración manual (R14) la hizo la propietaria el
  2026-12-14 en OGR SupraBlock, con la ventana abierta, al adoptar la `v0.1.7` (su spec 019), y todo
  salió correcto:
  - el diálogo de progreso de un cálculo del agente, con su Cancelar;
  - durante un cálculo de la propietaria, la petición del agente espera;
  - el `job_cancel` del agente no para ese cálculo.
- [x] Ningún nombre del programa de referencia (`test_rule9.py`).

**Comprobación en seco de la adopción** (T27; resultado en la guía de adopción del `CHANGELOG.md`):

- **OGR SupraBlock** (`e96fc6b`): de 85 herramientas, las 81 de operaciones son iguales en nombre,
  esquema, descripción y anotaciones; solo cambia el texto de las cuatro del servidor.
- **OGR InfraBlock** (`3583e74`): de 106 herramientas, todos los esquemas son iguales; las anotaciones
  solo añaden `openWorldHint` falso (R3); solo cambia el texto de las cuatro del servidor.
  `language_set` y `view_image` son suyas: las registra con `state.own`.

**Desviaciones del plan, por lo que salió al implementar:**

- `Program.error` y `Jobs(error=…)`: el error del programa (su `ApiError`). El plan lo decía de `call`
  y no lo puso en la firma.
- `program_problems` (la lista) junto a `check_program` (que lanza). Una operación con `**campos` que
  el catálogo no nombra ya no es un fallo: la comprobación en seco encontró `report_generate` de OGR
  InfraBlock, que toma así lo de la ventana. Su herramienta no da diccionario, como hoy.
- `ServerDescription` vive en `automation/mcp/description.py`, sin el SDK, porque la orden de línea la
  recibe antes de saber si el SDK está.
- `Router.call_local`: un trabajo propio ya eligió su destino. Si se abre una ventana a mitad, no se
  mandan por el canal su avance y su cancelación, que son funciones.
- `call(program, workspace, name, /, **arguments)`: los tres primeros, solo por posición, para que una
  operación pueda tomar un argumento `name`. Hoy ningún programa lo tiene.
- **El canal tiene una dirección nueva cada vez que se abre** (antes, una por proceso), y cerrarlo ya no
  puede bloquearse. Una corrida de la suite se colgó al cerrar un canal: el cliente que despierta al
  `accept` llegó a una instancia de la tubería que nadie atendía. Con canales seguidos en un mismo
  proceso compartían dirección. Con la dirección única y el despertar en otro hilo, 500 cierres seguidos
  no tardan más de 1 s ninguno, y 25 vueltas de `test_automation_bridge.py` no se cuelgan. En OGR
  SupraBlock, 100 cierres con dirección única no se colgaron: no hay evidencia de que les pase a los
  programas (una ventana abre su canal una vez).

**Veredicto: incompleta.** Falta:

1. Publicar la etiqueta `v0.1.7`: commit, PR y etiqueta, con el OK de la propietaria, y antes la
   suite de los dos programas contra ella.
2. Repetir la serie de tiempos con la máquina libre.
3. La demostración manual del diálogo, que espera a la primera adopción (R14) y no bloquea el cierre.

Hechos 1 y 2, la carpeta pasa a `spec/completed/` y el roadmap la marca «Hecho».

Actualización del 2026-12-14: **1 hecho**. Están en `main` el PR #43 (la spec) y el PR de la publicación, y la
etiqueta `v0.1.7` está puesta. Las suites de los dos programas contra el núcleo están en el `CHANGELOG.md`,
sección `v0.1.7`. Falta el 2.

Actualización del 2026-12-14, más tarde: **2 hecho**. Suite entera sobre `main` (`1b7524a`, la `v0.1.7`)
con la máquina libre (procesador al 7 %): `Passed: 1202  Failed: 0  Skipped: 0`, con los 33 de tiempos
al final y solos, todos en verde (también `test_rule9.py`, el de todo el repositorio en menos de 3 s).
Queda solo el 3, que no bloquea el cierre.

**Veredicto final: completa** (2026-12-14). La propietaria la cerró: la carpeta pasa a `spec/completed/`
y el roadmap la marca «Hecho». La demostración manual del diálogo (R14) queda para la primera adopción.

Actualización del 2026-12-14: **3 hecho**. La propietaria hizo la demostración en OGR SupraBlock al adoptar la
`v0.1.7` (su spec 019; su respuesta, en `../../Promps/2026_12_14_coreblock_avisa_infrablock_y_suprablock_v0.1.7_automatizacion.md`
desde la carpeta del repositorio). La lista UX está entera marcada.
