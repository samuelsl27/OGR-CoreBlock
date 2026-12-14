# Plan 001 — Esqueleto del paquete, runner de tests y reglas del repositorio

> Estado: **aprobado (2026-12-06)** por la propietaria, con la spec y los
> supuestos S-1 a S-10 (ya recogidos en la spec).

Sin código. Cada apartado dice qué RF cubre.

## Dependencias (regla 10)

Ninguna dura ni blanda: es la primera spec del repositorio. Comprobado el
2026-12-06 contra `spec/completed/` (vacía) y `../../00_ROADMAP.md` (C-001 sin
dependencias, la necesitan C-002, C-005, C-010, C-012, S-001 e I-001, igual que
la spec).

## Decisiones

### Paquete, versión y capas

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| La versión se escribe **una vez**, en `ogr_coreblock/__init__.py` (`__version__`), y `pyproject.toml` la lee de allí como versión dinámica de setuptools | La versión fija en los dos sitios con un test que las compare: dos sitios que editar en cada publicación, y el test solo avisa después | RF-6 |
| El test de RF-6 compara `__version__` con los metadatos instalados (`importlib.metadata`); si el paquete no está instalado, falla diciendo cómo instalarlo, no se omite | Omitirlo sin instalación: el runner corre siempre con el `.venv` instalado en editable, y un test omitido en silencio no protege nada | RF-6 |
| `ogr_coreblock/ui/` **siempre** viaja en el paquete; sin el extra, `import ogr_coreblock.ui` falla con un `ImportError` que dice «instala `ogr-coreblock[gui]`» **(S-4)** | Excluir `ui` del paquete sin el extra: setuptools no puede variar los archivos según el extra pedido | RF-3 |
| Test de capas con dos mitades: **lectura del código** (AST de cada módulo fuera de `ui`: `import`, `from … import`, también dentro de funciones, y las llamadas a `importlib.import_module` y `__import__` con un texto literal) y **medida en ejecución** (un proceso limpio importa todo `ogr_coreblock` salvo `ui` y mira `sys.modules`) | Solo la lectura: no ve una importación indirecta a través de otra biblioteca. Solo la ejecución: no dice qué línea la causa, y RF-4 pide nombrar módulo e importación | RF-2, RF-4 |
| Las raíces prohibidas fuera de `ui`: `PySide6`, `shiboken6`, `vtk`, `vtkmodules`, `pyvista`, `pyvistaqt`, `ogr_ui`, `matplotlib`, `qtawesome` **(S-5)**; y en todo `ogr_coreblock` salvo `ui`, el propio `ogr_coreblock.ui` | Solo las cinco que nombra RF-2: `matplotlib` y `qtawesome` solo llegan con el extra `[gui]`, y su importación rompería igual la instalación sin extras | RF-2, RF-4 |
| RF-5 busca `ogr-core` y `ogr_core` **como palabra** (que no siga una letra, una cifra ni `_`) en los archivos de `ogr_coreblock/` y en **todas** las dependencias declaradas de `pyproject.toml` (las del núcleo y las de cada extra) | Buscar el texto sin más: `ogr_coreblock` contiene `ogr_core` y el test fallaría consigo mismo y con todo el paquete | RF-5 |
| La interfaz pública se declara en **un módulo**, `ogr_coreblock/public.py`, con una tabla: nombre completo, tipo (cálculo, tipo de dato, constante) y, para cada función de cálculo, un **ejemplo de un caso** (sus argumentos de un bloque) | Un decorador en cada función: la declaración queda repartida por el paquete, y la spec pide un único lugar. `__all__` por subpaquete: no lleva el ejemplo con que comprobar los lotes | RF-7 |
| El test de RF-7 resuelve cada nombre de la tabla y, para cada función de cálculo, apila su ejemplo en lotes de N = 1 y N = 5, la llama y exige que cada resultado tenga N en su primera dimensión y que el lote de 5 dé lo mismo, caso a caso, que cinco llamadas de 1. En la 001 la tabla está **vacía**; el mecanismo se demuestra con una tabla falsa dentro del test (una función por lotes pasa, una escalar falla, un nombre que no existe falla) **(S-6)** | Esperar a la 002 para escribir el test: la 002 llegaría sin la puerta que la spec pone aquí | RF-7 |

### Runner de tests

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| El runner es el de **OGR Data, spec 035** (`tests/_runner.py` como entrada fina y la lógica en `tests/_suite.py`), traído a este repositorio y adaptado: mismo código de la propietaria, misma licencia, ya validado | El de OGR-GUI (`ogr_core.testing.runner`): vive en OGR-Core, y esta spec prohíbe depender de él (RF-5). Escribirlo desde cero: lo mismo con más riesgo. pytest: prohibido | RF-8 |
| Descubre `tests/test_*.py` y en cada uno las funciones `test_*` sin argumentos, por orden alfabético; un archivo que no carga es **un** fallo `archivo::<load>`; ningún test descubierto es fallo y código 1 | Clases de test como OGR-GUI: `AGENTS.md` y `tests/README.md` fijan funciones | RF-8, casos límite |
| **Omitir** es `unittest.SkipTest` (biblioteca estándar) lanzado por el test o por la carga del archivo; el informe dice `SKIP archivo::test — motivo` y cuenta en `Skipped` | Una excepción propia: los tests tendrían que importar el runner. Que un `ImportError` cuente como omitido: escondería un error de verdad de `ui` | RF-13, RF-16 |
| Paralelo: un proceso del mismo intérprete por archivo, lanzado con el runner en modo trabajador, que anuncia línea a línea «empieza `archivo::test`», el resultado con su traza y «terminado»; el informe se escribe archivo a archivo cuando acaba cada uno, con el mismo formato que en serie | `multiprocessing`: en Windows reimporta el proceso padre y un aborto rompe el grupo; sin el «empieza» no se sabe en qué test murió un proceso | RF-9, RF-13, RF-14 |
| Procesos = mitad de los lógicos × parte libre del procesador medida medio segundo al empezar (Windows: `GetSystemTimes`; Linux: `/proc/stat`; en macOS no se mide y se dice), al menos 1 y como mucho tantos como archivos. La línea del modo dice el número y el porqué | `psutil`: dependencia nueva. Contadores de Windows por PowerShell: sus nombres están traducidos en el PC de desarrollo (lo midió OGR Data) | RF-9, RF-10 |
| `--serial`, `--parallel` y `-j N` excluyentes; `-j` menor que 1 es error de uso | — | RF-10 |
| El registro de la última serie verde (commit, fecha y duración por archivo) va en la carpeta de git del clon (`git rev-parse --git-path`), nunca en el árbol | Un archivo en `tests/` con su línea en `.gitignore`: se puede versionar por error | RF-11, RNF aislamiento |
| Commits desde el registro con `git rev-list --count`, solo si el commit registrado es antecesor del actual; si no lo es o no hay registro, toca serie. Sin git: paralelo, y lo dice | Contar por fechas: falla con rebases | RF-12, casos límite |
| Un proceso que muere **antes** de su «terminado» es un fallo con archivo, último test empezado y su salida de error. Uno que acaba sus tests y sale con código anómalo al cerrar es un **aviso**, no un fallo, como en OGR Data **(S-7)** | Contar los dos como fallo: Qt y VTK abortan a veces al cerrar en Windows sin que ningún test esté mal | RF-14, RF-27 |
| Cada trabajador (y la corrida en serie) pone `QT_QPA_PLATFORM=offscreen` si no viene dado, y `OGR_SETTINGS_DIR` en una carpeta temporal suya que borra al salir (las preferencias de `ogr_ui` van a un INI allí, nunca al registro de Windows) | Confiar en que quien lanza ponga la variable: la puerta de cada tarea no puede depender de recordarlo | RF-17, RNF aislamiento |
| Tras cada test, pase o falle, y en los dos modos: si Qt está cargado, se ocultan y borran las ventanas de primer nivel y se procesan los borrados; si pyvista está cargado, se cierran sus ventanas de dibujo. Un proceso que no cargó Qt no lo carga | Que cada test cierre lo suyo: se olvida | RF-15 |
| Guarda contra modales: cuando Qt está cargado, el runner sustituye `exec` de los diálogos y los métodos estáticos de los cuadros de mensaje por uno que **falla** diciendo qué diálogo se abrió | Un tiempo límite por test: la spec lo deja fuera, y un modal colgado se vería como un test lento, no como un modal | RF-17 |
| Los tests de interfaz son los archivos `tests/test_ui_*.py`. El runner comprueba al empezar si el extra está (`PySide6`, `ogr_ui`, `pyvista` y `pyvistaqt` localizables); si no, no los carga y cuenta cada `test_*` que contienen (leído del AST) como omitido con el motivo «extra [gui] no instalado» | Cargarlos y capturar el `ImportError`: un error real de `ui` saldría como omitido | RF-16 |
| **Tests de tiempos** (cambio del 2026-12-07): cada archivo los declara en una constante de nivel de módulo, `TIMED = ("test_…", …)`, que el runner lee del AST sin ejecutar el archivo. La corrida tiene dos fases: la normal (en paralelo, un proceso por archivo, o en serie), que salta los de `TIMED`, y al final una fase de tiempos en **un** proceso con los de `TIMED` de todos los archivos, sin nada más en marcha (en serie, en el mismo proceso, también al final). La línea del modo añade «N timing tests at the end, on their own». Un nombre de `TIMED` que no es un `test_*` del archivo, o un `TIMED` que no es una tupla de textos, es un fallo `archivo::nombre` (o `archivo::TIMED`). Si el archivo no carga, el fallo `<load>` sale una vez, en la fase normal; en la de tiempos sus tests salen omitidos con ese motivo | Un decorador: el runner tendría que cargar el archivo para saberlo, y los tests importarían el runner. Por el nombre («in_less_than»): no todos lo llevan y un nombre no es una declaración. Un proceso por archivo en la fase final: el mismo aislamiento con más arranques; la spec pide uno | RF-29, RF-30, RF-31 |

### Integración continua

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| `.github/workflows/tests.yml` con dos trabajos. **suite**: Ubuntu y Windows × Python 3.11, 3.12 y 3.13, y macOS 15 con 3.12; instala `.[gui]` y las bibliotecas de sistema de Qt en Linux (la lista de OGR-GUI), corre `python tests/_runner.py --parallel`. **núcleo**: Ubuntu con 3.11, instala `.` **sin** editable ni extras en un entorno limpio y corre la suite: los `test_ui_*` salen omitidos y el test de capas en ejecución demuestra RF-2 | Un solo trabajo: no demostraría la instalación sin extras. `--serial` en la CI: la regla de los 100 commits es del PC (el registro no viaja), y en la CI el clon es nuevo y tocaría siempre serie | RF-18, RF-19 |
| Dispara en `push` a `main`, en `pull_request` y en etiquetas `v*`; con una etiqueta, un paso comprueba que coincide con `v` + `__version__` | Comprobarlo a mano al publicar: es justo lo que se olvida | RF-18, RF-24 |
| `ogr-gui` se instala desde su repositorio **público** por etiqueta: la CI no necesita credenciales para él. El repositorio de OGR-CoreBlock era privado (minutos de Actions limitados; macOS cuenta ×10) **(S-8)**; es público desde el 2026-12-07 (decisión de la propietaria, en la spec) | — | RF-18 |
| La vista 3D sin GPU en la CI se decide en la spec 015; la 001 solo deja el mecanismo para omitir con motivo **(S-2)** | Instalar ya renderizado por software: no hay ningún test 3D que lo necesite | RF-16, RF-18 |

### Regla 9

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| Lista de archivos: `git ls-files` desde la raíz; sin git, el árbol de trabajo sin `.git`, `.venv`, `build`, `dist`, `*.egg-info` ni cachés, y lo dice | Siempre el árbol: miraría el `.venv` y lo no versionado | RF-20, casos límite |
| *[Sustituida el 2026-12-08 por las huellas: ver «Cambio del 2026-12-08» al final.]* Los nombres prohibidos se arman **en el test a partir de fragmentos**, como en OGR-GUI; ni la spec, ni el plan, ni ningún otro archivo los escriben. La lista la aprueba la propietaria **fuera del repositorio** (en la conversación o en `../../Promps/`) **(S-1)** | Escribirlos en la spec para aprobarlos: la spec es un archivo versionado y la regla 9 la cubre | RF-20, RF-21 |
| Tres familias de patrones, sin distinguir mayúsculas: (1) el nombre de la empresa, también con espacio, guion o punto entre sus partes; (2) cada programa como nombre propio: con la marca delante o con la versión pegada, de modo que las palabras ordinarias sueltas («dip», «slide», «sliding»…) no casan; (3) cada extensión propia de fichero, como `.ext` seguida de algo que no sea letra ni cifra | Buscar palabras sueltas: contradice la decisión del 2026-12-06 y daría fallos en cada spec de orientación | RF-20 |
| Texto: UTF-8 y, si no decodifica, cp1252 con sustitución; los finales `\r\n` no cambian el número de línea. Cada hallazgo: `archivo:línea: nombre encontrado` (para nombre y ruta, `archivo: (ruta)`) | Saltar lo que no sea UTF-8: un archivo copiado de Windows escaparía al test | RF-20, casos límite |
| Binarios: se mira siempre nombre y ruta. Metadatos con la biblioteca estándar (sin dependencias nuevas): PNG, los trozos `tEXt`, `zTXt` e `iTXt` (con `zlib`); JPEG, los segmentos de comentario y APP1 (EXIF y XMP como bytes); PDF, el diccionario `Info` y el XMP, también dentro de flujos `FlateDecode` (con `zlib`) | `pypdf` o Pillow: dependencias nuevas para un test. Un PDF con otro filtro de compresión no se puede leer así: el test lo dice como aviso con el archivo, no lo pasa por bueno en silencio **(S-9)** | RF-22, RF-28 |
| El test se prueba a sí mismo con textos y archivos **sintéticos creados en una carpeta temporal** (un nombre prohibido armado de fragmentos, en texto, en ruta, en un PNG y en un PDF), y luego recorre el repositorio real, que debe pasar | Añadir al repositorio un archivo con el nombre para probarlo: lo prohibe la propia regla | RF-20–RF-22, criterio de finalización |
| No mira los mensajes de commit **(S-10)** | — | — |

### Licencia, versiones y consumidores

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| Cabecera: línea 1 `# SPDX-License-Identifier: AGPL-3.0-or-later`, línea 2 `# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena` (la de OGR-GUI) en todo `.py` versionado **y** en los YAML de `.github/` **(S-3)**. La regla 4 de `AGENTS.md` se corrige para mostrar las dos líneas | Solo SPDX, como dice hoy la regla 4: contradice RF-23 | RF-23 |
| El test de licencia comprueba además que `pyproject.toml` declara `AGPL-3.0-or-later` y que `LICENSE` es la AGPL v3 | — | RF-23 |
| `CHANGELOG.md` en la raíz, una sección por versión: `## vX.Y.Z — AAAA-MM-DD — compatible` o `— incompatible`, más una sección «Sin publicar». Un test exige que `__version__` (salvo `0.0.0`) tenga su sección y que cada sección diga si rompe | Notas en las etiquetas de GitHub: no se versionan con el código | RF-24 |
| `docs/publicar.md`: la lista de publicación (suite entera aquí, la de cada programa de `docs/consumidores.md` contra el commit que se etiqueta, `CHANGELOG`, versión, etiqueta, tabla de consumidores). Un test comprueba que la lista existe y nombra el paso de las suites de los programas | Ponerla en `AGENTS.md`: ya es largo y se lee en cada acción, la lista solo al publicar | RF-24, RF-26 |
| `docs/consumidores.md` toma las columnas `Programa \| Repositorio \| Fija \| Desde \| Suite` y las secciones «Cómo pide un programa un cambio» y «Cómo sube un programa la versión que fija» de la de OGR-GUI, adaptadas; un test comprueba la cabecera exacta y que estén las dos secciones | — | RF-25 |

## Capas y archivos

Ninguna función de cálculo. Todo lo nuevo del paquete es estructura.

- `pyproject.toml` — versión dinámica (de `ogr_coreblock.__version__`).
- `ogr_coreblock/__init__.py` — `__version__`; cabecera con copyright.
- `ogr_coreblock/public.py` — tabla de la interfaz pública (vacía en la 001).
- `ogr_coreblock/ui/__init__.py` — el subpaquete y el mensaje sin el extra.
- `tests/_runner.py` — entrada: opciones y modo trabajador.
- `tests/_suite.py` — descubrir, correr, omitir, limpiar, guarda de modales,
  procesos, registro, informe.
- `tests/test_runner.py` — RF-8 a RF-17 y RF-27, sobre carpetas de tests falsas.
- `tests/test_package.py` — RF-1, RF-3, RF-5, RF-6, RF-7.
- `tests/test_layers.py` — RF-2, RF-4.
- `tests/test_rule9.py` — RF-20 a RF-22 y RF-28.
- `tests/test_license.py` — RF-23.
- `tests/test_release.py` — RF-24, RF-25, RF-26 (documentos).
- `tests/test_ci.py` — RF-18, RF-19 (lee el YAML como texto: PyYAML no es
  dependencia).
- `tests/test_ui_package.py` — el primer test de interfaz: abre una ventana
  offscreen con `ogr_ui`; da contenido real a RF-15–RF-17.
- `.github/workflows/tests.yml`, `CHANGELOG.md`, `docs/publicar.md`,
  `docs/consumidores.md`, `AGENTS.md` («Comandos», regla 4, tiempos medidos),
  `tests/README.md`.

Interfaz pública que cambia: ninguna todavía. Efecto en los programas: pueden
fijar el núcleo en cuanto exista `v0.1.0` (no con esta spec sola).

## Modelo de datos

Ningún formato de proyecto. Solo el registro de la corrida en serie, JSON en
la carpeta de git del clon: `{"commit": "<sha>", "date": "AAAA-MM-DD",
"durations": {"test_x.py": s}}`. Si falta o no se lee, es como si no hubiera.

## Validación numérica

No hay fórmulas. Las referencias son de proceso: los números de procesos de
RF-9 se comprueban con casos fijados a mano (32 lógicos y libre → 16; ocupado
a la mitad → 8; lleno → 1; 3 archivos → 3; 1 lógico → 1; `-j 4` → 4).

## Estrategia de tests

- **Runner** (sin la suite real): carpetas de tests falsas en un temporal —
  uno que pasa, uno que falla, uno que omite, uno que no carga, uno que muere
  a mitad, uno que sale mal después de acabar, una carpeta vacía —, en serie y
  en paralelo: mismo total, códigos 0/1, línea de modo, fallo con último test.
  Modo y registro en un repositorio git temporal local (sin red): 99 commits →
  paralelo, 100 → serie, registro no antecesor → serie, sin git → paralelo con
  aviso.
- **Qt** (offscreen): una ventana abierta por un test ya no existe en el
  siguiente; un `exec` modal falla en vez de colgar; las preferencias de
  `ogr_ui` van a la carpeta temporal; un proceso sin Qt sigue sin Qt.
- **Sin el extra**: RF-16 se prueba lanzando el runner con un `PYTHONPATH`
  que tapa `PySide6` (un paquete falso que falla al importarse) sobre una
  carpeta con un `test_ui_x.py`: sale omitido con su motivo. En la CI lo
  demuestra además el trabajo «núcleo».
- **Reglas**: capas, `ogr-core`, regla 9 y licencia se prueban primero contra
  archivos sintéticos que deben fallar y luego contra el repositorio, que debe
  pasar.
- **Idioma y tema**: no aplica (no hay textos de interfaz).

## Riesgos

- **El runner se prueba con el runner.** El primer test (T2) solo puede
  correr con el runner que prueba; se lanza también una vez a mano con un
  archivo que falla para ver que el fallo sale.
- **`.venv`**: no existe. En el PC hay Python 3.12, 3.13, 3.14 y 3.15, no
  3.11 (el suelo; lo cubre la CI). Propuesta: `.venv` con 3.12. Crear el
  entorno instala NumPy, SciPy, PySide6, VTK y `ogr-gui`: se pide permiso en
  T1.
- **Repositorio privado**: la matriz entera son 7 trabajos por push; macOS en
  privado gasta minutos ×10.
- **Regla 9**: la lista (S-1) se arma en T13 a partir de `../Referencias/` y
  de las de los dos programas, y se enseña a la propietaria en la
  conversación antes de cerrar la tarea.
- Qt o VTK que abortan al cerrar en Windows: por eso el aviso de S-7.

## Supuestos de la clarificación (aceptados el 2026-12-06)

Aceptados todos por la propietaria; la spec los recoge en sus RF y en «Dudas
abiertas».

- **S-1** Lista de nombres y extensiones de la regla 9: la cierra la
  propietaria fuera del repositorio; el plan propone empresa + programas de
  referencia de taludes y de túneles + todas sus extensiones de proyecto,
  resultados y vistas.
- **S-2** Vista 3D en la CI: se decide en la 015; la 001 deja el mecanismo
  de omitir con motivo.
- **S-3** Cabecera: SPDX + copyright, en `.py` y en los YAML de `.github/`.
- **S-4** `ui` viaja siempre; el extra solo trae sus dependencias.
- **S-5** `matplotlib` y `qtawesome` también prohibidos fuera de `ui`.
- **S-6** RF-7 con tabla vacía se demuestra con una tabla falsa.
- **S-7** Salida anómala después de acabar: aviso, no fallo.
- **S-8** CI con la matriz entera en el repositorio privado.
- **S-9** PDF con compresión que no sea Flate: aviso con el archivo.
- **S-10** La regla 9 no mira los mensajes de commit.

---

## Cambio del 2026-12-07: `ogr_coreblock.testing` (RF-32 a RF-45)

> Estado: **aprobado (2026-12-07)** por la propietaria. Spec aprobada el mismo día (RF-32 a RF-45).

Sin código. El montaje es el del runner común de la suite (OGR-Core, OGR Slip2D, OGR FEM2D), leído
el 2026-12-07; el comportamiento, el de C-001 (RF-8 a RF-31), que no cambia.

### Dependencias (regla 10)

Ninguna dura ni blanda. Reevaluada el 2026-12-07 con `/sdd-clarify` (spec, «Última reevaluación»);
nada ha cambiado desde entonces. `../../00_ROADMAP.md` coincide: S-001 e I-001 citan esta petición
como dependencia de su RF-1 y RF-2.

### Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| Subpaquete `ogr_coreblock/testing/` con cuatro módulos: `runner.py` (lo estable: `cli`, `main`, `Hooks`, `pinned_from_pyproject`, la configuración, las líneas `tree:`/`shared:` y `--dev-core`), `_suite.py` (lo interno de hoy, movido: descubrir, correr, omitir, procesos, registro, informe), `rule9.py` y `header.py`. `__init__.py` no importa ninguno, para que pedir `rule9` no cargue el runner | Un solo módulo con todo: mezcla la interfaz estable (RF-45) con la interna y no deja ver qué se puede cambiar sin avisar | RF-32, RF-41, RF-43, RF-45 |
| `cli(tests_dir, argv=None, **config)` lee las opciones y devuelve el código de salida; `main(tests_dir, *, serial, parallel, jobs, dev_core, **config)` hace la corrida, para un test que la lance. Mismos nombres y reparto que en la suite | `main(argv)` con `--tests`, como pedía la petición: sin configuración no hay versión fijada ni `tree:`/`shared:` (decidido en la spec) | RF-32 |
| La configuración son argumentos con nombre: `own`, `shared`, `pinned`, `label`, `serial_every` (100), `run_folders` y `hooks`. `Hooks` tiene `before_run` (una vez por proceso, tras comprobar los árboles), `before_file` (antes de cada archivo) y `after_run` (en `cli`, al final, con los flujos ya vaciados). Una clave desconocida es error de uso | Un archivo de configuración (`pyproject.toml`, una sección propia): los `hooks` son funciones del programa y no se escriben en un TOML | RF-33 |
| Cada clave mueve algo y tiene su test (regla 7): `own` y `shared` las líneas y la negativa, `pinned` la versión que se exige, `label` el nombre del registro, `serial_every` cuándo toca la serie, `run_folders` qué variable recibe carpeta, `hooks` qué se llama | — | RF-33 |
| La raíz del repositorio es la carpeta madre de `tests_dir`. Los procesos hijos arrancan con `sys.executable tests_dir/_runner.py --phase … --worker …`: entran por el envoltorio y reciben su configuración y sus `hooks`, como en la suite | Arrancarlos con `python -m ogr_coreblock.testing.runner`: no tendrían la configuración del programa (sus `hooks`, sus `run_folders`) | RF-34 |
| `--tests <carpeta>` sigue como opción **oculta y no estable**: cambia solo de dónde salen los archivos de test y en qué clon se guarda el registro; la raíz, la entrada de los hijos y la configuración siguen siendo las del envoltorio. La usan los tests del propio runner (aquí y en los dos programas) con carpetas falsas | Quitarla: los tests del runner necesitarían un envoltorio falso por caso | RF-34, RF-39 |
| Sin importar Qt: las ventanas y los diálogos se toman de `sys.modules` (`PySide6.QtWidgets`, `PySide6.QtCore`, `pyvista`) cuando ya están cargados. La guarda de modales se pone **cuando** un test carga `PySide6.QtWidgets`: un buscador en `sys.meta_path` envuelve su carga y pone la guarda al terminar; si ya estaba cargado al empezar el proceso, se pone en ese momento | Poner la guarda solo antes de cada test: un test que importa Qt dentro de su función y abre un modal en la misma función colgaría la suite. Una excepción en RF-4: descartada en la spec | RF-35 |
| Antes de cargar nada, cada proceso localiza sus paquetes propios y compartidos con `importlib.util.find_spec` (sin ejecutarlos) y escribe `tree: <carpeta> @ <commit>` y una línea `shared: <paquete> <versión> <ruta> @ <commit>` o `(installed, no git tree)` por compartido. La versión se lee del `__version__` del código fuente, sin importarlo | Importar los paquetes para preguntarles: ejecutaría su código antes del primer test (regla 5) | RF-36 |
| Negativa con código 2, sin correr ningún test, si un propio resuelve fuera de la raíz o no se localiza, si un compartido no se localiza, si no tiene versión fijada (`pinned` vacío para él) o si su versión no es la fijada. El mensaje nombra paquete, ruta y las dos versiones, y dice cómo seguir (el entorno del proyecto, o `--dev-core`) | Avisar y correr igual: una suite que mide otro árbol en silencio es el peor fallo posible (lo vivió OGR Slip2D, v0.1.84–v0.1.89) | RF-37 |
| `pinned_from_pyproject(pyproject, dist)` da la versión de una referencia git a una etiqueta (`…@vX.Y.Z`, con o sin extras) o de un `==X.Y.Z`; un intervalo no es fijar y da `None` | Comparar con el límite inferior de un intervalo: aceptaría árboles que el programa nunca dijo soportar | RF-37, RF-45 |
| `--dev-core` acepta el compartido con la versión que tenga, y la línea `DEV CORE — ogr_coreblock <tiene> runs in place of the pinned <fija>; not evidence of a version` sale antes de la primera línea de test y después de los totales. La corrida lo pasa a sus hijos y a las corridas lanzadas dentro de ella por una variable de entorno, como en la suite. En un repositorio sin compartidos dice que no hay nada que aceptar y corre normal | Aceptar solo una versión de desarrollo posterior, como la suite: antes de la `v0.1.0` el árbol dice `0.0.0` (decidido en la spec) | RF-38 |
| El registro de la serie se llama `<label>-serial-run.json`, en la carpeta de git del clon de la carpeta de tests (`git rev-parse --git-path`), con el formato de hoy. Sin `label` no se lee ni se escribe ningún registro y la corrida va en paralelo diciéndolo | En la carpeta temporal por `label`, como la suite: RF-11 lo puso en git para que no se pierda al reiniciar | RF-39, RF-11, RF-12 |
| `tests/_runner.py` de este repositorio: pone la raíz primero en `sys.path` (como los envoltorios de la suite) y llama a `cli` con `own=("ogr_coreblock",)`, sin compartidos, `label="ogr-coreblock"`, `run_folders={"OGR_SETTINGS_DIR": "settings"}`. `tests/_suite.py` desaparece | Dejar `_suite.py` como reexportación: dos sitios donde mirar | RF-40 |
| La raíz primero en `sys.path` hace que el trabajo «núcleo» de la CI (instalado con `pip install .`, sin `[gui]`) pruebe el árbol y no la rueda instalada; RF-19 sigue demostrado, porque lo que prueba es que faltan las dependencias de interfaz | No poner la raíz y exigir instalación en editable: el trabajo «núcleo» se negaría por RF-37 | RF-37, RF-19 |
| `rule9.py` recibe tal cual de `tests/test_rule9.py` los fragmentos, `FORBIDDEN`, `versioned_files`, `violations` y `binary_metadata` con sus auxiliares; el test se queda con sus casos y los importa del paquete. «Ningún nombre entero» se comprueba sobre el módulo y sobre el test | Dejar la lista en el test y que el módulo la lea de allí: los programas no tienen el test | RF-41, RF-42, RF-21 |
| `header.py`: `SPDX`, `COPYRIGHT` y `header_problems(root, files)`, con la regla de hoy (`.py` y YAML de `.github/`). Un archivo que no es UTF-8 sale como `ruta: not UTF-8`; uno con marca de orden de bytes, `ruta: starts with a byte order mark` | Leer con `errors="replace"`: un archivo cp1252 con la cabecera bien escrita pasaría, y uno mal codificado se colaría | RF-43, RF-44 |
| `testing` no entra en `ogr_coreblock.public` (la tabla es de cálculo); la regla 3 de `AGENTS.md` añade que `ogr_coreblock.testing` es interfaz estable para los repositorios de Block y no trabaja por lotes | Declararlo en la tabla con un tipo nuevo: el test de RF-7 tendría que saltarlo | RF-45 |
| Los textos del runner que hoy nombran el runner común de la suite se reescriben sin nombrar su paquete (RF-5): «el runner común de la suite» | — | RF-5 |

### Capas y archivos

Todo fuera de `ui` y sin Qt ni VTK (RF-35, test de capas sin cambios). Solo biblioteca estándar.

- `ogr_coreblock/testing/__init__.py` — documentación del subpaquete; no importa nada.
- `ogr_coreblock/testing/runner.py` — `cli`, `main`, `Hooks`, `pinned_from_pyproject`, opciones,
  árboles (`tree:`, `shared:`, negativa), `--dev-core`, modo trabajador.
- `ogr_coreblock/testing/_suite.py` — lo de `tests/_suite.py`, con `run_folders`, `label`,
  `serial_every`, los `hooks` y la guarda por `sys.meta_path`.
- `ogr_coreblock/testing/rule9.py`, `ogr_coreblock/testing/header.py`.
- `tests/_runner.py` — envoltorio; `tests/_suite.py` — se borra.
- `tests/test_runner.py` — los 32 tests de hoy, con las funciones internas tomadas del paquete.
- `tests/test_runner_config.py` — nuevo: RF-32 a RF-39 sobre un repositorio falso.
- `tests/test_rule9.py`, `tests/test_license.py` — usan el paquete; RF-44.
- `tests/test_package.py` — RF-32: `ogr_coreblock.testing` viaja en la distribución.
- `AGENTS.md` (regla 3, «Estructura», «Comandos»), `tests/README.md`, `CHANGELOG.md` («Sin
  publicar»), `docs/consumidores.md` (cómo monta un programa su `tests/_runner.py`, con un ejemplo de
  configuración).
- Fuera del repositorio: la respuesta en `../../Promps/2026_12_07_suprablock_pide_runner_y_regla9.md`
  y `../../Promps/2026_12_07_coreblock_avisa_infrablock_testing.md`.

Interfaz pública que cambia: ninguna de cálculo. Nueva para los programas: la de RF-45. Efecto en
los dos programas: su `tests/_runner.py` pasa de `runner.main(argv)` a `runner.cli(_TESTS, argv,
**config())` y deja de hacer su `--dev-core`; `_shared.rule9()` sigue igual; su `header_problems`
local puede pasar a `ogr_coreblock.testing.header`.

### Modelo de datos

El registro de la serie, sin cambios de formato: `{"commit": "<sha>", "date": "AAAA-MM-DD",
"durations": {"test_x.py": s}}`, ahora en `<label>-serial-run.json`. El de este repositorio conserva
su nombre (`ogr-coreblock-serial-run.json`), así que su cuenta sigue.

### Validación numérica

No hay fórmulas. La referencia de proceso es el runner común de la suite: mismas claves, mismos
nombres de entrada y el mismo sentido de `tree:`, `shared:` y `DEV CORE`. `pinned_from_pyproject` se
comprueba con casos escritos a mano (etiqueta con y sin `v`, con extras, `==`, intervalo, ausente).

### Estrategia de tests

- **Lo que ya hay**: `tests/test_runner.py` (RF-8 a RF-17, RF-27, RF-29 a RF-31) corre por el
  envoltorio sin tocar sus aserciones de comportamiento; que pase igual es la prueba de RF-40.
- **Repositorio falso** (`test_runner_config.py`): en un temporal, un clon de git con `tests/` y su
  propio `_runner.py` que llama a `cli` con configuración, un paquete propio dentro y un «núcleo»
  falso fuera con su `__version__` y un `pyproject.toml` que lo fija. Casos: líneas `tree:` y
  `shared:`; versión distinta → código 2 sin tests; propio fuera de la raíz → código 2; sin fijar →
  código 2; `--dev-core` → corre y `DEV CORE` antes y después de los totales, también en paralelo y
  en una corrida lanzada dentro; `hooks` que dejan marcas (antes de la corrida, antes de cada
  archivo, al final) en serie y en cada hijo en paralelo; `run_folders` con una variable propia que
  cada proceso ve con una carpeta vacía distinta y que desaparece al terminar; `label` que da nombre
  al registro en la carpeta de git del clon falso; `serial_every=2` que pide la serie tras 2 commits.
- **Qt** (offscreen, se omite sin el extra): un test que importa Qt dentro de su función y abre un
  modal falla en vez de colgar.
- **Reglas**: capas (el subpaquete nuevo, sin excepción), RF-5 (el subpaquete no nombra el paquete
  común), regla 9 y cabecera contra archivos sintéticos y contra el repositorio; RF-44 con un `.py`
  en cp1252 y uno con BOM.
- **SupraBlock**: al final, su suite con `--dev-core` contra este árbol, cuando su envoltorio llame a
  `cli` (ver riesgos).
- **Idioma y tema**: no aplica.

### Riesgos

- **Los envoltorios de los programas se rompen contra este árbol en cuanto exista
  `ogr_coreblock.testing`**: los dos prueban primero el runner del paquete y le llaman
  `main(argv)`, que pasa a ser `main(tests_dir, …)`. Hasta que cambien a `cli`, su suite con
  `--dev-core` contra este árbol falla. Por eso la respuesta a SupraBlock y el aviso a InfraBlock
  salen en cuanto la interfaz está hecha, con el envoltorio de ejemplo, y la `v0.1.0` espera a que
  la suite de SupraBlock pase contra el árbol (`docs/publicar.md`, paso 2).
- **El runner se prueba con el runner**, como en la 001: tras mover el código, la suite entera se
  corre en serie y en paralelo y se compara el total con el de antes (mismo número de tests).
- **`test_runner.py` ya es casi todo el tiempo de la suite**: los casos nuevos lanzan pocas corridas
  y sobre carpetas de un test cada una.
- **La guarda por `sys.meta_path`** toca cómo se cargan los módulos en los procesos de test: se
  limita a `PySide6.QtWidgets`, delega en los buscadores normales y no cambia nada más.

---

## Cambio del 2026-12-07: `--skip-timed` (RF-46)

> Estado: aprobado (2026-12-07; decisión delegada por la propietaria, razonada en la spec).

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| `--skip-timed` es una opción de `cli`, y `skip_timed` un argumento de `main`. Con ella no hay fase de tiempos: cada nombre de `TIMED` que sea un test de su archivo sale `SKIP archivo::test: timing test, skipped (--skip-timed): the times of the specs are those of the development PC`. La fase normal ya los salta (RF-30). La línea del modo dice «N timing tests skipped (--skip-timed)» en vez de «… at the end, on their own». Los fallos de declaración de `TIMED` (RF-31) siguen siendo fallos | Leer la variable `CI`: el mismo comando mediría o no según la máquina, sin que se vea en el YAML | RF-46 |
| `.github/workflows/tests.yml`: `python tests/_runner.py --parallel --skip-timed` en los dos trabajos; `tests/test_ci.py` lo exige | Solo en Windows: Linux y macOS son la misma clase de máquina y fallarán igual con otra carga | RF-18, RF-46 |
| `--skip-timed` entra en la lista estable (RF-45) y en el test de nombres estables | — | RF-45 |


---

## Cambio del 2026-12-08: la lista de la regla 9 como huellas (RF-21, RF-42, RF-45, RF-47 a RF-51)

> Estado: **aprobado (2026-12-08)** por la propietaria. Spec aprobada el mismo día, con su reevaluación.

Sin código. Sustituye, en «Regla 9» de arriba, la fila «Los nombres prohibidos se arman en el test a
partir de fragmentos» y la parte de «armado de fragmentos» de la fila de los casos sintéticos; el
resto de aquella tabla (lista de archivos, texto, binarios, S-10) no cambia.

### Dependencias (regla 10)

Ninguna dura ni blanda. Reevaluada el 2026-12-08 con `/sdd-clarify` («Última reevaluación» de la
spec); nada ha cambiado desde entonces. Los dos programas usan de `rule9` solo `versioned_files`,
`violations` y `binary_metadata`, que no cambian, y SupraBlock además `_R` y `_SUFFIXES`, que
desaparecen (ver «Riesgos»).

### Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Huella**: los 16 primeros bytes del SHA-256 (biblioteca estándar) de `forma + "\0" + candidato normalizado`, guardados en hexadecimal en `rule9.py`. La forma va dentro de la huella para que el mismo texto no case en una forma que no es la suya (una extensión no es un nombre suelto) | SHA-256 entero: 64 cifras por entrada sin ganar nada a esta escala. Una sal secreta: el módulo es público, no puede haber secreto. Codificar la expresión de hoy: descartado en la spec | RF-21, RF-42 |
| **Una forma por cada construcción de la expresión de hoy**, con sus límites: (1) pegado en cualquier sitio, (2) igual y seguido de cifras que entran en el texto citado (`\d*`), (3) dos mitades con un separador de los cuatro de hoy, sin letra delante, (4) igual con cifras detrás, (5) nombres con versión, una forma por cada combinación de límite izquierdo (sin letra, o sin letra ni cifra) y derecho (ni letra ni cifra, ni cifra, nada), (6) extensión: tras un punto y sin letra ni cifra detrás. En la forma (3) y (4) el separador se normaliza antes de la huella, así una sola huella cubre los cuatro | Una sola forma «palabra entera»: cambiaría lo que se detecta (los nombres dentro de otra palabra, las cifras citadas, los límites de los nombres con versión), y RF-47 pide exactamente lo mismo | RF-47 |
| **Búsqueda**: para cada forma y cada longitud que tenga alguna huella de esa forma, cada ventana del texto normalizado que cumpla los límites de la forma se pasa por la huella y se busca en un conjunto. Solo se prueban ventanas de los caracteres que pueden formar un nombre (letras, cifras y, en las formas 3 y 4, un separador). Las longitudes se guardan con las huellas | Probar todas las subcadenas de todas las longitudes: 13 s sobre este repositorio (medido); con longitudes por forma y solo dentro de palabras, 1,0 s. *Al implementar (T41)*: cada palabra (secuencia de letras y cifras) se analiza una vez y su resultado se guarda, porque las palabras se repiten; los nombres con versión se descartan por sus límites antes de calcular ninguna huella; y `names_in_text` busca en el texto entero y reparte por líneas (ningún nombre cruza un fin de línea). Sin eso, 3–7 s sobre este repositorio | RF-47, RNF tiempo |
| **Normalización que conserva posiciones**: cada carácter pasa a la letra ASCII con la que hoy casa sin distinguir mayúsculas (se calcula una vez por carácter con la misma regla de Python que usa la expresión de hoy: así «ſ», «K», «İ» e «ı» quedan igual que ahora), y las cifras de `\d` (cualquier cifra decimal de Unicode) se tratan como hoy en las formas 2 y 4. Un carácter por carácter, para que el texto citado salga del original con las mismas posiciones | `str.lower()` o `casefold()`: la «ſ» no cambia con la primera, y la segunda convierte un carácter en dos y mueve las posiciones | RF-47 |
| **Qué gana cuando dos casan**: la de la izquierda; en la misma posición, la que va antes en el orden de la expresión de hoy (empresa pegada, empresa separada, prefijo pegado, prefijo separado, nombres distintivos, nombres con versión, extensiones; y dentro de cada grupo, el orden de la lista). Después se sigue tras el final de la elegida, sin solapes. Es como `finditer` recorre una alternancia, así que los problemas salen en el mismo número, orden y texto. Cada huella lleva su prioridad | Quedarse con la más larga: otro texto citado en algunos solapes | RF-47 |
| **La lista privada**: `../Referencias/regla9-lista-privada.txt` (relativo a la raíz del repositorio), UTF-8. Cada línea, una entrada: el nombre de la empresa en dos mitades, un prefijo con sus continuaciones, un nombre distintivo, un nombre con versión y sus límites, una extensión, un caso permitido (texto que no debe dar nada) o un caso encontrado (texto y lo que debe citar). Admite `#` y líneas en blanco; el orden de las líneas es la prioridad. El formato exacto va en la tarea | Un JSON: más difícil de mantener a mano para la propietaria. Dentro del repositorio: lo prohíbe la spec | RF-51 |
| **Una sola función interna arma la tabla de huellas a partir de un texto con ese formato**. La usan el test de RF-51 (la lista privada) y los tests de RF-49 (una lista de nombres inventados con el mismo formato), así que el analizador y la búsqueda se prueban en CI aunque la lista real no esté. Para añadir nombres inventados, un gestor de contexto interno que amplía la tabla y la deja como estaba al salir, también si el test falla (regla 5) | Una vía pública: no la pide nadie y la obligaría a ser estable (decidido en la reevaluación) | RF-49, RF-51 |
| **Cambiar la lista**: si las huellas del módulo no son las de la lista privada, el test de RF-51 falla e imprime la tabla que corresponde a la lista, lista para pegar en `rule9.py`, con el número y la suma de control nuevos para el test de RF-50 | Un programa o una opción aparte para generarla: otro punto de entrada que mantener para algo que pasa pocas veces | RF-50, RF-51 |
| **`sample()`**: devuelve siempre la misma palabra inventada (no se escribe aquí: la comprobación la señalaría) que no es de geotecnia ni de ningún programa. Su huella va en la tabla como un nombre distintivo más, así que se detecta en cualquier sitio y con cualquier mayúscula, por el mismo camino. En `rule9.py` se escribe en dos trozos para que el módulo no se señale a sí mismo; al ser inventada, sus trozos no son una referencia (RF-21) | Guardar su huella aparte: no probaría el mismo camino. Escribirla entera y eximir el módulo: RF-21 no quiere excepciones | RF-48 |
| **RF-50**: el test guarda cuántas huellas hay de cada forma y una suma de control (SHA-256 de la tabla en su orden, que es la prioridad). La muestra cuenta aparte | Solo la suma: un fallo no diría qué forma cambió | RF-50 |
| **Desaparecen** `FORBIDDEN` y todos los fragmentos (`_SEP`, `_R`, `_COMPANY`, `_SUFFIXES`, `_PREFIXED`, `_DISTINCT`, `_VERSIONED`, `_EXTENSIONS`). `versioned_files`, `violations`, `binary_metadata`, `names_in_text` e `is_binary` conservan nombre, argumentos y salida. `sample` entra en la lista de nombres estables de `tests/test_package.py` y en `docs/consumidores.md` | Dejar `FORBIDDEN` como una función que imite a una expresión: nadie fuera la usa | RF-42, RF-45 |
| **El docstring de `rule9.py`** dice las seis formas y la regla de las palabras ordinarias, sin decir qué programa lleva qué (hoy dice «las del programa de estereográfica») | — | RF-21 |
| **Versión `v0.1.2`, compatible**: solo añade `sample()`. En `CHANGELOG.md` se dice que desaparecen los nombres internos, para el test de SupraBlock | `v0.2.0`: nada estable se rompe | RF-24, RF-45 |

### Capas y archivos

- `ogr_coreblock/testing/rule9.py`: la tabla de huellas, las formas, la normalización, la búsqueda,
  el analizador de la lista, `sample()`, el gestor de contexto interno; sin la lista de fragmentos.
  Sigue con la biblioteca estándar sola y sin Qt (RF-4, RF-35).
- `tests/test_rule9.py`: rehecho (ver «Estrategia de tests»).
- `tests/test_package.py`: `sample` en los nombres estables.
- `../Referencias/regla9-lista-privada.txt`: nueva, fuera del repositorio, creada a partir de los
  fragmentos de hoy **antes** de quitarlos, con los casos permitidos de hoy que solo existen por
  parecerse a un nombre. Se te enseña en la conversación (como en la T13 del 2026-12-06).
- `CHANGELOG.md`, `docs/consumidores.md` (la muestra para los programas), roadmap, `tasks.md`.

### Modelo de datos

La tabla de `rule9.py`: una entrada por huella con su forma, la longitud del candidato, la prioridad
y los 32 caracteres hexadecimales. Ninguna otra cosa sobre los nombres.

### Validación (RF-47)

No hay fórmulas. La referencia es la comprobación de hoy, que la propietaria aprobó (S-1):

- **Antes de quitarla**, un script fuera del repositorio (en la carpeta temporal de la sesión)
  compara la vieja y la nueva sobre: todos los archivos versionados de los tres repositorios, todos
  los blobs de la historia de los tres, los casos de `tests/test_rule9.py` de hoy y un corpus
  generado (cada nombre de la lista con mayúsculas mezcladas, con los cuatro separadores, con letras,
  cifras, puntos y caracteres de Unicode delante y detrás, con «ſ», «K», «İ», «ı» y cifras no ASCII,
  y solapes entre familias). Tolerancia: ninguna diferencia en la lista de problemas (texto citado,
  orden y número).
- **Después, para siempre**, el test de RF-51 hace lo mismo con el corpus generado: arma con la lista
  privada una expresión como la de hoy (el armado es genérico: no escribe ningún nombre) y exige los
  mismos problemas que la búsqueda por huellas. Corre donde está la lista.

### Estrategia de tests

- **Mecanismo con nombres inventados (RF-49)**, en CI: una lista inventada con una entrada de cada
  forma; cada forma casa donde debe y no donde no (límites, separadores, cifras citadas, dentro de
  otra palabra, mayúsculas, «ſ» y «K»); prioridad y solapes; en texto, en ruta, en cp1252 con `\r\n`,
  y en PNG, JPEG y PDF (los mismos de hoy, con `sample()` en lugar del nombre armado); una línea de la
  lista que no se entiende da su número; el gestor deja la tabla como estaba, también tras un fallo.
- **Palabras permitidas**: solo palabras de la geotecnia y del software («dip», «dip direction»,
  «slides», «sliding», `joint.dip`, `plane.dips`, «wedge analysis», «settings»…); los casos de hoy que
  se parecen a un nombre pasan a la lista privada.
- **`sample()`**: detectada en texto, en ruta, con otras mayúsculas y dentro de otra palabra; siempre
  la misma cadena.
- **RF-50**: número por forma y suma de control.
- **RF-51**: se omite con su motivo si no está la lista; si está: huellas = lista (y, si no, imprime
  la tabla), cada nombre detectado con lo que cita la lista, casos permitidos y encontrados, y la
  comparación con la expresión armada sobre el corpus generado.
- **Lo de siempre**: el repositorio entero pasa; ni el módulo ni el test hacen referencia (se
  comprueban a sí mismos con la búsqueda nueva).
- **Tiempos** (`TIMED`): el repositorio entero en menos de 3 s; 1 millón de caracteres sin separador
  en menos de 10 s. SupraBlock e InfraBlock se miden al validar y se apuntan.
- **Idioma y tema**: no aplica.

### Riesgos

- **El test de SupraBlock se rompe contra la rama**: usa `_R` y `_SUFFIXES`. Al terminar la tarea
  del módulo se le avisa en su petición; cambia a `sample()` y pasa su suite con `--dev-core` antes
  de etiquetar (RF-26). InfraBlock no se rompe (solo usa lo estable), pero tiene que quitar su línea
  35 por la regla 9.
- **Diferencias finas con la expresión de hoy** (Unicode, `\d`, prioridad): por eso la comparación
  sobre los tres repositorios, su historia y el corpus antes de quitarla, y la de RF-51 después.
- **La CI no ve nunca los nombres reales**: solo el mecanismo y la suma de control. Aceptado en la
  spec.
- **Si se pierde la lista privada**, las huellas siguen funcionando, pero no se pueden comprobar ni
  ampliar sin rehacerla. `../Referencias/` no se versiona: conviene que la propietaria tenga copia.
- **Las huellas de nombres cortos se adivinan probando**: fuera de alcance en la spec.
- **El texto de la muestra escrito en un archivo versionado** se señala: lo dicen el docstring de
  `sample()` y los avisos a los programas.


---

## Cambio del 2026-12-14: cada ventana se destruye con lo suyo (RF-15, RF-52)

> Estado: **aprobado (2026-12-14)** por la propietaria. Spec aprobada el mismo día, con su
> reevaluación.

Sin código. Sustituye, en «Runner de tests» de arriba, «se ocultan y borran las ventanas de primer
nivel» por «se ocultan y borran las ventanas de primer nivel **sin padre**»; el resto de aquella fila
(pyvista, procesar los borrados, no cargar Qt) no cambia.

### Dependencias (regla 10)

Ninguna dura ni blanda. Reevaluada el 2026-12-14 («Última reevaluación» de la spec). Ningún programa
llama a `cleanup_windows`: lo usa el runner entre test y test. OGR SupraBlock tiene su propia limpieza
igual (`delete_windows`) al cerrar sus programas de prueba; no choca con esta, porque después ya no
queda nada que limpiar.

### Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Qué se borra**: de `QApplication.topLevelWidgets()`, solo los que tienen `parent() is None`; a cada uno, `hide()` y `deleteLater()`, y luego `sendPostedEvents(None, DeferredDelete)` y `processEvents()`, como hoy. Qt borra cada menú, desplegable y diálogo con padre al borrar su raíz (documentación de `QObject`, «Object Trees & Ownership») | Borrar primero las raíces y después el resto, o por profundidad: descartadas en la spec | RF-15, RF-52 |
| **La lista sale de una función interna** (`_windows_to_delete()`), que `cleanup_windows` usa y el test inspecciona. Así RF-52 se comprueba sin depender de que Qt se caiga, que aquí no se ha reproducido | Comprobar solo que no queda ninguna ventana: pasaba también con la limpieza de hoy | RF-52 |
| **Sin cambio de interfaz**: `cleanup_windows` no es de la lista estable (RF-45) y conserva nombre y comportamiento visible | — | RF-45 |
| **Versión `v0.1.8`, compatible**: solo arregla. En `CHANGELOG.md`, el aviso de SupraBlock y que no se reprodujo aquí | — | RF-24 |

### Capas y archivos

- `ogr_coreblock/testing/_suite.py`: `_windows_to_delete()` y `cleanup_windows` con ella. Sigue sin
  importar Qt si el test no lo cargó (RF-35).
- `tests/test_runner.py`: el archivo de prueba `test_windows.py` deja además lo que dio el aviso (ver
  «Estrategia de tests»).
- `tests/test_ui_testing_cleanup.py`, nuevo: la limpieza llamada directamente, en el mismo proceso.
- `CHANGELOG.md`, `ogr_coreblock/__init__.py` (versión), roadmap, `tasks.md`, y la respuesta en el
  archivo del aviso en la carpeta de prompts.

### Modelo de datos

No aplica.

### Validación

No hay fórmulas. La referencia es el comportamiento de Qt documentado (los hijos se borran con su
padre) y el aviso de OGR SupraBlock con sus medidas. La caída no se reprodujo aquí, así que no se usa
como test.

### Estrategia de tests

- **RF-52, en el mismo proceso** (`test_ui_testing_cleanup.py`): dos ventanas principales, una con una
  barra de herramientas que no cabe dentro de una página (para que exista su menú de lo que no cabe),
  una barra de menús y un desplegable abierto una vez, y un diálogo con una de ellas como padre; una
  ventana sin padre escondida. `_windows_to_delete()` da solo las que no tienen padre (las dos
  principales y la escondida), y ningún menú; antes de limpiar, la lista completa de Qt sí tiene
  menús con padre (prueba de que el caso existe). Tras `cleanup_windows()` no queda ninguna ventana y
  se emitió `destroyed` de cada menú, del diálogo y de cada ventana.
- **RF-15, en los dos modos** (`test_runner.py`): el `test_windows.py` de prueba deja además la barra
  que no cabe y el diálogo con padre; el test siguiente no encuentra ninguna ventana.
- **Sin Qt**: la limpieza no carga Qt si el test no lo cargó (ya lo prueba RF-35).
- **Tiempos e idioma**: no aplica.

### Riesgos

- **La caída no se reprodujo aquí**: el test asegura el orden y lo que se borra, no la caída. Que
  desaparezca lo confirma la suite de OGR SupraBlock cuando quite su `delete_windows` (lo decide su
  sesión) y la de OGR InfraBlock al subir la etiqueta.
- **Una ventana sin padre que Qt no da como de primer nivel**: no existe; un widget sin padre es
  siempre una ventana.
