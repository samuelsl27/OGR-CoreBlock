# Tareas 001 — Esqueleto del paquete, runner de tests y reglas del repositorio

> Estado: **aprobadas (2026-12-06)** por la propietaria. Las marcas **(S-n)**
> remiten a los supuestos aceptados del plan.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca
`[x]` al terminarla con la suite en verde. Una tarea cada vez. Los tests van
en la misma tarea que el código que prueban, y primero. Toda la suite con
`.venv\Scripts\python tests\_runner.py`.

## Entorno

- [x] **T1** Crear `.venv` con Python 3.12 e instalar en editable con
  `.[gui]` (**pedir permiso antes**: instala NumPy, SciPy, PySide6, VTK,
  pyvista, pyvistaqt, matplotlib y `ogr-gui` v0.2.0). Comprobar la licencia de
  lo que entra. — RF-1, RF-3
  - Hecho cuando: `.venv\Scripts\python -c "import ogr_coreblock, numpy, scipy, ogr_ui, pyvistaqt"` termina sin error y la lista de paquetes instalados no trae nada con licencia incompatible con AGPL.

## Runner

- [x] **T2** Runner en serie mínimo: `tests/_runner.py` (entrada) y
  `tests/_suite.py` (descubrir `test_*.py` y sus funciones `test_*`, correr,
  `ok` / `FAIL` / `SKIP` con `unittest.SkipTest`, archivo que no carga como un
  fallo `<load>`, total `Passed/Failed/Skipped`, detalle de fallos, duración,
  código 0/1, carpeta sin tests = fallo). Primero `tests/test_runner.py` con
  carpetas falsas en un temporal. — RF-8, RF-13
  - Hecho cuando: `test_runner.py` en verde (pasa, falla, omite, no carga, vacía), y una corrida a mano con un test falso que falla sale con código 1 y su traza.
- [x] **T3** Modo paralelo: trabajador por archivo con «empieza / resultado /
  terminado», informe archivo a archivo con el mismo formato, `--serial`,
  `--parallel` y `-j N` (y `-j 0` como error). — RF-9, RF-10, RF-13
  - Hecho cuando: en `test_runner.py`, la misma carpeta falsa da el mismo total y el mismo código en serie y en paralelo, y `-j 0` sale con error de uso.
- [x] **T4** Número de procesos: mitad de lógicos × parte libre medida
  (Windows `GetSystemTimes`, Linux `/proc/stat`, macOS sin medida y dicho),
  entre 1 y el número de archivos; la línea del modo dice cuántos y por qué. — RF-9, RF-10
  - Hecho cuando: los seis casos del plan («Validación numérica») en verde y la línea del modo de una corrida real lleva el número y el motivo.
- [x] **T5** Proceso que muere: antes de «terminado», fallo con archivo,
  último test empezado y salida de error; después, aviso **(S-7)**. — RF-14, RF-27
  - Hecho cuando: en `test_runner.py`, un archivo falso que llama a `os._exit` a mitad sale como fallo nombrando su último test, y uno que lo hace al final sale como aviso sin cambiar el código de salida.
- [x] **T6** Registro de la serie verde en la carpeta de git y regla de los 100
  commits: serie sin registro, con ≥ 100 commits o con registro no antecesor;
  sin git, paralelo con aviso; `--parallel` avisa si tocaba serie; una serie
  con fallos no escribe registro. — RF-11, RF-12, RF-10
  - Hecho cuando: en un repositorio git temporal local, los casos 99 → paralelo, 100 → serie, no antecesor → serie, sin git → paralelo con aviso, y serie con fallo → sin registro, en verde.
- [x] **T7** Tests de interfaz sin bloquear: `QT_QPA_PLATFORM=offscreen` y
  `OGR_SETTINGS_DIR` temporal en cada proceso, limpieza de ventanas Qt y de
  pyvista tras cada test, guarda contra diálogos modales. Primer test de
  interfaz `tests/test_ui_package.py` (una ventana de `ogr_ui` offscreen). — RF-15, RF-17
  - Hecho cuando: en `test_runner.py`, una ventana abierta por un test no existe en el siguiente, un `exec` modal falla diciendo qué diálogo era en vez de colgar, las preferencias de `ogr_ui` caen en la carpeta temporal y un archivo sin Qt no carga Qt; `test_ui_package.py` en verde.
- [x] **T8** Omisión sin el extra: el runner detecta si están `PySide6`,
  `ogr_ui`, `pyvista` y `pyvistaqt`; si no, cada `test_*` de los
  `test_ui_*.py` (leído del AST, sin cargarlos) sale omitido con el motivo. — RF-16
  - Hecho cuando: el runner lanzado con un `PYTHONPATH` que tapa `PySide6` sobre una carpeta con un `test_ui_x.py` de dos tests da `Skipped: 2` con el motivo «extra [gui] no instalado», y sin taparlo da `Passed: 2`.

- [x] **T21** (cambio del 2026-12-07) Tests de tiempos al final y solos: `TIMED` leído del AST, fase normal sin ellos y fase final en un proceso (paralelo y serie), línea del modo, fallos por nombres que no existen; `TIMED` en los 7 archivos con tests de rendimiento; `AGENTS.md` y `tests/README.md`. — RF-29, RF-30, RF-31
  - Hecho cuando están en verde en `tests/test_runner.py`: con una suite falsa, los tests de `TIMED` salen después de todos los demás en serie y en paralelo, con el mismo informe; un test de tiempos no coincide con ningún otro en marcha (lo comprueba un archivo falso que apunta en un fichero cuándo empieza y acaba cada test); la línea del modo dice cuántos; un nombre de `TIMED` que no existe y un `TIMED` mal formado son fallos; un archivo que no carga falla una sola vez; y la suite entera en los dos modos.

## Paquete y capas

- [x] **T9** Versión única y subpaquete de interfaz: `pyproject.toml` con
  versión dinámica desde `ogr_coreblock.__version__`; `ogr_coreblock/ui/__init__.py`
  con el `ImportError` que dice cómo instalar el extra **(S-4)**;
  `tests/test_package.py`. — RF-1, RF-3, RF-6
  - Hecho cuando: `test_package.py` comprueba `__version__` igual a `importlib.metadata.version("ogr-coreblock")`, que `ogr_coreblock.ui` se importa con el extra, y que el mensaje sin él nombra `ogr-coreblock[gui]`; reinstalado en editable, en verde.
- [x] **T10** Test de capas: AST de todo módulo fuera de `ui` (también
  importaciones dentro de funciones, `importlib.import_module` y `__import__`
  con literal) contra las raíces prohibidas **(S-5)** y contra
  `ogr_coreblock.ui`; y un proceso limpio que importa el núcleo y mira
  `sys.modules`. `tests/test_layers.py`. — RF-2, RF-4
  - Hecho cuando: un módulo sintético en un temporal con `import PySide6` dentro de una función hace fallar el análisis nombrando módulo, línea e importación; el paquete real pasa las dos mitades.
- [x] **T11** Independencia de `ogr-core`: busca `ogr-core` / `ogr_core` como
  palabra en `ogr_coreblock/` y en todas las dependencias de `pyproject.toml`. — RF-5
  - Hecho cuando: en `test_package.py`, el texto sintético `ogr_core.units` falla, `ogr_coreblock` no, y el repositorio real pasa.
- [x] **T12** Interfaz pública: `ogr_coreblock/public.py` con la tabla vacía
  y el test por lotes (N = 1 y N = 5, lote igual a casos sueltos), demostrado
  con una tabla falsa **(S-6)**. — RF-7
  - Hecho cuando: en `test_package.py`, con la tabla falsa una función por lotes pasa, una escalar falla y un nombre que no existe falla diciendo cuál; con la tabla real (vacía) pasa.

## Reglas del repositorio

- [x] **T13** Regla 9, texto y rutas: lista de archivos (`git ls-files`; sin
  git, el árbol sin `.git`, `.venv` ni cachés, y lo dice), nombres armados de
  fragmentos en tres familias, sin distinguir mayúsculas, con separadores,
  UTF-8 y cp1252, `archivo:línea: nombre`. `tests/test_rule9.py`.
  La lista (S-1) se enseña a la propietaria en la conversación. — RF-20, RF-21
  - Hecho cuando: con archivos sintéticos en un temporal, cada familia se detecta en el contenido y en la ruta (con mayúsculas, guion y espacio), «dip», «slide» y «sliding» sueltas no, `test_rule9.py` no contiene ningún nombre entero, y el repositorio real pasa.
- [x] **T14** Regla 9, binarios: nombre y ruta siempre; metadatos de PNG
  (`tEXt`, `zTXt`, `iTXt`), JPEG (comentario y APP1) y PDF (`Info` y XMP,
  también en flujos Flate), sin dependencias nuevas; otra compresión, aviso
  **(S-9)**. — RF-22, RF-28
  - Hecho cuando: un PNG, un JPEG y un PDF sintéticos con el nombre en sus metadatos fallan nombrando archivo y campo, y los mismos sin él pasan.
- [x] **T15** Licencia: SPDX + copyright en las dos primeras líneas de todo
  `.py` versionado y de los YAML de `.github/` **(S-3)**; `pyproject.toml` y
  `LICENSE` coherentes; añadir la línea de copyright a lo existente y
  corregir la regla 4 de `AGENTS.md`. `tests/test_license.py`. — RF-23
  - Hecho cuando: un `.py` sintético sin cabecera falla nombrándolo y el repositorio real pasa.
- [x] **T16** Versiones y publicación: `CHANGELOG.md` (sección «Sin
  publicar» y formato `## vX.Y.Z — fecha — compatible|incompatible`) y
  `docs/publicar.md` con la lista de publicación, incluido el paso de las
  suites de los programas. `tests/test_release.py`. — RF-24, RF-26
  - Hecho cuando: `test_release.py` exige la sección de `__version__` (salvo `0.0.0`) y la marca de compatibilidad de cada sección, y que la lista nombre las suites de los programas; un `CHANGELOG` sintético sin marca falla.
- [x] **T17** `docs/consumidores.md` con la columna «Desde» y las secciones de
  cómo pedir un cambio y cómo subir la versión fijada. — RF-25
  - Hecho cuando: en `test_release.py`, la cabecera `Programa | Repositorio | Fija | Desde | Suite` y las dos secciones se comprueban y pasan.

## Integración continua

- [x] **T18** `.github/workflows/tests.yml`: trabajo «suite» (Ubuntu y Windows
  × 3.11–3.13, macOS 15 con 3.12, `.[gui]`, librerías de Qt en Linux,
  offscreen) y trabajo «núcleo» (Ubuntu 3.11, `pip install .` sin extras ni
  editable); disparo en `main`, PR y etiquetas `v*` con la comprobación de
  etiqueta = `v` + `__version__` **(S-8)**. `tests/test_ci.py`. — RF-18, RF-19, RF-24
  - Hecho cuando: `test_ci.py` (lectura como texto) comprueba la matriz, los dos trabajos y los disparadores, y está en verde; la CI en verde en la PR queda para cuando la propietaria pida el push.

## Cierre

- [x] **T19** `AGENTS.md` («Comandos») y `tests/README.md`: los dos modos, las
  opciones, la regla de los 100 commits, los `test_ui_*` y la omisión sin el
  extra; medir la suite en serie y en paralelo en el PC y apuntar los tiempos. — RNF tiempo
  - Hecho cuando: los dos tiempos están en `AGENTS.md` y el paralelo es menor de 5 minutos.
- [x] **T20** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, la lista UX de la spec está marcada, la suite entera pasa en serie y en paralelo, y el informe de `/sdd-validate` está hecho. La instalación por etiqueta desde git y la CI en verde se comprueban cuando la propietaria pida el push (la etiqueta `v0.1.0` no es de esta spec).

## Cobertura

| RF | Tareas |
|---|---|
| RF-1 | T1, T9 (la instalación por etiqueta, en la validación) |
| RF-2 | T10, T18 (trabajo «núcleo») |
| RF-3 | T1, T9 |
| RF-4 | T10 |
| RF-5 | T11 |
| RF-6 | T9 |
| RF-7 | T12 |
| RF-8 | T2 |
| RF-9 | T3, T4 |
| RF-10 | T3, T4, T6 |
| RF-11, RF-12 | T6 |
| RF-13 | T2, T3 |
| RF-14, RF-27 | T5 |
| RF-15 | T7 |
| RF-16 | T8 |
| RF-17 | T7 |
| RF-18, RF-19 | T18 |
| RF-20, RF-21 | T13 |
| RF-22, RF-28 | T14 |
| RF-23 | T15 |
| RF-24 | T16, T18 |
| RF-25 | T17 |
| RF-26 | T16 (solo como paso de la lista: no hay todavía programa que fije el núcleo) |

Todos los RF tienen tarea.

## Validación (2026-12-06)

Suite entera: `Passed: 61  Failed: 0  Skipped: 0`, en serie (24–27 s) y en
paralelo (23–31 s). En un entorno limpio con Python 3.13, `pip install .` sin
extras ni editable: `Passed: 54  Failed: 0  Skipped: 7`, los siete omitidos con
el motivo «the [gui] extra is not installed».

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | `test_package::test_the_distribution_and_the_import_names`; instalación limpia sin extras, a mano | verde; **por etiqueta, pendiente** (no hay etiqueta) |
| RF-2 | `test_layers::test_the_core_does_not_load_the_interface_when_run`; entorno limpio sin extras | verde |
| RF-3 | `test_package::test_the_interface_subpackage_imports_with_the_extra`, `…says_how_to_install_it` | verde |
| RF-4 | `test_layers::test_reading_finds_a_forbidden_import…`, `…when_read` | verde |
| RF-5 | `test_package::test_a_mention_of_ogr_core…`, `…do_not_name_ogr_core` | verde |
| RF-6 | `test_package::test_the_version_is_written_once_and_matches_the_metadata` | verde |
| RF-7 | `test_package::test_the_batch_check…`, `test_the_public_interface_is_declared…` | verde (tabla vacía) |
| RF-8 | `test_runner::test_serial_run_reports…`, `…only_test_files…`, `…does_not_load…`, `…empty_folder…` | verde |
| RF-9 | `test_runner::test_worker_count…`, `…mode_line…`, `…free_share…`, `…real_parallel_run…` | verde |
| RF-10 | `test_runner::test_jobs_must_be_at_least_one`, `…cannot_be_combined`, `…asked_jobs…`, `…parallel_asked_says…` | verde |
| RF-11 | `test_runner::test_a_green_serial_run_is_recorded…`, `…with_failures_is_not_recorded` | verde |
| RF-12 | `test_runner::test_a_green_serial_run_is_recorded…` (99/100), `…out_of_the_history…`, `…without_git…` | verde |
| RF-13 | `test_runner::test_serial_run_reports…`, `…same_report_as_serial`, `…one_block`, `…exits_with_zero` | verde |
| RF-14 | `test_runner::test_a_process_that_dies_halfway…` | verde |
| RF-15 | `test_runner::test_windows_left_open_are_destroyed…` | verde |
| RF-16 | `test_runner::test_interface_tests_are_skipped_without_the_extra`, `…run_with_the_extra` | verde |
| RF-17 | `test_runner::test_a_modal_dialog_fails…`, `…settings_go_to_a_temporary_folder…`, `…without_qt…`; `test_ui_package` | verde |
| RF-18 | `test_ci::test_the_suite_job…`, `…runs_on_push…` | verde; CI en verde (PR #1) |
| RF-19 | `test_ci::test_the_core_job…`; simulado en local | verde; CI en verde (PR #1) |
| RF-20 | `test_rule9::test_each_family…`, `…ordinary_words…`, `…cp1252…`, `…listing…`, `…no_versioned_file…` | verde |
| RF-21 | `test_rule9::test_this_file_does_not_carry_any_name_whole` | verde |
| RF-22 | `test_rule9::test_names_in_image_and_pdf_metadata…` | verde |
| RF-23 | `test_license::*` | verde |
| RF-24 | `test_release::test_the_changelog…`; `test_ci::test_a_version_tag_must_match…` | verde |
| RF-25 | `test_release::test_the_table_of_consumers` | verde |
| RF-26 | `test_release::test_the_release_checklist…` | verde (sin programas que lo fijen todavía) |
| RF-27 | `test_runner::test_a_process_that_exits_badly…` | verde |
| RF-28 | `test_rule9::test_clean_binaries_pass_and_an_unreadable_pdf…` | verde |

Cerrada el 2026-12-06 por decisión de la propietaria, con lo de abajo; lo que
queda se comprueba con la primera etiqueta:

- [x] La integración continua en verde en GitHub (RF-18, RF-19): PR #1, las 8
      combinaciones en verde el 2026-12-06 (61 pasados en cada «suite»; en
      «núcleo», 54 pasados y 7 omitidos por falta del extra).
- [ ] `pip install` por etiqueta, sin extras y con `[gui]`: con la primera
      etiqueta (`v0.1.0`, que no es de esta spec).

## Cambio del 2026-12-07 (T21)

- RF-29: `test_runner::test_the_timing_tests_run_at_the_end_with_nothing_else_running` (`TIMED` como
  tupla y como lista). RF-30: el mismo test, en serie y en paralelo (al final, sin solaparse con
  ningún otro, el mismo informe, la línea del modo), y
  `test_runner::test_a_suite_without_timing_tests_says_nothing_about_them`. RF-31:
  `test_runner::test_a_timing_test_that_does_not_exist_or_a_bad_declaration_is_a_failure` (también el
  archivo que no carga, un solo fallo). Todo en verde; suite entera 489 pasados en serie y en paralelo.
- `TIMED` declarado en los 10 tests de rendimiento de 7 archivos.
- Medido al cerrar: el test de la 005 tarda un 20 % más en el proceso común (0,15–0,17 s) que en uno
  nuevo (0,13–0,14 s), y con el PC ocupado por otros programas falló una vez de cinco corridas
  (0,217 s). La propietaria decide dejarlo así (2026-12-07): el PC de desarrollo prueba varios
  programas a la vez y es normal que tarde más.


---

## Cambio del 2026-12-07: `ogr_coreblock.testing` (RF-32 a RF-45)

> Estado: **aprobadas (2026-12-07)** por la propietaria. Spec y plan aprobados el mismo día (plan, sección «Cambio del
> 2026-12-07: `ogr_coreblock.testing`»).

Mismas reglas: en orden, cada tarea ≤ 30 min, tests primero, `[x]` con la suite en verde, una cada
vez. Dependencias: ninguna (comprobado otra vez el 2026-12-07).

### Reglas del repositorio, al paquete

- [x] **T22** `ogr_coreblock/testing/__init__.py` (sin importar nada) y `rule9.py`, con los fragmentos,
  `FORBIDDEN`, `versioned_files`, `violations` y `binary_metadata` y sus auxiliares, movidos de
  `tests/test_rule9.py`. El test se queda con sus casos y los importa del paquete; «ningún nombre
  entero» comprueba el módulo y el test; `tests/test_license.py` toma `versioned_files` del paquete. — RF-41, RF-42, RF-21
  - Hecho cuando: `test_rule9.py`, `test_license.py`, `test_layers.py` y `test_package.py` (RF-5) en verde; un test nuevo comprueba que `rule9.py` no contiene ningún nombre entero; y `_shared.rule9()` de OGR SupraBlock, con `PYTHONPATH` en este árbol, devuelve el módulo del paquete.
- [x] **T23** `ogr_coreblock/testing/header.py`: `SPDX`, `COPYRIGHT` y `header_problems(root, files)` con
  la regla de hoy; primero los tests de un `.py` en cp1252 (`not UTF-8`) y uno con marca de orden de
  bytes, que se nombran sin excepción. `tests/test_license.py` lo usa. — RF-43, RF-44
  - Hecho cuando: `test_license.py` en verde con los casos de hoy más los dos de RF-44.

### Runner, al paquete

- [x] **T24** Mover `tests/_suite.py` a `ogr_coreblock/testing/_suite.py` y las opciones y la entrada
  de `tests/_runner.py` a `ogr_coreblock/testing/runner.py` (`cli(tests_dir, argv)`); los hijos
  arrancan por `tests_dir/_runner.py`; `--tests` oculta. `tests/_runner.py` queda como envoltorio
  (raíz primero en `sys.path`, `cli`) y `tests/_suite.py` se borra. `tests/test_runner.py` toma las
  funciones internas del paquete. Los textos no nombran el paquete común de la suite. — RF-32, RF-34, RF-40, RF-5
  - Hecho cuando: los 32 tests de `test_runner.py` en verde sin cambiar lo que comprueban, y la suite entera da el mismo número de tests que antes de la tarea, en serie y en paralelo.
- [x] **T25** Sin Qt en `testing`: ventanas, diálogos y pyvista tomados de `sys.modules`; guarda de
  modales puesta por un buscador de `sys.meta_path` al cargar `PySide6.QtWidgets`, o al empezar si ya
  está cargado. Primero el test: un archivo falso que importa Qt dentro de su función y abre un
  modal. — RF-35, RF-15, RF-17
  - Hecho cuando: ese test sale como fallo que nombra el diálogo, en serie y en paralelo, en vez de colgar (omitido sin el extra); `test_layers.py` en verde sobre `ogr_coreblock/testing` sin excepción; los tests de ventanas y modales de hoy en verde.

### Configuración de cada repositorio

- [x] **T26** `main(tests_dir, …, **config)` y las claves `label`, `serial_every`, `run_folders` y
  `hooks` (`Hooks` con `before_run`, `before_file`, `after_run`); una clave desconocida es error de
  uso. Primero `tests/test_runner_config.py` con un repositorio git falso con su propio
  `tests/_runner.py`. — RF-33, RF-34, RF-39
  - Hecho cuando: en `test_runner_config.py`, `label` da el nombre del registro en la carpeta de git del clon falso; sin `label` no hay registro y lo dice; `serial_every=2` pide la serie tras 2 commits y no tras 1; una variable de `run_folders` llega a cada proceso con una carpeta vacía distinta que desaparece al terminar; los tres `hooks` dejan su marca en serie y en cada hijo en paralelo (`after_run` solo desde `cli`); y una clave desconocida sale con error de uso.
- [x] **T27** `own`, `shared` y `pinned`: líneas `tree:` y `shared:` sin importar los paquetes; negativa
  con código 2 sin correr ningún test; `pinned_from_pyproject`. Primero los casos. — RF-36, RF-37
  - Hecho cuando: en `test_runner_config.py`, las dos líneas salen con carpeta, commit y versión; un núcleo falso con otra versión, un paquete propio fuera de la raíz y un compartido sin fijar salen con código 2, ningún test corrido y el porqué; y `pinned_from_pyproject` acierta los casos del plan (etiqueta con y sin `v`, con extras, `==`, intervalo, ausente).
- [x] **T28** `--dev-core`: acepta el compartido con su versión, `DEV CORE` con las dos versiones antes
  de la primera línea de test y después de los totales, pasado a los hijos y a corridas lanzadas
  dentro por una variable de entorno; sin compartidos, dice que no hay nada que aceptar. — RF-38
  - Hecho cuando: en `test_runner_config.py`, con el núcleo falso a otra versión, `--dev-core` corre, la línea sale dos veces en serie y en paralelo, una corrida lanzada desde un test hereda la aceptación, y en este repositorio `--dev-core` corre diciendo que no hay nada que aceptar.

### Interfaz estable y documentos

- [x] **T29** RF-45 y RF-32 comprobados: un test que exige los nombres estables (`runner.cli`,
  `runner.main`, `runner.Hooks`, `runner.pinned_from_pyproject`, las claves, las tres funciones de
  `rule9` y `header_problems`) y otro que exige `ogr_coreblock.testing` en la distribución. Documentos:
  `AGENTS.md` (regla 3, «Estructura», «Comandos»), `tests/README.md`, `CHANGELOG.md` («Sin publicar»)
  y `docs/consumidores.md` (cómo monta un programa su `tests/_runner.py`, con un ejemplo). — RF-45, RF-32
  - Hecho cuando: los dos tests en verde y fallan si se quita un nombre (comprobado a mano una vez); `test_release.py` en verde con la entrada nueva del registro de cambios.
- [x] **T30** Respuesta en la sección «Respuesta de OGR-CoreBlock» de
  `../../Promps/2026_12_07_suprablock_pide_runner_y_regla9.md` y aviso
  `../../Promps/2026_12_07_coreblock_avisa_infrablock_testing.md`: versión que lo trae (`v0.1.0`),
  nombres finales, lo que cambia respecto a la petición (`cli` en vez de `main(argv)`, `--dev-core`
  en el runner común, `header`), envoltorio de ejemplo y que la `v0.1.0` espera a su suite. — (petición)
  - Hecho cuando: los dos archivos están escritos y nombran los mismos nombres que el test de T29.

### Cierre

- [x] **T31** Validación final — RF-32 a RF-45, y RF-16 y RF-21 con su texto nuevo.
  - Hecho cuando: cada RF tiene su test en verde; la suite entera pasa en serie y en paralelo; el informe de `/sdd-validate` está añadido abajo; y la suite de OGR SupraBlock con `--dev-core` contra este árbol pasa si su envoltorio ya llama a `cli` (si no, queda apuntado como pendiente de la `v0.1.0`, `docs/publicar.md`, paso 2).

### Cobertura del cambio

| RF | Tareas |
|---|---|
| RF-16 (texto nuevo) | T24 (sus tests de hoy siguen en verde) |
| RF-21 (texto nuevo) | T22 |
| RF-32 | T24, T29 |
| RF-33 | T26 |
| RF-34 | T24, T26 |
| RF-35 | T25 |
| RF-36 | T27 |
| RF-37 | T27 |
| RF-38 | T28 |
| RF-39 | T26 |
| RF-40 | T24 |
| RF-41 | T22 |
| RF-42 | T22 |
| RF-43 | T23 |
| RF-44 | T23 |
| RF-45 | T29 |

Todos los RF del cambio tienen tarea. Sin textos de interfaz (no hay tarea de español).

### Validación del cambio (2026-12-07, T31)

Suite entera en la rama `spec-001-testing`: **Passed: 900  Failed: 0  Skipped: 0**, en paralelo
(0 min 54 s, 13 procesos) y en serie (1 min 36 s). Antes del cambio eran 872 tests.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-16 (texto nuevo) | `test_runner::test_interface_tests_are_skipped_without_the_extra` | ok |
| RF-21 (texto nuevo) | `test_rule9::test_this_file_does_not_carry_any_name_whole`, `test_rule9::test_the_module_that_assembles_the_list_does_not_carry_any_name_whole` | ok |
| RF-32 | `test_package::test_testing_travels_in_the_distribution`; `test_runner_config` entero (otro repositorio usa `cli`); `test_runner_config::test_main_runs_a_suite_for_a_test_that_drives_one` | ok |
| RF-33 | `test_runner_config::test_the_label_names_the_record_in_the_git_folder_of_the_clone`, `…::test_serial_every_moves_when_the_serial_run_is_due`, `…::test_each_run_folder_is_new_for_each_process_and_removed_at_the_end`, `…::test_the_hooks_are_called_in_every_process_that_runs_tests`, `…::test_an_unknown_key_of_the_configuration_is_a_mistake_of_the_caller` | ok |
| RF-34 | `test_runner_config::test_the_hooks_are_called_in_every_process_that_runs_tests` (los hijos entran por el envoltorio del repositorio falso y reciben sus `hooks`), `…::test_each_run_folder_is_new_for_each_process_and_removed_at_the_end` | ok |
| RF-35 | `test_runner::test_a_modal_opened_by_a_test_that_imports_qt_itself_fails_too` (rojo antes: colgaba); `test_layers::test_the_core_does_not_import_the_interface_when_read` y `…_when_run` sobre `ogr_coreblock/testing` sin excepción; los tests de ventanas y modales de hoy | ok |
| RF-36 | `test_runner_config::test_the_run_names_its_tree_and_its_shared_core` | ok |
| RF-37 | `test_runner_config::test_a_shared_core_at_another_version_is_refused_before_any_test`, `…::test_a_shared_core_not_pinned_is_refused`, `…::test_an_own_package_outside_the_repository_is_refused`, `…::test_the_pin_is_read_from_a_tag_or_an_exact_version_only` | ok |
| RF-38 | `test_runner_config::test_dev_core_accepts_another_version_and_says_so_before_and_after_the_totals` (serie, paralelo y corrida lanzada dentro), `…::test_dev_core_without_a_shared_core_has_nothing_to_accept` | ok |
| RF-39 | `test_runner_config::test_the_label_names_the_record_in_the_git_folder_of_the_clone`, `…::test_without_a_label_nothing_is_recorded_and_the_run_says_so`; los tests de serie de `test_runner` con `ogr-coreblock-serial-run.json` (mismo nombre que antes) | ok |
| RF-40 | `test_runner` entero (32 tests de hoy más uno nuevo) por el envoltorio, sin cambiar lo que comprueban | ok |
| RF-41 | `test_rule9` entero, con las funciones del paquete; `test_rule9::test_no_versioned_file_names_them` | ok |
| RF-42 | `test_rule9::test_the_module_that_assembles_the_list_does_not_carry_any_name_whole` | ok |
| RF-43 | `test_license::test_a_file_without_the_header_is_named`, `…::test_every_code_file_starts_with_the_licence_and_the_copyright` | ok |
| RF-44 | `test_license::test_a_file_that_cannot_be_read_is_named_not_raised` | ok |
| RF-45 | `test_package::test_the_stable_names_of_testing_are_there` (también comprueba que su propia comprobación encuentra un nombre quitado o un parámetro renombrado) | ok |
| RF-5 | `test_package::test_the_package_and_its_dependencies_do_not_name_ogr_core`, sobre el subpaquete nuevo | ok |

- **UX**: no toca la interfaz. Los mensajes nuevos (negativa, `DEV CORE`, sin `label`) dicen qué
  pasa, dónde y cómo seguir.
- **Programas, contra este árbol** (corrida en serie desde fuera de sus repositorios, sin tocarlos,
  sin `label` y con `PYTHONPATH` en este árbol):
  - OGR SupraBlock `a53ec96`: 86 pasados y 1 fallo;
  - OGR InfraBlock `ac6edd5`: 91 pasados y 1 fallo.
  En los dos, el fallo es su `test_runner.py::test_with_dev_core_…`: su `tests/_runner.py` llama
  todavía a `main(argv)`. Lo arreglan ellos pasando a `cli`; está avisado en los dos archivos de
  prompts.
- **Pendiente de la `v0.1.0`, no de esta spec**: la suite de cada programa con su envoltorio nuevo,
  contra el árbol que se etiqueta (`docs/publicar.md`, paso 2), y la CI en verde cuando la
  propietaria pida el push.
- **Anomalía corregida por el camino** (regla 6, dicha antes de tocarla):
  `test_runner::test_the_timing_tests_run_at_the_end_with_nothing_else_running` fallaba a veces
  porque dos procesos falsos escribían en el mismo registro y en Windows esos añadidos no son
  atómicos. Ahora escribe un archivo por proceso, y lo que el test comprueba no cambia.
- Tests de tiempos que fallaron en dos corridas intermedias en serie, con el PC ocupado por otras
  sesiones (0,27 s frente a 0,2 s y similares): el mismo caso que la propietaria aceptó el 2026-12-07
  (T21). Las corridas finales, en los dos modos, salieron en verde.

**Veredicto: completa.** La propietaria dio el OK el 2026-12-07: el cambio queda marcado como hecho
en la cabecera de la spec y en el roadmap.

---

## Cambio del 2026-12-07: `--skip-timed` (RF-46)

> Estado: aprobadas (2026-12-07; decisión delegada por la propietaria).

- [x] **T32** `--skip-timed` en el runner (y `skip_timed` en `main`), primero sus tests en
  `tests/test_runner.py`; la integración continua la usa en sus dos trabajos (`tests/test_ci.py`); lista
  estable, `AGENTS.md`, `tests/README.md`, `docs/consumidores.md` y `CHANGELOG.md`. — RF-46, RF-18, RF-45
  - Hecho cuando: con una suite falsa con dos tests de tiempos, `--skip-timed` da los dos como omitidos con su motivo, en serie y en paralelo, y la línea del modo lo dice; sin la opción corren como antes; un `TIMED` que nombra un test que no existe sigue siendo fallo con la opción; `test_ci.py` y la suite entera en verde; y la integración continua en verde en la PR sin relanzar ningún trabajo.


---

## Cambio del 2026-12-08: la lista de la regla 9 como huellas (RF-21, RF-42, RF-45, RF-47 a RF-51)

> Estado: **aprobadas (2026-12-08)** por la propietaria. Spec y plan aprobados el mismo día (plan, sección «Cambio del
> 2026-12-08»).

Mismas reglas: en orden, cada tarea ≤ 30 min, tests primero, `[x]` con la suite en verde, una cada
vez. Dependencias: ninguna (comprobado otra vez el 2026-12-08). Hasta T38, la comprobación de hoy
(`FORBIDDEN`) sigue siendo la que usa `violations`: la nueva se construye al lado y se compara con
ella antes de sustituirla.

### La lista privada y el mecanismo

- [x] **T33** Lista privada: `../Referencias/regla9-lista-privada.txt` (fuera del repositorio), sacada
  de los fragmentos de hoy en el orden de la expresión (empresa en dos mitades, prefijo con sus
  continuaciones, nombres distintivos, nombres con versión con sus límites, extensiones), con los
  casos permitidos de `test_the_ordinary_words_of_geotechnics_are_allowed` que solo existen por
  parecerse a un nombre, y los casos encontrados de `test_each_family_is_found_in_text_and_in_paths`.
  Se enseña a la propietaria. — RF-51
  - Hecho cuando: un script de la carpeta temporal de la sesión arma con la lista, de forma genérica,
    una expresión como la de hoy, y da los mismos problemas que `FORBIDDEN` sobre los archivos
    versionados de los tres repositorios y sobre los textos de los tests de hoy; y la propietaria ha
    visto la lista.
  - Hecho (2026-12-08): 36 entradas (1 empresa, 1 prefijo con 7 continuaciones, 7 distintivos, 13
    con versión, 14 extensiones), 4 casos permitidos y 9 encontrados. Expresión armada de la lista
    frente a `FORBIDDEN`: 0 diferencias en los 581 archivos versionados de los tres repositorios
    (`violations` y texto de cada archivo) y en las líneas de `tests/test_rule9.py`; una lista
    alterada a propósito (un límite cambiado) sí da diferencias. Enseñada a la propietaria en la
    conversación del mismo día.
- [x] **T34** En `rule9.py`, al lado de lo de hoy: las seis formas, la normalización que conserva
  posiciones (la letra ASCII con la que casa cada carácter sin distinguir mayúsculas, calculada como
  la expresión de hoy) y el analizador interno que convierte un texto con el formato de la lista en la
  tabla de huellas (forma, longitud, prioridad, huella). Tests primero, con una lista inventada. — RF-47, RF-49
  - Hecho cuando: en `tests/test_rule9.py`, en verde, la lista inventada da una entrada por forma con
    su prioridad en el orden de las líneas; los separadores se normalizan a una sola huella; «ſ»,
    «K», «İ» e «ı» se normalizan sin mover posiciones; una línea que no se entiende hace fallar el
    análisis diciendo su número; comentarios y líneas en blanco no cuentan.
- [x] **T35** La búsqueda por huellas: ventanas por forma y longitud con los límites de cada forma,
  cifras de `\d` citadas en las formas 2 y 4, prioridad izquierda primero y luego el orden, sin
  solapes; y el gestor de contexto interno que añade una lista inventada y deja la tabla como estaba
  al salir. Tests primero, con la lista inventada. — RF-47, RF-49
  - Hecho cuando: en verde, con nombres inventados: cada forma casa donde debe y no donde no (dentro
    de otra palabra, con cada separador, con letra o cifra delante y detrás, con mayúsculas mezcladas,
    con «ſ» y «K»); el texto citado es el del original; dos formas en la misma posición dan la de más
    prioridad; y la tabla vuelve a ser la de antes tras el gestor, también si dentro se lanza una
    excepción.
- [x] **T36** Comparación de la comprobación de hoy y la nueva antes de sustituirla: un script de la
  carpeta temporal, con la tabla armada de la lista privada, sobre los archivos versionados de los
  tres repositorios, todos los blobs de su historia, los casos de los tests de hoy y un corpus
  generado (mayúsculas mezcladas, los cuatro separadores, letras, cifras, puntos y Unicode delante y
  detrás, «ſ», «K», «İ», «ı», cifras no ASCII, solapes entre familias). — RF-47
  - Hecho cuando: cero diferencias en la lista de problemas (número, orden y texto citado); los
    números de archivos, blobs y textos comparados quedan apuntados en «Validación del cambio».
  - Hecho (2026-12-08): 0 diferencias en 303 785 textos: los 582 archivos versionados de los tres
    repositorios (contenido, ruta y metadatos de binarios), los 1142 blobs de su historia con cada
    ruta que tuvieron, las líneas de `tests/test_rule9.py`, los 13 casos de la lista y 300 000 textos
    generados (el 62 % con algún nombre). Con una normalización más simple (sin «ſ», «K», «İ», «ı») la
    misma comparación da 1955 diferencias en 20 000: la comparación ve lo que debe.

### La sustitución

- [x] **T37** La tabla real en `rule9.py` (generada de la lista privada) y `sample()`: devuelve
  siempre la palabra inventada del plan, escrita en dos trozos en el módulo, con su huella en la tabla
  como un nombre distintivo. `sample` entra en los nombres estables de `tests/test_package.py`. Tests
  primero. — RF-48, RF-45, RF-42
  - Hecho cuando: en verde: `sample()` devuelve siempre la misma cadena; la búsqueda nueva la
    encuentra en texto, en ruta, con otras mayúsculas, dentro de otra palabra y en los metadatos de un
    PNG, un JPEG y un PDF; `test_package.py` exige `sample`.
- [x] **T38** `violations` y `names_in_text` pasan a la búsqueda por huellas; desaparecen
  `FORBIDDEN` y todos los fragmentos; el docstring del módulo dice las seis formas y las palabras
  permitidas sin decir qué programa lleva qué. `tests/test_rule9.py` sin `_company` ni `_program`:
  los casos de familias y de binarios, con `sample()` y con la lista inventada; los permitidos, solo
  palabras de la geotecnia y del software. — RF-21, RF-42, RF-47, RF-49
  - Hecho cuando: la suite entera en verde; el módulo y el test pasan su propia comprobación; un
    script de la carpeta temporal confirma que ningún archivo versionado contiene ninguno de los
    trozos que formaban los nombres en la lista de fragmentos; y `versioned_files`, `violations`,
    `binary_metadata`, `names_in_text` e `is_binary` conservan sus argumentos.

### Lo que comprueba la lista

- [x] **T39** RF-50 y RF-51: el test de la suma de control (número por forma y SHA-256 de la tabla
  en su orden, que es la prioridad; la muestra aparte), y el test de la lista privada: se omite con su motivo si no está; si
  está, exige que la tabla sea la de la lista (y si no, imprime la tabla y la suma nuevas), que cada
  nombre se detecte en texto y en ruta con el texto que apunta la lista, y que los casos permitidos y
  encontrados den lo que dicen. — RF-50, RF-51
  - Hecho cuando: en verde con la lista; con la lista movida a otro sitio, el test sale como omitido
    con su motivo; con una huella cambiada a mano en una copia del módulo, fallan el de RF-50 y el de
    RF-51, este con la tabla para pegar.
  - Hecho (2026-12-08): en verde con la lista; sin ella, los dos tests de RF-51 salen omitidos con su
    motivo; con una huella cambiada, fallan el de RF-50 (otra suma) y el de RF-51 (con la tabla, el
    número y la suma para pegar).
- [x] **T40** RF-51, la comparación permanente: el test arma con la lista privada, de forma genérica,
  una expresión como la de hoy y la compara con la búsqueda por huellas sobre el corpus generado de
  T36. — RF-47, RF-51
  - Hecho cuando: en verde con la lista; con una entrada de la lista cambiada de forma (por ejemplo un
    límite de un nombre con versión), el test falla diciendo el texto que da distinto.
  - Hecho (2026-12-08): 20 000 textos generados, 0 diferencias (0,7 s); con un límite de un nombre
    con versión cambiado en una copia de la lista, 34 textos distintos, nombrados. En CI, el mismo
    mecanismo con la lista inventada: igual consigo misma, distinta con un límite cambiado.

### Tiempos, documentos y avisos

- [x] **T41** Tiempos en `TIMED`: el repositorio entero en menos de 3 s; 1 millón de caracteres sin
  separador en menos de 10 s. Medidos también SupraBlock e InfraBlock. — RNF «Tiempo de la regla 9»
  - Hecho cuando: los dos tests en verde en la fase final; los tiempos de los tres repositorios
    apuntados en «Validación del cambio».
  - Hecho (2026-12-08), en el PC de desarrollo sin otra carga: este repositorio 1,3–1,4 s (268
    archivos; con la expresión de antes, 0,7 s); OGR SupraBlock 0,6 s (151); OGR InfraBlock 0,7–1,0 s
    (207); 1 millón de caracteres sin separador, 7,0–7,3 s (el más justo: con otra sesión cargando el
    PC llegó a 12 s, como le pasa al test de arrastre de la estereográfica). Tras las mejoras de
    velocidad se repitió la comparación de T36: 0 diferencias en 304 129 textos.
- [x] **T42** `CHANGELOG.md` («Sin publicar»: `sample()`, y que desaparecen los nombres internos de la
  lista); `docs/consumidores.md` (`rule9.sample()` para los programas); aviso a SupraBlock en su
  petición y a InfraBlock en su aviso de que la rama está lista para `--dev-core`. — RF-45, RF-24
  - Hecho cuando: `test_release.py` en verde; los dos avisos dicen la rama y qué cambiar.

### Cierre

- [x] **T43** Validación final — RF-21, RF-42, RF-45, RF-47 a RF-51 y el RNF de tiempo.
  - Hecho cuando: cada RF tiene su test en verde; la suite entera pasa en serie y en paralelo; la
    integración continua en verde en la PR (con RF-51 omitido con su motivo); las suites de
    SupraBlock e InfraBlock pasan con `--dev-core` contra la rama tras su cambio (si aún no, queda
    pendiente de la `v0.1.2`, `docs/publicar.md`, paso 2); el informe de `/sdd-validate` está abajo; y
    el cambio, marcado hecho en la cabecera de la spec y en el roadmap.

### Cobertura del cambio

| RF | Tareas |
|---|---|
| RF-21 (texto nuevo) | T38 |
| RF-42 (texto nuevo) | T37, T38 |
| RF-45 (texto nuevo) | T37, T42 |
| RF-47 | T34, T35, T36, T38, T40 |
| RF-48 | T37 |
| RF-49 | T34, T35, T38 |
| RF-50 | T39 |
| RF-51 | T33, T39, T40 |
| RNF «Tiempo de la regla 9» | T41 |

Todos los RF del cambio tienen tarea. La limpieza de la historia queda fuera (spec, «Fuera de
alcance»).

### Validación del cambio (2026-12-08, T43)

Dependencias: ninguna. Suite entera en el PC de desarrollo: **en serie** `Passed: 1023  Failed: 0
Skipped: 0` (2 min 11 s); **en paralelo** `Passed: 1023  Failed: 0  Skipped: 0` (13 procesos, 1 min
15 s). Con `--skip-timed`, `Passed: 995  Failed: 0  Skipped: 28`.

| RF | Test que lo cubre (`tests/test_rule9.py` salvo que se diga) | Resultado |
|---|---|---|
| RF-21 | `test_this_file_makes_no_reference`, `test_the_module_that_keeps_the_list_makes_no_reference`, `test_no_versioned_file_names_them`; script de T38 (ningún nombre armado de trozos en CoreBlock, salvo la muestra inventada) | verde |
| RF-42 | `test_the_module_that_keeps_the_list_makes_no_reference`, `test_the_table_is_that_of_the_private_list` | verde |
| RF-45 | `tests/test_package.py::test_the_stable_names_of_testing_are_there` (`sample`) | verde |
| RF-47 | `test_each_shape_matches_where_it_should_and_not_where_it_should_not`, `test_folding_keeps_every_position_and_matches_like_the_old_pattern`, `test_each_family_is_found_in_text_and_in_paths`, `test_names_in_image_and_pdf_metadata_are_found_and_named_by_field`, `test_the_search_finds_what_the_pattern_of_the_private_list_finds`; comparación de T36 (0 diferencias en 304 129 textos, repetida tras T41) | verde |
| RF-48 | `test_the_sample_is_always_the_same_made_up_name`, `test_the_sample_is_found_like_any_name_in_text_paths_and_metadata`, `test_cp1252_text_is_read_too` | verde |
| RF-49 | `test_the_list_gives_one_fingerprint_per_shape_in_the_order_of_its_lines`, `test_a_line_of_the_list_that_is_not_understood_is_named_by_its_number`, `test_the_cases_of_the_list_give_what_they_say`, `test_the_extra_names_go_away_afterwards_also_after_an_error`, `test_the_ordinary_words_of_geotechnics_and_software_are_allowed`, `test_the_comparison_sees_a_difference_of_the_list` | verde |
| RF-50 | `test_the_table_has_not_changed_by_accident` | verde |
| RF-51 | `test_the_table_is_that_of_the_private_list`, `test_every_name_of_the_private_list_is_found_and_its_cases_give_what_they_say`, `test_the_search_finds_what_the_pattern_of_the_private_list_finds` (omitidos con su motivo sin la lista) | verde en el PC de la propietaria |
| RNF «Tiempo de la regla 9» | `test_the_whole_repository_is_checked_in_less_than_three_seconds` (1,3 s), `test_a_million_characters_without_a_separator_in_less_than_ten_seconds` (7,0–7,3 s) | verde |

Criterios y «Hecho cuando»: T33 a T43 hechos.

- [x] La integración continua en verde en la PR #25 (fusionada el 2026-12-08), los 8 trabajos a la
  primera, con los tests de RF-51 omitidos con su motivo (Ubuntu, Python 3.11: `Passed: 983
  Failed: 0  Skipped: 40`).
- [ ] Las suites de OGR SupraBlock y OGR InfraBlock contra `main`, tras cambiar su test a `sample()`
  (avisados en sus archivos de `Promps/`): **pendientes de la `v0.1.2`** (`docs/publicar.md`, paso
  2). Hasta entonces, la suite de SupraBlock con `--dev-core` falla contra `main`, porque usa `_R` y
  `_SUFFIXES`; la `v0.1.1` que fija no cambia.

Veredicto: **completa** en este repositorio (2026-12-08). Lo que queda es de la publicación de la
`v0.1.2`, no de la spec.

Fuera de los RF: el test `test_ui_stereonet_output.py::test_a_drag_with_twenty_planes_runs_at_thirty_images_a_second_or_more`
falló varias veces el 2026-12-08 (1054 ms frente a 1000) también **sin** este cambio (comprobado con
`git stash`), mientras otra sesión cargaba el PC; solo pasa. No se ha tocado (regla 6).

---

## Cambio del 2026-12-14: cada ventana se destruye con lo suyo (RF-15, RF-52)

> Estado: **hechas (2026-12-14)**. Spec y plan aprobados el mismo día (plan, sección «Cambio del
> 2026-12-14»).

Mismas reglas: en orden, cada tarea ≤ 30 min, tests primero, `[x]` con la suite en verde, una cada
vez. Dependencias: ninguna (comprobado otra vez el 2026-12-14).

- [x] **T44** En `ogr_coreblock/testing/_suite.py`, `_windows_to_delete()`: las ventanas de
  `QApplication.topLevelWidgets()` sin padre; `cleanup_windows` borra solo esas, y lo demás sigue
  igual (pyvista, procesar los borrados, no cargar Qt). Primero el test nuevo
  `tests/test_ui_testing_cleanup.py`: dos ventanas principales, una con una barra de herramientas que
  no cabe dentro de una página (con su menú de lo que no cabe ya creado), una barra de menús y un
  desplegable abierto una vez, un diálogo con una de ellas como padre y una ventana sin padre
  escondida. — RF-15, RF-52
  - Hecho cuando: el test comprueba que antes de limpiar la lista de Qt tiene menús con padre, que
    `_windows_to_delete()` da solo las tres ventanas sin padre y ningún menú, y que tras
    `cleanup_windows()` no queda ninguna ventana y se emitió `destroyed` de cada menú, del diálogo y de
    cada ventana; falla con la limpieza de antes; y la suite pasa.
  - Hecho (2026-12-14): tres tests en `tests/test_ui_testing_cleanup.py`. Con la limpieza de antes
    falla el de lo que se borra (no existe `_windows_to_delete`); los otros dos pasaban ya, porque
    la caída no se reproduce aquí. Qt da como de primer nivel el menú de la barra que no cabe (con
    `qt_toolbar_ext_button` como padre), el de la barra de menús y la lista del desplegable; la
    limpieza nueva borra solo las tres ventanas sin padre y Qt destruye con ellas los menús y el
    diálogo. Suite entera: `Passed: 1205  Failed: 0  Skipped: 0` (en paralelo; en una primera
    corrida falló por tiempo el test de la regla 9 sobre el repositorio entero, 3,12 s frente a 3,
    con el PC cargado, y pasó al repetir).
- [x] **T45** En `tests/test_runner.py`, el archivo de prueba `test_windows.py` deja además la barra
  que no cabe, la barra de menús y el diálogo con padre; el test siguiente no encuentra ninguna
  ventana, en serie y en paralelo. — RF-15
  - Hecho cuando: `test_windows_left_open_are_destroyed_before_the_next_test` en verde en los dos
    modos, con el caso nuevo.
  - Hecho (2026-12-14): el primer test del archivo de prueba deja además una ventana con una barra
    que no cabe, una barra de menús, un desplegable abierto una vez dentro de la barra y un diálogo
    con la ventana como padre, y comprueba que Qt da al menos tres ventanas de primer nivel con padre;
    el segundo no encuentra ninguna, en serie y en paralelo. Suite sin tiempos: `Passed: 1172
    Failed: 0  Skipped: 33`. Con los tiempos fallaron 7 tests de tiempos de otras specs (geometría,
    regla 9, resistencia, sostenimiento, editores, estereográfica) con el PC al 88 % por otras
    sesiones; esta tarea solo cambia un archivo de prueba de `tests/test_runner.py`. Se repiten con
    la máquina libre en T47.
- [x] **T46** `CHANGELOG.md` («Sin publicar»: el arreglo, el aviso de SupraBlock y que la caída no se
  reprodujo aquí); respuesta en el archivo del aviso de SupraBlock (rama lista para `--dev-core` y
  qué comprueba el test); el cambio en el roadmap («Hecho», 001). — RF-24
  - Hecho cuando: `test_release.py` en verde; la respuesta dice la rama y que la versión llegará con
    la `v0.1.8`.
  - Hecho (2026-12-14): «Sin publicar» con el arreglo, el aviso y que la caída no se reprodujo
    aquí; respuesta al final del aviso de SupraBlock (rama, PR #50, `v0.1.8`, qué comprueba el test y
    que quitar su `delete_windows` es cosa suya); en el roadmap, el cambio en la entrada de la 001.
    `test_release.py` en verde (suite sin tiempos: `Passed: 1172  Failed: 0  Skipped: 33`).

### Cierre

- [x] **T47** Validación final — RF-15 y RF-52.
  - Hecho cuando: cada RF tiene su test en verde; la suite entera pasa en serie y en paralelo; la
    integración continua en verde en la PR; el informe de `/sdd-validate` está abajo; y el cambio,
    marcado hecho en la cabecera de la spec y en el roadmap. Publicar la `v0.1.8`
    (`docs/publicar.md`, con las suites de los dos programas) va aparte, cuando lo pida la
    propietaria.

### Cobertura del cambio

| RF | Tareas |
|---|---|
| RF-15 (texto nuevo) | T44, T45 |
| RF-52 | T44 |

Todos los RF del cambio tienen tarea.

### Validación del cambio (2026-12-14, T47)

Dependencias: ninguna. Suite entera en el PC de desarrollo: **en serie** `Passed: 1205  Failed: 0
Skipped: 0` (2 min 06 s). **En paralelo**, con otras sesiones cargando el PC (CPU al 10–84 % antes
de empezar), los tests no de tiempos pasan siempre y fallan 7–9 tests de tiempos de otras specs
(geometría, regla 9, resistencia, sostenimiento, agua, editores, estereográfica). `main` (`529f15d`,
en un árbol de trabajo aparte), corrido justo antes en las mismas condiciones, falla los mismos 7:
vienen de la carga, no del cambio, que solo toca la limpieza de ventanas. Sin tiempos:
`Passed: 1172  Failed: 0  Skipped: 33`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-15 (texto nuevo) | `tests/test_ui_testing_cleanup.py::test_only_the_windows_without_a_parent_are_deleted_by_the_cleanup`, `::test_after_the_cleanup_no_window_is_left_and_each_menu_went_with_its_window`; `tests/test_runner.py::test_windows_left_open_are_destroyed_before_the_next_test` (en serie y en paralelo, con el caso del aviso) | verde |
| RF-52 | `tests/test_ui_testing_cleanup.py::test_the_case_of_the_notice_exists_qt_lists_menus_owned_by_a_window` (el caso existe), `::test_only_the_windows_without_a_parent_are_deleted_by_the_cleanup` (ningún menú en lo que se borra), `::test_after_the_cleanup_no_window_is_left_and_each_menu_went_with_its_window` (cada menú y el diálogo, destruidos con su ventana) | verde |

Criterios y «Hecho cuando»: T44 a T47 hechos.

- [x] Cada RF con su test en verde; la suite entera en verde en serie, y en paralelo salvo tiempos
  por la carga (comparado con `main`, arriba).
- [x] Integración continua de la PR #50 en verde en Linux y Windows (7 trabajos). El de macOS no
  llegó a correr dos veces: GitHub no le asignó máquina («The job was not acquired by Runner…»,
  falta de capacidad de macOS arm64), no es un resultado de los tests; relanzado.
- [x] La caída del aviso no se reprodujo aquí (spec, «Cambio 2026-12-14»): la confirmación de que
  desaparece la dará la suite de OGR SupraBlock si quita su `delete_windows`, y la de OGR InfraBlock
  al subir la etiqueta. Es de la publicación, no de la spec.

Veredicto: **completa** (2026-12-14). Queda publicar la `v0.1.8` (`docs/publicar.md`, con las
suites de los dos programas), cuando lo pida la propietaria.

## Cambio del 2026-12-16: macOS, solo a mano (RF-18, RF-53)

- [x] **T48** `tests/test_ci.py` primero: el trabajo `suite` solo en Linux y Windows con las tres versiones;
  un trabajo `macos` que corre solo lanzado a mano con la casilla `macos`, con 3.12, el extra `[gui,mcp]` y
  la suite sin tiempos; `workflow_dispatch` con esa casilla. Después, `.github/workflows/tests.yml`. — RF-18,
  RF-53
  - Hecho cuando: los tests fallan con el flujo de antes y pasan con el nuevo; la suite entera en verde.

### Validación del cambio (2026-12-16, T48)

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-18 (texto nuevo) | `tests/test_ci.py::test_the_suite_job_covers_linux_and_windows_with_three_pythons` | verde |
| RF-53 | `tests/test_ci.py::test_macos_runs_only_when_asked_by_hand`, `::test_it_runs_on_push_to_main_on_pull_requests_and_on_version_tags` (la casilla de `workflow_dispatch`) | verde |

