# Registro de cambios

Una sección por versión publicada, la más reciente arriba, con su fecha y si
es **compatible** o **incompatible** con la anterior para los programas que
fijan el núcleo. Mientras la serie sea 0.x, un cambio incompatible sube el
segundo número y uno compatible el tercero; un cambio incompatible se anuncia
una versión antes (`AGENTS.md`, «Un núcleo y dos programas»). Lo comprueba
`tests/test_release.py` (spec 001, RF-24). La lista de publicación está en
[`docs/publicar.md`](docs/publicar.md).

## Sin publicar

## v0.1.34 — 2026-12-30 — compatible

Compatible: ningún nombre cambia. En Windows y Linux la imagen es la misma.

- **En Mac, a la vista 3D ya no le faltan caras ni líneas** (spec 015, RF-49 y RF-50). Las que se salen de la vista, o siguen por
  detrás del ojo, podían no dibujarse: un talud entero, parte de un bloque o un perno, también en las imágenes de informe y sin
  avisar. Ahora la escena se recorta allí a lo que se ve antes de pintarla. Medido en máquinas de GitHub con macOS 26 y 15, que
  pintan por software; **no se ha probado en un Mac con tarjeta gráfica**. Afecta a los dos programas, que no tienen que cambiar
  nada más que la versión que fijan.
- En Mac, la arista que comparten un bloque y el talud sale siempre del color del bloque.
- Solo tests (specs 015 y 016), por tres archivos que fallaban en macOS: la tabla de orientaciones recupera el foco al
  cerrarse la lista, que allí tarda y es la ventana activa; el color de las líneas del alámbrico se mira en las de 4 px; y
  dos imágenes de la misma escena se comparan sin contar un nivel de 255.

Probada en Mac el 2026-12-30 (spec 015, T62) y en Windows el 2026-12-30, con el núcleo instalado desde el commit de la
versión (`9e0470e`) en un entorno nuevo por programa:

- **Este repositorio:** en serie, sin tiempos, 1372 pasados y 0 fallos.
- **OGR SupraBlock** en `88fc618`, con la fijación cambiada: 1887 pasados y 0 fallos. Los diez archivos con tests que necesitan
  `Referencias`, aparte, pasan (84 tests).
- **OGR InfraBlock** en `db575cb`, con la fijación cambiada: 1598 pasados y 1 fallo, el test que pide cambiar la `v0.1.33`. Los
  tres archivos con tests que necesitan `Referencias`, aparte, pasan (44 tests).
- **Los tiempos**, aparte y alternando esta versión y la `v0.1.33`: con las dos fallan algunos, distintos de una vuelta a otra
  salvo el de la regla 9 (más de 3 s casi siempre). Los cuatro que fallaban más con esta versión (arranque de OGR SupraBlock y de su
  servidor MCP, histograma y arrastre en la estereográfica) se midieron en 12 o 16 pares en igualdad de condiciones: no hay
  diferencia (cociente mediano entre 0,99 y 1,01).

## v0.1.33 — 2026-12-29 — compatible

Compatible: ningún nombre cambia y la imagen es la misma.

- **En Mac, el programa ya no se cierra solo al dibujar la vista 3D** (spec 015, RF-48; ficha R03-53 de la revisión de OGR
  SupraBlock). Tras el primer dibujo de cada ventana, VTK atendía allí los avisos del sistema, entre ellos el de volver a
  pintar la vista que se estaba pintando. Ahora se pinta sin atenderlos. Windows y Linux no cambian. Afecta a los dos
  programas, que no tienen que cambiar nada más que la versión que fijan.

Probada en Mac el 2026-12-28 (spec 015, T56) y en Windows el 2026-12-29, con el núcleo instalado desde el commit de la versión
(`d9fafdf`) en un entorno nuevo por programa:

- **Este repositorio:** en serie, sin tiempos, 1337 pasados y 0 fallos.
- **OGR SupraBlock** en `5279af7`, ya con esta fijación: 1910 pasados, 0 fallos.
- **OGR InfraBlock** en `8043979`, con la fijación cambiada: 1596 pasados y 3 fallos: el test que pide cambiar la `v0.1.32` y dos
  de `test_processes.py`, que con el equipo menos cargado pasan 3 de 3 veces, igual que con la `v0.1.32`.
- **Los tiempos**, aparte y con el equipo ocupado por otros trabajos, alternando esta versión y la `v0.1.32`: fallan 7 y 4 de 38 aquí,
  3 y 2 de 28 en OGR SupraBlock y 1 y 1 de 21 en OGR InfraBlock. Con esta versión pasan todos los de la vista 3D; los que
  fallan son de código que no cambia (geometría, estereográfica, regla 9, arranque).

## v0.1.32 — 2026-12-26 — compatible

Compatible: ningún nombre cambia. **Al fijarla, cada programa cambia la cabecera de sus archivos en el mismo commit.**

- **La cabecera de licencia nombra solo al autor** (spec 001, RF-23): la segunda línea pasa a
  `# Copyright (C) 2026 Samuel Sáez López`, sin la universidad, que es solo donde se hace el doctorado.
  `ogr_coreblock.testing.header.COPYRIGHT` da el texto nuevo y `header_problems` lo exige.

Probada el 2026-12-26, con el núcleo instalado desde el commit de la versión (`72f6154`):

- **Este repositorio:** en serie, con los 38 de tiempos, 1371 pasados y 2 fallos: la versión de los metadatos, porque el
  `.venv` tenía instalada la `v0.1.31` (pasa con la `v0.1.32` instalada), y el tiempo de la regla 9 (3,20 s, con 3 s de
  tope), que falla igual en la `v0.1.31`.
- **OGR InfraBlock** en `7b8b708`: 1603 pasados y 1 fallo, el que busca en el `.venv` la versión fijada (pasa con ella
  instalada). Los 21 de tiempos, aparte, pasan.
- **OGR SupraBlock** en `903f010`: 1865 pasados, 0 fallos. Los 27 de tiempos, aparte, pasan.

## v0.1.31 — 2026-12-25 — compatible

Compatible: ningún nombre cambia ni desaparece, pero **cambia lo que hace el ratón** en la vista 3D de los dos programas.

- **El giro vertical de la vista 3D sigue al cursor** (spec 015, RF-7), como ya hacía el horizontal: arrastrar hacia abajo
  levanta el ojo y enseña la escena desde arriba, y arrastrar hacia arriba lo baja. Antes iba al revés. No cambian la
  velocidad, el giro horizontal, los topes, el desplazamiento ni la rueda. Un programa no tiene que cambiar nada, salvo un
  test o una ayuda suya que diga el sentido anterior.

Probada el 2026-12-25, con el equipo ocupado por otros trabajos:

- **Este repositorio:** en serie, con los 38 de tiempos, 1371 pasados y 1 fallo, el tiempo de la regla 9 (3,39 s, con 3 s
  de tope), que ya fallaba al publicar la `v0.1.30`.
- **OGR SupraBlock** en `afcffcf`, con el núcleo del commit de la versión (`--dev-core`, sin tiempos, en una copia aparte):
  1855 pasados, 0 fallos.
- **OGR InfraBlock** en `6a6e7ca`, igual: 1591 pasados y 1 fallo, el test que pide cambiar la `v0.1.28`.

## v0.1.30 — 2026-12-25 — compatible

Compatible: ningún nombre cambia ni desaparece y, con las opciones por defecto, el dibujo es el de antes. Una petición de
OGR SupraBlock (su R02-28).

- **Forma y tamaño de los símbolos de la estereográfica** (spec 014, RF-23 a RF-25). Campos nuevos de `StereonetOptions`:
  `pole_symbol` («square»), `pole_size` (7,0 px), `intersection_symbol` (`None`) e `intersection_size` (7,0 px). Las
  formas son las de siempre (`square`, `triangle`, `circle`, `diamond`, `cross`, `plus`) y los tamaños, de 3 a 20 px. Con
  `None`, cada intersección lleva su `StereoIntersection.symbol`; si se elige una forma, vale para todas. Se eligen en el
  diálogo de opciones de la estereográfica.
- **Modo alámbrico y grosor de las aristas de la vista 3D** (spec 015, RF-45 a RF-47). Campos nuevos de `View3DOptions`:
  `wireframe` (`False`) y `edge_width` (1,5 px, de 1 a 10). La vista tiene una orden nueva, `wireframe`, en `actions()` y
  en su menú; el grosor lo ofrece cada programa.
- Las opciones guardadas antes se leen igual, con los valores por defecto en los campos nuevos.
- **El extra `[gui]` fija `ogr-gui` `v0.2.11`** (antes `v0.2.8`). Trae sus specs 017, 018 y 019, y **las dos primeras se
  notan al mirar**: un botón de texto lleva borde, y el de los botones y los campos se ve más. La 019 añade cinco paletas
  a los contornos (Turbo, Magma, Plasma, Cividis y Batlow), el intervalo por su tamaño y una tabla de colores propia.
  OGR InfraBlock puede quitar su `gui/text_buttons.py` (§4 del changelog de OGR-GUI `v0.2.9`); OGR SupraBlock, nada.

Probada el 2026-12-25, con `ogr-gui` `v0.2.11` y el equipo ocupado por otros trabajos:

- **Este repositorio:** en serie, con los 38 de tiempos, 1370 pasados y 1 fallo, el tiempo de la regla 9 (3,29 s, con 3 s
  de tope), que ya fallaba al publicar la `v0.1.29`.
- **OGR SupraBlock** en `0882e2e`, con el núcleo del commit de la versión (`--dev-core`, sin tiempos, en una copia aparte):
  1848 pasados, 0 fallos.
- **OGR InfraBlock** en `6a6e7ca`, igual: 1592 pasados y 1 fallo, el test que pide cambiar la `v0.1.28`.

## v0.1.29 — 2026-12-24 — compatible

Compatible: ningún nombre cambia ni desaparece y ningún cálculo cambia de resultado.

- **Un proyecto de juntas dañado da un error claro** (spec 011, RF-7): con un ZIP cortado, dañado o que no se puede
  descomprimir, `JointImport.from_file` lanza `JointImportError` con el motivo `archive_damaged`, que ya existía para el
  archivo de resultados, y no la excepción de la biblioteca. Un programa que ya traduce ese motivo no tiene que cambiar nada.

Probada el 2026-12-24, con el equipo ocupado por otros trabajos:

- **Este repositorio:** en serie, sin los 38 de tiempos, 1311 pasados, 0 fallos. En paralelo, con ellos, 5 fallos, todos de
  tiempos; repetidos a solas, sigue el de la regla 9 (3,26 s, con 3 s de tope).
- **OGR SupraBlock** en `92164b8`, con el núcleo instalado desde el commit del cambio (`--dev-core`, sin tiempos, en una copia
  aparte): 1780 pasados y 1 fallo, un test que lleva escrita la versión del núcleo que fija.
- **OGR InfraBlock** en `9328ff8`, igual: 1538 pasados y 1 fallo, el test que pide cambiar la `v0.1.28`.

## v0.1.28 — 2026-12-24 — compatible

Compatible: ningún nombre cambia ni desaparece y ningún cálculo cambia de resultado. Una petición de OGR SupraBlock.

- **Juntas de las versiones 7 y 9 del programa de redes estereográficas** (spec 011, RF-1 y RF-16 a RF-19).
  `JointImport.from_file` lee también, por su contenido:
  - los proyectos de la versión 7, igual que los de la 8;
  - el archivo de resultados que exporta la versión 9: polos, cantidades, familias con su nombre y pesos de Terzaghi, los
    del archivo. `source` es `JointSource.RESULTS` (4), `declination` es 0 (el archivo no la dice) y `min_bias`, NaN; la
    línea de un polo es su posición en la lista.

  El proyecto de la versión 9 y los de la 6 y anteriores siguen sin leerse.
- **Lo que un programa tiene que traducir**, nuevo:
  - motivos de `JointImportError`: `archive_damaged` (archivo cortado o dañado) y `option_not_applicable` (`views` o
    `min_bias` con un archivo de resultados; solo si el programa los pasa);
  - código de aviso: `Code.SET_NAME_AMBIGUOUS` (109), varias familias con el nombre que cita el polo, que queda sin familia;
  - claves de `not_imported`: `user_planes`, `traverses`, `set_statistics`, `spacing_statistics`,
    `persistence_statistics` y `other_data`.

  OGR InfraBlock tiene que cambiar `test_a_file_that_is_not_of_joints_is_refused_with_its_reason`, que usa la versión 7 como
  ejemplo de lo que no se lee (vale la 6), y su mensaje «only version 8 is read». OGR SupraBlock, ningún test.

Probada el 2026-12-24, con el equipo ocupado por otros trabajos:

- **Este repositorio:** en paralelo, con los 38 de tiempos, 1347 pasados, 0 fallos; en serie, sin ellos, 1309 pasados, 0
  fallos. El de la regla 9 está en su límite (de 2,8 a 3,1 s, con 3 s de tope) y falló en otra corrida.
- **OGR SupraBlock** en `92164b8`, con el núcleo instalado desde el commit del cambio (`--dev-core`, sin tiempos): 1798
  pasados, 0 fallos. Los FS publicados del tutorial 8 salen desde su archivo de resultados.
- **OGR InfraBlock** en `3df2bfd`, igual: 1533 pasados y 4 fallos. Uno es de este cambio, el test de arriba; los otros
  tres avisan de la `v0.1.26`, que ese commit no recoge todavía (fija la `v0.1.25`).

## v0.1.27 — 2026-12-23 — compatible

Compatible: sin cambios en `ogr_coreblock`; solo sube la fijación de OGR-GUI.

Probada contra este árbol, con `ogr-gui` `v0.2.8` en el entorno del núcleo:

- **Este repositorio:** en paralelo, con los 37 de tiempos, 1322 pasados y 1 fallo, de tiempos (la regla 9: 3,29 s para
  324 archivos, con 3 s de tope, con el equipo al 70 % de carga; ya fallaba en versiones anteriores en este equipo).

- **El extra `[gui]` fija `ogr-gui` `v0.2.8`** (antes `v0.2.7`). Compatible, sin cambios en `ogr_coreblock`. Trae su spec
  016, y **se nota al teclear** en las casillas numéricas de los editores, la estereográfica y la vista 3D, que heredan de
  `NumberBox`:
  - una coma, una cifra que saca el número del rango o un decimal de más no entran, y un aviso bajo la casilla dice por
    qué;
  - Intro sobre lo que no es un número de la casilla (`-`, `1e`) lo corrige y no acepta el diálogo; el segundo Intro, sí;
  - nuevas en `ogr_ui`, para los programas: `PreciseNumberBox`, `keep_value` y `kept_value`, `number_columns` y
    `ask_number`.

  OGR SupraBlock tiene que cambiar dos tests de `tests/test_typed_cells.py`, que teclean `-3` en una dirección de
  buzamiento de 0 a 360 (§4 del changelog de OGR-GUI `v0.2.8`). OGR InfraBlock, nada.

## v0.1.26 — 2026-12-23 — compatible

Compatible: ningún nombre cambia ni desaparece y ningún cálculo cambia de resultado. **Cambian textos** en MPa,
toneladas, tons/ft² y ksf, y la pestaña de orientaciones de un análisis determinista. Seis peticiones de OGR InfraBlock.

- **Los decimales por defecto van con la unidad** (spec 012, RF-12; decidido por la propietaria): sin decimales del
  programa, `UnitSystem.format` y los editores comunes escriben 5 en MPa y MN, 3 en toneladas, y de 3 a 5 en tons/ft² y
  ksf («0.02417 MPa», antes «0.02 MPa»). En kPa y psf, nada cambia. `Decimals.of_system(sistema)` los da;
  `DEFAULT_DECIMALS` y los decimales que da un programa, igual que antes.
- **Rótulos junto a un punto del programa** (spec 015, RF-42): `Block3D(label_point=…)`, el vértice de una cuña. No se
  quita ninguno; más pálido si otro bloque tapa el punto. `View3DCanvas.point_labels(panel)` dice cuáles y dónde.
- **Contornos con el color exacto de la leyenda** (spec 015, RF-43): `View3DOptions(flat_fields=True)`, sin luz y con el
  contexto en líneas. Apagado por defecto. `ui.colours.readable_colour` da un color con 3:1 sobre un fondo.
- **El diagrama de fuerza de un bulón en el espacio** (spec 008, RF-24 a RF-26): `support.bolt_diagram` y
  `support.intersection_mark`, por lotes; `colours.BOLT_FAILURE_COLOURS`; y `View3DData(segment_legend=…)`, la leyenda de
  esos colores sobre la vista (spec 015, RF-44).
- **La fila de la estadística de `JointOrientationTable`, siempre a la vista** (spec 016, RF-39): en gris con su motivo
  en el análisis determinista. Un test que compruebe que está escondida (`isVisible()`) pasa a `isEnabled()`.
- **Los métodos de eficiencia en español** (spec 016, RF-40): «Coseno (tracción/corte)» y «Lineal (tracción/corte)».
- **`geometry.block` con pocas filas cuesta menos** (spec 004, RF-25), con los mismos bits: una cuña de 2 partes, de
  2,5 a 2,1 ms de mediana con el equipo cargado (la mejor, de 1,0–1,3 a 0,8 ms).

OGR InfraBlock puede quitar `gui/view3d_local.py` y su `core/views/diagrams.py`, y sus tests centinela avisarán de ello.

Probada contra este árbol el 2026-12-23, con el equipo ocupado por otros trabajos:

- **Este repositorio:** en serie, con los 37 de tiempos (5 min 46 s), un solo fallo aparte de la versión del entorno,
  que pasa al reinstalarlo: es de tiempos (la regla 9: 3,64 s para 324 archivos, con 3 s de tope; ya fallaba en
  versiones anteriores en este equipo). La propietaria lo da por bueno ese día, por la carga del equipo.
- **OGR InfraBlock** en `18965c2`, con cambios sin commit en su árbol (`--dev-core`, sin tiempos): 1448 pasados, 3 fallos,
  los que avisan de este cambio: el centinela de los rótulos, las dos claves de eficiencia que ya tienen español aquí y
  la elección de la estadística escondida (`isVisible()`).
- **OGR SupraBlock** en `bf53974`, igual: 1602 pasados, 2 fallos: `test_units.py` espera «0.10 MPa» (ahora «0.10000
  MPa») y `test_report_api.py`, la versión `0.1.24` del núcleo, que ya cambia con la `v0.1.25`.

## v0.1.25 — 2026-12-22 — compatible

Compatible: sin cambios en `ogr_coreblock`; solo sube la fijación de OGR-GUI (aviso de OGR-GUI del 2026-12-21).

Probada contra este árbol, con `ogr-gui` `v0.2.7` en el entorno del núcleo:

- **Este repositorio:** en paralelo, 1295 pasados, 0 fallos, con los 35 de tiempos (1 min 25 s). En serie, antes de
  escribir esta sección, el único fallo aparte de los dos de la versión sin su sección fue de tiempos (la regla 9:
  3,13 s para 320 archivos, con 3 s de tope; ya fallaba en la `v0.1.24` en este equipo). Ningún test del núcleo usa
  la entrada X,Y de OGR-GUI.
- **OGR SupraBlock** y **OGR InfraBlock**: no se probaron contra este árbol. OGR-GUI probó la `v0.2.7` contra este
  repositorio (`0d1aa3f`, la `v0.1.24`, en una copia exportada): ningún fallo de `ogr_ui`.

- **El extra `[gui]` fija `ogr-gui` `v0.2.7`** (antes `v0.2.6`). Compatible con la `v0.2.6`. Trae sus specs 014 y 015,
  las peticiones R01-09 y R01-28 de OGR InfraBlock:
  - `ogr_ui.point_entry.read_point` lee también dos números separados por blancos (`264.5 303`, `@13 0`); el motivo
    `WRITE_A_POINT` y la ayuda dicen las dos formas;
  - `ElidingStatusBar` cuenta todos los widgets de la barra y recorta otra vez el mensaje cuando uno cambia;
  - `ogr_ui.themes.install_style(app)`, para llamarlo una vez al arrancar, y `remove_style(app)` para los tests: las
    flechas de los campos numéricos y la fila elegida de una lista o tabla; la pestaña activa y los rótulos apagados,
    en la hoja, sin hacer nada.

  Los programas: OGR InfraBlock quita sus copias locales (`gui/point_entry.py` y las partes de `gui/status_bar.py` y
  `gui/theme.py` del §4 del changelog de OGR-GUI `v0.2.7`); los dos llaman a `install_style(app)` al arrancar y a
  `remove_style(app)` en los tests que lo activen. Para reinstalar el entorno:
  `python -m pip install --force-reinstall "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.25"`.

## v0.1.24 — 2026-12-21 — compatible

Compatible en la interfaz: ningún nombre cambia. **Cambia resultados**, del lado seguro: un bulón en el modo F sin
eficiencia ni corte. Una petición de OGR SupraBlock (crítica); OGR InfraBlock la recibe con la etiqueta.

Probada contra este árbol:

- **Este repositorio:** en paralelo, 1293 pasados y 2 fallos, los dos de tiempos (la regla 9 y el arrastre de la
  estereográfica), que fallan igual solos en este equipo y ya fallaban en la `v0.1.23`. Sin los de tiempos, 1260
  pasados, 0 fallos. La integración continua del PR #86, en verde (Ubuntu y Windows, Python 3.11–3.13, y sin el
  extra).
- **Referencia externa:** la verificación 2.2 de rotura plana con su bulón a 25° y 60°, pasivo y activo, medida en el
  programa de referencia (`test_support_validation.py`).
- **OGR SupraBlock** en `f206116` (con `--dev-core`, sin tiempos): los mismos 179 fallos que contra la `v0.1.23` (lo
  que le falta por adoptar de la `v0.1.22` y la `v0.1.23`, y su `test_bench_validation.py`, que se quedó parado con
  dos suites a la vez y pasa solo). Su guion del R02-02 da lo mismo que su propuesta en las 110 filas, con el modo de
  fallo de las 10 que cambian en `COMPRESSION`.
- **OGR InfraBlock** en `cea38c3`, con cambios sin commit en su árbol (igual): un fallo más que contra la `v0.1.23`,
  `test_bolt_efficiency_axis.py::test_decision33_without_the_efficiency_a_bolt_that_gets_shorter_gives_its_whole_tension`,
  que comprobaba la regla de antes en los bulones en F de la cuña [6] de `W11`.

- Spec 008, cambio del 2026-12-20 (petición de OGR SupraBlock, su R02-02; OGR InfraBlock lo pidió el 2026-12-17):
  **sin eficiencia ni corte, un bulón en el modo F no aplica fuerza** y falla por compresión, como con eficiencia.
  Antes aplicaba la tracción entera (la tabla 1 de la ayuda de la referencia), que en F empuja el bloque a favor del
  deslizamiento; el programa de referencia, medido a mano en su verificación 2.2 de rotura plana con un bulón de
  3000 kN a 60°, no aplica nada: FS 0,49 frente a 0,7247 (pasivo) y 0,8124 (activo) del núcleo. **Cambia resultados**
  (del lado seguro) de los modelos con bulones sin eficiencia ni corte en F; el modo E, el bulón que se acorta por
  una junta que se abre, el corte, la eficiencia, la fuerza simple y el bloque quieto no cambian.

## v0.1.23 — 2026-12-20 — compatible

Compatible en la interfaz: un argumento nuevo (`angle_tol`) con su valor de siempre, ningún nombre cambia. **Cambia
resultados**: las partes largas y finas que antes salían planas se miden. Una petición de OGR InfraBlock; OGR
SupraBlock la recibe con la etiqueta.

Probada contra este árbol:

- **Este repositorio:** en serie, 1291 pasados y 3 fallos: el del CHANGELOG antes de escribir esta sección y 2 de
  tiempos (la regla 9 y el arrastre de la estereográfica), con el equipo ocupado por otras sesiones. Los de tiempos de
  la geometría (RF-24) pasan. Sin los de tiempos, 1259 pasados, 0 fallos. La integración continua del PR #84, en
  verde (Ubuntu y Windows, Python 3.11–3.13, y sin el extra).
- **Referencia externa:** las ocho cuñas con cola de OGR InfraBlock (`TAIL_WEDGES`, los valores del programa de
  referencia), con la tolerancia por defecto y sin su paso fino: volumen a 1e-6 y longitud z a 1e-3.
- **OGR SupraBlock** en `a51fff5` (con `--dev-core`, la `v0.1.21` más este cambio, sin tiempos): 1523 pasados, 1 fallo,
  la versión que espera su informe.
- **OGR InfraBlock** en `20aa090` (igual): además de sus tests de procesos con la memoria justa, cambian dos:
  `test_wedges_thin_parts.py::test_decision17_the_default_tolerance_lost_those_tails_and_the_fine_one_keeps_them`
  (comprobaba el defecto del núcleo) y `test_probabilistic_engine.py::test_rf12…` (la cuña de techo escalada reposa en
  los segmentos 8–12 y no en 7–12; factor 0,65279 → 0,65297), por astillas de una micra que ahora se miden.

- Spec 004, cambio del 2026-12-20 (petición de OGR InfraBlock, su R01-03): **las partes finas se miden**. Una parte
  convexa es plana cuando no es más gruesa que la tolerancia de un punto sobre un plano (3V/S ≤ `rel_tol`·L), y una
  cara nula cuando no es más ancha (2A/P ≤ `rel_tol`·L); antes, con el volumen contra `rel_tol`·L³ y el área contra
  `rel_tol`·L², una parte larga y fina salía plana (la cola de 718 m de una cuña de túnel, una aguja de 300 m) y
  los extremos pequeños de una parte larga no eran caras. **Cambia resultados**: lo que se perdía ahora se mide; lo
  que es de verdad plano lo sigue siendo. `block`, `block_measures` y `scale_block` aceptan `angle_tol` (grados,
  1e-4° por defecto, como hasta ahora), la tolerancia angular de la prueba de no acotado.

## v0.1.22 — 2026-12-20 — compatible

Compatible en la interfaz: ningún nombre público cambia y ningún cálculo cambia. Sube la fijación de OGR-GUI (aviso de
OGR-GUI del 2026-12-20) y trae el punto 2 de la petición de OGR SupraBlock (su R01-39). **Al fijarla, cada programa
quita su copia local de los diálogos fijos**: con ella dentro, sus diálogos de editor no se abren (`ValueError` de
OGR-GUI, una zona por diálogo).

Probada contra este árbol, con el equipo ocupado al 60–70 % por otras sesiones:

- **Este repositorio:** en serie, 1284 pasados y 7 fallos, todos de tiempos (geometría, resistencia, regla 9, el
  diagrama del bulón y el arrastre de la estereográfica), de módulos que este cambio no toca; los de geometría y
  resistencia fallan hoy igual con la `v0.1.19` publicada. Sin los de tiempos, 1256 pasados, 0 fallos. La integración
  continua del PR #82, en verde (Ubuntu y Windows, Python 3.11–3.13, y sin el extra).
- **OGR SupraBlock** en `a51fff5` (fija la `v0.1.19`; con `--dev-core` y este árbol y el de OGR-GUI 0.2.6 por delante
  en `PYTHONPATH`, sin tocar su `.venv`, sin tiempos): 1381 pasados, 143 fallos. 134 son el `ValueError` de su
  `gui/steady_dialogs.py`, que mete otra vez el editor en su zona; uno, la línea `ogr_gui_dark < 3.0` de
  `test_theme_r01_23.py`, que OGR-GUI ya pidió quitar; uno, la versión que espera su informe; los demás, diálogos que
  no se abrieron por lo mismo. Se van al quitar la copia.
- **OGR InfraBlock** en `221c156`, con cambios sin commit en su árbol (igual): 1174 pasados, 7 fallos: su
  `test_steady_dialogs.py` y dos de sus ventanas por su copia, y cuatro de su `test_processes.py` (la memoria del
  equipo, justa; fallan también sin este cambio).

- **El extra `[gui]` fija `ogr-gui` `v0.2.6`** (antes `v0.2.5`; aviso de OGR-GUI del 2026-12-20). Compatible con la
  `v0.2.5`: trae `ogr_ui.dialog_size.SteadyScrollArea` y `hold_buttons`, y `apply_theme` dice a Qt el esquema de color
  del tema (`ogr_ui.themes.forget_color_scheme` lo devuelve al sistema): con el estilo de Windows 11, la casilla sin
  marcar del tema oscuro pasa de un contraste de 1,33 a 6,09.
- Spec 016, cambio del 2026-12-20 (petición de OGR SupraBlock, su R01-39, punto 2): **los diálogos de los editores no
  cambian de tamaño ni mueven OK cuando cambia su contenido.** `EditorDialog` mete su editor en la zona desplazable de
  OGR-GUI (`dialog.scroll`, cuyo `widget()` es `dialog.editor`), con el motivo y los botones fuera, siempre a la vista;
  abre con el contenido entero (al menos 480 × 320 px, no más alto que la pantalla) y no se puede hacer más pequeño.
  Ya no llama a `open_at_content_size`. **Un programa que mete el editor de un `EditorDialog` en su propia zona (las
  copias locales de OGR SupraBlock e InfraBlock) tiene que quitarla**: OGR-GUI no deja poner dos en el mismo diálogo.

## v0.1.21 — 2026-12-20 — compatible

Compatible: dos nombres públicos nuevos, ninguno cambia y ningún cálculo cambia. Una petición de OGR SupraBlock; OGR
InfraBlock la recibe con la etiqueta y la necesitará cuando tenga ejecutable.

Probada contra este árbol, con el equipo ocupado al 50–80 % por otras sesiones:

- **Este repositorio:** en serie, 1274 pasados y 9 fallos: el del CHANGELOG antes de escribir esta sección y 8 tests
  de tiempos de otras specs (geometría, resistencia, sostenimiento, regla 9, editores y el arrastre de la
  estereográfica), de módulos que este cambio no toca; los de geometría y resistencia fallan hoy igual con la
  `v0.1.19` publicada. La integración continua (sin
  tiempos) en verde en Ubuntu y Windows, Python 3.11 a 3.13 (PR #80). En la de Windows, sin OpenGL 3.2, el hijo de
  `probe_main` se cae dentro de VTK y la vista sigue: es el caso de la petición.
- **OGR SupraBlock** en `7d6b966` (fija la `v0.1.19`, con su copia de esta prueba; con `--dev-core` y este árbol por
  delante en `PYTHONPATH`, sin tocar su `.venv`, sin tiempos): 1523 pasados, 1 fallo, `test_report_api.py`, que busca
  la versión fijada en su informe. Sus `test_rf20_*`, en verde.
- **OGR InfraBlock** en `20aa090` con cambios sin commit en su árbol (igual): 1166 pasados, 2 fallos de su
  `test_processes.py` (el motivo «start» frente a «memory» con la memoria del equipo justa); los dos pasan solos, con
  este núcleo y con la `v0.1.20`.

- Spec 015, cambio del 2026-12-20 (2) (petición de OGR SupraBlock, su spec 021, RF-20): **un programa congelado
  pregunta a un proceso hijo si VTK dibuja**, como con pip. Antes lo preguntaba en su propio proceso, y en un Windows
  sin OpenGL 3.2 el ejecutable de OGR SupraBlock se cerraba al pintar la vista 3D. Ahora se lanza a sí mismo con
  `--opengl-probe INFORME` (`ogr_coreblock.ui.view3d.PROBE_OPTION`). **Un programa con ejecutable tiene que atender
  esa opción** antes que nada en su `__main__`: `raise SystemExit(probe_main(argv[2]))` con
  `ogr_coreblock.ui.view3d.probe_main`. Compatible: dos nombres nuevos; fuera de un ejecutable nada cambia.

## v0.1.20 — 2026-12-20 — compatible

Compatible: ningún nombre público cambia y ningún cálculo cambia. Una petición de OGR SupraBlock; OGR InfraBlock la
recibe con la etiqueta, sin cambios propios.

Probada contra este árbol, con el equipo ocupado al 50–85 % por otras sesiones:

- **Este repositorio:** en serie, 1273 pasados y 8 fallos: 2 del número de versión antes de escribir esta sección y
  de reinstalar el paquete, y 6 tests de tiempos (geometría, resistencia, regla 9 y el arrastre de la estereográfica)
  que la `v0.1.19` publicada también falla hoy en este equipo, con el mismo código en esos módulos. La integración
  continua (sin tiempos) en verde en Ubuntu y Windows, Python 3.11 a 3.13 (PR #77).
- **OGR SupraBlock** en `fdacb55` con su árbol de trabajo a medias (rama `feat-020-021-icon-and-installers`; con
  `--dev-core` y este árbol por delante en `PYTHONPATH`, sin tocar su `.venv`, sin tiempos): 1516 pasados, 5 fallos.
  Ninguno de la vista 3D: `test_report_api.py` busca «OGR-CoreBlock 0.1.19» (se va al fijar esta etiqueta), y
  `test_packaging.py` (3) y `test_i18n.py` vienen de sus cambios sin commit. Sus tests de R01-38 en verde, también el
  que pinta.
- **OGR InfraBlock** en `20aa090` con cambios sin commit en su árbol (igual, `--dev-core`, sin tiempos): 1168
  pasados, 0 fallos.

- Spec 015, cambio del 2026-12-20 (petición de OGR SupraBlock, su R01-38): **la cara de un bloque se dibuja delante
  de una superficie del contexto que está en su mismo plano** (la cara del talud, el terreno, la freática por él, la
  pared de una excavación). Antes las dos profundidades empataban y cada píxel elegía: la cara salía con dos tonos,
  en dientes de sierra o rayada, y cambiaba al girar. Cada superficie del contexto se desplaza ahora un poco hacia
  atrás en la profundidad (`scene.CONTEXT_OFFSET`). Compatible: ningún nombre público cambia. OGR SupraBlock puede
  quitar su compensación (`GAP`, `_gap`); OGR InfraBlock no tiene nada que hacer.

## v0.1.19 — 2026-12-19 — compatible

Compatible: sin cambios en `ogr_coreblock`. Sube la fijación de OGR-GUI (aviso de OGR-GUI del 2026-12-19) y
limita el SDK de MCP a menos de la 2.4.

Probada contra este árbol, con `ogr-gui` `v0.2.5` en el entorno del núcleo:

- **Este repositorio:** 1280 pasados, 0 fallos, en serie, con los 35 tests de tiempos (4 min 11 s).
- **OGR SupraBlock** y **OGR InfraBlock**: no se probaron contra este árbol. OGR-GUI probó la `v0.2.5` contra este
  repositorio (`8af9b59`, 1280 de 1280) y contra la corrida en serie de OGR SupraBlock que fallaba (`aae508a`, 216 en
  verde y 0 en rojo), con su árbol por delante en `PYTHONPATH`.

- **El extra `[gui]` fija `ogr-gui` `v0.2.5`** (antes `v0.2.4`): `ogr_ui.testing.columns.interface_fonts()` carga
  las letras de Windows cuando falta Segoe UI, aunque qtawesome haya registrado ya sus fuentes de iconos. Arregla el
  último fallo de orden de OGR SupraBlock (`test_columns.py`, el detector, en serie). Compatible con la `v0.2.4`: no
  añade nada a la API. Los programas no tienen que cambiar código; OGR SupraBlock, comprobar `test_columns.py` con
  `--serial`. Para reinstalar el entorno:
  `python -m pip install --force-reinstall "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.19"`.
- **El extra `[mcp]` pide `mcp>=2.1,<2.4`** (antes `<3`; decisión de la propietaria del 2026-12-19). La 2.4.0 ya
  no escribe las claves `title` en el esquema de entrada de cada herramienta (`"title": "Project Id"`,
  `"title": "undoArguments"`), así que el contrato de `ogr_coreblock.automation.mcp` (spec 017, RF-46) cambiaba con
  ella y la integración continua, que instala lo último, fallaba en `test_automation_mcp.py`. El rango queda dentro
  del `mcp>=2.1,<3` de los dos programas: pip instala una 2.3 como mucho. Un programa con la 2.4 en su entorno
  vuelve a la 2.3 al reinstalar con `[mcp]`.

## v0.1.18 — 2026-12-18 — compatible

Compatible: ningún nombre público cambia y ningún cálculo cambia. Dos peticiones de OGR SupraBlock; OGR InfraBlock
las recibe con la etiqueta.

Probada contra este árbol, con el equipo ocupado al 40–60 % por otras sesiones:

- **Este repositorio:** 1280 pasados, 0 fallos, en paralelo y en serie.
- **OGR SupraBlock** en `31e131d` (fija la `v0.1.17`; con `--dev-core` y este árbol por delante en `PYTHONPATH`, sin
  tocar su `.venv`): 1460 pasados, 1 fallo. El fallo es `test_report_api.py`, que busca «OGR-CoreBlock 0.1.17» en su
  informe: la versión subió a 0.1.18 durante la corrida. Se va al fijar esta etiqueta.
- **OGR InfraBlock**: no se probó contra ella, por decisión de la propietaria (2026-12-18): las dos peticiones son de
  OGR SupraBlock y OGR InfraBlock tiene cambios a medias en su árbol (su R01-02), que hacen fallar 3 de sus tests de
  segmentos y escalado sin relación con esta versión. La recibe con la etiqueta; lo que puede notar es lo de
  `ValueBox` de abajo.

- Spec 014, cambio del 2026-12-18 (su R01-24): **un halo del color del fondo detrás de los rótulos de la
  estereográfica**, de 2,5 px alrededor de las letras, en la pantalla, el PNG, el SVG y el portapapeles: un rótulo
  cruzado por un círculo máximo de su mismo color se lee, y el círculo se sigue viendo a sus lados. Los rótulos se
  pintan en un píxel entero (antes, en uno fraccionario que Qt redondeaba). En el SVG el halo es un trazado y el
  rótulo sigue siendo texto.
- Spec 016, cambio del 2026-12-18 (su R01-29, RF-2): **`ValueBox` deja en el cuadro el número fuera de rango que
  se escribió**, con su borde rojo y su motivo, al salir del cuadro o con Intro (antes volvía al último valor
  aceptable: «-20» → «4°», «150» → «15°»). `value()` e `internal_value()` dan ese número mientras siga escrito: un
  programa que lea un cuadro sin mirar `invalid_reason()` verá lo escrito, no el último valor aceptable. Las
  flechas y la rueda siguen sin salir del rango, y `set_internal` y `set_range` siguen recortando a él.

## v0.1.17 — 2026-12-18 — compatible

Compatible: una norma predefinida más y un argumento opcional en cinco piezas de `ui`; ningún cálculo cambia.
Petición de OGR SupraBlock (su R01-20).

- Spec 009, cambio del 2026-12-17: **BS 8006-1:2010, sección 7 (taludes reforzados)** como norma predefinida,
  `STANDARDS["bs_8006_1_2010_section_7"]`, la última de la lista. Coeficientes de su tabla 21 (estado límite
  último): γG 1,2 y γQ 1,3, desfavorables y favorables (7.4.4.3: un coeficiente por carga); γc′ 1,6; γφ′ 1; γγ 0,8,
  para que el peso vaya × 1,5 (ffs) con γG 1,2; γa de adherencia 1,3 (fp); el resto 1 (fm y fn dependen del
  producto y de la obra; la presión de poro va sin coeficiente, 7.2.6). Su nombre en el editor, «BS 8006-1:2010,
  reinforced slopes» / «BS 8006-1:2010, taludes reforzados». Validada con la rotura plana a mano (FS
  0,975101413222629 con la norma, a 7e-16). 1,2 / 0,8 es 1,5 menos una ulp en binario: el peso sale
  × 1,4999999999999998. Un programa que liste las predefinidas la verá también (OGR InfraBlock incluido).
- Spec 016, cambio del 2026-12-17 (2): **`factor_uses`**, argumento por nombre de `FactorsTable`,
  `DesignStandardEditor`, `DesignStandardDialog`, `BoltPropertiesEditor` y `BoltPropertiesDialog`: por clave de
  `FACTORS`, una función que da en el idioma activo a qué se aplica el coeficiente. El texto va en la ayuda de su
  fila y, el de la fila elegida, en `FactorsTable.use_note`, una línea bajo la tabla que no ensancha el diálogo;
  se vuelve a pedir al cambiar de idioma. Sin el argumento nada cambia.
- Spec 016: la tabla de la pestaña de coeficientes del editor de bulones sigue ahora al idioma (antes se quedaba en
  el que se creó).

## v0.1.16 — 2026-12-17 — compatible

Compatible: solo se añade un nombre público; ningún cálculo cambia.

Probada contra este árbol (`745564c`; el código de `ogr_coreblock` no cambia después, solo la tolerancia de un test y
los textos). El equipo estuvo ocupado todo el rato por las suites de OGR FEM2D y un cálculo largo de OGR Slip2D de
otras sesiones, y por eso fallan tests de tiempos que no tocan nada de esta versión:

- **Este repositorio:** en paralelo, 1265 pasados, 0 fallos (antes de que se cargara el equipo); en serie, 1260
  pasados y 5 fallos, los 5 de tiempos (`test_geometry_batches`, `test_rule9`, `test_strength_batches`, dos de
  arrastre en `ui`). Tres de ellos, repetidos sobre la `v0.1.15` en una copia aparte, fallan igual (0,035–0,040 s
  frente a 0,035; 0,21 s frente a 0,2). La integración continua, en verde (Ubuntu y Windows, Python 3.11–3.13).
- **OGR InfraBlock** en `5d9aa71` (fija la `v0.1.14`; con `--dev-core` y este árbol por delante en `PYTHONPATH`, sin
  tocar su `.venv`, con `ogr-gui` 0.2.3): 1081 pasados, 0 fallos, 1 omitido (el que exige el núcleo fijado), con sus
  20 de tiempos.
- **OGR SupraBlock** en `2ddebc4` (fija la `v0.1.14`; igual): 1350 pasados, 13 fallos. Dos son los de la `v0.1.15`:
  `test_report_api.py` comprueba el texto «OGR-CoreBlock 0.1.14» y `test_slope_dialogs.py::
  test_the_window_and_the_api_make_the_same_slope` es su intermitente. Los otros 11 son de tiempos, de 2 a 10 veces
  más lentos (el servidor MCP tardó 18–33 s en arrancar). Cuatro de cálculo, repetidos alternando su núcleo fijado y
  este árbol bajo la misma carga, se comportan igual con los dos (el vuelco falla con los dos).

- Spec 005, cambio del 2026-12-17 (petición de OGR SupraBlock, su R01-22): **`JointStrength(model, params,
  waviness=0.0, *, max_angle=None)`**, una propiedad de junta evaluada valor a valor con floats, para lo que no
  puede ir por lotes (el vuelco). Comprueba la propiedad una vez (una inválida es `ValueError` con el `Code` de
  los lotes en `error.code`) y da `tau(σn)`, `shear(N, A)` (cara en contacto; 0 con A = 0),
  `beyond_angle_limit(σn)` y `beyond_jcs(σn)`, con los mismos valores que `shear_strength` y `shear_force`: las
  fórmulas escalares están junto a las de lotes en `strength/_criteria.py`, con las mismas operaciones en el mismo
  orden, y `tests/test_strength_scalar.py` compara las dos formas punto a punto. En Windows dan los mismos bits; en
  Linux NumPy usa sus propias rutinas de tan y log₁₀ y, con Barton-Bandis cerca de 90°, tan amplifica esa ulp a unos
  cientos (5·10⁻¹⁴ relativo): el test admite 4 ulp por el condicionamiento de tan en θ. Un σn o una N NaN o
  infinitos, o un área negativa o no finita, es `ValueError` con su código. ~0,9 µs por τ de Barton-Bandis y
  ~0,4 µs con la curva potencial, frente a 0,1–0,2 ms de `shear_force` con un caso. No divide por el coeficiente
  de la norma: quien lo usa divide, como con `shear_force`. La regla 3 de `AGENTS.md` lo dice como excepción a
  «todo por lotes».

## v0.1.15 — 2026-12-17 — compatible

Compatible: ningún nombre cambia ni desaparece; `bolt_forces` gana un argumento por nombre que, si no se da, deja
todo como antes. Cambia un número, del lado inseguro antes: el bulón que se acorta con la eficiencia binaria.

Probada contra este árbol (`5c4c8b2`, con `ogr-gui` `v0.2.4` en el entorno del núcleo):

- **Este repositorio:** 1252 pasados y 1 fallo, en serie, con los 33 tests de tiempos (4 min 22 s). El fallo era
  `test_package.py::test_the_version_is_written_once_and_matches_the_metadata`: el editable instalado seguía en
  0.1.14; reinstalado, pasa.
- **OGR InfraBlock** en `5d9aa71` (fija la `v0.1.14`; con `--dev-core`, en su `.venv`, con `ogr-gui` 0.2.3): 1081
  pasados, 0 fallos, 1 omitido (el que exige el núcleo fijado), en paralelo con sus 20 de tiempos.
- **OGR SupraBlock** en `2ddebc4` (fija la `v0.1.14`; igual): 1361 pasados, 2 fallos, en paralelo con sus 25 de
  tiempos. `test_report_api.py` comprueba el texto «OGR-CoreBlock 0.1.14»; `test_slope_dialogs.py::
  test_the_window_and_the_api_make_the_same_slope` es el intermitente que OGR SupraBlock apuntó con la `v0.1.14`:
  solo, pasa cuatro veces de cuatro.

- **El extra `[gui]` fija `ogr-gui` `v0.2.4`** (aviso de OGR-GUI del 2026-12-17): palabras de búsqueda en las
  acciones (`search_words`), la lupa del buscador que sigue al tema, `file_folders` y `window_places`. Compatible con
  la `v0.2.3`: sin cambios en `ogr_coreblock`. Lo que pide a cada programa está en el §4 de
  `CHANGELOG_v0.2.4.md` de OGR-GUI (OGR SupraBlock: `search_words`, `file_folders`, `window_places`; OGR InfraBlock:
  quitar la línea de `MainWindow.follow_theme` que rehace la lupa). Para reinstalar el entorno:
  `python -m pip install --force-reinstall "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.15"`.
- Spec 008, cambio del 2026-12-17 (petición de OGR InfraBlock, su R01-18; responde también a la anomalía de la
  fórmula lineal del aviso de sostenimiento a OGR SupraBlock):
  - **`bolt_forces(..., axis=None)`**: el eje ẑ de la eficiencia «Linear», g = |(b̂ × ẑ) · ŝ|, en ejes globales,
    (3,) o (N, 3), no hace falta unitario. Es el eje de la excavación: en un túnel, su eje; en un pozo, la vertical.
    Sin él, la vertical, como antes (OGR SupraBlock no cambia). Un eje nulo o no finito da `VECTOR_ZERO` o
    `VECTOR_NOT_FINITE` (RF-12). Con el eje del túnel, la malla del tutorial 03 del programa de referencia de
    túneles da sus FS (2,012, 0,473 y 0,620 frente a 2,484, 0,790 y 0,736 con la vertical); lo comprueba OGR
    InfraBlock con su `W08`.
  - **Un bulón que se acorta** (−b̂ · ŝ < 0) y cuya eficiencia se usa no da fuerza y falla por compresión con los
    tres métodos, salga por la junta que salga (RF-23). Antes, en una junta que se abre (modos A y C), «Cosine» y
    «Linear» ya le daban fuerza nula pero su modo de fallo era el del diagrama, y la binaria le daba toda su
    capacidad (en el `W11` de OGR InfraBlock, FS 0,253 frente a 0,210 de la referencia). Sin eficiencia, como
    antes.
- Spec 009: se conserva el criterio del núcleo en la ondulación y la tracción de la junta, el peso de la gunita y
  los tres coeficientes de anclajes, frente al programa de referencia de túneles (decisión de la propietaria del
  2026-12-17, por el R01-24 de OGR InfraBlock). Sin cambio de código.
- `docs/consumidores.md`: los dos programas fijan la `v0.1.14`.

## v0.1.14 — 2026-12-17 — compatible

Probada contra el commit `299faf6` (el `main` de esta versión, que solo cambia el número), con las mismas copias
limpias de cada programa que la `v0.1.13`, sus `Referencias` al lado y sin tocar sus `.venv`:

- **Este repositorio:** 1249 pasados y 1 fallo, en serie, con los 33 tests de tiempos. El fallo es de tiempos
  (`test_rule9.py::test_the_whole_repository_is_checked_in_less_than_three_seconds`): la corrida tuvo el
  procesador ocupado por otros trabajos; repetido solo, falla una vez y pasa la siguiente.
- **OGR InfraBlock** en `20a0d57` (fija la `v0.1.8`, con `--dev-core`): 1063 pasados, 0 fallos, 0 omitidos, en
  paralelo (5 min 33 s). La primera corrida se quedó colgada en un proceso de `test_mcp_server.py` (un núcleo
  al 100 % durante horas, después de 1038 tests en verde); ese archivo, solo, pasó cuatro veces de cuatro, y la
  corrida entera repetida, entera en verde.
- **OGR SupraBlock** en `9fd9dea` (fija la `v0.1.12`, con el núcleo instalado desde `299faf6`): 1355 pasados, 7
  fallos, en serie (15 min 45 s), con sus 25 tests de tiempos en verde. Son los mismos 7 de la `v0.1.13`, y
  ninguno viene de esta versión: `test_report_api.py` comprueba el texto «OGR-CoreBlock 0.1.12», y los otros 6
  (`test_columns.py`, `test_report_r01_10.py` y 4 de `test_windows_r01_15.py`) dependen del orden de sus propios
  tests.

Compatible: no cambia ningún nombre ni lo que devuelve un editor.

- Spec 016, cambio del 2026-12-17 (punto 4 del aviso de OGR-GUI de la `v0.2.3`, que nace de la R01-14 de OGR
  SupraBlock):
  - Las tablas de orientaciones, del bulón de usuario y de los coeficientes de una norma usan `fit_columns` de
    `ogr_ui.columns`: cada columna tan ancha como su cabecera y sus celdas; lo que sobra, para todas; si falta
    sitio, la tabla se desplaza y no corta. La cabecera es la de `ogr_ui.columns` y puede partir un título en
    dos líneas (RF-32).
  - **Los editores de las celdas caben.** El desplegable de la propiedad ocupa la celda entera y su columna es
    tan ancha como su nombre más largo con el cuadrado: era el «Joi…y 1» de la revisión de SupraBlock (88 px de
    132). Una casilla numérica cabe con su unidad («123456.75 kPa»: 83 px de 95) (RF-32).
  - La tabla de coeficientes pide el ancho que mide el ajuste, con el relleno del tema: el diálogo se abre sin
    barra horizontal (antes, a su tamaño mínimo, la tenía).
  - Las listas de propiedades (juntas, bulones, gunita) y la de normas usan `fit_list`: tan anchas como su
    nombre más largo y cada nombre entero en su ayuda (RF-31, RF-33).

## v0.1.13 — 2026-12-16 — compatible

Probada contra el commit `47dc172` (el de esta versión, con `ogr-gui` `v0.2.3`), con copias limpias del último
commit de cada programa, sus `Referencias` al lado y un entorno nuevo para cada una, sin tocar sus `.venv`. Las
de los dos programas, a la vez y con la máquina cargada por suites de otras sesiones (la propietaria pidió no
esperar):

- **Este repositorio:** 1247 pasados, 0 fallos, en serie, con los 33 tests de tiempos. En verde los ocho de
  tiempos que el aviso de OGR-GUI de la `v0.2.3` no pudo repetir con la máquina libre.
- **OGR InfraBlock** en `20a0d57` (fija la `v0.1.8`, con `--dev-core`): 1063 pasados, 0 fallos, 0 omitidos.
- **OGR SupraBlock** en `9fd9dea` (su `main` local, con la `v0.1.12` fijada, `--dev-core`): 1354 pasados, 8
  fallos, y el proceso se cayó al salir, después de los totales. Ninguno viene de esta versión:
  - `test_report_api.py::test_the_filter_the_mode_filter_and_the_scaling_used_are_written` comprueba el texto
    «OGR-CoreBlock 0.1.12» en el informe: cambia al fijar la `v0.1.13`.
  - `test_columns.py`, `test_report_r01_10.py` y 4 de `test_windows_r01_15.py` (su trabajo de R01-10, R01-14 y
    R01-15, sin subir): fallan solo en su corrida entera, también con el núcleo `25c2483` y la `ogr-gui` `v0.2.2`;
    corridos solos, sus 44 tests pasan con esta versión. Dependen del orden de sus propios tests.
  - `test_mcp_timing.py` (tiempos): pasa solo.

Compatible: no cambia ningún nombre ni lo que devuelve un editor.

- El extra `[gui]` fija `ogr-gui` `v0.2.3` (antes `v0.2.2`), por el aviso de OGR-GUI del 2026-12-16 (su spec 009,
  columnas de tabla que se leen enteras, a petición de OGR SupraBlock, su R01-14). Compatible: trae
  `ogr_ui.columns` (`fit_columns`, `fit_list`, `open_at_table_size`) y `ogr_ui.testing.columns` (`cuts`,
  `interface_fonts`), y no cambia nada de lo que usa el núcleo. Los programas la reciben con esta etiqueta: OGR
  SupraBlock puede cambiar su copia `ogr_suprablock.gui.columns` por `ogr_ui.columns`, y OGR InfraBlock poner
  el ajuste en sus tablas. Las tablas de los editores del núcleo todavía no lo usan.
- Spec 016, cambio del 2026-12-16 (petición de OGR SupraBlock, su R01-14; copia a OGR InfraBlock):
  - `JointOrientationTable`: la celda de la propiedad (o de una lista del programa) a la que se llega con Tab o
    Mayús+Tab abre su editor con la lista cerrada; un clic o una tecla en ella la abren como antes, y Alt+↓ la
    despliega (RF-8 precisado). La celda que se edita pinta solo su fondo bajo el editor: su nombre y su color ya
    no se ven dos veces.
  - `DesignStandardEditor`: la lista de normas es tan ancha como su nombre más largo (nunca menos de 220 px,
    `LIST_WIDTH`) y cada nombre está entero en su ayuda, también al añadir, importar, renombrar y cambiar de
    idioma o de letra (RF-31). Un programa que la ensanchaba por fuera (OGR SupraBlock, `fit_list`) puede dejar
    de hacerlo.

- Spec 001, cambio del 2026-12-16 (decisión de la propietaria): la integración continua ya no corre en macOS en
  cada empuje, PR y etiqueta (RF-18). macOS queda como un trabajo que solo corre lanzado a mano con la casilla
  «Run the suite on macOS too» (RF-53), para las versiones de un programa que lleven instalador. No cambia nada
  del paquete.

## v0.1.12 — 2026-12-16 — compatible

Probada contra `main` tras el PR #62 (`b8e7fb1`, el mismo árbol que `288824c`), con copias limpias del último
commit de cada programa, sus `Referencias` al lado y un entorno nuevo para cada una, sin tocar sus `.venv`:

- **OGR SupraBlock** en `05e2506` (su `main` local, con la fijación de la `v0.1.11` y su compensación de
  R01-09): 1207 pasados, 0 fallos, 1 omitido. La primera prueba, contra `47f2b37` (PR #61), dio 2 fallos de esa
  compensación: la vista adaptaba al leer la cámara, y las cámaras se adaptaban dos veces. Lo arregla el PR #62
  (T46).
- **OGR InfraBlock** en `20a0d57` (fija la `v0.1.8`, con `--dev-core`): 1061 pasados, 0 fallos, 2 omitidos (los
  dos de su runner que no se corren con `--dev-core`).
- **Este repositorio:** 1242 pasados, 0 fallos, en serie (PR #61); 1243 en paralelo con el PR #62.

Compatible: solo añade nombres y argumentos por nombre. Lo que cambia sin pedirlo es que la vista encuadra otra
vez al cambiar de tamaño (RF-40).

- Spec 015, cambio del 2026-12-16 (petición de OGR SupraBlock, su R01-09; copia a OGR InfraBlock):
  - `View3DOptions.frame`: lo que encuadra la vista, `"blocks"` (por defecto, como antes) o `"all"` (los
    bloques visibles más el entorno mostrado y los segmentos dibujados). Lo usan los datos nuevos, las vistas,
    las caras del cubo y el cambio de tamaño; unas opciones guardadas sin él toman `"blocks"` (RF-39).
  - La orden `zoom_fit_all` («Zoom to fit all» / «Encuadrar todo») junto a `zoom_fit`, en las acciones y en el
    menú contextual; cada una encuadra lo suyo y lo deja en la opción, que se emite. `View3DWidget.zoom_fit_all()`
    y `View3DCanvas.zoom_fit(target)`; `frame_points(target)` (RF-19).
  - Al cambiar de tamaño, una cámara como la dejó un encuadre se encuadra otra vez, y una movida a mano o
    fijada por el programa conserva su punto mirado y lo que cabe en el lado corto del panel
    (`camera.kept`); también un tamaño cambiado con la vista oculta. Sin historial ni `view_changed` (RF-40).
    Un programa que reencuadraba al cambiar de tamaño puede dejar de hacerlo; si lo sigue haciendo en un filtro
    del cambio de tamaño, la vista no adapta otra vez las cámaras que él fija: cada cámara recuerda su tamaño y
    `camera()` la devuelve tal cual (T46).

## v0.1.11 — 2026-12-15 — compatible

Probada contra `main` tras el PR #59 (`eee031e`), con copias limpias del último commit de cada programa, sus
`Referencias` al lado y sin tocar sus `.venv`:

- **OGR SupraBlock** en `df88350` (fija la `v0.1.10`): 1158 pasados, 0 fallos, 1 omitido.
- **OGR InfraBlock** en `20a0d57` (fija la `v0.1.8`, con `--dev-core`): 1061 pasados, 1 fallo, 1 omitido. El
  fallo es un test de tiempos suyo, `test_scaling_timing.py::test_the_quick_start_tutorial_scaled_by_a_trace_takes_less_than_600_ms`
  (668 ms). Con la `v0.1.10` publicada, en el mismo entorno y con el procesador libre, da lo mismo
  (655–704 ms frente a 692–713 ms): no viene de esta versión, que no toca la geometría. Se avisa a OGR
  InfraBlock.
- **Este repositorio:** 1234 pasados, 0 fallos, en paralelo. En serie, 1233 y un test de tiempos de la regla 9
  (3,12 s frente a 3 s, con otras sesiones trabajando), que pasa las dos veces que se repite solo. La integración
  continua de `main` en `eee031e`, en verde en los tres sistemas.

Compatible: solo añade nombres y argumentos por nombre, y arregla un redondeo.

- Spec 016, cambio del 2026-12-15 (2) (peticiones abiertas de OGR InfraBlock y OGR SupraBlock):
  - `BoltPropertiesEditor` y `BoltPropertiesDialog` aceptan `application=False`: sin la fila de la aplicación,
    y pasivas todas las propiedades (RF-25). Nuevo `application_shown()`.
  - `ShotcreteProperty`, `ShotcretePropertiesEditor` y `ShotcretePropertiesDialog`: la lista de propiedades de
    gunita con nombre y color, y las usadas sin poder borrarse (RF-26).
  - `ColourButton` se exporta en `ogr_coreblock.ui.editors`.
  - `JointOrientationTable.set_row_colours()`, la señal `rows_deleted(list)` (antes de `changed`) y
    `set_first_number()` (RF-27 a RF-29); `row_colours()` y `first_number()` los devuelven.
  - `ogr_coreblock.colours` con `BLOCK_PALETTE` y `block_colour`, sin Qt; `ogr_coreblock.ui.colours` da los
    mismos objetos.
  - `ValueBox` devuelve exactamente el valor interno que se le dio mientras no se edite (RF-30): 15 m
    mostrados en pies volvían como 15,000000001464 m.
  - Importar `ValueBox`, `EditorDialog`, `Units` o `ColourButton` ya no carga scipy ni matplotlib (0,2 s
    frente a 1,6–2,1 s): el paquete de editores da sus nombres al pedirlos, y `Units` y `format_cell` viven
    en `ui/editors/display.py`. Los nombres y las rutas de siempre siguen valiendo.
- Spec 015, cambio del 2026-12-15 (2) (respuesta de OGR InfraBlock a la `v0.1.3`):
  - Un asa sin color se dibuja con la tinta del tema, no con el color de selección (RF-26).
  - `set_data` con otro `front_trend` pone cada panel en su vista para el nuevo rumbo, con la cámara vieja
    en su historial y `view_changed` (RF-6); con `keep_cameras=True`, como antes. Un programa que ya ponía
    las cámaras al cambiar el rumbo puede dejar de hacerlo.

## v0.1.10 — 2026-12-15 — compatible

Probada contra `main` tras el PR #56 (`992cef4`; el árbol de `acd6af6`, que se probó, solo cambia en un
test), en copias limpias del último commit de cada programa, con sus `Referencias` al lado y sin tocar
sus `.venv`:

- **OGR SupraBlock** en `9b1cd67` (fija la `v0.1.9`): 1158 pasados, 0 fallos, 1 omitido, en serie.
- **OGR InfraBlock** en `20a0d57` (fija la `v0.1.8`, con `--dev-core`): 1062 pasados, 0 fallos, 1
  omitido, en serie (el test del runner con `--dev-core`, repetido con una copia del núcleo al lado).
- **Este repositorio:** 1219 pasados, 0 fallos, en serie; la integración continua del PR #56, en verde en
  Ubuntu y Windows. En macOS corrió una vez: falló solo el test nuevo de la primera tecla, porque allí
  la tecla de edición es Intro y no F2; corregido en `a29704e`. Las tres veces siguientes GitHub canceló
  el job sin darle máquina.

Compatible: arregla dos defectos de interfaz y añade un argumento por nombre.

- Spec 015, cambio del 2026-12-15 (petición de OGR SupraBlock, su R01-06; OGR InfraBlock, su R01-26): la
  vista 3D vuelve a repintarse tras `set_data`, `set_options`, `set_selection`, `set_segment_selection`,
  `reset_drags`, `maximize`, el clic que elige un bloque, el arrastre de un bloque y Escape. Desde la
  `v0.1.3` no lo hacía hasta que algo de fuera la repintaba: el `update()` de `_stale()` había quedado
  detrás de un `return`. Los programas pueden quitar su compensación al subir la etiqueta.
- Spec 016, cambio del 2026-12-15 (petición de OGR SupraBlock, su R01-07; OGR InfraBlock, su R01-27,
  punto 1): una celda de la tabla de orientaciones abierta con una tecla guarda esa tecla («70» quedaba
  «0»). `ValueBox`, la caja de ángulos de la estereográfica y la de porcentaje de la vista 3D seleccionan
  al entrar solo si no se ha tecleado nada desde que tomaron el foco (B8).
- Spec 016, cambio del 2026-12-15 (petición de OGR SupraBlock, su R01-04; OGR InfraBlock, su R01-17):
  `JointPropertiesEditor` y `JointPropertiesDialog` aceptan `max_angle=None`, el ángulo máximo de
  Barton-Bandis con que calcula el programa (spec 005, RF-9), y `JointPropertiesEditor.set_max_angle`
  lo cambia y redibuja la curva y la tangente (RF-24). Sin él, nada cambia.

**Lo estable que se añade:** `JointPropertiesEditor(..., max_angle=None)`,
`JointPropertiesEditor.set_max_angle`, `JointPropertiesEditor.max_angle`,
`JointPropertiesDialog(..., max_angle=None)`.

## v0.1.9 — 2026-12-15 — compatible

Compatible: solo añade. Nada de lo publicado cambia, y ningún programa usa lo
nuevo hasta que lo adopte.

Probada en serie contra `main` tras el PR #54 (`efca31f`), en copias limpias
del último commit de cada programa, con sus `Referencias` al lado, el núcleo
de ese árbol y OGR-GUI `v0.2.2` por delante (`--dev-core`, sin tocar sus
`.venv`):

- **OGR SupraBlock** en `3499d81`: 1061 pasados, 0 fallos, 1 omitido (el test
  que solo vale con un núcleo distinto del fijado).
- **OGR InfraBlock** en `20a0d57`: 1063 pasados, 0 fallos.
- **Este repositorio:** 1215 pasados, 0 fallos, en serie; la integración
  continua de los PR #53 y #54, en verde en los tres sistemas.

### El extra `[gui]` fija `ogr-gui` `v0.2.2`

Compatible (aviso de OGR-GUI del 2026-12-14). La `v0.2.2` añade
`ogr_ui.widgets.StatusLabel`, un rótulo de la barra de estado que no ensancha
la ventana: responde al punto 1 del aviso de OGR SupraBlock (su R01-36). El
núcleo no lo usa ni cambia código. Los programas lo reciben con esta etiqueta:
OGR SupraBlock cambia su `StatusLabel` por el de `ogr_ui`, y OGR InfraBlock lo
usa en los rótulos de su barra cuyo texto crece.

### Spec 018: el vigilante de los grupos de procesos

Compatible: solo añade. Aviso de OGR SupraBlock del 2026-12-14 (su R01-36):
los procesos de un `ProcessPoolExecutor` con arranque «spawn» sobrevivían a
un programa que terminaba de golpe (matado por el sistema, abortado por Qt,
`os._exit`) y se quedaban esperando trabajo para siempre.

`ogr_coreblock.processes.watch_parent()` se da como `initializer` del grupo,
o se llama **lo primero** desde el inicializador del programa (o desde una
tarea). Cada proceso del grupo termina, en menos de 5 s desde que muere el
padre, sin ejecutar su limpieza de salida y sin escribir nada; mientras el
padre vive, no cambia ni un bit de los resultados ni el cierre ordenado. Solo
se garantiza con «spawn». Crear y cerrar el grupo sigue siendo de cada
programa. Solo importa la biblioteca estándar. Es estable pero no de cálculo:
queda fuera de la regla 3, como `testing` y la automatización.

**Lo estable** (lo comprueba `tests/test_processes.py`):

- `processes`: `watch_parent` (sin parámetros).

Cómo la adoptan los programas, cada uno en un commit suyo: OGR SupraBlock
pasa `initializer=watch_parent` y borra su `_watch_parent`; OGR InfraBlock
llama a `watch_parent()` como primera línea de `_start_worker`, en sus dos
motores, antes de cargar el proyecto.

## v0.1.8 — 2026-12-14 — compatible

Compatible: solo arregla. Ningún nombre ni opción del runner cambia.

Probada contra `main` tras el PR #50 (`45017cb`), en copias limpias del
último commit de cada programa, con sus `Referencias` al lado y el núcleo en
ese árbol (`--dev-core`, sin tocar sus `.venv`), en serie, y comparada en las
mismas condiciones con la `v0.1.7`. El PC de desarrollo estaba cargado por
otras sesiones.

- **OGR SupraBlock** en `477b342`: 1040 pasados y 7 fallos, igual que con la
  `v0.1.7` (1040 y 7). Ninguno viene del núcleo:
  - 5 son de tiempos (con la `v0.1.7`, 4 de ellos y el arranque del programa
    no, pero sí `test_slope_dialogs.py`, que falla de vez en cuando);
  - `test_views_display.py::test_every_colour_moves_a_drawing` y uno de
    `test_sensitivity_window.py` fallan igual con los dos núcleos.
  - En una primera corrida en serie, el proceso murió (*Segmentation fault*)
    al empezar `test_views_display.py`, tras 812 tests. No se repitió ni con
    este núcleo ni con la `v0.1.7`.
- **OGR InfraBlock** en `abd4fd3`: 1062 pasados y 1 fallo, el de tiempos de
  siempre (el tutorial escalado por una traza); con la `v0.1.7`, 1061 y 2. En
  una primera corrida se quedó colgado más de una hora en
  `test_automation_adoption.py::test_rf26_rf27_while_the_user_computes_the_agent_waits_and_its_cancel_never_stops_the_user`
  (el canal con la ventana, no la limpieza); no se repitió con ninguno de
  los dos núcleos.
- **Este repositorio:** la suite en serie pasa salvo 2 tests de tiempos por
  la carga, los mismos que falla `main` antes del cambio; la integración
  continua del PR #50 está en verde.

- Spec 001, cambio del 2026-12-14 (aviso de OGR SupraBlock): la limpieza
  entre tests (RF-15) borra solo las ventanas de primer nivel **sin padre**,
  y cada una se lleva sus menús, desplegables y diálogos (RF-52). Antes
  borraba todo lo que Qt da como de primer nivel, menús incluidos, sin un
  orden fijo. Si el menú de una barra de herramientas que no cabe se
  borraba antes que su ventana, el proceso podía morir sin traza en Python
  (`0xC0000005`; OGR SupraBlock lo vio 1 de cada 4–7 veces en un archivo de
  tests con gráficas). Aquí la caída no se reprodujo, así que el test
  comprueba qué se borra y que todo desaparece con su ventana.

## v0.1.7 — 2026-12-14 — compatible

Compatible: solo añade. Nada de lo publicado cambia, y ningún programa usa lo
nuevo hasta que lo adopte (spec 017, E4).

Probada contra `main` tras el PR #43 (`bd926bd`), en copias limpias del
último commit de cada programa, con sus `Referencias` al lado y el núcleo en
ese árbol (`--dev-core`, sin tocar sus `.venv`). El PC de desarrollo estaba
cargado al 57–80 % por otras sesiones.

- **OGR SupraBlock** en `e96fc6b`: 1039 pasados y 8 fallos. Ninguno viene
  del núcleo:
  - 6 son de tiempos: el diseño de bermas, el histograma, la flexión, el
    arranque del servidor MCP, el de la ventana y el vuelco.
  - `test_report_api.py` espera «OGR-CoreBlock 0.1.5» en el informe, la
    versión que fija.
  - `test_slope_dialogs.py::test_the_window_and_the_api_make_the_same_slope`
    falla una vez de cada dos suelto, también con su `v0.1.5` instalada.
- **OGR InfraBlock** en `3583e74`: 1059 pasados y 2 fallos:
  - El de tiempos de siempre, el tutorial escalado por una traza.
  - `test_mcp_server.py`: se quedó colgado y lo paré. Usa la copia del
    canal de InfraBlock, no la del núcleo. Repetido varias veces en un
    mismo proceso, `test_rf9_rf12_with_a_window…` falla o se cuelga igual
    con su `v0.1.6` instalada. InfraBlock ya contó en el aviso de la
    `v0.1.6` que este archivo se le colgó 9 horas. Encaja con el fallo que
    esta versión arregla en el canal del núcleo: los canales seguidos de
    un mismo proceso compartían dirección.
- **Este repositorio:** la suite sin tiempos pasa, con `[gui,mcp]` y sin
  extras, y la integración continua del PR #43 está en verde. Con la
  máquina cargada fallan 8 o 9 tests de tiempos de otras specs. Queda
  repetirlos con la máquina libre.

### Spec 017: la automatización común

El canal con la ventana, los trabajos largos, la llamada por nombre, los
mensajes y el servidor MCP que OGR InfraBlock (I-015) y OGR SupraBlock (S-017)
tenían copiados pasan al núcleo. Son tres partes:

- `ogr_coreblock.automation`, sin extras;
- `ogr_coreblock.automation.mcp`, con el extra nuevo `[mcp]`
  (`mcp>=2.1,<3`, MIT, que trae pydantic);
- `ogr_coreblock.ui.agent_bridge`, con `[gui]`.

Es interfaz estable, pero no de cálculo: queda fuera de la regla 3, como
`ogr_coreblock.testing`.

**Lo estable** (nombres y parámetros; lo comprueba
`tests/test_automation_stable.py`):

- `automation.messages`: `Term`, `Messages`, `Said`, `said_of`,
  `ProjectError`, `FieldError`, `CODES`, `check_messages`.
- `automation.program`: `Program`, `Catalog`, `KINDS`, `program_problems`,
  `check_program`.
- `automation.calls`: `call`, `error_info`, `translate`, `is_message`, `same`.
- `automation.jobs`: `Jobs` (con `WAIT_SECONDS` 2 s y `KEEP_FINISHED` 50).
- `automation.bridge`: `settings_folder`, `discovery_path`, `read_discovery`,
  `find_window`, `BridgeServer`, `BridgeClient`, `Router`, `encode`, `decode`,
  `error_to_wire`, `error_from_wire` (con `PROTOCOL` 1, `FAMILIES` y
  `MAX_BYTES` 256 MiB).
- `automation.mcp.description`: `ServerDescription`.
- `automation.mcp.server`: `build_server`, `tool_parameters`,
  `tool_description`, `json_safe`.
- `automation.mcp.contract`: `contract`.
- `automation.mcp.cli`: `main`, `default_build`.
- `ui.agent_bridge`: `AgentBridge`.

**Los ocho códigos que dice el núcleo** (RF-10). El programa los tiene en su
catálogo con estos campos, y `check_messages` lo comprueba en su suite:

| Código | Campos | Plantilla recomendada (R7) |
|---|---|---|
| `api.internal` | operation, kind, detail | `{operation} failed unexpectedly ({kind}): {detail}` |
| `api.unknown_operation` | name | `There is no operation «{name}»` |
| `api.argument_unknown` | operation, argument, arguments | `{operation} has no argument «{argument}»: it takes {arguments}` |
| `api.argument_missing` | operation, argument | `{operation} needs the argument «{argument}»` |
| `api.project_needed` | count | `Give the project (project_id): {count} projects are open` |
| `job.unknown` | job_id | `There is no job «{job_id}»` |
| `mcp.outside_workdir` | path, workdir | `{path} is outside the working folder {workdir}: files are written only inside it` |
| `compute.cancelled` | — | `The calculation was cancelled: the results shown are out of date` |

**Guía de adopción** (cada programa, cuando quiera y en un commit suyo):

- **Qué sustituye cada parte:**
  - `core/messages.py`: la maquinaria pasa a `automation.messages`. El
    catálogo se queda en el programa, como `Messages(MESSAGES)`. `say` y
    `FieldError(code, path, **fields)` siguen siendo del programa, como
    envoltorios finos.
  - `api/ops/__init__.py` (`call`): pasa a `automation.calls.call`.
  - `api/language.py` o `api/errors.py`: pasan a `automation.calls`.
  - `api/jobs.py`: pasa a `automation.jobs`.
  - `api/bridge.py`: pasa a `automation.bridge`.
  - `mcp_server/server.py` y `mcp_server/cli.py`: pasan a
    `automation.mcp.server` y `automation.mcp.cli`. Las herramientas propias
    se registran con `server.state.own`.
  - `gui/agent_bridge.py`: pasa a `ui.agent_bridge.AgentBridge`, con un
    adaptador de la aplicación.
- **El catálogo declara, además de lo de hoy:**
  - las rutas que lee y las que escribe cada operación;
  - qué operaciones escriben en el fichero de origen;
  - el parámetro de los campos abiertos;
  - qué operaciones abren o cierran un proyecto.

  `program_problems` dice lo que falta.
- **Lo que cambia para los agentes:**
  - Las dos: se pueden leer rutas en cualquier carpeta, pero solo se
    escribe dentro de la carpeta de trabajo (E5). Para OGR SupraBlock,
    leer fuera es nuevo; para OGR InfraBlock, el rechazo de escrituras
    fuera es un cambio que anunciará su `CHANGELOG.md`.
  - OGR InfraBlock: todas sus herramientas pasan a declarar
    `openWorldHint` falso (R3). `server_info` da la carpeta de trabajo
    resuelta (R13).
  - Las dos: el texto de `server_info`, `job_get`, `job_cancel` y
    `job_list` pierde la cita de la spec del programa («RF-10:»). El de
    `server_info` dice que solo se escriben ficheros dentro de la carpeta.
  - Las dos: un «cancelar» del agente ya no para un cálculo que lanzó el
    usuario (R4).
  - Las dos: una petición del agente espera a que acabe el cálculo del
    usuario, en vez de ejecutarse dentro de él (anomalía A1).
  - Las dos: un error que llega por el canal con un código desconocido es
    `api.internal` (R1).
  - OGR InfraBlock: su traductor ya no viaja por el canal (anomalía A2).
- **Comprobación en seco, sin tocar los programas.** Las herramientas de
  cada programa, construidas con el núcleo, se compararon con las de su
  servidor de hoy, con `contract`:
  - **OGR SupraBlock** (`e96fc6b`): de 85 herramientas, las 81 de
    operaciones tienen el mismo nombre, esquema, descripción y anotaciones.
    Solo cambia el texto de las cuatro del servidor.
  - **OGR InfraBlock** (`3583e74`): de 106 herramientas, todos los esquemas
    son iguales. Las anotaciones solo añaden `openWorldHint` falso, y solo
    cambia el texto de las cuatro del servidor. `language_set` y
    `view_image` las registra el programa con `state.own`.
  - La guía (`<programa>://guide`) es igual en las dos.
- **Un error reconstruido.** El `FieldError` que llega por el canal es el
  del núcleo, no la subclase del programa: quien capture la subclase en ese
  camino no lo verá.
- **Cancelar un trabajo sin proyecto** (`batch_run`) quita de la cola todas
  las peticiones del agente que esperan: el protocolo 1 no distingue
  peticiones.

## v0.1.6 — 2026-12-13 — compatible

Compatible: solo añade un código; donde antes había resultado, el resultado
es el mismo. Probada contra el commit del PR #40 (`c7a40be`), con copias
limpias del último commit de cada programa, sus `Referencias` al lado y el
núcleo en ese árbol (`--dev-core`, sin tocar sus `.venv`). OGR SupraBlock en
`e182805`: 925 pasados y 1 fallo de interfaz que depende del tiempo (la
selección al entrar en la caja de intervalos del diálogo de sensibilidad),
que falla igual con la `v0.1.5` instalada (6 de 6 veces suelto, con el PC
cargado). OGR InfraBlock en `3f8c1c7`: 1060 pasados y 1 fallo de tiempos (el
tutorial escalado por una traza), el mismo que con la `v0.1.4` y la `v0.1.5`.

- Spec 010, cambio del 2026-12-13 (aviso de OGR InfraBlock al adoptar la
  `v0.1.5`): compatible, solo añade un código. `best_fit` ya no lanza la
  excepción de NumPy (`All-NaN slice encountered`) cuando ninguna candidata se
  puede definir: valores cuyo rango desborda, con la desviación infinita. Es
  `FIT_UNDEFINED` (108), con NaN, y el resto del lote no cambia.

## v0.1.5 — 2026-12-12 — compatible

Compatible: solo arregla; donde antes había resultado, el resultado es el
mismo. Probada contra el commit del PR #37 (`64fd0db`), con copias limpias del
último commit de cada programa, sus `Referencias` al lado y el núcleo en ese
árbol (`--dev-core`, sin tocar sus `.venv`). OGR SupraBlock en `db4e657`:
873 pasados, 0 fallos, 0 omitidos. OGR InfraBlock en `4972a6f`: 1013
pasados y 1 fallo de tiempos (el tutorial escalado por una traza, 654–964 ms
con 600 de límite), que falla igual con la `v0.1.4` instalada (649–733 ms) y
pasó en una primera corrida sin sus referencias. El PC de desarrollo estaba
cargado por otros procesos.

- Spec 010, cambio del 2026-12-12 (aviso de OGR SupraBlock): compatible,
  solo arregla. `histogram` ya no lanza la excepción de NumPy cuando no puede
  partir el rango en los intervalos pedidos: valores iguales salvo en la
  última cifra (dos cuñas que empatan a 1e-15) abren media unidad por cada
  lado, como los valores iguales. Un rango con algún límite dado que no se
  puede partir, o uno de los valores que desborda, es
  `HISTOGRAM_RANGE_INVALID`. Mismo tiempo que antes.

## v0.1.4 — 2026-12-11 — compatible

Compatible: solo añade; sin `ruler_axes`, las reglas son las de la `v0.1.3`.
Probada contra el commit del PR #34 (`efeddcf`), con copias limpias del
último commit de cada programa y el núcleo en ese árbol (`--dev-core`, sin
tocar sus `.venv`, porque otra sesión trabajaba en InfraBlock). OGR InfraBlock
en `8ed42be`: 832 pasados y 4 fallos, todos de tiempos y los mismos 4 que con
la `v0.1.3` instalada. OGR SupraBlock en `855ee38`: 638 pasados y 2 fallos de
tiempos (arranque y vuelco); con la `v0.1.2` falla el del vuelco, y el
arranque ya se midió igual con los dos núcleos en la `v0.1.3`. El PC de
desarrollo seguía cargado por procesos ajenos.

- Spec 015, cambio del 2026-12-11 (2) (aviso de OGR InfraBlock al adoptar la
  `v0.1.3`): compatible, solo añade. `View3DData.ruler_axes`: los ejes del
  programa, tres `(nombre, vector unitario)` ortogonales. Cada regla toma el
  signo del eje más alineado con su borde, sus cifras crecen hacia donde
  apunta (también hacia la izquierda o hacia abajo) y lleva su nombre con la
  unidad, «Z (m)», en el extremo hacia el que crecen. Con el eje paralelo al
  borde, la cifra es su coordenada exacta. Sin ejes, nada cambia.

## v0.1.3 — 2026-12-11 — compatible

Compatible: solo añade; un programa que no pide nada nuevo ve la misma vista
3D. Probada contra el commit `c3b90f9` (el mismo árbol que `be63565`) con las
suites de OGR InfraBlock (en `7056cce`: 819 pasados y 4 fallos, todos tests de
tiempos; sin ellos, 809 pasados y 0 fallos) y de OGR SupraBlock (en `958a990`:
556 pasados, 2 fallos de tiempos y 1 omitido, el que comprueba la versión
fijada). Los fallos de tiempos también salen con la `v0.1.2` en el mismo
momento (2 en InfraBlock y 1 en SupraBlock): el PC de desarrollo tenía un
servidor de modelos de lenguaje local cargándolo. El arranque de SupraBlock,
medido tres veces con cada núcleo, tarda lo mismo (2,7 s con los dos).

- Spec 015, cambio del 2026-12-11 (petición de OGR InfraBlock, I-011):
  compatible, solo añade; sin tocar nada, la vista 3D hace lo mismo que antes.
  - Segmentos que se eligen: `Segments3D(pickable=True)` y un clic emite
    `segment_selection_changed(capa, índice)`. Bloque y segmento son una sola
    selección: al pasar de uno a otro se emite **primero** la selección vacía
    del que se suelta (`selection_changed("")` o
    `segment_selection_changed("", -1)`). `set_segment_selection`,
    `segment_selection` y `segment_at`.
  - Dato rápido de un segmento: `Segments3D(tips=(...))`.
  - Asas: `Handle3D(key, ends, constraint, surface, plane_point,
    plane_normal, snap, colour)` en `View3DData.handles`. Un asa mueve
    extremos de segmentos con su desplazamiento (los dos extremos de un bulón
    lo trasladan; el final de uno y el principio de otro mueven su vértice
    común). Va libre, sobre un plano o sobre una superficie de contexto, y se
    engancha a vértices de bloques, superficies o segmentos. Señales
    `handle_moved`, `handle_released` y `handle_cancelled`. No se agarra
    con su bloque fuera de su sitio.
  - Reglas en los paneles ortogonales: `View3DOptions.show_rulers` (apagadas
    por defecto) y la orden «Rulers in orthogonal views»; origen y unidad en
    `View3DData.ruler_origin` y `ruler_unit`.
  - Nombres de panel del programa: `View3DData.panel_names`.
  - `set_camera(key, camera, remember=True)` y
    `set_data(data, keep_cameras=False)`.

## v0.1.2 — 2026-12-08 — compatible

Compatible: solo añade. Los programas que usan nombres internos de la regla 9
tienen que cambiar su test (ver abajo). Probada contra el commit `152a2a1`
con las suites de OGR InfraBlock (446 pasados, 0 fallos, en paralelo y en
serie) y de OGR SupraBlock (267 pasados, 0 fallos, 1 omitido: el que
comprueba la versión fijada); los dos solo cambiaron su test de la regla 9.

- Spec 004, cambio del 2026-12-08 (petición de OGR InfraBlock, I-005): un
  bloque de muchas partes convexas se calcula mucho más deprisa. `block` hace
  juntas las partes con el mismo número de semiespacios y mide la persistencia
  solo sobre los puntos reales de cada cara: un bloque de 60 partes de 6
  semiespacios pasa de 197 ms a 9 ms y uno de 100 de 815 ms a 22 ms. Sin
  cambio de interfaz. Los números no cambian con un solo bloque; en lotes, las
  áreas y los centros de cara pueden cambiar en la última cifra (hasta 4e-16
  relativo). La persistencia es la misma, bit a bit. `block_measures` y
  `scale_block` mejoran con él.

- Spec 006, aviso de OGR SupraBlock del 2026-12-08: la documentación de
  `block_equilibrium` dice que `exposed` da la presión necesaria con el
  criterio de túneles, y que en taludes la referencia usa
  max(0, (FS_d · D − R) / área de la cara del talud), que calcula el programa.
  Ningún número cambia.

- Spec 001, cambio del 2026-12-08: la lista de la regla 9 se guarda solo como
  huellas (SHA-256) en `ogr_coreblock.testing.rule9`, sin nombres ni trozos de
  nombres en el código; se detecta exactamente lo mismo que antes. Nuevo y
  estable: `rule9.sample()`, un nombre inventado que la comprobación prohíbe,
  para los tests de los programas. Desaparecen `FORBIDDEN` y los fragmentos
  internos de la lista (`_R`, `_SUFFIXES` y los demás): un test que los use
  tiene que pasar a `sample()`. `versioned_files`, `violations` y
  `binary_metadata` no cambian.

## v0.1.1 — 2026-12-08 — compatible

Solo añade: los programas suben la etiqueta sin cambiar nada (y reinstalan su
entorno, que trae OGR-GUI 0.2.1).

- El extra `[gui]` fija OGR-GUI `v0.2.1` (era `v0.2.0`), que trae el buscador
  de órdenes (`ogr_ui.command_search`, Ctrl+K) que piden OGR SupraBlock y OGR
  InfraBlock; se importa de `ogr_ui`, no de aquí. Compatible con la 0.2.0.
- Spec 016 (extra `[gui]`): `ogr_coreblock.ui.editors`, los editores comunes
  de los dos programas, cada uno como widget y como diálogo no modal: la tabla
  de orientaciones de juntas (`JointOrientationTable`, pegar desde una hoja de
  cálculo con el informe de lo que se salta, distribuciones de buzamiento y de
  dirección de buzamiento o dispersión de Fisher por fila), las propiedades de
  junta (`JointPropertiesEditor`, los tres modelos de la spec 005 con su
  gráfica τ–σn), los bulones (`BoltPropertiesEditor`, los siete tipos de la
  spec 008 con su diagrama de fuerza y el bulón de usuario en CSV), la gunita
  (`ShotcreteEditor`), la distribución de un dato (`DistributionEditor`, con
  su densidad) y la norma de diseño (`DesignStandardEditor`, con importar y
  exportar). Los datos, sin Qt, en `ogr_coreblock.ui.editors.model`; el
  español, registrado al importar. matplotlib dibuja las gráficas (ya estaba
  en el extra). Falta la demostración manual de la propietaria para cerrar la
  spec.
- Spec 001 (cambio del 2026-12-07, RF-46): `--skip-timed` en el runner (y
  `skip_timed` en `runner.main`), que omite los tests de tiempos con su motivo.
  La integración continua la usa: sus máquinas pasaban los límites, que son los
  del PC de desarrollo. Compatible.

## v0.1.0 — 2026-12-07 — compatible

Primera versión: no hay ninguna anterior con la que romper. La fijan OGR
SupraBlock y OGR InfraBlock.

- Conocido: con el renderizador por software de Apple (la máquina virtual de
  macOS de la integración continua), el contexto translúcido de la vista 3D no
  se dibuja. Los tests omiten esa comprobación allí, con su motivo, y el
  diagnóstico sigue pendiente (spec 015, cambio del 2026-12-07).
- Spec 001: paquete `ogr-coreblock` con la versión escrita una vez
  (`ogr_coreblock.__version__`), el subpaquete `ogr_coreblock.ui` (solo con el
  extra `[gui]`) y la tabla de la interfaz pública (`ogr_coreblock.public`,
  vacía todavía).
- Spec 001 (cambio del 2026-12-07): `ogr_coreblock.testing`, para que OGR
  SupraBlock y OGR InfraBlock prueben con lo mismo que el núcleo. `runner`: el
  runner de la suite (`cli`, `main`, `Hooks`, `pinned_from_pyproject`) con la
  configuración de cada repositorio (`own`, `shared`, `pinned`, `label`,
  `serial_every`, `run_folders`, `hooks`), las líneas `tree:` y `shared:`, la
  negativa con código 2 ante otro árbol u otra versión del núcleo y
  `--dev-core`. `rule9`: la regla 9 con la lista única de nombres
  (`versioned_files`, `violations`, `binary_metadata`). `header`: la cabecera
  de licencia (`header_problems`). Solo biblioteca estándar y sin Qt.
  `tests/_runner.py` queda como envoltorio y `tests/_suite.py` desaparece.
- Spec 001: runner de tests propio, en paralelo por defecto y en serie cada
  100 commits; tests de capas, de independencia de `ogr-core`, de la regla 9,
  de licencia y de publicación; integración continua.
- Spec 002: `ogr_coreblock.orientation`, el convenio de orientaciones de la
  suite de bloques (x Este, y Norte, z arriba; buzamiento/dirección de
  buzamiento y trend/plunge en grados) y sus operaciones por lotes: normales y
  polos, líneas, rumbo con la regla de la mano derecha o izquierda,
  declinación, diferencia de acimuts, ecuación del plano, normal orientada
  hacia un punto, buzamiento aparente, intersección de dos planos, punto de
  tres planos, ángulos, proyección sobre un plano y ejes locales de una línea
  (vectores, puntos, tensores y orientaciones). Cada resultado lleva `valid` y
  `code` (`Code`) por caso. Son las primeras entradas de `ogr_coreblock.public`.
- Spec 003: la proyección estereográfica (geometría) en
  `ogr_coreblock.orientation`: proyección de igual ángulo e igual área en los
  dos hemisferios y su inversa (también fuera del disco), círculos máximos,
  conos y conos de fricción como polilíneas de tamaño fijo con NaN entre
  tramos, circunferencias exactas en igual ángulo, redes de eje cualquiera
  (polar, ecuatorial, personalizada), puntos del borde y trazos radiales.
  Códigos nuevos al final de `Code` (20-24).
- Spec 005: `ogr_coreblock.strength`, la resistencia al corte de las juntas por
  lotes: Mohr-Coulomb, Barton-Bandis (sin límite de ángulo salvo que se pida,
  marcado por encima de 70° y con σn ≥ JCS) y curva potencial, con la
  ondulación sumada a cualquiera de ellos; τ (`shear_strength`), fuerza
  resistente y de tracción de una cara con su contacto (`shear_force`),
  cohesión y fricción instantáneas (`instantaneous`), la curva τ–σn
  (`strength_curve`) y la tabla de modelos, parámetros, rangos y valores por
  defecto (`MODELS`). Un lote puede mezclar modelos. Códigos nuevos al final de
  `Code` (32-46).
- Spec 006: `ogr_coreblock.mechanics`, el equilibrio de un bloque rígido por
  lotes con m caras de normales exteriores (las de la spec 004): modo y
  dirección de movimiento (`sliding_direction`; cae, se levanta, desliza sobre
  una cara o por la intersección de dos, estable), fuerzas normales, FS sin
  sostenimiento, con sostenimiento y de caída, el mayor y cuál gobierna, sismo
  en un vector o en la dirección de deslizamiento y presión de sostenimiento
  necesaria (`block_equilibrium`), y filtro de modos (`mode_allowed`). El FS de
  un bloque estable es infinito. Códigos nuevos al final de `Code` (47-54).
- Spec 007: `ogr_coreblock.water`, las presiones de agua sobre las caras de un
  bloque por lotes: la presión por cota con Hu (`water_table_pressure`), por
  superficie de agua (`water_surface_pressure`) y lineal por puntos
  (`linear_pressure`) en cualquier punto, para contornos y para los vértices;
  la fuerza de agua sobre polígonos planos convexos (`water_force`), exacta con
  la presión en los vértices (recortada por la línea de presión nula, sin
  succión) o por subdivisión con una función de puntos, con su centro de
  presiones, área mojada, presiones media y máxima, la precisión alcanzada y la
  suma por caso para `active` de la spec 006; y los polígonos de las caras de un
  bloque de la spec 004 (`face_polygons`). `WATER_UNIT_WEIGHT` = 9,81 kN/m³.
  Códigos nuevos al final de `Code` (55-64).
- Spec 008: `ogr_coreblock.support`, el sostenimiento de un bloque por lotes de
  N bloques con M bulones: los siete tipos de bulón (`BoltType`) con su tabla
  de parámetros y valores por defecto (`BOLT_TYPES`); cómo cruza cada bulón su
  bloque, con la longitud dentro y la anclada y el motivo si no actúa
  (`bolt_crossing`); su capacidad a tracción por el diagrama de fuerza
  (`bolt_capacity`, `force_diagram`); su modo de deformación (Windsor 1996),
  su eficiencia («Cosine», «Linear» o la binaria), la fuerza que aplica (la
  tabla de tracción y corte), su modo de fallo y las sumas activa y pasiva
  para la spec 006 (`bolt_forces`); la capacidad a corte y el peso de la
  gunita (`shotcrete_force`) y la fuerza de una presión de sostenimiento, con
  dirección (`pressure_force`). Códigos nuevos al final de `Code` (65-77).
- Spec 009: `ogr_coreblock.design`, las normas de diseño y los coeficientes
  parciales: los quince coeficientes con su clave, símbolo, grupo y sentido
  (`FACTORS`, `Factor`); las normas predefinidas «none» y Eurocódigo 7 DA1-C1,
  DA1-C2, DA2 y DA3 con los valores del anejo A de EN 1997-1 (`STANDARDS`); las
  normas de usuario (`DesignStandard.derive`, nombres únicos) y su archivo JSON
  versionado (`StandardsFile`); y, por lotes, los valores de cálculo de las
  juntas (`design_joint`), el peso (`design_weight`), las cargas por su clase
  (`design_load`, `LoadAction`, `LoadEffect`), el agua (`design_water`), el
  sismo (`design_seismic`), los bulones (`design_bolts`) y la gunita
  (`design_shotcrete`). `block_equilibrium` (spec 006) gana el argumento
  opcional `strength_factor`, el divisor de la resistencia de cada cara; sin él
  no cambia nada (compatible). Códigos nuevos al final de `Code` (78-81).
- Spec 010: `ogr_coreblock.statistics`, distribuciones, muestreo y resultados
  probabilísticos. Las ocho distribuciones (`Distribution`, `DISTRIBUTIONS`)
  dadas por media, desviación y mínimo y máximo relativos, truncadas, con sus
  límites (`check_distribution`), densidad y función de distribución
  (`distribution_density`), inversa (`distribution_quantile`), «3σ»
  (`three_sigma`) y estadístico de Kolmogorov-Smirnov (`ks_statistic`); Fisher
  (`fisher_orientations`, `fisher_k`, `fisher_deviation`) y planos de
  buzamiento y dirección muestreados aparte (`normalize_plane`); el plan de
  muestreo `Sampling` (`RandomVariable`, `FisherVariable`, `PlaneVariable`,
  `Correlation`; Monte Carlo o Latin Hypercube, semilla 10116 o del reloj, una
  secuencia por variable, correlación de rangos de Iman y Conover); y los
  resúmenes por conjuntos de resultados (`value_statistics`, `fs_statistics`
  con las probabilidades de rotura y de deslizamiento y los infinitamente
  estables aparte, `reliability_index`, `histogram`, `percentiles`,
  `best_fit`). Códigos nuevos al final de `Code` (82-94).
- Spec 011: `ogr_coreblock.io`, la importación de juntas. `JointImport.from_file`
  lee el formato de proyecto de la versión 8 del programa de redes
  estereográficas (el ZIP con los textos de datos y de vistas, o el de datos
  con el de vistas aparte, reconocidos por su contenido, con límites de tamaño
  y sin extraer nada al disco): formatos dip/dip direction, rumbo derecho y
  trend/plunge del polo, global o por tramo, declinación, cantidad, tramos,
  familias con su nombre y planos de usuario. `JointImport.from_csv` lee CSV
  con cabeceras en inglés o español. Las filas omitidas y los avisos van con su
  línea y su código; hay duplicados (`without_duplicates`) y resumen
  (`summary`). En `ogr_coreblock.statistics`, `set_statistics` (media vectorial,
  N, R, K de Fisher, desviación y conos de variabilidad y de confianza, con o
  sin pesos) y `terzaghi_weights` (`TraverseKind`). Códigos nuevos al final de
  `Code` (95-104).
- Spec 014 (extra `[gui]`): `ogr_coreblock.ui.stereonet`, el widget de
  estereográfica de los dos programas. `StereonetWidget` dibuja con `QPainter`
  los planos (círculo, marca y etiqueta «J1 45/125»), polos con el color de su
  familia, intersecciones que calcula él, líneas con su trazo radial, conos,
  nubes de polos y rejillas de la spec 003, con las roturas resaltadas con un
  anillo y una leyenda que se mueve; menú contextual y acciones para el menú
  del programa, diálogo de opciones no modal, texto para la barra de estado,
  edición arrastrando el polo o el círculo (paso de 1°, libre con Ctrl,
  Escape cancela) y en campos, y salida a PNG, SVG y portapapeles; datos y
  opciones en `StereonetData` y `StereonetOptions` (con diccionario). En
  `ogr_coreblock.ui`: los colores de estado por tema (`colours`) y el español
  de las piezas, registrado al importar.
- La licencia en `pyproject.toml` como expresión SPDX (`license =
  "AGPL-3.0-or-later"`, setuptools 77 o posterior para construir).
