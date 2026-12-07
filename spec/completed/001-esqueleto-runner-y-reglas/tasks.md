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

