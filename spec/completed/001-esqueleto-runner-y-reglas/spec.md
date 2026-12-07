# Spec 001 — Esqueleto del paquete, runner de tests y reglas del repositorio

> Estado: hecha (2026-12-06), validada con la suite y la CI de la PR #1. La
> instalación por etiqueta se comprueba con la `v0.1.0`.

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

La necesitan (dependencia dura): C-002, C-005, C-010, C-012, I-001, S-001.

Última reevaluación: 2026-12-06, con `/sdd-clarify`. Sin dependencias; contrastada con el código
de hoy (solo `ogr_coreblock/__init__.py` y `pyproject.toml`), con OGR Data (runner de su spec 035)
y con OGR-GUI `v0.2.0` (público; su runner viene de `ogr_core`, que aquí no se puede usar).
Decisiones de la propietaria del mismo día en «Dudas abiertas» (S-1 a S-10 del plan).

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
  destruirá las ventanas que haya dejado abiertas antes del siguiente.
- **RF-16** (no deseado): SI el extra `[gui]` no está instalado, ENTONCES EL SISTEMA marcará los
  tests de `ogr_coreblock.ui` como omitidos con ese motivo, sin contarlos como pasados.
- **RF-17** (ubicuo): EL SISTEMA correrá los tests de interfaz sin pantalla, sin bloquear (ningún
  diálogo modal esperando) y sin escribir en los ajustes del usuario.
- **RF-29** (ubicuo): EL SISTEMA permitirá declarar, en su archivo, qué tests miden tiempos (los de
  «Rendimiento» de cada spec), sin depender de su nombre.
- **RF-30** (evento): CUANDO la suite tenga tests de tiempos, EL SISTEMA los correrá después de todos
  los demás, en un solo proceso y sin ningún otro test en marcha, también en paralelo, y dirá en la
  línea del modo cuántos son y que van al final; su resultado entra en el mismo informe (RF-13).
- **RF-31** (no deseado): SI un archivo declara como test de tiempos uno que no existe, ENTONCES EL
  SISTEMA lo contará como fallo, con el archivo y el nombre.

Integración continua:

- **RF-18** (evento): CUANDO se empuje a `main` o se abra una petición de cambios, EL SISTEMA correrá
  la suite entera con el extra `[gui]` en Linux y Windows con Python 3.11, 3.12 y 3.13, y en macOS
  con 3.12, como OGR-GUI.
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
- **RF-21** (ubicuo): EL SISTEMA construirá en ese test los nombres a partir de fragmentos, de modo
  que el propio test no los contenga y no necesite excepciones.
- **RF-22** (no deseado): SI un archivo versionado es binario (imagen, PDF), ENTONCES EL SISTEMA
  comprobará su nombre y ruta y, si es una imagen o un PDF, también sus metadatos de texto.
- **RF-28** (no deseado): SI un PDF guarda sus metadatos con una compresión que el test no sabe
  leer, ENTONCES EL SISTEMA lo dirá como aviso con el archivo, no lo dará por bueno en silencio (decisión S-9 del 2026-12-06).

Licencia y versiones:

- **RF-23** (ubicuo): EL SISTEMA empezará cada archivo Python versionado, y cada archivo YAML de la
  integración continua, con estas dos líneas, y un test lo comprobará (decisión S-3 del 2026-12-06;
  la regla 4 de `AGENTS.md` se corrige para mostrarlas):
  `# SPDX-License-Identifier: AGPL-3.0-or-later`
  `# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena`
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

## Fuera de alcance

- Cualquier cálculo (specs 002–013) y cualquier pieza de interfaz (014–016).
- Publicar en PyPI y construir ruedas binarias; un núcleo en otro lenguaje (ADR-0001: solo se
  reabre con medidas).
- La historia de git anterior a la regla, y los mensajes de commit (decisión S-10 del 2026-12-06).
- La vista 3D en la integración continua: se decide en la spec 015 (decisión S-2 del 2026-12-06).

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

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: opción A. La apariencia común viene de OGR-GUI por etiqueta y lo propio de Block vive en `ogr_coreblock.ui`, sin repositorio aparte. La etiqueta de OGR-GUI la fija **solo** OGR-CoreBlock, en su extra `[gui]`; los programas la reciben por él y no la fijan (pip no admite dos referencias git a la misma distribución). Subir esa etiqueta es un cambio de OGR-CoreBlock, con su versión.]
- [DECIDIDO 2026-12-06, propietaria: «dip(s)», «slide(s)», «sliding» y demás palabras ordinarias de la geotecnia están permitidas en cualquier forma; la regla 9 prohíbe los nombres de la empresa y de sus programas como nombres propios y sus extensiones de fichero. El test de la regla 9 no busca esas palabras sueltas: busca los nombres compuestos (p. ej. con versión o prefijo de la marca) y las extensiones.]
- [DECIDIDO 2026-12-06, propietaria (S-1): la regla 9 prohíbe el nombre de la empresa, los de los
  dos programas de referencia (taludes y túneles) y **todas** sus extensiones propias de fichero
  (proyectos, resultados y vistas). La lista no se escribe en ningún archivo versionado: solo existe
  armada a partir de fragmentos dentro del test.]
- [DECIDIDO 2026-12-06, propietaria (S-2): la 001 solo deja el mecanismo para omitir un test con su
  motivo; si la vista 3D necesita renderizado por software en la integración continua se decide en
  la spec 015.]
- [DECIDIDO 2026-12-06, propietaria: los supuestos S-3 a S-10 del plan, recogidos en RF-2, RF-3,
  RF-5, RF-23, RF-27, RF-28, «Casos límite» y «Fuera de alcance». S-8: la integración continua corre
  la matriz entera de RF-18 aunque el repositorio sea privado.]
