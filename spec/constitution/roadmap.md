# Roadmap

> Estado (2026-12-30): las dieciocho specs están hechas y publicadas; la
> última versión es la `v0.1.34`. Una spec nueva, o un cambio de una hecha,
> necesita la aprobación de la propietaria antes de su plan.

La spec 016 es una sola con tres entregas (a, b, c), porque los programas
necesitan sus editores en momentos distintos.

El orden por fases de los tres repositorios, y qué necesita cada spec de los
otros, está en el roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona). Este es el mismo orden visto desde aquí.

El orden sigue las dependencias: cada fila necesita las anteriores que cita.
La última columna es la primera versión publicada que trae la spec: los
programas (OGR SupraBlock y OGR InfraBlock) la reciben al fijar esa etiqueta o
una posterior. Los cambios de una spec ya hecha están en «Hecho» y en el
`CHANGELOG.md`, con la versión que los trae.

| Spec | Qué | Depende de | Estado | Versión |
|---|---|---|---|---|
| 001 | Esqueleto, runner de tests y reglas (regla 9, SPDX, etiquetas, consumidores) | — | **Hecho** (2026-12-06) | `v0.1.0` |
| 002 | Orientaciones y planos | 001 | **Hecho** (2026-12-06) | `v0.1.0` |
| 003 | Proyección estereográfica (geometría) | 002 | **Hecho** (2026-12-06) | `v0.1.0` |
| 004 | Poliedros convexos y códigos de semiespacios | 002 | **Hecho** (2026-12-06) | `v0.1.0` |
| 005 | Resistencia de juntas | 001 | **Hecho** (2026-12-07) | `v0.1.0` |
| 006 | Equilibrio de bloque rígido | 004, 005 | **Hecho** (2026-12-07) | `v0.1.0` |
| 012 | Unidades | 001 | **Hecho** (2026-12-07) | `v0.1.0` |
| 007 | Presiones de agua sobre una junta | 004 | **Hecho** (2026-12-07) | `v0.1.0` |
| 008 | Sostenimiento (bulones, gunita, presión) | 004, 006 | **Hecho** (2026-12-07) | `v0.1.0` |
| 013 | Escalado de bloques | 004 | **Hecho** (2026-12-07) | `v0.1.0` |
| 014 | Widget de estereográfica | 003 | **Hecho** (2026-12-07) | `v0.1.0` |
| 015 | Vista 3D de bloques | 004 | **Hecho** (2026-12-07) | `v0.1.0` |
| 016a | Editores comunes: orientaciones y propiedades de junta | 002, 005, 012 | **Hecho** (2026-12-08) | `v0.1.1` |
| 016b | Editores comunes: bulones y gunita | 008, 012 | **Hecho** (2026-12-08) | `v0.1.1` |
| 016c | Editores comunes: distribuciones y normas | 009, 010, 012 | **Hecho** (2026-12-08) | `v0.1.1` |
| 009 | Normas de diseño y coeficientes parciales | 006 | **Hecho** (2026-12-07) | `v0.1.0` |
| 010 | Distribuciones y muestreo | 001, 002 | **Hecho** (2026-12-07) | `v0.1.0` |
| 011 | Importación de juntas | 002, 010 | **Hecho** (2026-12-07) | `v0.1.0` |
| 017 | Automatización común: mensajes, llamadas, trabajos, canal con la ventana y servidor MCP (petición de OGR SupraBlock) | 001 | **Hecho** (2026-12-14) | `v0.1.7` |
| 018 | Grupo de procesos de cálculo: el vigilante del programa (aviso de OGR SupraBlock) | 001 | **Hecho** (2026-12-15) | `v0.1.9` |

## Hitos

El borrador planeaba tres versiones: la 0.1.0 con un bloque determinista en
seco, la 0.2.0 con agua, sostenimiento, escalado y las dos vistas, y la 0.3.0
con normas, probabilístico, importación y editores. Las specs 001 a 015
estuvieron hechas antes de la primera etiqueta, así que salieron todas juntas
en la `v0.1.0`, y nada de lo publicado después ha roto la interfaz: la serie
sigue en 0.1 (un cambio compatible sube el tercer número, `AGENTS.md`).

- **`v0.1.0`** (2026-12-07) — specs 001 a 015. Validación de partida: ORWA
  (FS 1,751) y la tabla del caso de partida de túneles.
- **`v0.1.1`** (2026-12-08) — spec 016 (las tres entregas) y `--skip-timed`
  del runner (001).
- **`v0.1.2`** (2026-12-08) — bloques de muchas partes más rápidos (004) y la
  lista de la regla 9 como huellas (001).
- **`v0.1.3`** y **`v0.1.4`** (2026-12-11) — segmentos, asas y reglas en la
  vista 3D (015).
- **`v0.1.5`** (2026-12-12) y **`v0.1.6`** (2026-12-13) — el histograma y el
  mejor ajuste sin excepciones de NumPy (010).
- **`v0.1.7`** (2026-12-14) — spec 017.
- **`v0.1.8`** (2026-12-14) — la limpieza de ventanas entre tests borra cada
  ventana con lo suyo (001).
- **`v0.1.9`** (2026-12-15) — spec 018 y el extra `[gui]` con `ogr-gui` `v0.2.2`.
- **`v0.1.10`** (2026-12-15) — la vista 3D vuelve a repintarse (015), la primera tecla de una celda y el
  ángulo máximo de Barton-Bandis en el editor (016).
- **`v0.1.11`** (2026-12-15) — los pedidos abiertos de los dos programas: editores de bulones sin
  aplicación, lista de gunitas, color, aviso y número de las filas, paleta sin Qt, la caja que no redondea
  y editores ligeros (016); el color por defecto de un asa y las cámaras con otro frente (015).
- **`v0.1.12`** (2026-12-16) — la vista 3D encuadra el bloque o todo, con «Encuadrar todo», y encuadra otra
  vez al cambiar de tamaño (015).
- **`v0.1.13`** (2026-12-16) — con el tabulador, la lista de la propiedad se abre cerrada y la celda en
  edición no se pinta bajo su editor; los nombres de las normas caben en su lista (016). La integración
  continua, sin macOS salvo a mano (001). El extra `[gui]` con `ogr-gui` `v0.2.3`.
- **`v0.1.14`** (2026-12-17) — las tablas y listas de los editores con `ogr_ui.columns`, y los editores de
  las celdas que caben enteros (016).
- **`v0.1.15`** (2026-12-17) — el eje de la eficiencia «Linear» y la fuerza nula del bulón que se acorta
  (008). El extra `[gui]` con `ogr-gui` `v0.2.4`.
- **`v0.1.16`** (2026-12-17) — `JointStrength`: una propiedad de junta evaluada valor a valor, para el vuelco de
  OGR SupraBlock (005).
- **`v0.1.17`** (2026-12-18) — BS 8006-1:2010, sección 7, como norma predefinida (009) y el texto «a qué se
  aplica» de cada coeficiente en los editores de normas y de bulones (016), petición de OGR SupraBlock (su R01-20).
- **`v0.1.18`** (2026-12-18) — un halo detrás de los rótulos de la estereográfica (014) y el número fuera de rango
  que se queda en su cuadro (016), dos peticiones de OGR SupraBlock (su R01-24 y su R01-29).
- **`v0.1.19`** (2026-12-19) — el extra `[gui]` con `ogr-gui` `v0.2.5` (las fuentes de iconos no son letras para
  `interface_fonts()`, el último fallo de orden de OGR SupraBlock), y el extra `[mcp]` por debajo de la 2.4 del
  SDK, que cambiaba el contrato (017).
- **`v0.1.20`** (2026-12-20) — la cara de un bloque delante de una superficie del contexto en su mismo plano
  (015), petición de OGR SupraBlock (su R01-38).
- **`v0.1.21`** (2026-12-20) — un programa congelado pregunta a un proceso hijo si VTK dibuja (015), petición de
  OGR SupraBlock (su spec 021, RF-20).
- **`v0.1.22`** (2026-12-20) — el extra `[gui]` con `ogr-gui` `v0.2.6` y los diálogos de los editores que no cambian
  de tamaño ni mueven OK (016), petición de OGR SupraBlock (su R01-39, punto 2).
- **`v0.1.23`** (2026-12-20) — las partes finas se miden (plana por su espesor, cara nula por su anchura) y
  `angle_tol` para la prueba de no acotado (004), petición de OGR InfraBlock (su R01-03); cambia resultados.
- **`v0.1.24`** (2026-12-21) — sin eficiencia ni corte, un bulón en el modo F no aplica fuerza y falla por compresión
  (008), petición de OGR SupraBlock (su R02-02); cambia resultados, del lado seguro.
- **`v0.1.25`** (2026-12-22) — el extra `[gui]` con `ogr-gui` `v0.2.7` (la entrada X,Y que acepta «264.5 303», la
  barra de estado que recorta otra vez el mensaje e `install_style` para el estilo de la suite), dos peticiones de
  OGR InfraBlock a OGR-GUI (su R01-09 y su R01-28).
- **`v0.1.26`** (2026-12-23) — seis peticiones de OGR InfraBlock: los decimales por defecto según la unidad (012), los
  rótulos junto a un punto, los contornos sin luz y la leyenda de los segmentos en 3D (015), el diagrama de fuerza de
  un bulón (008), la fila de la estadística siempre a la vista y los métodos de eficiencia en español (016), y `block`
  con pocas filas más barato (004).
- **`v0.1.27`** (2026-12-23) — el extra `[gui]` con `ogr-gui` `v0.2.8` (su spec 016: la casilla numérica dice por qué
  rechaza lo que rechaza, y vale siempre lo que muestra).
- **`v0.1.28`** (2026-12-24) — las juntas de los proyectos de la versión 7 y del archivo de resultados de la versión 9 del
  programa de redes estereográficas (011), petición de OGR SupraBlock (su R02-18).
- **`v0.1.29`** (2026-12-24) — un proyecto de juntas dañado (ZIP) da su error, y no el de la biblioteca (011).
- **`v0.1.30`** (2026-12-25) — la forma y el tamaño de los símbolos de la estereográfica (014), el modo alámbrico y el
  grosor de las aristas de la vista 3D (015), petición de OGR SupraBlock (su R02-28), y el extra `[gui]` con `ogr-gui`
  `v0.2.11` (más paletas, el intervalo por su tamaño y una tabla propia; los bordes de los botones y los campos).
- **`v0.1.31`** (2026-12-25) — el giro vertical de la vista 3D sigue al cursor, como el horizontal (015), petición de la
  propietaria.
- **`v0.1.32`** (2026-12-26) — la cabecera de licencia nombra solo al autor (001, RF-23), decisión de la propietaria; cada
  programa cambia sus cabeceras en el mismo commit en que la fija.
- **`v0.1.33`** (2026-12-29) — en Mac, el programa ya no se cierra solo al dibujar la vista 3D (015, RF-48), ficha R03-53 de
  la revisión de OGR SupraBlock.
- **`v0.1.34`** (2026-12-30) — en Mac, a la vista 3D ya no le faltan caras ni líneas (015, RF-49 y RF-50).

Qué fija cada programa está en `docs/consumidores.md`.

## Hecho

- **001** Esqueleto, runner de tests y reglas — 2026-12-06, PR #1
  (`spec/completed/001-esqueleto-runner-y-reglas/`). Pendiente de la `v0.1.0`:
  comprobar `pip install` por etiqueta, sin extras y con `[gui]`.
  Cambio del 2026-12-07 hecho (RF-32 a RF-45): el runner, la regla 9 y la
  cabecera como `ogr_coreblock.testing`, para OGR SupraBlock y OGR InfraBlock;
  publicado en la `v0.1.0` (2026-12-07), con las suites de los dos programas
  en verde contra ella.
  Cambio del 2026-12-08 hecho (RF-21, RF-42 y RF-45 cambiados, RF-47 a RF-51
  nuevos; PR #25): la lista de la regla 9 como huellas, sin nombres ni trozos
  en el código, y `rule9.sample()` para los programas. Publicado en la
  `v0.1.2` (2026-12-08), con las suites de los dos programas en verde contra
  ella.
  Cambio del 2026-12-14 **aprobado** (RF-15 cambiado y RF-52 nuevo, aviso de
  OGR SupraBlock): la limpieza entre tests borra solo las ventanas sin padre,
  y cada una se lleva sus menús; compatible, **hecho** (T44–T47, PR #50,
  validado el 2026-12-14) y publicado en la `v0.1.8` (2026-12-14).
- **002** Orientaciones y planos — 2026-12-06
  (`spec/completed/002-orientaciones-y-planos/`): `ogr_coreblock.orientation`,
  validada contra Wyllie y Mah (2004) y los manuales y tutoriales de los
  programas de referencia. Desbloquea C-003, C-004, C-010, C-011 y C-016a; los
  programas la reciben con la `v0.1.0`.
- **003** Proyección estereográfica (geometría) — 2026-12-06
  (`spec/completed/003-proyeccion-estereografica/`): `ogr_coreblock.orientation`
  (`project`, `unproject`, círculos, conos, redes), validada contra las
  ecuaciones de Priest (1985) en las notas de Amadei y Brady y Brown (2004).
  Desbloquea C-014.
- **004** Poliedros convexos y teoría de bloques — 2026-12-06
  (`spec/completed/004-poliedros-convexos/`): `ogr_coreblock.geometry` (bloques por semiespacios y
  por partes convexas, medidas, trazas, cruces de segmento, códigos, pirámides, finitud y
  removibilidad), validada contra soluciones cerradas, el §7 del manual de teoría de túneles, ORWA,
  los problemas 5–7 del manual de verificación de cuñas y Brady y Brown (2004). El bloque máximo
  (RF-14) pasó a los programas y a la 013, y la reducción de cuñas de encaje (RF-22) a la 013
  (RF-11). Desbloquea C-007, C-013, C-015 y, con C-005, C-006; los programas la reciben con la
  `v0.1.0`.
  Cambio del 2026-12-08 hecho (RF-23 y RF-24 nuevos, petición de OGR InfraBlock): bloques
  compuestos de muchas partes en lote, sin cambio de interfaz (60 partes en 9 ms, antes 197).
  Publicado en la `v0.1.2` (2026-12-08), con las suites de los dos programas en verde contra ella
  (la terna de I-005 con 200 vértices, 85–96 ms, antes ~430).
  Cambio del 2026-12-20 **implementado** (T25–T26; petición de OGR InfraBlock, su R01-03): una parte es plana por su
  espesor (3V/S) y una cara nula por su anchura (2A/P), no por L³ y L²; la tolerancia angular de la prueba de no
  acotado, un argumento (`angle_tol`). Las ocho cuñas con cola de la referencia, con la tolerancia por defecto.
  Publicado en la `v0.1.23` (PR #84 y #85).
  Cambio del 2026-12-23 **implementado** (T27, RF-25; petición de OGR InfraBlock, su R01-13): una llamada a `block` con
  pocas filas cuesta menos (una fila, de 2,5 a 2,1 ms de mediana y 0,8 la mejor), con los mismos bits; sin publicar.
- **005** Resistencia de juntas — 2026-12-07
  (`spec/completed/005-resistencia-de-juntas/`): `ogr_coreblock.strength` (Mohr-Coulomb,
  Barton-Bandis y curva potencial con ondulación; τ, fuerza por cara con contacto y tracción,
  cohesión y fricción instantáneas, curva τ–σn y la tabla de modelos y parámetros), validada contra
  el caso de partida y el §7 del manual de teoría de túneles, la figura 9 de Hoek (2007, cap. 4) y
  los 96 casos de Miller (1988) de los manuales de verificación. Desbloquea C-006 (con C-004, ya
  hecha) y C-016a; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-17 **implementado** (T9–T11, petición de OGR SupraBlock, su R01-22): `JointStrength`,
  una propiedad evaluada valor a valor con floats, con los mismos valores que los lotes; publicado en la `v0.1.16`.
- **006** Equilibrio de bloque rígido — 2026-12-07
  (`spec/completed/006-equilibrio-de-bloque-rigido/`): `ogr_coreblock.mechanics` (modo y dirección
  de movimiento de Goodman y Shi para m caras, fuerzas normales de Hoek y Bray, FS sin
  sostenimiento, con sostenimiento y de caída, el mayor y cuál gobierna, sismo en un vector o en la
  dirección de deslizamiento, presión de sostenimiento necesaria como pasiva y filtro de modos),
  validada contra ORWA, el caso de partida y el §7 del manual de teoría de túneles, los problemas
  1–7 del manual de verificación de cuñas en taludes (Kovari y Fritz 1976, Kumsar et al. 2000,
  Priest 1993) y su bulón simple, y el caso por defecto de taludes. Desbloquea C-008 y C-009 y, en
  los programas, S-004, S-005, S-007, S-008, S-009, S-015, I-005, I-007 e I-008; la reciben con la
  `v0.1.0`.
- **007** Presiones de agua sobre una junta — 2026-12-07
  (`spec/completed/007-presiones-de-agua/`): `ogr_coreblock.water` (presión por cota con Hu, por
  superficie de agua y lineal por puntos en cualquier punto; fuerza, centro de presiones y área mojada
  sobre polígonos planos convexos, exacta con la presión en los vértices o por subdivisión con una
  función, sin succión; suma por caso para la 006; polígonos de las caras de un bloque de la 004),
  validada contra soluciones cerradas de la hidrostática, Hoek (2007) (rotura plana de Sau Mau Ping, con
  y sin grieta), Wyllie y Mah (2004), apéndice III, y el manual de verificación de cuñas en taludes (agua
  embalsada y juntas llenas, 16 FS, y Priest 1993). Desbloquea, con C-006, S-007 e I-007; los programas
  la reciben con la `v0.1.0`.
- **008** Sostenimiento: bulones, gunita y presión — 2026-12-07
  (`spec/completed/008-sostenimiento/`): `ogr_coreblock.support` (siete tipos de bulón con su tabla de
  parámetros y valores por defecto; cómo cruza cada bulón su bloque, Lw, La y el motivo si no actúa;
  diagrama de fuerza y capacidad; modos de deformación de Windsor, eficiencia «Cosine», «Linear» y la
  binaria, tabla de la fuerza aplicada, modo de fallo y sumas activa y pasiva para la 006; gunita con
  su capacidad a corte y su peso; presión de sostenimiento con dirección), validada contra los 18 FS
  de la tabla 2.1.5 del manual de verificación de cuñas en taludes, el §7 del manual de teoría de
  túneles, la cuenta de la gunita de las ayudas y la presión necesaria de la 006. Desbloquea, con
  C-016b, S-009 e I-009; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-17 **implementado** (T10–T12, petición de OGR InfraBlock, su R01-18): `axis` en
  `bolt_forces`, el eje ẑ de «Linear» (el de la excavación; la vertical por defecto), y eficiencia y fuerza
  nulas con compresión para el bulón que se acorta con los tres métodos; publicado en la `v0.1.15`.
  Cambio del 2026-12-20 **implementado** (T13–T15, petición de OGR SupraBlock, su R02-02): sin eficiencia ni corte,
  un bulón en el modo F no aplica fuerza y falla por compresión (la verificación 2.2 de rotura plana medida en la
  referencia); publicado en la `v0.1.24`.
  Cambio del 2026-12-23 **implementado** (T16, RF-24 a RF-26; petición de OGR InfraBlock, su R01-08): el diagrama de
  fuerza y la intersección de un bulón como puntos en el espacio (`bolt_diagram`, `intersection_mark`) y los colores
  de los modos de fallo; sin publicar.
- **009** Normas de diseño y coeficientes parciales — 2026-12-07
  (`spec/completed/009-normas-de-diseno/`): `ogr_coreblock.design` (los quince coeficientes con su
  símbolo, grupo y sentido; «none» y el Eurocódigo 7 DA1-C1, DA1-C2, DA2 y DA3 del anejo A de
  EN 1997-1; normas de usuario y su archivo JSON versionado; y, por lotes, los valores de cálculo de
  juntas, peso, cargas por su clase, agua, sismo, bulones y gunita) y el divisor de la resistencia de
  cada cara en `block_equilibrium` (006), validada contra EN 1997-1 (Frank et al. 2004), las capturas
  de los diálogos de coeficientes de los programas de referencia y el tutorial de diseño con el
  Eurocódigo 7 del de cuñas en taludes (seis FS con y sin norma a ±0,0001). BS 8006 y el formato de
  normas del programa de referencia quedaron fuera. Desbloquea C-016c (con C-010) y, como blanda,
  S-001, S-004, S-008, S-009, I-001, I-003 e I-009; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-17 **implementado y validado** (T11–T12, 2026-12-18; RF-4 vuelve; petición de OGR
  SupraBlock, su R01-20, parte B): BS 8006-1:2010, sección 7 (taludes reforzados), como norma predefinida, con
  los coeficientes de su tabla 21, validada con la rotura plana a mano; compatible, publicado en la `v0.1.17`.
- **010** Distribuciones, muestreo y resultados probabilísticos — 2026-12-07
  (`spec/completed/010-distribuciones-y-muestreo/`): `ogr_coreblock.statistics` (las ocho
  distribuciones de los programas de referencia con media, desviación y relativos, truncadas, con sus
  límites, densidad, función de distribución, inversa, 3σ y estadístico de Kolmogorov-Smirnov; Fisher
  con K o desviación de Butler y buzamiento y dirección por separado normalizados; el plan de muestreo
  `Sampling` con Monte Carlo o Latin Hypercube, semilla 10116 o del reloj, una secuencia por variable y
  correlación de rangos de Iman y Conover; y los resúmenes por conjuntos: estadísticos con los
  infinitamente estables aparte, probabilidades de rotura y de deslizamiento, índices de fiabilidad
  normal y lognormal, histograma, percentiles y mejor ajuste), validada contra Hoek (2007), cap. 8
  (normal truncada y Sau Mau Ping probabilístico: 1,34, 0,23, 6,4 %), Fisher (1953), McKay et al.
  (1979), Iman y Conover (1982), Massey (1951) y el índice lognormal del tutorial probabilístico del
  programa de taludes. El contraste con el tutorial probabilístico de túneles pasó a I-012. Desbloquea,
  con C-009, C-016c; y C-011, S-012, S-014 e I-012; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-12 **aprobado** (aviso de OGR SupraBlock): un histograma cuyo rango NumPy no
  puede partir (valores iguales salvo en la última cifra) abre media unidad por cada lado, o da
  `HISTOGRAM_RANGE_INVALID`, en vez de lanzar una excepción; compatible, **implementado** (PR #37) y
  publicado en la `v0.1.5`.
  Cambio del 2026-12-13 **aprobado** (aviso de OGR InfraBlock al adoptar la `v0.1.5`): un ajuste en que
  ninguna candidata se puede definir (un rango que desborda) es `FIT_UNDEFINED` en vez de lanzar una
  excepción; compatible, **implementado** (PR #40) y publicado en la `v0.1.6`.
- **011** Importación de juntas — 2026-12-07
  (`spec/completed/011-importacion-de-juntas/`): `ogr_coreblock.io` (`JointImport.from_file` lee el
  formato de proyecto de la versión 8 del programa de redes estereográficas —el ZIP con los textos de
  datos y de vistas, o el de datos solo con el de vistas aparte, reconocidos por su contenido—, con
  los formatos dip/dip direction, rumbo derecho y trend/plunge del polo, global o por tramo, la
  declinación, la cantidad, los tramos, las familias con su nombre y los planos de usuario;
  `JointImport.from_csv` lee CSV en inglés o español; las filas omitidas y los avisos con su línea y
  código, los duplicados y el resumen de lo que no se importa) y, en `ogr_coreblock.statistics`,
  `set_statistics` (media vectorial alineada por el eje principal, N, R, K de Fisher con pesos
  normalizados, desviación y conos de variabilidad y de confianza) y `terzaghi_weights` (línea o plano
  de muestreo, ángulo mínimo), validada contra el manual de verificación del programa de redes
  estereográficas (65,4771/111,4391) y los informes de siete archivos de muestra (23 familias, sus K y
  conos a la sexta cifra, con y sin Terzaghi), Fisher (1953), Diederichs (1990) y Terzaghi (1965). Las
  filas de testigos orientados, sondeos curvos y clinorregla no se importan (la clinorregla, sin
  fuente que la reproduzca). Desbloquea, como blanda, S-003, S-012, I-004 e I-012; los programas la
  reciben con la `v0.1.0`.
  Cambio del 2026-12-24 **implementado** (PR #92) y publicado en la `v0.1.28` (petición de OGR SupraBlock, su R02-18): los proyectos de la versión
  7 y el archivo de resultados de la versión 9 (RF-1, RF-7, RF-16 a RF-19); compatible. Otro del mismo día (PR #93), en la
  `v0.1.29`: el error de un ZIP dañado (RF-7).
- **012** Unidades — 2026-12-07 (`spec/completed/012-unidades/`): `ogr_coreblock.units` (las trece
  magnitudes y los seis sistemas de los programas de referencia con sus claves y símbolos, los de la
  suite; factores exactos desde el pie, la libra y g_n; peso específico del agua de cada sistema;
  `to_internal` y `from_internal` por lotes, con exponente para el a de la curva potencial;
  `Quantity.of_unit` para los símbolos de las tablas del núcleo; decimales por magnitud y
  `UnitSystem.format`, que escribe como `ogr_ui.numbers`, sin ceros falsos), validada contra NIST SP
  811 (2008), Wyllie y Mah (2004, apéndice IV) y las ayudas de los programas de referencia. Ningún
  cálculo del núcleo importa `units` (test de capas) y los 97 cálculos públicos anteriores dicen sus
  unidades en un párrafo «Units:» (test). Tabla en `docs/unidades.md`. Desbloquea S-001, S-002 e
  I-001 y, como blanda, S-005; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-23 **implementado** (T10, RF-12; petición de OGR InfraBlock, decidido por la propietaria): los
  decimales por defecto van con la unidad (5 en MPa, 3 en toneladas); sin publicar.
- **013** Escalado de bloques — 2026-12-07 (`spec/completed/013-escalado-de-bloques/`):
  `ogr_coreblock.geometry` (`block_measures`: traza sobre las caras libres, la mayor o la suma,
  persistencia, volumen, peso, área expuesta, altura de vértice y longitud; `scaled_half_spaces`: el
  bloque escalado respecto a un centro moviendo las juntas, la homotecia cuando las caras quietas pasan
  por él; `scale_block`: el factor de cada límite, el menor y el que gobierna, por fórmula en la
  homotecia y por barrido y bisección si no; `scale_to_line`: la reducción de una cuña de encaje hasta
  una recta), validada contra el bloque plano por defecto del programa de taludes (27,67 m, 555,5 m³,
  14 443,1 kN), la cuña del §9 del manual de túneles (5,208 m³, 5,103 m²) y las reglas del tutorial de
  tamaño de cuña y de las ayudas de escalado. El bloque máximo y la posición del bloque escalado quedan
  en los programas (S-004 RF-2, I-005 RF-2, I-010). Desbloquea S-015 e I-010 y, como blanda, S-004; los
  programas la reciben con la `v0.1.0`.
- **014** Widget de estereográfica — 2026-12-07 (`spec/completed/014-ui-estereografica/`):
  `ogr_coreblock.ui.stereonet` (extra `[gui]`): `StereonetWidget` dibuja con `QPainter` la red de la spec
  003 con planos (círculo, marca de buzamiento y etiqueta «J1 45/125»), polos con el color de su familia,
  intersecciones que calcula él, líneas con su trazo radial, conos, nubes de polos y rejillas polar,
  ecuatorial y personalizada; roturas con el color de estado y un anillo; leyenda que se mueve y no tapa
  la red; menú contextual con las mismas acciones que el programa pone en su menú; diálogo de opciones no
  modal; texto para la barra de estado; edición arrastrando el polo o el círculo (1°, libre con Ctrl,
  Escape cancela) y en campos; PNG, SVG y portapapeles; temas e idiomas en vivo. `ogr_coreblock.ui.colours`
  (colores de estado por tema, contraste ≥ 3:1) y el español de las piezas. Validada contra las funciones
  de la spec 003 (1e-12 en el disco), la ec. 12 de las notas de Amadei (Priest 1985) y WCAG 2.1; 20 planos,
  50 intersecciones y 10⁴ polos en ≈ 25 ms. Desbloquea, con C-015, S-010 e I-011, y con C-016a, I-004; los
  programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-18 **implementado** (T16, RF-22; petición de OGR SupraBlock, su R01-24): un halo del color
  del fondo detrás de las letras de cada rótulo, para que se lea aunque lo cruce un círculo máximo; compatible,
  publicado en la `v0.1.18`.
- **015** Vista 3D de bloques — 2026-12-07 (`spec/completed/015-ui-vista-3d/`): `ogr_coreblock.ui.view3d`
  (extra `[gui]`): `View3DWidget` dibuja los bloques de la spec 004 (`Block3D.from_result`, con todas sus
  partes) opacos con su color, aristas y etiqueta, el contexto translúcido, bulones, flechas atadas o no a un
  bloque y valores escalares por cara o por vértice con la leyenda de OGR-GUI; planta, alzado, perfil y
  perspectiva desde el azimut del programa y cuatro vistas a la vez; cubo de vista, ejes y norte; encuadrar,
  girar, desplazar, acercar y vista anterior; deslizador de separación y arrastre de un bloque; selección por
  clic y datos rápidos; Escape deshace el gesto; órdenes como acciones con su porqué; PNG opaco o
  transparente y portapapeles; temas e idiomas en vivo; mensaje sin OpenGL. VTK pinta fuera de pantalla y Qt
  pinta la imagen y lo de encima; proyección igual a la de VTK a 0,5 px; 200 bloques a ~11 ms por imagen y
  2000 a ~30 ms. `ui/colours.py` suma el color de selección y la paleta de Okabe e Ito (2008). Desbloquea,
  con C-014, S-010 e I-011; los programas la reciben con la `v0.1.0`.
  Cambio del 2026-12-11 **aprobado** (RF-23 a RF-37 nuevos, petición de OGR InfraBlock; reevaluado el mismo día):
  segmentos que se eligen, asas que mueven extremos de segmentos (sobre una superficie, un plano o libres,
  con enganche), dato rápido de un segmento, reglas en los paneles ortogonales, nombres de panel del
  programa, cámara fijada por el programa y datos nuevos sin encuadrar; compatible. **Implementado**
  (T14–T33, 2026-12-11) y publicado en la `v0.1.3` (2026-12-11, PR #31); pendientes la serie de tiempos con
  la máquina libre y la demostración manual.
  Cambio del 2026-12-11 (2) **aprobado** (RF-38, aviso de OGR InfraBlock al adoptar la `v0.1.3`): las reglas
  toman el signo y el nombre de los ejes del programa; compatible, **implementado** (T34–T37) y publicado
  en la `v0.1.4` (PR #34).
  Cambio del 2026-12-15 **implementado** (T38–T39, petición de OGR SupraBlock, su R01-06; OGR InfraBlock, su
  R01-26): cada cambio de la escena vuelve a repintar la vista, roto desde la `v0.1.3`; publicado en la `v0.1.10` (PR #56).
  Cambio del 2026-12-15 (2) **implementado** (T40–T41, dos cabos de la respuesta de OGR InfraBlock a la
  `v0.1.3`): un asa sin color se dibuja con la tinta del tema, y unos datos con otro rumbo del frente ponen
  cada panel en su vista para él; compatible, publicado en la `v0.1.11` (PR #59).
  Cambio del 2026-12-16 **implementado** (T42–T46, petición de OGR SupraBlock, su R01-09; copia a OGR
  InfraBlock): qué encuadra la vista (el bloque o todo, RF-39), «Encuadrar todo» (RF-19) y el encuadre al
  cambiar de tamaño (RF-40); compatible, publicado en la `v0.1.12` (PR #61 y #62).
  Cambio del 2026-12-20 **implementado** (T47, RF-41; petición de OGR SupraBlock, su R01-38; copia a OGR
  InfraBlock): la cara de un bloque se dibuja delante de una superficie del contexto que está en su mismo plano
  (antes, dentada o rayada según el lado); compatible, publicado en la `v0.1.20` (PR #77 y #78).
  Cambio del 2026-12-20 (2) **implementado** (T48, RF-15; petición de OGR SupraBlock, su spec 021, RF-20): un
  programa congelado pregunta a un proceso hijo, el propio ejecutable con `--opengl-probe`, si VTK dibuja
  (`PROBE_OPTION`, `probe_main`); compatible, publicado en la `v0.1.21` (PR #80 y #81).
  Cambio del 2026-12-23 **implementado** (T49–T51, RF-42 a RF-44; petición de OGR InfraBlock, su R01-10 y su R01-08):
  rótulos junto al punto que da el programa (`label_point`), contornos con el color exacto de la leyenda
  (`flat_fields`) y leyenda de los segmentos (`segment_legend`); sin publicar.
- **016** Editores comunes — 2026-12-08 (`spec/completed/016-ui-editores-comunes/`):
  `ogr_coreblock.ui.editors` (extra `[gui]`), cada editor como widget y como diálogo no modal, con sus
  datos sin Qt en `ui/editors/model.py`: la tabla de orientaciones de juntas (pegar desde una hoja de
  cálculo con el informe de lo que se salta, distribuciones o Fisher por fila), las propiedades de junta
  (los tres modelos de la 005 con su gráfica τ–σn), los bulones (los siete tipos de la 008 con su
  diagrama de fuerza y el de usuario en CSV), la gunita, la distribución de un dato (con su densidad) y la
  norma de diseño (con importar y exportar). Validada contra las funciones de las specs 005, 008, 009 y 010
  y sus soluciones cerradas (Barton y Choubey 1977, Law y Kelton 1991); la propietaria hizo la
  demostración manual. Las tres entregas salieron juntas en la `v0.1.1`.
  Cambio del 2026-12-15 **implementado** (T14–T16, dos peticiones de OGR SupraBlock): una celda abierta con
  una tecla guarda esa tecla (B8 precisado) y el editor de propiedades de junta dibuja con el ángulo máximo
  de Barton-Bandis del programa (RF-24); compatible, publicado en la `v0.1.10` (PR #56).
  Cambio del 2026-12-15 (2) **implementado** (T17–T22, seis peticiones abiertas de los dos programas): bulones
  sin activo ni pasivo (RF-25), la lista de gunitas (RF-26), `ColourButton` público, color por fila,
  filas borradas y numeración de la tabla (RF-27 a RF-29), la paleta sin Qt, la caja que no redondea
  (RF-30) y los editores ligeros de importar; compatible, publicado en la `v0.1.11` (PR #58).
  Cambio del 2026-12-17 (2) **implementado y validado** (T29–T31, 2026-12-18; RF-34 a RF-36; petición de OGR
  SupraBlock, su R01-20, parte A): `factor_uses`, el texto «a qué se aplica» de cada coeficiente, que da el
  programa, en la ayuda de su fila y en una línea bajo la tabla de normas y la de bulones, y la tabla de bulones
  que sigue al idioma; compatible, publicado en la `v0.1.17`.
  Cambio del 2026-12-18 **implementado** (T32, RF-37; petición de OGR SupraBlock, su R01-29, RF-2): un número
  fuera de rango se queda escrito en el cuadro, con su motivo, al salir de él o con Intro; compatible, publicado en
  la `v0.1.18`.
  Cambio del 2026-12-20 **implementado** (T33–T34, RF-38; petición de OGR SupraBlock, su R01-39, punto 2, tras la
  `v0.2.6` de OGR-GUI): `EditorDialog` mete su editor en la zona desplazable de OGR-GUI (`hold_buttons`) y ningún
  diálogo de editor cambia de tamaño ni mueve OK cuando cambia su contenido; el extra `[gui]`, en `ogr-gui` `v0.2.6`.
  Publicado en la `v0.1.22` (PR #82 y #83).
  Cambio del 2026-12-23 **implementado** (T35–T36, RF-39 y RF-40; petición de OGR InfraBlock, su R01-11): la fila de la
  estadística siempre en su sitio y los métodos de eficiencia en español; sin publicar.
- **017** Automatización común — 2026-12-14 (`spec/completed/017-automatizacion-comun/`), petición de
  OGR SupraBlock: `ogr_coreblock.automation` (mensajes con código y plantilla inglesa y su traducción,
  ocho códigos comunes; lo que da cada programa y su catálogo; la llamada por nombre con sus errores;
  trabajos largos con espera corta, cancelación y los 50 últimos terminados; el canal con la ventana por
  tubería o socket con clave, descubrimiento y un mensaje máximo), `ogr_coreblock.automation.mcp` (extra
  `[mcp]`: una herramienta por operación con su esquema, descripción y anotaciones, `server_info`,
  `job_*`, la guía como recurso, el contrato en JSON y la orden de línea) y `ui/agent_bridge.py` (el
  lado de la ventana: cada cambio es un paso que se deshace, espera mientras el usuario calcula y el
  diálogo «Calculando» con su Cancelar). Sin fórmulas: validada contra la propia spec y la comprobación
  en seco con las copias de hoy de los dos programas (las 81 herramientas de operaciones de OGR
  SupraBlock, iguales; los esquemas de OGR InfraBlock, iguales). Publicada en la `v0.1.7` (2026-12-14,
  PR #43 y #44), con la serie de tiempos en verde. Los dos programas la adoptaron el mismo día en lugar de
  sus copias: OGR SupraBlock con su spec 019 y OGR InfraBlock con un cambio de su spec 015. La
  demostración manual del diálogo (R14) la hizo la propietaria en OGR SupraBlock, y todo salió correcto.
- **018** Grupo de procesos de cálculo — 2026-12-15 (`spec/completed/018-grupo-de-procesos-de-calculo/`),
  aviso de OGR SupraBlock (su R01-36): `ogr_coreblock.processes.watch_parent()`, que cada programa pone en
  los procesos de su grupo «spawn» y que los termina en menos de 5 s cuando muere el programa, sin
  limpieza de salida y sin escribir nada; con el programa vivo no cambia ni un bit. Sin fórmulas ni
  referencia externa: validada con un programa aparte que mata al padre de cuatro formas, un test de
  control sin vigilante y la identidad de cada proceso (manejador en Windows, `flock` en Linux y macOS),
  en la integración continua de los tres sistemas. Publicada en la `v0.1.9` (2026-12-15, PR #53).
