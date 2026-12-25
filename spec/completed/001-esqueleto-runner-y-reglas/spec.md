# Spec 001 — Esqueleto del paquete, runner de tests y reglas del repositorio

> Estado: hecha (2026-12-06), validada con la suite y la CI de la PR #1. La
> instalación por etiqueta se comprueba con la `v0.1.0`.
>
> Cambio del 2026-12-07 (RF-32 a RF-45, las piezas de prueba dentro del paquete, con el
> montaje del runner de la suite): **hecho** (2026-12-07), validado con la suite
> (`tasks.md`, «Validación del cambio»). Llega con la `v0.1.0`.
>
> Cambio del 2026-12-08 (RF-21, RF-42 y RF-45 cambiados, RF-47 a RF-51 nuevos: la lista de la
> regla 9 como huellas, sin nombres ni trozos de nombres): **hecho** (2026-12-08), validado con la
> suite y la integración continua de la PR #25 (`tasks.md`, «Validación del cambio (2026-12-08,
> T43)»). Publicado en la `v0.1.2` (2026-12-08), con las suites de los dos programas en verde.
>
> Cambio del 2026-12-14 (RF-15 cambiado, RF-52 nuevo: la limpieza de ventanas destruye cada ventana
> con lo suyo, sin borrar antes sus menús): **hecho** (2026-12-14), validado con la suite y la
> integración continua de la PR #50 (`tasks.md`, «Validación del cambio (2026-12-14, T47)»).
> Publicado en la `v0.1.8` (2026-12-14).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 1 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| — | — | — | Ninguna: es la primera de su repositorio |

La necesitan (dependencia dura): C-002, C-005, C-010, C-012, I-001, S-001. El cambio del
2026-12-07 (RF-32 a RF-45) es además dependencia dura de los RF-1 (runner) y RF-2 (regla 9) de S-001
y de I-001. Las dependencias de esta spec no cambian: ninguna.
El cambio del 2026-12-08 (RF-47 a RF-51) lo piden S-001 e I-001 para sus tests de la regla 9; no es
dependencia dura de nada que esté por hacer: los dos programas ya la usan y cambian su test cuando
llegue la etiqueta.
El cambio del 2026-12-14 (RF-15, RF-52) es un aviso de OGR SupraBlock; no cambia las dependencias de
esta spec ni las de quien la necesita. OGR SupraBlock ya lo evita en su propia suite; OGR InfraBlock
lo recibe al subir la etiqueta.

Última reevaluación: 2026-12-06, con `/sdd-clarify`. Sin dependencias; contrastada con el código
de hoy (solo `ogr_coreblock/__init__.py` y `pyproject.toml`), con OGR Data (runner de su spec 035)
y con OGR-GUI `v0.2.0` (público; su runner viene de `ogr_core`, que aquí no se puede usar).
Decisiones de la propietaria del mismo día en «Dudas abiertas» (S-1 a S-10 del plan).
Reevaluada otra vez el 2026-12-07, con `/sdd-clarify`, para el cambio de RF-32 a RF-45: contrastada
con `tests/_runner.py`, `tests/_suite.py`, `tests/test_rule9.py`, `tests/test_license.py`,
`tests/test_layers.py` y `tests/test_package.py` de hoy, y con los `tests/_runner.py`,
`tests/_shared.py` y `tests/test_rules.py` de OGR SupraBlock y OGR InfraBlock. Lo que salió está en
«Cambio 2026-12-07: las piezas de prueba dentro del paquete».
Reevaluada otra vez el 2026-12-08, con `/sdd-clarify`, para el cambio de RF-47 a RF-51: contrastada
con `ogr_coreblock/testing/rule9.py` y `tests/test_rule9.py` de hoy, con los `tests/test_rules.py`
de OGR SupraBlock y OGR InfraBlock, con las etiquetas (`v0.1.1` la última) y con los archivos de los
tres repositorios. Lo que salió está en «Decisiones de la reevaluación del 2026-12-08».
Reevaluada otra vez el 2026-12-14 para el cambio de RF-15 y RF-52: contrastada con
`cleanup_windows` de `ogr_coreblock/testing/_suite.py`, con su test en `tests/test_runner.py` y con
`delete_windows` de `tests/_gui.py` de OGR SupraBlock, que ya hace lo que pide el cambio. Sin
dependencias nuevas.

## Contexto y objetivo

OGR-CoreBlock es el núcleo que comparten los dos programas de bloques rígidos de la suite: OGR
SupraBlock (taludes) y OGR InfraBlock (excavaciones subterráneas). Antes de escribir una sola línea
de cálculo hace falta el esqueleto: un paquete instalable que los dos programas fijen por etiqueta,
un runner de tests propio como el de OGR Data (su spec 035: en paralelo por defecto y en serie cada
100 commits), la integración continua, la regla 9 comprobada por un test sobre todo archivo
versionado, la cabecera de licencia en cada archivo de código y la tabla de quién usa qué versión.

Decisiones ya tomadas por la propietaria (2026-12-06) que esta spec convierte en comprobaciones:
OGR-CoreBlock **no depende de ogr-core** (independiente, como OGR Data); la apariencia común viene
de OGR-GUI (`ogr-gui`, paquete `ogr_ui`) y solo entra con el extra de interfaz; todo en Python con
PySide6, NumPy, SciPy y VTK (ADR-0001, opción A); la interfaz pública trabaja por lotes (arrays de
muestras) para que el probabilístico sea vectorizable y el lenguaje interior pueda cambiar sin tocar
a los programas (ADR-0001, «Consecuencias»).

## Usuarios / actores

- La propietaria y los agentes que implementan las specs y pasan la suite como puerta de cada tarea.
- OGR SupraBlock y OGR InfraBlock, que instalan el núcleo por etiqueta y necesitan saber qué cambió.
- La integración continua del repositorio.

## Historias de usuario

- H1: Como programa de la suite quiero instalar el núcleo por una etiqueta `vX.Y.Z` y sin interfaz
  gráfica para usarlo desde mi capa de cálculo, mi API y mi servidor MCP.
- H2: Como programa quiero instalar las piezas de interfaz de bloques solo cuando las pido, con
  OGR-GUI y VTK, para no arrastrar Qt a mis tests de cálculo.
- H3: Como quien implementa una tarea quiero pasar la suite entera en minutos, en paralelo, y que de
  vez en cuando corra en serie sin que nadie lo recuerde.
- H4: Como propietaria quiero que ningún archivo versionado nombre al fabricante del programa de
  referencia ni a sus programas, y que un test lo impida.
- H5: Como propietaria quiero ver en una tabla qué etiqueta fija cada programa, para saber quién se
  queda atrás.

## Requisitos funcionales (EARS)

Paquete y capas:

- **RF-1** (ubicuo): EL SISTEMA se distribuirá como `ogr-coreblock`, con el paquete importable
  `ogr_coreblock`, instalable desde su repositorio git por etiqueta.
- **RF-2** (ubicuo): EL SISTEMA, instalado sin extras, no requerirá ni importará PySide6, VTK,
  pyvista, pyvistaqt, `ogr_ui`, matplotlib ni qtawesome (las dos últimas solo llegan con el extra
  `[gui]`; decisión S-5 del 2026-12-06).
- **RF-3** (opcional): DONDE se instale el extra `[gui]`, EL SISTEMA hará utilizable el subpaquete
  `ogr_coreblock.ui` instalando sus dependencias de interfaz (PySide6, pyvista, pyvistaqt, ogr-gui).
  El subpaquete viaja siempre en el paquete; sin el extra, importarlo falla con un mensaje que dice
  cómo instalarlo (decisión S-4 del 2026-12-06).
- **RF-4** (no deseado): SI un módulo fuera de `ogr_coreblock.ui` importa Qt, VTK u `ogr_ui`,
  ENTONCES un test de capas fallará nombrando el módulo y la importación.
- **RF-5** (no deseado): SI algún archivo del paquete o sus dependencias declaradas (las del núcleo
  y las de cada extra) nombran `ogr-core` u `ogr_core` como palabra entera, ENTONCES un test fallará
  (decisión de independencia del 2026-12-06). `ogr_coreblock` no cuenta: el nombre sigue.
- **RF-6** (ubicuo): EL SISTEMA expondrá su versión como `ogr_coreblock.__version__`, igual a la de
  sus metadatos de paquete, y un test lo comprobará.
- **RF-7** (ubicuo): EL SISTEMA declarará su interfaz pública en un único lugar, y un test
  comprobará que todo lo declarado existe y que cada función de cálculo declarada acepta lotes (un
  array de N casos) y devuelve arrays de N resultados.

Runner de tests:

- **RF-8** (ubicuo): EL SISTEMA tendrá un runner propio (`python tests/_runner.py`), sin pytest, que
  descubrirá los archivos `tests/test_*.py` y correrá sus tests.
- **RF-9** (ubicuo): EL SISTEMA correrá la suite por defecto en paralelo, cada archivo de test en su
  propio proceso, con tantos procesos como la mitad de los procesadores lógicos (al menos uno y como
  mucho tantos como archivos), reducidos en la proporción en que el procesador ya esté ocupado al
  empezar, y dirá cuántos usa y por qué.
- **RF-10** (opcional): DONDE quien la lance pida `--serial`, `--parallel` o `-j N`, EL SISTEMA
  correrá en serie en un solo proceso, en paralelo aunque toque la serie, o con N procesos.
- **RF-11** (evento): CUANDO una corrida en serie de la suite entera termine sin fallos, EL SISTEMA
  recordará en ese equipo, sin versionarlo, el commit en que se hizo.
- **RF-12** (evento): CUANDO se lance la suite sin elegir modo y hayan pasado 100 commits o más desde
  la última corrida en serie sin fallos recordada (o no haya ninguna), EL SISTEMA correrá en serie y
  dirá por qué.
- **RF-13** (ubicuo): EL SISTEMA dará el mismo informe en paralelo que en serie: una línea por test
  con su resultado y `archivo::test`, el total «Passed: N  Failed: M  Skipped: K», el detalle de
  cada fallo, el modo, la duración, y el código de salida 0 sin fallos y 1 con alguno.
- **RF-14** (no deseado): SI un proceso termina antes de acabar sus tests, ENTONCES EL SISTEMA lo
  contará como fallo y dirá el archivo, el último test que empezó y su salida de error.
- **RF-27** (no deseado): SI un proceso acaba todos sus tests y sale después con un código anómalo,
  ENTONCES EL SISTEMA lo dirá como aviso, con el archivo y su salida de error, sin contarlo como fallo (decisión S-7 del
  2026-12-06).
- **RF-15** (evento): CUANDO termine un test de interfaz, pase o falle, EL SISTEMA cerrará y
  destruirá las ventanas que haya dejado abiertas antes del siguiente, empezando solo por las que no
  pertenecen a otra ventana, para que cada una se lleve consigo sus menús y emergentes (cambiado el
  2026-12-14).
- **RF-52** (no deseado): SI una ventana que dejó un test tiene menús o emergentes suyos (los de su
  barra de menús, la lista de un desplegable, el menú de una barra de herramientas que no cabe),
  ENTONCES EL SISTEMA no los destruirá por su cuenta ni antes que su ventana.
- **RF-16** (no deseado): SI el extra `[gui]` no está instalado, ENTONCES EL SISTEMA marcará los
  tests de interfaz (los archivos `test_ui_*.py` de la carpeta de tests) como omitidos con ese
  motivo y los módulos que faltan, sin contarlos como pasados.
- **RF-17** (ubicuo): EL SISTEMA correrá los tests de interfaz sin pantalla, sin bloquear (ningún
  diálogo modal esperando) y sin escribir en los ajustes del usuario.
- **RF-29** (ubicuo): EL SISTEMA permitirá declarar, en su archivo, qué tests miden tiempos (los de
  «Rendimiento» de cada spec), sin depender de su nombre.
- **RF-30** (evento): CUANDO la suite tenga tests de tiempos, EL SISTEMA los correrá después de todos
  los demás, en un solo proceso y sin ningún otro test en marcha, también en paralelo, y dirá en la
  línea del modo cuántos son y que van al final; su resultado entra en el mismo informe (RF-13).
- **RF-31** (no deseado): SI un archivo declara como test de tiempos uno que no existe, ENTONCES EL
  SISTEMA lo contará como fallo, con el archivo y el nombre.
- **RF-46** (opcional): DONDE quien lance la corrida pida `--skip-timed`, EL SISTEMA no correrá los
  tests de tiempos y los contará como omitidos, cada uno con el motivo de que sus tiempos son los del
  PC de desarrollo, y lo dirá en la línea del modo (cambio del 2026-12-07).

Integración continua:

- **RF-18** (evento): CUANDO se empuje a `main` o se abra una petición de cambios, EL SISTEMA correrá
  la suite entera con el extra `[gui]` en Linux y Windows con Python 3.11, 3.12 y 3.13, con los tests
  de tiempos omitidos (RF-46; cambio del 2026-12-07). macOS, solo a mano (RF-53; cambio del
  2026-12-16).
- **RF-19** (evento): CUANDO corra la integración continua, EL SISTEMA correrá además los tests del
  núcleo en un entorno sin el extra `[gui]`, para demostrar RF-2.

Regla 9:

- **RF-20** (ubicuo): EL SISTEMA tendrá un test que recorra todo archivo versionado (contenido de
  texto, nombre y ruta) y falle ante el nombre de la empresa del programa de referencia, de
  cualquiera de sus programas o de sus extensiones de fichero propias, sin distinguir mayúsculas,
  diciendo archivo, línea y nombre encontrado. Las palabras ordinarias de la geotecnia que coinciden
  con el nombre de un programa («dip», «dips», «slide», «slides», «sliding»…) están permitidas en
  cualquier forma (decisión de la propietaria del 2026-12-06): el test busca los nombres
  compuestos que solo designan productos (con la marca, la versión o el prefijo del fabricante) y
  las extensiones.
- **RF-21** (ubicuo): EL SISTEMA guardará la lista solo como huellas de una sola dirección de los
  nombres, de modo que ningún archivo versionado los contenga ni haga referencia explícita a ellos, y
  ninguno necesite excepciones (cambio del 2026-12-08; antes: «construirá los nombres a partir de
  fragmentos»). Es referencia explícita un nombre escrito entero, en trozos que se unen para
  formarlo, o una descripción que señale un programa concreto (qué programa usa qué extensión, cuál
  lleva qué versión). No lo es una palabra ordinaria de la geotecnia o del software («dip», «dip
  direction», «slide», «sliding», «wedge», «phase», «settle», «data», «support», «settings»…), que se
  puede escribir en cualquier forma aunque coincida con una parte del nombre de un programa
  (decisión de la propietaria del 2026-12-08, que confirma la del 2026-12-06).
- **RF-22** (no deseado): SI un archivo versionado es binario (imagen, PDF), ENTONCES EL SISTEMA
  comprobará su nombre y ruta y, si es una imagen o un PDF, también sus metadatos de texto.
- **RF-28** (no deseado): SI un PDF guarda sus metadatos con una compresión que el test no sabe
  leer, ENTONCES EL SISTEMA lo dirá como aviso con el archivo, no lo dará por bueno en silencio (decisión S-9 del 2026-12-06).

Regla 9 sin nombres en el código (cambio del 2026-12-08):

- **RF-47** (ubicuo): EL SISTEMA detectará con las huellas exactamente lo mismo que con la lista de
  fragmentos del 2026-12-07: los mismos problemas, con el mismo archivo, la misma línea y el mismo
  texto citado, en las tres familias, con los separadores entre las dos mitades del nombre de la
  empresa, los nombres dentro de otra palabra o de una ruta, los mismos límites de palabra y las
  mismas equivalencias de mayúsculas que hoy (también las de Unicode, como «ſ» por «s»); y dejará
  pasar las palabras ordinarias de la geotecnia (RF-20, RF-21).
- **RF-48** (ubicuo): EL SISTEMA dará en `ogr_coreblock.testing.rule9` una muestra pública,
  `sample()`, que devuelve siempre la misma cadena: un nombre inventado, que no es de la empresa, de
  ningún programa ni una palabra de la geotecnia, y que la comprobación trata como prohibido por el
  mismo camino que los reales, con cualquier mayúscula, dentro de otra palabra, en texto, en rutas y
  en metadatos de binarios.
- **RF-49** (ubicuo): EL SISTEMA probará cada familia de RF-20, los separadores, los nombres dentro de
  otra palabra y los límites de palabra con nombres inventados que entran por el mismo camino que los
  reales, por una vía interna de los tests que se deshace al acabar cada uno (regla 5); los tests
  versionados no harán ninguna referencia explícita (RF-21) y solo escribirán, como permitidas,
  palabras ordinarias de la geotecnia. Los casos permitidos que existen solo porque se parecen a un
  nombre real van a la lista privada (RF-51).
- **RF-50** (ubicuo): EL SISTEMA tendrá un test que falle si cambia la lista de huellas sin querer:
  cuántas hay en cada familia y una suma de control de todas. Un cambio querido de la lista lo
  aprueba la propietaria y cambia, en el mismo commit, las huellas y ese test, con la lista privada
  ya corregida y el test de RF-51 en verde.
- **RF-51** (opcional): DONDE exista la lista privada en `../Referencias/` (fuera del repositorio,
  nunca versionada ni publicada, mantenida por la propietaria), EL SISTEMA tendrá un test que
  compruebe que las huellas son exactamente las de esa lista, que cada nombre de ella se detecta en
  texto y en ruta con el texto citado que apunte la lista, y que los casos permitidos que allí se
  apunten pasan; donde no exista (la integración continua, otro clon), lo omitirá con su motivo. La
  lista dice de cada línea si es un nombre (con su familia) o un caso permitido, admite comentarios
  y líneas en blanco, y una línea que no se entiende hace fallar el test diciendo su número.

Piezas de prueba para los programas (cambio del 2026-12-07; el mismo montaje que
`ogr_core.testing.runner` en OGR-Core, OGR Slip2D, OGR FEM2D y OGR-GUI):

- **RF-32** (ubicuo): EL SISTEMA distribuirá el runner de RF-8 a RF-17, RF-27 y RF-29 a RF-31 dentro
  de su paquete instalado, como `ogr_coreblock.testing.runner`, para que cada repositorio lo use
  desde un `tests/_runner.py` fino que solo dice lo suyo y llama a `cli(carpeta de tests, argv,
  **configuración)`, que devuelve el código de salida; `main(carpeta de tests, ...)` hace lo mismo
  para un test que quiera lanzar una corrida.
- **RF-33** (ubicuo): EL SISTEMA aceptará como configuración del repositorio sus paquetes propios
  (`own`), los compartidos y la versión que fija de cada uno (`shared`, `pinned`), el nombre de sus
  registros (`label`), cada cuántos commits toca la serie (`serial_every`, 100 si no lo dice), las
  variables de entorno que reciben una carpeta vacía propia en cada proceso (`run_folders`;
  `OGR_SETTINGS_DIR` siempre) y lo que el programa añade antes de la corrida, antes de cada archivo y
  al terminar (`hooks`).
- **RF-34** (ubicuo): EL SISTEMA arrancará cada proceso de la corrida en paralelo por el
  `tests/_runner.py` del repositorio que la lanzó, de modo que cada proceso reciba su configuración y
  sus `hooks`.
- **RF-35** (ubicuo): EL SISTEMA no importará Qt, VTK ni `ogr_ui` desde `ogr_coreblock.testing`:
  cerrará ventanas y bloqueará diálogos modales (RF-15, RF-17) solo cuando un test haya cargado Qt,
  y lo propio de cada programa llega por sus `hooks`. RF-2 y RF-4 valen para `testing` sin
  excepción, y el test de capas lo comprueba.
- **RF-36** (ubicuo): EL SISTEMA abrirá cada corrida con una línea `tree:` que nombra la carpeta donde
  resuelven los paquetes propios del repositorio y una línea `shared:` por paquete compartido, con su
  ruta, su commit y su versión.
- **RF-37** (no deseado): SI un paquete propio resuelve fuera del repositorio, o un compartido no
  tiene la versión que fija el repositorio, ENTONCES EL SISTEMA no correrá ningún test, dirá cuál,
  dónde y qué versión, y saldrá con el código 2.
- **RF-38** (opcional): DONDE quien lance la corrida pida `--dev-core`, EL SISTEMA aceptará el
  compartido con la versión que tenga, la nombrará junto a la fijada y dirá `DEV CORE` antes y
  después de los totales, porque esa corrida no vale como evidencia de una versión.
- **RF-39** (evento): CUANDO una corrida en serie de la suite entera termine sin fallos, EL SISTEMA
  guardará su registro (RF-11) en la carpeta de git del clon que contiene la carpeta de tests, con el
  nombre de su `label`; el de este repositorio (`ogr-coreblock`) conserva el nombre de hoy, y un
  registro que no sepa leer cuenta como ninguno (RF-12).
- **RF-40** (ubicuo): EL SISTEMA dejará `tests/_runner.py` de este repositorio como un envoltorio de
  RF-32, con su paquete propio y sin compartidos, los mismos argumentos (RF-10) y el mismo informe
  (RF-13) que hoy.
- **RF-41** (ubicuo): EL SISTEMA dará la comprobación de la regla 9 (RF-20 a RF-22 y RF-28) en
  `ogr_coreblock.testing.rule9`, como funciones que sirven para la raíz de cualquier repositorio: la
  lista de sus archivos versionados (`versioned_files(root)`), los problemas y avisos de una lista de
  archivos (`violations(root, files, metadata)`) y los metadatos de texto de una imagen o un PDF
  (`binary_metadata(path, data)`). Sin el tercer argumento, `violations` mira los binarios solo por
  su nombre y su ruta.
- **RF-42** (ubicuo): EL SISTEMA tendrá la lista de nombres de la regla 9 en un solo lugar, ese
  módulo del paquete, guardada como huellas (RF-21; cambio del 2026-12-08) para los tres repositorios
  (decisión S-1), y el test de la regla 9 de este repositorio usará esas funciones sobre sus propios archivos.
- **RF-43** (ubicuo): EL SISTEMA dará la comprobación de la cabecera de RF-23 como
  `ogr_coreblock.testing.header.header_problems(root, files)`, que nombra cada archivo Python o YAML
  de `.github/` que no empiece por las dos líneas (la misma regla que ya copian los dos programas), y
  el test de RF-23 de este repositorio la usará.
- **RF-44** (no deseado): SI un archivo que necesita la cabecera no se lee como UTF-8 o empieza con
  la marca de orden de bytes, ENTONCES EL SISTEMA lo nombrará con ese motivo, sin detenerse en una
  excepción.
- **RF-45** (ubicuo): EL SISTEMA tratará como interfaz estable para los repositorios que fijan el
  núcleo `runner.cli`, `runner.main`, `runner.Hooks`, `runner.pinned_from_pyproject` (la versión que
  fija un `pyproject.toml`), las claves de RF-33, las opciones `--serial`, `--parallel`, `-j`,
  `--dev-core` y `--skip-timed`, la línea de totales «Passed: N  Failed: M  Skipped: K», los códigos de salida 0, 1 y
  2, las tres funciones de RF-41, la de RF-43 y `sample()` de RF-48 (cambio del 2026-12-08): un cambio incompatible sigue la regla 5 de «Un núcleo
  y dos programas». El resto del informe y de los módulos es interno. `testing` no entra en la tabla
  de cálculo de RF-7 ni trabaja por lotes, y la regla 3 de `AGENTS.md` lo dirá.

Licencia y versiones:

- **RF-23** (ubicuo): EL SISTEMA empezará cada archivo Python versionado, y cada archivo YAML de la
  integración continua, con estas dos líneas, y un test lo comprobará (decisión S-3 del 2026-12-06;
  sin la universidad desde el cambio del 2026-12-25;
  la regla 4 de `AGENTS.md` se corrige para mostrarlas):
  `# SPDX-License-Identifier: AGPL-3.0-or-later`
  `# Copyright (C) 2026 Samuel Sáez López`
- **RF-24** (ubicuo): EL SISTEMA publicará cada versión como una etiqueta `vX.Y.Z` con su entrada
  en el registro de cambios (`CHANGELOG.md`), que dirá si rompe la interfaz pública (mientras X sea 0, un cambio que
  rompe sube Y; uno que no rompe sube Z).
- **RF-25** (ubicuo): EL SISTEMA mantendrá `docs/consumidores.md` (ya creado con los dos
  programas) con las columnas Programa | Repositorio | Fija | Desde | Suite, como la de OGR-GUI, y
  dirá cómo se pide y se adopta un cambio (`AGENTS.md`, «Un núcleo y dos programas»).
- **RF-26** (evento): CUANDO se vaya a etiquetar una versión y exista algún programa que fije el
  núcleo, EL SISTEMA exigirá, como paso de la lista de publicación (`docs/publicar.md`), la suite entera de cada programa
  en verde contra el commit que se etiqueta.

## Requisitos no funcionales

- **Tiempo**: la suite entera en paralelo, en el PC de desarrollo, en menos de 5 minutos; el tiempo
  en serie se mide al validar y se apunta en `AGENTS.md`.
- **Tiempo de la regla 9** (cambio del 2026-12-08): la comprobación sobre todos los archivos
  versionados de cada uno de los tres repositorios, en menos de 3 s en el PC de desarrollo (hoy, con
  la lista de fragmentos, 0,7 s sobre los 268 archivos y 2,9 millones de caracteres de este; los
  otros dos tienen 0,9 y 1,1 millones); y un texto de 1 millón de caracteres sin un solo separador,
  el peor caso, en menos de 10 s (un prototipo tarda 4,6 s).
- **Aislamiento**: cada proceso de test escribe sus ajustes en un directorio temporal propio; lo que
  recuerda RF-11 no se versiona.
- Python 3.11 o posterior; sin red ni telemetría en los tests; sin pytest.
- Licencia AGPL-3.0-or-later, como el resto de la suite.
- El material de `../Referencias/` (y el de los otros dos repositorios de bloques) nunca se
  versiona aquí; los tests de validación citan sus casos por número, no copian su texto.

## UX

No toca la interfaz de usuario. Los mensajes del runner y de los tests de reglas dicen qué falló,
dónde y cómo seguir (guía de interfaz, `spec/constitution/guia-de-interfaz.md`, «Mensaje»):

- [x] Cada fallo nombra el archivo y la línea, o el test y el proceso.
- [x] El modo de corrida y su motivo se dicen una vez, al empezar.

## Casos límite

- Repositorio sin git o sin historia: el runner corre en paralelo y lo dice; el test de la regla 9
  recorre el árbol de trabajo si no puede pedir la lista de archivos versionados.
- Un nombre prohibido dentro de otra palabra o en una ruta (una carpeta copiada de referencias).
- Nombres en mayúsculas, con guiones o con espacios intercalados de la forma en que los escriben sus
  autores (p. ej. con mayúscula interior).
- Archivos con codificación distinta de UTF-8 y finales de línea de Windows.
- Ningún test descubierto: la suite falla, no pasa en vacío.
- El paquete sin instalar: el test de la versión (RF-6) falla diciendo cómo instalarlo.
- macOS, donde el runner no mide la ocupación del procesador: usa la mitad de los lógicos y lo dice.
- La interfaz pública todavía vacía (RF-7): el mecanismo se demuestra con una tabla de prueba.
- Equipo con un solo procesador lógico, o ya ocupado al 100 %.
- Un archivo con todos sus tests de tiempos (no queda nada para la fase en paralelo), y una suite sin
  ninguno (no hay fase final).
- Un test de tiempos que falla o mata su proceso: se informa como cualquier otro (RF-13, RF-14).
- El runner del paquete lanzado desde otro clon de git: la serie se cuenta y se recuerda en ese
  clon, con su `label`, nunca en el del núcleo ni en el paquete instalado (RF-39). Los dos programas
  ya tienen un registro con el nombre del núcleo, de sus corridas con `--dev-core`: con su propio
  `label` empiezan la cuenta de cero, una vez.
- Una carpeta de tests vacía o que no existe: ningún test descubierto, la suite falla y dice qué
  carpeta buscó.
- Un programa sin el extra `[gui]`: sus `test_ui_*.py` se omiten con su motivo (RF-16);
  `ogr_coreblock.testing` se importa igual (RF-35).
- Un test que importa Qt dentro de su propia función y abre un diálogo modal: falla en vez de
  esperar, igual que si lo hubiera importado al cargar el archivo (RF-17, RF-35).
- Una ventana con una barra de herramientas más ancha que ella, con su menú de lo que no cabe ya
  creado, junto a otras ventanas y a diálogos que tienen una de ellas como padre: al limpiar no queda
  ninguna, y los menús y diálogos desaparecen con su ventana (RF-15, RF-52).
- Una ventana que el test escondió sin cerrarla, o un emergente que el test cerró: se limpian igual,
  sin error (RF-15).
- Un `pip install -e .` de otro clon que responde por un paquete propio: la corrida se niega y lo
  dice (RF-37), en vez de medir otro árbol.
- `--dev-core` antes de la primera etiqueta: el árbol del núcleo dice `0.0.0` y el programa fija la
  `v0.1.0`; se acepta y se nombran las dos (RF-38).
- `--dev-core` en un repositorio sin compartidos (este): no hay nada que aceptar, y lo dice.
- Un `pyproject.toml` que no fija el compartido por etiqueta ni por versión exacta: el envoltorio no
  tiene contra qué comprobar y lo dice.
- Un nombre prohibido escrito con mayúsculas interiores, pegado a su versión, con un separador entre
  las dos mitades de la empresa o dentro de otra palabra: el problema lo nombra tal como está escrito
  en el archivo (RF-47).
- La muestra de RF-48 escrita en un archivo versionado: es un problema, como cualquier nombre.
- La lista en claro de `../Referencias/` con un nombre que las huellas no detectan, o huellas que no
  salen de ningún nombre de la lista: el test de RF-51 falla diciendo cuál, solo en el PC de la
  propietaria.
- Una huella añadida, quitada o cambiada en el módulo: falla el test de RF-50, aunque no exista la
  lista en claro.
- La lista privada copiada por error dentro del repositorio: la comprobación la señala, nombre a
  nombre, como cualquier archivo versionado.
- Un nombre escrito con letras de Unicode que hoy cuentan como su mayúscula o minúscula ASCII
  («ſ», el signo Kelvin): se detecta igual que hoy (RF-47).

## Fuera de alcance

- Cualquier cálculo (specs 002–013) y cualquier pieza de interfaz (014–016).
- Publicar en PyPI y construir ruedas binarias; un núcleo en otro lenguaje (ADR-0001: solo se
  reabre con medidas).
- La historia de git anterior a la regla, y los mensajes de commit (decisión S-10 del 2026-12-06).
- La vista 3D en la integración continua: se decide en la spec 015 (decisión S-2 del 2026-12-06).
- Lo que `ogr_core.testing` tiene y C-001 no pide: la comprobación de fugas de estado entre archivos
  (`leaks`), la selección por fragmento, `-k`, `--list` y `--fast` con su lista de lentos, la corrida
  por trozos y la imitación de pytest. Si hacen falta, son otra spec.
- Las comprobaciones de interfaz (`tr()`, menús): son de OGR-GUI (`ogr_ui.testing`).
- Que las huellas sean secretas (cambio del 2026-12-08): esconden los nombres a la vista y a los
  buscadores, pero quien ya sospeche un nombre puede calcular su huella y confirmarlo, y los cortos se
  adivinan probando. Lo que se pide es que no se puedan leer.
- Reescribir la historia de git de este repositorio para quitar los fragmentos de antes del
  2026-12-08: lo decide la propietaria aparte (exige recrear el repositorio en GitHub por las
  referencias de las PR).
- Los tests de la regla 9 de OGR SupraBlock y OGR InfraBlock: cada programa cambia el suyo a
  `sample()` (RF-48).

## Criterios de finalización

- [ ] `pip install` por etiqueta funciona sin extras y con `[gui]`, en un entorno limpio.
- [x] Todos los RF con su test en verde; la suite entera en verde en los dos modos.
- [x] El test de la regla 9 falla ante un archivo de prueba con un nombre prohibido y pasa sin él.
- [x] La integración continua en verde en las combinaciones de RF-18 y RF-19 (PR #1).
- [x] `docs/consumidores.md` con la columna «Desde» y el procedimiento de cambio; `AGENTS.md`
      con los dos modos de la suite y los tiempos medidos.
- [ ] Primera etiqueta `v0.1.0` cuando lo pida el roadmap (no con esta spec sola).

## Cambio 2026-12-07: los tests de tiempos, al final y solos (RF-29 a RF-31)

[DECIDIDO 2026-12-07, propietaria: RF-29 a RF-31 aprobados tal como están.] Motivo, medido: el test de rendimiento de la
spec 005 (10⁶ resistencias en menos de 0,2 s) tarda 0,137 s con la máquina libre, pero con la suite
corriendo en paralelo su mediana sube a 0,17 s y su máximo a 0,19 s, y su tiempo de CPU sube igual
que el de reloj: no espera turno, compite por memoria y frecuencia con los procesos vecinos. Desde que
la spec 008 añadió su test de rendimiento (unos 30 MB por llamada), el de la 005 ha fallado en 4 de
unas 9 corridas en paralelo y en ninguna en serie ni en la integración continua (un proceso). Los
tests de tiempos miden la máquina además del código cuando comparten el procesador.

- Se declaran en su archivo, no por el nombre: hoy son 10 en 7 archivos, y no todos dicen «in less
  than».
- Corren al final en un solo proceso para que ninguno moleste a otro; en serie el orden también cambia
  (al final), para que los dos modos den lo mismo.
- Alternativas descartadas: subir los límites (cambiaría las specs y el código ya cumple), medir
  tiempo de CPU (también sube con la carga, medido), repetir más veces la medida (lo hace más raro,
  no lo quita, y alarga la suite).

## Cambio 2026-12-07: las piezas de prueba dentro del paquete (RF-32 a RF-45)

[DECIDIDO 2026-12-07, propietaria: RF-32 a RF-45 aprobados tal como están. Antes había aprobado una
primera versión (RF-32 a RF-39), delegado las dudas de la reevaluación y pedido seguir el montaje de
OGR-Core, OGR Slip2D y OGR FEM2D; esta es la versión rehecha.] Petición de OGR SupraBlock del 2026-12-07
(`../../Promps/2026_12_07_suprablock_pide_runner_y_regla9.md`), que OGR InfraBlock necesita igual: el
runner y la regla 9 viven hoy en `tests/`, fuera del paquete instalado, así que un programa solo
podría copiarlos, y dos copias del runner o de la lista de la regla 9 acaban diciendo cosas distintas
(principio 4 de la constitución, «lo común, una vez»).

- **El montaje es el de la suite.** `ogr_core.testing.runner` (que aquí no se puede usar,
  independencia del 2026-12-06) vive en el núcleo; cada repositorio tiene un `tests/_runner.py` fino
  que dice lo suyo (`own`, `shared`, `pinned`, `hooks`, `run_folders`, `label`, `serial_every`) y
  llama a `runner.cli(_TESTS, **config())`; los procesos hijos entran por ese envoltorio; las líneas
  `tree:` y `shared:`, la negativa ante otra versión y `--dev-core` con su `DEV CORE` están en el
  runner común. Así OGR SupraBlock y OGR InfraBlock se montan como OGR Slip2D y OGR FEM2D, y el aviso
  de `--dev-core` que pedía la petición deja de copiarse en cada programa.
- **El comportamiento de C-001 no cambia** (RF-8 a RF-31): en paralelo por archivo y en serie cada
  100 commits, tests de tiempos con `TIMED`, tests como funciones. No se trae lo que C-001 no pide
  («Fuera de alcance»).
- RF-35: el runner de hoy importa PySide6 dentro de sus funciones, y el test de capas lee también
  esas importaciones (RF-4): movido tal cual al paquete, fallaría. `testing` actúa sobre el Qt que un
  test ya cargó, y lo propio de cada programa va en sus `hooks`, como en la suite.
- RF-38: la suite acepta con `--dev-core` solo una versión de desarrollo posterior a la fijada. Aquí
  la primera etiqueta todavía no existe y el árbol dice `0.0.0`, así que esa regla dejaría a los dos
  programas sin poder correr; se acepta la que tenga y se nombran las dos.
- RF-39: la suite guarda el registro de la serie en la carpeta temporal; C-001 lo guarda en la
  carpeta de git del clon (RF-11, aprobado), que no se borra al reiniciar. Se queda en git, con el
  nombre del `label`, como en la suite.
- RF-5: el texto del runner de hoy nombra el paquete común del resto de la suite; en el paquete,
  ningún archivo lo nombra (RF-5 no cambia).
- Nombres que cambian respecto a la petición: los programas llamaban `runner.main(argv)` con
  `--tests`; ahora llaman `runner.cli(_TESTS, argv, **config())`, como en la suite. `rule9` mantiene
  sus tres nombres. Se dirá en la respuesta.
- Dudas de la reevaluación, delegadas por la propietaria: estables solo los nombres de RF-45;
  `header_problems(root, files)` con la regla de archivos que ya copian los dos programas (RF-43), y
  los archivos que no se leen, nombrados (RF-44); tests de interfaz = `test_ui_*.py` con el mismo
  motivo de hoy, porque las dependencias de interfaz llegan a los programas por el extra `[gui]` del
  núcleo (decisión del 2026-12-06, opción A) (RF-16); estable la línea de totales, que los dos
  programas toman como veredicto.
- RF-43 es la parte opcional de la petición: la cabecera de dos líneas es igual en los tres
  repositorios y los dos programas ya la comprueban con una copia.
- Alternativas descartadas: que cada programa copie el runner y la lista (lo que S-1 y el principio
  4 quieren evitar); un repositorio aparte de herramientas de prueba (otra etiqueta que fijar); una
  excepción en RF-4 para `testing` (abriría la puerta a importar Qt sin el extra); `main(argv)` con
  `--tests` como única entrada, la de la petición (sin configuración no hay `tree:`, `shared:` ni
  versión fijada, y cada programa tendría que seguir haciendo su `--dev-core`).

## Cambio 2026-12-07: los tests de tiempos fuera de la integración continua (RF-46)

[DECIDIDO 2026-12-07. La propietaria delegó la decisión: «analiza las dudas, evalúalas y
resuélvelas».] Al publicar la `v0.1.0`, las máquinas Windows de la integración continua pasaron los
límites de los tests de tiempos una y otra vez, y cada vez falló uno distinto:
- el arrastre de la estereográfica: 1009–1021 ms frente a 1000;
- 10⁴ muestras de 20 variables: 0,23 s frente a 0,2;
- `strength`, `support` y `design`.

Fallaron 7 de 11 trabajos de Windows entre la PR #19, la etiqueta y la PR #20, y la PR #20 (solo
documentos) falló tres veces seguidas. Linux y macOS pasaron.

- **Por qué se omiten allí.** Los límites de «Rendimiento» de las specs son los del PC de desarrollo
  (lo dicen las de la 002, 003, 004, 014 y 015, y RNF «Tiempo» de esta), no los de una máquina
  virtual compartida de dos núcleos. Un fallo allí no dice nada del código y deja `main` en rojo.
  Allí, además, ya se omiten los tiempos de la vista 3D (spec 015) y la corrida en serie, por la
  misma razón.
- **Dónde se siguen comprobando.** En el PC de desarrollo, en cada tarea: la suite entera es la
  puerta de cada una, con los tests de tiempos al final y solos (RF-30), y la lista de publicación
  pide la suite en serie antes de etiquetar (`docs/publicar.md`, paso 1).
- **Una opción del runner, explícita en el YAML, y no detectar `CI`.** Así el mismo comando, sin la
  opción, sigue midiendo en cualquier máquina. Y los dos programas, que tienen tests de tiempos y la
  misma integración continua, pueden usarla igual.
- **Alternativas descartadas:**
  - Subir los límites en la integración continua con un factor: el factor sería arbitrario, hay que
    tocar los 18 tests de tiempos y seguiría fallando con una máquina más cargada.
  - Repetir el test que falla: lo haría más raro, no lo quitaría, y el arrastre falló por encima del
    límite en dos trabajos a la vez.
  - Convertir el fallo en aviso: algunos tests de tiempos comprueban también resultados, y un fallo de
    esos se perdería.
  - Relanzar a mano hasta que salga verde: es lo que se hizo al publicar la `v0.1.0`, y no se sostiene.

## Cambio 2026-12-08: la lista de la regla 9 como huellas (RF-21, RF-42, RF-45; RF-47 a RF-51)

[DECIDIDO 2026-12-08, propietaria: RF-47 a RF-51 y los cambios de RF-21, RF-42 y RF-45 aprobados tal
como están: huellas, una muestra con un nombre inventado y la lista en claro en `../Referencias/`
para un test local.] Petición de OGR
SupraBlock del 2026-12-08 (`../../Promps/2026_12_08_suprablock_pide_coreblock_regla9_sin_nombres_en_publico.md`),
al pasar su repositorio a público: la propietaria quiere el código público de la suite limpio de
referencias a la empresa del programa de referencia y a sus programas. Este repositorio es público
desde el 2026-12-07, y la lista armada de fragmentos (RF-21 de antes) se lee a simple vista en
`ogr_coreblock/testing/rule9.py` y en `tests/test_rule9.py`. OGR InfraBlock escribe además la empresa
en dos mitades en su `tests/test_rules.py`.

- **Lo que se comprobó antes de escribir esto.** Ningún commit de la historia (75, todas las ramas)
  lleva un nombre entero: solo los fragmentos de esos dos archivos. Un prototipo con huellas sobre los
  archivos de hoy tarda 1,0 s, frente a 0,7 s con la lista de fragmentos.
- **Lo que se detecta no cambia** (RF-47): solo cambia cómo se guarda la lista. Antes de cerrar el
  cambio se comparan las dos comprobaciones sobre todos los archivos de los tres repositorios y sobre
  los casos de los tests de hoy.
- **La muestra es inventada** (RF-48): con solo huellas, el módulo ya no conoce ningún nombre real y
  no podría devolverlo sin guardarlo de nuevo en una forma legible. A un programa le basta para
  probar que su test usa bien la comprobación; que la lista real detecta los nombres reales es cosa
  de este repositorio (RF-50, RF-51).
- **Cómo se sabe que la lista real funciona** sin escribirla: el mecanismo, con nombres inventados
  (RF-49); que no cambia sin querer, con su suma de control (RF-50); y que detecta cada nombre real,
  con la lista en claro, que solo vive en `../Referencias/` (RF-51), en el PC de la propietaria. En la
  integración continua y en otros clones, RF-51 se omite con su motivo.
- **Lo que deja de ser público.** `FORBIDDEN` y los fragmentos (`_R`, `_SUFFIXES` y los demás)
  desaparecen. No estaban en la interfaz estable (RF-45), pero el test de OGR SupraBlock usa `_R` y
  `_SUFFIXES`: antes de etiquetar, cambia a `sample()` y pasa su suite contra la rama con
  `--dev-core` (RF-26). Como solo se añade una función estable, la versión sube Z (RF-24).
- **Decisiones de la reevaluación del 2026-12-08** (la propietaria respondió RF-21, RF-41, RF-47 a
  RF-51 y aceptó las propuestas para el resto):
  - Lo que se prohíbe es la referencia explícita a la empresa y a sus programas; las palabras de la
    geotecnia y del software se pueden usar aunque coincidan con una parte de un nombre (RF-21). Eso
    alcanza a los comentarios y docstrings que describen la lista: dicen las familias, no qué
    programa usa qué.
  - La vía para añadir nombres inventados en los tests es interna, no entra en RF-45 (RF-49).
  - `names_in_text` e `is_binary` se quedan como están, fuera de la interfaz estable.
  - Que los nombres reales se detectan solo se prueba donde está la lista privada (RF-51). No es una
    excepción a la regla 1: la referencia de la regla 9 es la lista que aprobó la propietaria
    (S-1), y esa lista no puede publicarse.
  - La lista privada va en `../Referencias/`; `AGENTS.md` («Estructura») dice desde ahora que esa
    carpeta guarda también esa lista.
  - El plan de este cambio va en una sección nueva de `plan.md`, como los del 2026-12-07; lo que el
    plan de 2026-12-06 dice de los fragmentos queda como historia, marcado como sustituido.
- **Alternativas descartadas:**
  - Guardar la expresión de hoy codificada (por ejemplo en base64): detecta exactamente lo mismo, pero
    cualquiera la descodifica con una línea.
  - Que `sample()` devuelva un nombre real: obligaría a guardar al menos uno en una forma legible.
  - Que los tests de este repositorio sigan escribiendo nombres troceados: es lo que se quiere quitar.
  - Probar los nombres reales solo con la suma de control: diría que la lista no cambió, no que
    detecte lo que debe.

## Cambio 2026-12-14: cada ventana se destruye con lo suyo (RF-15, RF-52)

[DECIDIDO 2026-12-14, propietaria: RF-15 cambiado y RF-52 aprobados tal como están.] Aviso de OGR SupraBlock del 2026-12-14
(`../../Promps/2026_12_14_suprablock_avisa_coreblock_cleanup_windows_borra_menus_de_qt.md`).

- **Lo que pasa.** Al terminar un test de interfaz, el runner destruye todo lo que Qt da como ventana
  de primer nivel. En esa lista están también los menús emergentes que pertenecen a una ventana: los
  de su barra de menús, la lista de un desplegable y el menú de una barra de herramientas que no
  cabe. La lista no tiene un orden fijo. Si el menú se destruye antes que su ventana, Qt usa después
  memoria ya liberada al destruir la ventana, y el proceso entero muere sin traza en Python
  (`0xC0000005`, PySide6 6.12.1).
- **Lo que vio OGR SupraBlock.** En su `test_charts_window.py`, con pestañas de gráfica cuya barra de
  herramientas no cabe, el proceso se caía 1 de cada 4–7 veces, con la `v0.1.5` y con la `v0.1.7`.
  Con la misma limpieza y orden fijo: las ventanas sin padre primero, 0 caídas de 6; los widgets con
  padre primero, 3 de 6. Su repetición mínima, solo con Qt, se cae 2 de cada 6. Borrando solo las
  ventanas sin padre, 20 corridas seguidas sin caídas.
- **Lo que se comprobó aquí** (2026-12-14). Que `cleanup_windows` borra esos menús es cierto: el menú
  de desbordamiento de un `QToolBar` aparece en la lista de ventanas de primer nivel con un
  `QToolButton` como padre. La caída **no se reprodujo** aquí: con PySide6 6.12.1, en el entorno de
  este repositorio y en el de OGR SupraBlock, ni su caso mínimo, ni 30 ventanas con los menús
  borrados primero, ni el menú ya abierto una vez se cayeron (0 de unas 200 corridas). Puede que
  falte algo de sus pestañas de gráfica. Por eso el test de este cambio comprueba qué se destruye y
  en qué orden (RF-52), no la caída.
- **Por qué este arreglo.** En Qt, un objeto destruye a sus hijos al destruirse (documentación de
  `QObject`, «Object Trees & Ownership»), y una ventana sin padre es la raíz de todo lo suyo. Destruir
  solo las raíces deja que Qt destruya cada menú en el orden que conoce. No deja nada vivo que antes
  se destruyera: todo widget con padre cuelga de alguna ventana sin padre.
- **Compatibilidad.** No cambia la interfaz del runner ni lo que ve un test; la versión sube Z
  (RF-24). Lo que destruía antes se sigue destruyendo, ahora a través de su ventana.
- **Alternativas descartadas:**
  - Destruir primero las ventanas sin padre y después las demás: los menús ya estarían destruidos con
    su ventana y se tocarían objetos que no existen.
  - Ordenar por profundidad en el árbol de padres: más código para llegar a lo que Qt ya hace solo.
  - Cerrar las ventanas en vez de destruirlas: una ventana principal puede preguntar por cambios sin
    guardar (lo que RF-15 evita desde el principio).
  - Dejar que cada programa lo resuelva en sus `hooks`: es lo que hizo OGR SupraBlock, pero el fallo
    está en el runner común y OGR InfraBlock, o cualquier test con una barra que no cabe, lo hereda.

## Cambio 2026-12-16: macOS, solo a mano (RF-18, RF-53)

[DECIDIDO 2026-12-16, propietaria: «como la corrida del CI de Mac tarda mucho lo vamos a quitar y solo
lanzaremos el CI de Mac para aquellas versiones que lleven un instalador de programa, es decir que sea necesario
testear. En esa versión corregimos».]

- **Lo que pasa.** El trabajo de macOS de RF-18 es el más lento (de 4 a 15 min, frente a 2–6 min los de
  Linux y Windows) y a menudo GitHub no le da máquina: se queda esperando y se cancela a los 15 min sin
  ningún paso (PR #50, #60, #61, #62 y #65). No dice nada del código y retrasa cada fusión.
- **RF-18** pierde macOS: Linux y Windows con 3.11, 3.12 y 3.13, en cada empuje a `main`, petición de
  cambios y etiqueta.
- **RF-53** (evento): CUANDO se lance la integración continua a mano pidiendo macOS, EL SISTEMA correrá
  además la suite entera con el extra `[gui]` (y `[mcp]`) en macOS con Python 3.12, con los tests de
  tiempos omitidos (RF-46).
- **Cuándo se pide.** Al preparar una versión de un programa que lleve instalador (cuando haya que probar
  en macOS lo que se entrega). OGR-CoreBlock es una biblioteca sin instalador: su macOS se pide cuando un
  programa lo necesite. Lo que falle entonces se corrige en esa versión.
- **Alternativas descartadas:**
  - Dejarlo en cada PR sin que bloquee (lo que se hacía desde el 2026-12-16): cada PR seguía esperando
    hasta 15 min a un trabajo que no dice nada, y un fallo de verdad se confundía con uno sin máquina.
  - macOS solo en las etiquetas `v*`: una etiqueta del núcleo no es una versión con instalador, y un fallo
    allí llegaría con la versión ya publicada.

## Cambio 2026-12-25: la cabecera nombra solo al autor (RF-23)

[DECIDIDO 2026-12-25, propietaria: «Sí, en todo»: la línea de copyright pasa a
`# Copyright (C) 2026 Samuel Sáez López` en todos los archivos de la suite.]

- **Por qué.** La cabecera ponía a la universidad detrás del autor, como si fuera titular o institución
  del programa. La universidad es solo donde se hace el doctorado y no tiene otra vinculación con la suite.
- **RF-23** y la regla 4 de `AGENTS.md` cambian la segunda línea; la primera, no. `testing.header.COPYRIGHT`
  da el texto nuevo; la función `header_problems` y lo que comprueba siguen igual (RF-43, RF-44).
- Igual en `LICENSE` (solo el aviso de copyright del final), los README y la cita. El doctorado se sigue
  diciendo en el equipo de los README.
- **Los programas** cambian sus cabeceras en el mismo commit en que fijan la versión que lleve esto; antes
  o después, su test de la cabecera falla.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: opción A. La apariencia común viene de OGR-GUI por etiqueta y lo propio de Block vive en `ogr_coreblock.ui`, sin repositorio aparte. La etiqueta de OGR-GUI la fija **solo** OGR-CoreBlock, en su extra `[gui]`; los programas la reciben por él y no la fijan (pip no admite dos referencias git a la misma distribución). Subir esa etiqueta es un cambio de OGR-CoreBlock, con su versión.]
- [DECIDIDO 2026-12-06, propietaria: «dip(s)», «slide(s)», «sliding» y demás palabras ordinarias de la geotecnia están permitidas en cualquier forma; la regla 9 prohíbe los nombres de la empresa y de sus programas como nombres propios y sus extensiones de fichero. El test de la regla 9 no busca esas palabras sueltas: busca los nombres compuestos (p. ej. con versión o prefijo de la marca) y las extensiones.]
- [DECIDIDO 2026-12-06, propietaria (S-1): la regla 9 prohíbe el nombre de la empresa, los de los
  dos programas de referencia (taludes y túneles) y **todas** sus extensiones propias de fichero
  (proyectos, resultados y vistas). La lista no se escribe en ningún archivo versionado: solo existe
  armada a partir de fragmentos dentro del test. Cambiado el 2026-12-08: solo como huellas (RF-21), y
  en claro únicamente en `../Referencias/` (RF-51).]
- [DECIDIDO 2026-12-06, propietaria (S-2): la 001 solo deja el mecanismo para omitir un test con su
  motivo; si la vista 3D necesita renderizado por software en la integración continua se decide en
  la spec 015.]
- [DECIDIDO 2026-12-06, propietaria: los supuestos S-3 a S-10 del plan, recogidos en RF-2, RF-3,
  RF-5, RF-23, RF-27, RF-28, «Casos límite» y «Fuera de alcance». S-8: la integración continua corre
  la matriz entera de RF-18 aunque el repositorio sea privado.]
- [DECIDIDO 2026-12-07, propietaria: el repositorio pasa a **público**, para quedarse en el plan
  gratuito de GitHub. En privado, la matriz de RF-18 agotó los 2.000 minutos del mes el 2026-12-07
  (51 corridas, unos 2.100 contados: Windows ×2, macOS ×10). En público, los runners estándar no
  gastan minutos. Antes de abrirlo se revisó toda la historia: ningún nombre de la regla 9, ningún
  secreto, y solo correos noreply de GitHub. S-8 queda sin objeto.]
