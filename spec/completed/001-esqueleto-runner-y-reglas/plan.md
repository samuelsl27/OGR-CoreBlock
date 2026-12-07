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
| `ogr-gui` se instala desde su repositorio **público** por etiqueta: la CI no necesita credenciales para él. El repositorio de OGR-CoreBlock es privado (minutos de Actions limitados; macOS cuenta ×10) **(S-8)** | — | RF-18 |
| La vista 3D sin GPU en la CI se decide en la spec 015; la 001 solo deja el mecanismo para omitir con motivo **(S-2)** | Instalar ya renderizado por software: no hay ningún test 3D que lo necesite | RF-16, RF-18 |

### Regla 9

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| Lista de archivos: `git ls-files` desde la raíz; sin git, el árbol de trabajo sin `.git`, `.venv`, `build`, `dist`, `*.egg-info` ni cachés, y lo dice | Siempre el árbol: miraría el `.venv` y lo no versionado | RF-20, casos límite |
| Los nombres prohibidos se arman **en el test a partir de fragmentos**, como en OGR-GUI; ni la spec, ni el plan, ni ningún otro archivo los escriben. La lista la aprueba la propietaria **fuera del repositorio** (en la conversación o en `../../Promps/`) **(S-1)** | Escribirlos en la spec para aprobarlos: la spec es un archivo versionado y la regla 9 la cubre | RF-20, RF-21 |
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
