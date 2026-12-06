# Spec 001 — Esqueleto del paquete, runner de tests y reglas del repositorio

> Estado: borrador (2026-12-06)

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

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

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
  pyvista, pyvistaqt ni `ogr_ui`.
- **RF-3** (opcional): DONDE se instale el extra `[gui]`, EL SISTEMA añadirá el subpaquete
  `ogr_coreblock.ui` con sus dependencias de interfaz (PySide6, pyvista, pyvistaqt, ogr-gui).
- **RF-4** (no deseado): SI un módulo fuera de `ogr_coreblock.ui` importa Qt, VTK u `ogr_ui`,
  ENTONCES un test de capas fallará nombrando el módulo y la importación.
- **RF-5** (no deseado): SI algún archivo del paquete o sus dependencias declaradas nombran
  `ogr-core` u `ogr_core`, ENTONCES un test fallará (decisión de independencia del 2026-12-06).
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
- **RF-15** (evento): CUANDO termine un test de interfaz, pase o falle, EL SISTEMA cerrará y
  destruirá las ventanas que haya dejado abiertas antes del siguiente.
- **RF-16** (no deseado): SI el extra `[gui]` no está instalado, ENTONCES EL SISTEMA marcará los
  tests de `ogr_coreblock.ui` como omitidos con ese motivo, sin contarlos como pasados.
- **RF-17** (ubicuo): EL SISTEMA correrá los tests de interfaz sin pantalla, sin bloquear (ningún
  diálogo modal esperando) y sin escribir en los ajustes del usuario.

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

Licencia y versiones:

- **RF-23** (ubicuo): EL SISTEMA empezará cada archivo Python versionado con
  `# SPDX-License-Identifier: AGPL-3.0-or-later` y la línea de copyright de la suite, y un test lo
  comprobará.
- **RF-24** (ubicuo): EL SISTEMA publicará cada versión como una etiqueta `vX.Y.Z` con su entrada
  en el registro de cambios, que dirá si rompe la interfaz pública (mientras X sea 0, un cambio que
  rompe sube Y; uno que no rompe sube Z).
- **RF-25** (ubicuo): EL SISTEMA mantendrá `docs/consumidores.md` (ya creado con los dos
  programas) con las columnas Programa | Repositorio | Fija | Desde | Suite, como la de OGR-GUI, y
  dirá cómo se pide y se adopta un cambio (`AGENTS.md`, «Un núcleo y dos programas»).
- **RF-26** (evento): CUANDO se vaya a etiquetar una versión y exista algún programa que fije el
  núcleo, EL SISTEMA exigirá, como paso de la lista de publicación, la suite entera de cada programa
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

- [ ] Cada fallo nombra el archivo y la línea, o el test y el proceso.
- [ ] El modo de corrida y su motivo se dicen una vez, al empezar.

## Casos límite

- Repositorio sin git o sin historia: el runner corre en paralelo y lo dice; el test de la regla 9
  recorre el árbol de trabajo si no puede pedir la lista de archivos versionados.
- Un nombre prohibido dentro de otra palabra o en una ruta (una carpeta copiada de referencias).
- Nombres en mayúsculas, con guiones o con espacios intercalados de la forma en que los escriben sus
  autores (p. ej. con mayúscula interior).
- Archivos con codificación distinta de UTF-8 y finales de línea de Windows.
- Ningún test descubierto: la suite falla, no pasa en vacío.
- Equipo con un solo procesador lógico, o ya ocupado al 100 %.

## Fuera de alcance

- Cualquier cálculo (specs 002–013) y cualquier pieza de interfaz (014–016).
- Publicar en PyPI y construir ruedas binarias; un núcleo en otro lenguaje (ADR-0001: solo se
  reabre con medidas).
- La historia de git anterior a la regla.

## Criterios de finalización

- [ ] `pip install` por etiqueta funciona sin extras y con `[gui]`, en un entorno limpio.
- [ ] Todos los RF con su test en verde; la suite entera en verde en los dos modos.
- [ ] El test de la regla 9 falla ante un archivo de prueba con un nombre prohibido y pasa sin él.
- [ ] La integración continua en verde en las combinaciones de RF-18 y RF-19.
- [ ] `docs/consumidores.md` con la columna «Desde» y el procedimiento de cambio; `AGENTS.md`
      con los dos modos de la suite y los tiempos medidos.
- [ ] Primera etiqueta `v0.1.0` cuando lo pida el roadmap (no con esta spec sola).

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: opción A. La apariencia común viene de OGR-GUI por etiqueta y lo propio de Block vive en `ogr_coreblock.ui`, sin repositorio aparte. La etiqueta de OGR-GUI la fija **solo** OGR-CoreBlock, en su extra `[gui]`; los programas la reciben por él y no la fijan (pip no admite dos referencias git a la misma distribución). Subir esa etiqueta es un cambio de OGR-CoreBlock, con su versión.]
- [DECIDIDO 2026-12-06, propietaria: «dip(s)», «slide(s)», «sliding» y demás palabras ordinarias de la geotecnia están permitidas en cualquier forma; la regla 9 prohíbe los nombres de la empresa y de sus programas como nombres propios y sus extensiones de fichero. El test de la regla 9 no busca esas palabras sueltas: busca los nombres compuestos (p. ej. con versión o prefijo de la marca) y las extensiones.]
- [NECESITA ACLARACIÓN: ¿la lista de extensiones prohibidas se cierra con las del brief o se amplía
  con todas las extensiones propias del fabricante (proyectos, resultados y vistas de cada programa)?]
- [NECESITA ACLARACIÓN: ¿la integración continua necesita renderizado 3D por software para los tests
  de la vista 3D (spec 015), o esos tests se omiten en ella y se corren solo en el PC?]
