# Tareas 018 — Grupo de procesos de cálculo: el vigilante del programa

> Estado: hechas (2026-12-15). Aprobadas por la propietaria el 2026-12-14.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-14): C-001 está hecha y no ha cambiado desde la
reevaluación de hoy; spec y plan aprobados.

**Lo que vale para todas las tareas** (plan, «Decisiones», «Capas y archivos» y «Estrategia de tests»):

- Los tests se escriben antes que el código y se ven en rojo.
- El proceso de tests nunca abre un grupo: todo grupo lo abre `tests/_parent_program.py`, lanzado con
  `sys.executable`, con su salida estándar y de error a ficheros de la carpeta temporal del test, nunca a
  tuberías (R8). Ninguna espera es sin límite: 60 s para «listo», 5 s para el fin.
- Cada test que lanza el programa aparte guarda la identidad de los procesos del grupo antes de matar al
  padre y, en un `finally`, mata lo que quede vivo, cierra manejadores y borra la carpeta (regla 5, R7).
- El docstring de cada test de terminación dice que no hay referencia numérica externa (R12).
- Ningún test de esta spec va en `TIMED` (plan).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** El vigilante y lo que se prueba sin grupo: `ogr_coreblock/processes.py` con
  `watch_parent()` (testigo `multiprocessing.parent_process()`, hilo *daemon*
  `ogr-coreblock-parent-watch`, `os._exit(0)`, una sola instalación con indicador y cerrojo; docstring con
  el porqué, R9, E2 y el riesgo del GIL); `tests/test_processes.py` con RF-9 y la tabla `STABLE`; el test
  de capa de `tests/test_layers.py`. Al empezar, la fila 018 del roadmap pasa a «En curso». — RF-1, RF-9,
  RF-11
  - Hecho cuando: están en verde:
    - `watch_parent()` en el proceso de tests vuelve `None`, no lanza y no cambia la lista de hilos, también
      llamado dos veces (RF-9);
    - `STABLE` (`ogr_coreblock.processes: watch_parent` sin parámetros) pasa `stable_problems`, y un
      nombre falso falla;
    - `test_layers.py`: `processes.py` importa solo nombres de `sys.stdlib_module_names`, y un módulo falso
      que importa `numpy` sale como problema con su línea (RF-11).

- [x] **T2** El programa aparte y la identidad de los procesos: `tests/_parent_program.py` con el arranque
  común (grupo «spawn» de dos procesos, tareas cortas hasta que los dos han contestado con su fichero de
  identidad, tareas «ocupadas» de 120 s en bucle de Python con NumPy pequeño, fichero «listo») y el
  escenario `control`; las funciones de identidad (Windows: `OpenProcess`, `WaitForSingleObject`,
  `TerminateProcess` por `ctypes`; Linux y macOS: `fcntl.flock` y `SIGKILL` solo con el bloqueo tomado),
  importables por los tests; `tests/test_processes_end.py` con el test de control. — regla 7, R1, R2, R7,
  R8
  - Hecho cuando: en verde el test de control: tras `kill()` y `wait()` del programa aparte, a los 5 s
    los dos procesos siguen vivos según su identidad; el `finally` los mata y, después, la identidad dice
    que han terminado. Y un caso de la propia identidad: el programa aparte, sin grupo (escenario `hold`),
    sale de vivo a terminado cuando se le mata por su identidad (no un proceso «spawn» del test, que
    abriría procesos desde el proceso de tests, contra el plan).

- [x] **T3** El padre muere a la fuerza con los procesos esperando: escenario `idle`
  (`initializer=watch_parent`). — RF-1, RF-2
  - Hecho cuando: en verde en `test_processes_end.py`: tras `kill()` y `wait()`, los dos procesos han
    terminado en menos de 5 s, contados desde que `wait()` vuelve. Visto en rojo antes con
    `watch_parent` vacío.

- [x] **T4** El padre sale de golpe con los procesos calculando: escenario `busy-exit`, con el
  inicializador de test (primero `watch_parent()`, luego `sys.stderr` y el descriptor 2 a un fichero
  propio, luego un `atexit` que escribe «limpieza»). — RF-3, RF-4, RF-5, RF-8
  - Hecho cuando: en verde en `test_processes_end.py`: el programa aparte sale con `os._exit` tras
    «listo»; con los dos procesos en su tarea «ocupada», han terminado en menos de 5 s; sus ficheros de
    error están vacíos y no existe ningún «limpieza».

- [x] **T5** El vigilante instalado tarde y dos veces: escenario `late` (sin inicializador; una tarea
  llama dos veces a `watch_parent()` y da cuántos hilos `ogr-coreblock-parent-watch` tiene su proceso).
  — RF-12, RF-10, RF-4
  - Hecho cuando: en verde en `test_processes_end.py`: cada proceso cuenta un solo hilo vigilante; tras
    `kill()` y `wait()`, con los procesos ocupados, han terminado en menos de 5 s.

- [x] **T6** Mientras el padre vive, nada cambia: escenario `orderly`. `mechanics.block_equilibrium` con
  400 bloques del ejemplo de `public.py` y semilla fija, en 8 tareas, en un grupo con vigilante y en otro
  sin él; cada grupo se cierra con `shutdown(wait=True)`, con `warnings` en modo error, y el programa sale
  normalmente. — RF-6, RF-7
  - Hecho cuando: en verde en `tests/test_processes.py`: los bytes de cada array del resultado coinciden
    tarea a tarea y en orden; los números de proceso del grupo con vigilante son como mucho los dos del
    principio y el grupo no se rompe; el programa aparte sale con 0, sus ficheros de error (los suyos y los
    de cada proceso) están vacíos con y sin vigilante, y los procesos de los dos grupos han terminado
    según su identidad.

- [x] **T7** Documentación: `AGENTS.md` (fila de `ogr_coreblock/processes.py` en «Estructura», tercera
  excepción de la regla 3, solo biblioteca estándar en el párrafo de capas); `CHANGELOG.md` («Sin
  publicar»: la spec 018 y su nombre estable, la misma lista que `STABLE`); el tiempo de la suite medido
  en serie y en paralelo, y en `AGENTS.md` si cambia la cifra. — RF-1, RF-11
  - Hecho cuando: el `CHANGELOG.md` nombra `ogr_coreblock.processes.watch_parent()`, `AGENTS.md` dice
    dónde vive y su excepción, y la suite entera pasa en serie y en paralelo, con sus tiempos dichos.

- [x] **T8** Validación final — RF-1 a RF-12
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test → resultado), la integración continua
    pasa en Windows y Linux con Python 3.11 a 3.13 y en macOS con 3.12, y la suite entera pasa. La spec no
    toca la interfaz: no hay lista UX que marcar.

## Cobertura

| RF | Tarea |
|---|---|
| RF-1 | T1, T3, T7 |
| RF-2 | T3 |
| RF-3 | T4 |
| RF-4 | T4, T5 |
| RF-5 | T4 |
| RF-6 | T6 |
| RF-7 | T6 |
| RF-8 | T4 |
| RF-9 | T1 |
| RF-10 | T5 |
| RF-11 | T1, T7 |
| RF-12 | T5 |

Todos los RF de la spec están en alguna tarea. El test de control de T2 no cubre un RF: demuestra que los
tests de terminación detectan el fallo (regla 7).

## Validación (2026-12-14, `/sdd-validate`)

Dependencia dura: C-001 hecha. Suite entera en el PC de desarrollo (Windows, Python 3.12, `[gui,mcp]`):
**Passed: 1215, Failed: 0, Skipped: 0**, en paralelo (13 procesos, 1 min 07 s) y en serie (2 min 08 s).
Tras la suite no queda ningún proceso de los tests de esta spec.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_processes::test_the_stable_name_of_the_processes_is_there`; `test_processes_end::test_killed_with_its_processes_waiting_the_pool_ends_within_five_seconds` | verde |
| RF-2 | `test_processes_end::test_killed_with_its_processes_waiting_the_pool_ends_within_five_seconds` | verde (rojo con el vigilante vacío) |
| RF-3 | `test_processes_end::test_ended_at_once_with_its_processes_busy_the_pool_ends_within_five_seconds_saying_nothing` | verde (rojo con el vigilante vacío) |
| RF-4 | el anterior y `test_processes_end::test_installed_late_and_twice_from_a_task_one_watch_ends_the_busy_pool_within_five_seconds` | verde |
| RF-5 | `test_processes_end::test_ended_at_once_…_saying_nothing` | verde (rojo con un vigilante que escribe) |
| RF-6 | `test_processes::test_while_the_program_lives_the_watch_changes_neither_the_results_nor_the_closing` | verde (rojo con un vigilante que termina enseguida) |
| RF-7 | el anterior | verde |
| RF-8 | `test_processes_end::test_ended_at_once_…_saying_nothing` (inicializador del programa) | verde |
| RF-9 | `test_processes::test_in_a_process_that_no_pool_made_the_watch_does_nothing` | verde |
| RF-10 | `test_processes_end::test_installed_late_and_twice_…` | verde (rojo sin el indicador de una instalación) |
| RF-11 | `test_layers::test_the_watch_imports_only_the_standard_library` y `test_layers::test_reading_finds_an_import_outside_the_standard_library` | verde |
| RF-12 | `test_processes_end::test_installed_late_and_twice_…` | verde |
| regla 7 | `test_processes_end::test_without_the_watch_the_processes_outlive_their_parent` | verde |

Sin lista UX: la spec no toca la interfaz.

**Integración continua** (PR #53, 2026-12-14): en verde en Windows y Linux con Python 3.11, 3.12 y 3.13,
en macOS con 3.12 y en el trabajo del núcleo sin extras. La primera ejecución falló en Linux y macOS en
una sola comprobación del test de RF-5, que miraba de más: la salida de error del propio programa
aparte, donde el *resource tracker* de la biblioteca estándar (no un proceso del grupo) avisa de los
semáforos de un grupo cuyo programa terminó con `os._exit`, con vigilante o sin él. Lo de los procesos
del grupo estaba vacío. Se quitó esa comprobación (`d34f6a0`) y todo pasó; el camino de Linux y macOS
(`flock`, `SIGKILL`) quedó probado.

**Publicada** en la `v0.1.9` (2026-12-15), con el aviso a los dos programas en la carpeta de prompts de
Block. Veredicto: **completa**.
