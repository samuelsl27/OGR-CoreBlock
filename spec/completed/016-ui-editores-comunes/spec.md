# Spec 016 — Editores comunes

> Estado: **completada** (2026-12-08). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas); la propietaria hizo la demostración manual y la
> cerró el 2026-12-08. Las decisiones de la reevaluación están al final, con su
> evidencia; las que no tienen fuente están marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-23 (RF-39 y RF-40 nuevos: la fila de la estadística siempre en su sitio y los métodos de eficiencia
> en español, a petición de OGR InfraBlock): **implementado** el mismo día (T35 y T36), sin publicar.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 3, 4 y 6 (tres entregas) del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-002 Orientaciones y planos | este repositorio | **dura** (a) | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-005 Resistencia de juntas | este repositorio | **dura** (a) | `005-resistencia-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-012 Unidades | este repositorio | **dura** (a, b, c) | `012-unidades` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-008 Sostenimiento: bulones, gunita y presión | este repositorio | **dura** (b) | `008-sostenimiento` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | este repositorio | **dura** (c); blanda (b: la pestaña de coeficientes del bulón) | `009-normas-de-diseno` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-010 Distribuciones, muestreo y resultados probabilísticos | este repositorio | **dura** (c); blanda (a: las columnas y los botones del probabilístico) | `010-distribuciones-y-muestreo` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock (`v0.2.0`): los
editores usan lo que ya trae (`tr()`, `add_translations`, `on_language_changed`, temas y
`theme_color`, `NumberBox`, `disabled_reasons`, `dialog_size`, `numbers`, `testing.texts` y
`testing.menus`); no necesitan nada nuevo de OGR-GUI. matplotlib, del mismo extra.

Se entrega en tres partes, cada una en su fase: **a** (orientaciones y propiedades de junta), **b**
(bulones y gunita) y **c** (distribuciones y normas). Una parte se puede empezar cuando están hechas sus
dependencias duras, aunque falten las de las otras partes. Hoy (2026-12-07) están hechas todas: las tres
partes se hacen juntas.

La necesitan (dependencia dura): I-004, I-009, I-012, S-003, S-009, S-012 (roadmap de Block; coincide
con esta tabla).

Última reevaluación: 2026-12-20, para el cambio del 2026-12-20 (contra `EditorDialog` de `ui/editors/fields.py` en la
`v0.1.21`, `ogr_ui.dialog_size` de OGR-GUI `v0.2.6` —`SteadyScrollArea` y `hold_buttons`, su spec 012— y las copias
locales de los dos programas); sus dependencias siguen hechas, y lo nuevo de OGR-GUI lo trae la `v0.2.6`, que fija
desde este cambio el extra `[gui]`. La anterior, 2026-12-18, para el cambio del 2026-12-18 (contra `ui/editors/fields.py` en la `v0.1.17`,
`NumberBox` de OGR-GUI `v0.2.4` y los editores del núcleo que leen sus cajas); sus dependencias siguen hechas y no
necesita nada nuevo de OGR-GUI. La anterior, 2026-12-17, para el cambio del 2026-12-17 (2) (contra `ui/editors/standards.py` y `ui/editors/bolts.py` en la `v0.1.16` y cómo los crean los dos programas); sus dependencias siguen hechas y no necesita nada nuevo de OGR-GUI. La anterior, 2026-12-07 (`/sdd-clarify` contra C-002, C-005, C-008, C-009, C-010 y C-012, todas
hechas —`StrengthModel`, `MODELS`, `WAVINESS`, `strength_curve` e `instantaneous`; `BoltType`,
`BOLT_TYPES`, `BOLT_PARAMETERS`, `force_diagram`, `EfficiencyMethod` y los valores por defecto de la
gunita; `DesignStandard`, `STANDARDS`, `FACTORS` y `StandardsFile`; `Distribution`, `DISTRIBUTIONS`,
`check_distribution`, `three_sigma`, `distribution_density` y `Correlation`; `UnitSystem`, `Quantity`,
`Decimals`, `to_internal`/`from_internal` y `UnitSystem.format`—; los nombres que fijan sus secciones
«UX»; C-014 y C-015 —el patrón de piezas de `ui`: textos, idioma y tema en vivo, acciones con su
porqué, `AngleBox`—; OGR-GUI `v0.2.0`; el roadmap de Block, que pone duras las dependencias que esta
tabla tenía como blandas; y el análisis de interfaz de los dos programas de referencia:
`03_dialogos_de_entrada.md` y capturas 030, 031, 050–056, 091–105, 153, 154, 170–176 del de taludes
(`../../SupraBlock/Referencias/`), `03_dialogos_de_entrada.md` del de túneles
(`../../InfraBlock/Referencias/`) y la ayuda de teoría de la gunita de este último).

## Contexto y objetivo

Los dos programas de referencia piden los mismos datos con los mismos diálogos: la tabla de
orientaciones de juntas, las propiedades de junta (modelo con su fórmula y su gráfica), las
propiedades de bulón y de gunita, el editor de distribución estadística de cualquier dato y la
norma con sus coeficientes parciales (análisis de interfaz, `../../SupraBlock/Referencias/`
capturas 031, 050–056, 091–105, 153–154, 170–176; `../../InfraBlock/Referencias/` `03`). También
tienen los mismos defectos que no hay que copiar: Escape en una rejilla cancela el diálogo entero,
el desplegable de una rejilla pide doble clic, los campos no seleccionan su contenido al entrar.

Esta spec hace esos editores una vez, en `ogr_coreblock.ui`, sobre las piezas de OGR-GUI y los
modelos de las specs 005, 008, 009, 010 y 012. Son editores de **datos**: reciben y devuelven
valores, no saben de taludes ni de túneles; lo propio de cada programa (familias de vuelco,
continuidad de junta del túnel, tipos de agua de cada uno) se añade por los puntos de extensión que
cada editor ofrece. No calculan nada que no calcule ya el núcleo: la curva τ–σn, el diagrama del bulón,
la densidad y los límites de una distribución y la validación de una norma son las funciones de las
specs 005, 008, 009 y 010.

## Usuarios / actores

- El geotécnico, que introduce y revisa datos.
- OGR SupraBlock y OGR InfraBlock, que abren estos editores desde sus menús y guardan lo editado
  en su modelo con su pila de deshacer.

## Historias de usuario

- H1: Como geotécnico quiero pegar desde una hoja de cálculo una lista de buzamientos y direcciones
  y asignar una propiedad a varias filas a la vez.
- H2: Como geotécnico quiero elegir el modelo de resistencia de una junta, ver su fórmula y su curva
  τ–σn mientras cambio los parámetros.
- H3: Como geotécnico quiero definir un bulón de cada tipo, con su diagrama de capacidad a la vista.
- H4: Como geotécnico quiero dar una distribución a un dato y ver su densidad con los límites.
- H5: Como geotécnico quiero elegir una norma, ver sus coeficientes y crear la mía.

## Requisitos funcionales (EARS)

Comunes a todos los editores:

- **RF-1** (ubicuo): EL SISTEMA construirá cada editor con las piezas de OGR-GUI (tema, `tr()`,
  caja numérica, motivos de deshabilitado, tamaño de diálogo) y una gráfica de matplotlib embebida, y
  mostrará cada número en el sistema de unidades que le dé el programa (spec 012, por defecto el
  métrico en kPa) con el símbolo de su unidad junto al campo; los valores que recibe y emite van en
  las unidades internas.
- **RF-2** (ubicuo): EL SISTEMA validará cada campo en línea con su rango y su motivo, y no dejará
  aceptar ni aplicar con un campo inválido (el botón deshabilitado dice por qué, B6).
- **RF-3** (ubicuo): EL SISTEMA tendrá en cada diálogo «Apply» / «Aplicar» (emite los valores sin
  cerrar), «OK» / «Aceptar» y «Cancel» / «Cancelar»; Intro acepta, salvo con una celda de tabla en
  edición, donde solo confirma la celda; Escape cierra solo el editor activo (una celda, un
  desplegable abierto, un campo con texto sin confirmar, que vuelve a su valor) y, sin editor activo,
  cierra el diálogo sin aplicar. Los diálogos no son modales.
- **RF-4** (ubicuo): EL SISTEMA no modificará el modelo del programa: emitirá los valores editados
  para que el programa los aplique y los pueda deshacer.
- **RF-22** (ubicuo): EL SISTEMA dará las órdenes de cada lista y de la tabla (añadir, borrar, copiar,
  pegar, subir, bajar, importar, exportar…) como acciones con su texto y su atajo, que el programa puede
  poner en sus menús y en su buscador de órdenes; una acción deshabilitada dice por qué.
- **RF-23** (evento): CUANDO cambie el idioma o el tema con un editor abierto, EL SISTEMA rehará sus
  textos o sus colores sin perder lo editado.

Tabla de orientaciones de junta:

- **RF-5** (ubicuo): EL SISTEMA mostrará las columnas «Dip» / «Buzamiento» (°), «Dip direction» /
  «Dirección de buzamiento» (°) y «Joint property» / «Propiedad de junta» con el color de cada
  propiedad junto a su nombre, y las columnas numéricas o de lista que añada el programa.
- **RF-6** (ubicuo): EL SISTEMA ofrecerá copiar, pegar (texto tabulado o separado por punto y coma
  de una hoja de cálculo), añadir una fila, añadir N filas, borrar las seleccionadas y asignar una
  propiedad a las seleccionadas.
- **RF-7** (evento): CUANDO se pegue texto con filas inválidas, EL SISTEMA pegará las válidas y dirá
  cuáles no (su número de línea) y por qué.
- **RF-8** (ubicuo): EL SISTEMA abrirá el desplegable de propiedad con un solo clic. (Precisado el
  2026-12-16: con el tabulador se abre el editor con la lista cerrada; ver «Cambio 2026-12-16».)
- **RF-9** (opcional): DONDE el análisis sea probabilístico, EL SISTEMA mostrará por fila las
  columnas del método elegido: distribución de buzamiento y de dirección (cada una con el editor de
  distribución), o Fisher con la desviación (°) o la K de Fisher.

Propiedades de junta (spec 005):

- **RF-10** (ubicuo): EL SISTEMA mostrará la lista de propiedades con color (añadir, borrar, copiar
  valores a otra, subir, bajar, mostrar solo las usadas) y, de la elegida, nombre, color, modelo
  (Mohr-Coulomb, Barton-Bandis, curva potencial), sus parámetros con sus valores por defecto y el
  ángulo de ondulación.
- **RF-11** (ubicuo): EL SISTEMA mostrará la fórmula del modelo elegido con el término de la
  ondulación y la gráfica τ–σn que se redibuja al cambiar un parámetro, con un rango de tensión normal
  ajustable y la cohesión y la fricción instantáneas en la tensión que señale el cursor.
- **RF-12** (opcional): DONDE el programa lo pida, EL SISTEMA añadirá las pestañas que el programa
  defina (agua, continuidad) y, en probabilístico, el botón de distribución de cada parámetro y la
  correlación cohesión–fricción de Mohr-Coulomb con su coeficiente.

Bulones y gunita (spec 008):

- **RF-13** (ubicuo): EL SISTEMA mostrará el tipo de bulón con su dibujo, los parámetros de ese tipo
  con sus valores por defecto, la aplicación activa (método A) o pasiva (método B), la eficiencia
  (sí/no y método) y la capacidad a corte (sí/no y valor); el bulón de fuerza simple solo tiene su
  fuerza y la aplicación.
- **RF-14** (ubicuo): EL SISTEMA mostrará el diagrama de capacidad a tracción a lo largo de un bulón
  de longitud dada, con el modo de fallo que gobierna en cada tramo (color y texto), y lo redibujará
  al cambiar un dato.
- **RF-15** (ubicuo): EL SISTEMA permitirá definir el bulón de usuario con una tabla distancia–
  capacidad y su gráfica, importarla y exportarla en CSV.
- **RF-16** (ubicuo): EL SISTEMA mostrará en una pestaña, en solo lectura, los coeficientes de la
  norma activa que afectan al bulón (los de anclaje).
- **RF-17** (ubicuo): EL SISTEMA tendrá un diálogo de gunita con espesor, resistencia a corte y peso
  específico, y una ayuda que estima la resistencia a corte a partir de la resistencia a compresión.

Distribución estadística (spec 010):

- **RF-18** (ubicuo): EL SISTEMA mostrará el tipo de distribución, media, desviación (deshabilitada
  con su motivo en ninguna, uniforme, triangular y exponencial), mínimo y máximo relativos con los
  absolutos calculados al lado, el botón «3σ» y la gráfica de la densidad truncada con los límites y la
  media marcados.
- **RF-19** (no deseado): SI los parámetros no definen una distribución, ENTONCES EL SISTEMA lo dirá
  junto al campo culpable y dejará la gráfica vacía con el motivo.

Norma de diseño (spec 009):

- **RF-20** (ubicuo): EL SISTEMA mostrará la lista de normas (ninguna, predefinidas, de usuario) y
  la tabla de coeficientes de la elegida con su grupo, símbolo y «×» o «÷» por fila, en solo lectura
  para las predefinidas, y avisará de que con una norma el FS es un factor de sobredimensionamiento.
- **RF-21** (ubicuo): EL SISTEMA ofrecerá añadir (eligiendo la norma de partida), editar, borrar,
  importar y exportar normas de usuario; al importar, dirá las que renombra.

## Requisitos no funcionales

- **Rendimiento**: redibujar una gráfica (τ–σn, diagrama de bulón, densidad) en menos de 100 ms
  al cambiar un parámetro; pegar 1000 filas en menos de 1 s.
- **Idiomas**: inglés y español, con los nombres que fijan las specs 005, 008, 009, 010 y 012.
- **Accesibilidad**: todo se maneja con teclado; orden de foco que sigue la lectura; contraste WCAG
  2.1 AA en los dos temas.
- **Números**: con punto decimal siempre, en los dos idiomas (decisión de la propietaria del
  2026-11-28, `NumberBox` de OGR-GUI); al pegar, con tabulador o punto y coma como separador, la coma
  también es decimal (como el CSV de la spec 011).
- Tests sin pantalla y sin `exec()` (spec 001).

## UX

Reglas de la guía de interfaz: B1 (valores por defecto válidos al crear una propiedad), B2 (cada
cambio se ve en la gráfica al momento), B4 (el color de cada propiedad y familia, el mismo en todas
las vistas), B6 (lo deshabilitado dice por qué), B8 (entradas que seleccionan al entrar, punto decimal
como toda la suite, Escape solo en el editor activo), B9 (deshacer en el programa en lugar de
confirmar), B11 (marcar lo que no está del lado de la seguridad: cohesión y resistencia a tracción,
sostenimiento pasivo), B12 (unidades junto a cada número).

Nombres (además de los fijados por las specs 005, 008, 009, 010 y 012): «Joint orientations» /
«Orientaciones de juntas», «Joint properties» / «Propiedades de junta», «Bolt properties» /
«Propiedades de bulón», «Shotcrete properties» / «Propiedades de la gunita», «Statistical
distribution» / «Distribución estadística», «Design standard» / «Norma de diseño», «Apply» /
«Aplicar», «Copy values to» / «Copiar valores a», «Show only used» / «Mostrar solo las usadas»,
«Assign property» / «Asignar propiedad», «User-defined support» / «Sostenimiento definido por el
usuario».

Lista por pieza (al validar, para cada editor):

- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).
- [ ] La lista de OGR-GUI.

## Casos límite

- Pegar con coma decimal (con tabulador o punto y coma), columnas de más o de menos, filas vacías,
  buzamiento fuera de [0°, 90°], dirección de 360° o negativa (se lleva a [0°, 360°)), una propiedad
  que no existe.
- Borrar una propiedad en uso por alguna junta: se impide con su motivo; borrar la última: se impide.
- Cambiar de modelo de resistencia y volver (los parámetros del primero se conservan).
- Bulón de usuario con una sola fila o con distancias repetidas: inválido, con su motivo.
- Distribución con media fuera de [mínimo, máximo] tras pulsar «3σ» y cambiar la media.
- Diálogo abierto mientras cambia el idioma o el tema.
- Dos propiedades o normas con el mismo nombre: el campo lo dice y no deja aceptar.
- Un archivo de normas o un CSV de bulón que no se puede leer: se dice por qué y no se importa nada.

## Fuera de alcance

- Los diálogos propios de cada programa (geometría del talud, sección del túnel, patrones de bulones,
  configuración del proyecto) y dónde se abren estos editores.
- Guardar los datos en el proyecto y la pila de deshacer (cada programa).
- La importación de juntas desde archivos (spec 011 y el diálogo de cada programa).
- El editor de familias de juntas (nombre, color, ajustes de vuelco): de cada programa (S-003, I-004);
  la tabla de orientaciones es la de una familia.
- La presión de sostenimiento: sus campos (presión, dirección, activa o pasiva) van en el diálogo de
  cargas de cada programa.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] La lista por pieza marcada para los cinco editores, con capturas en los dos temas y los dos
      idiomas.
- [x] Demostración manual de pegar desde una hoja de cálculo y de editar un bulón de usuario (la
      propietaria, 2026-12-08).

## Decisiones de la reevaluación

[DECIDIDO 2026-12-07, en la reevaluación pedida por la propietaria; para su revisión]

- **Dependencias** (desfasado): el roadmap de Block pone C-008 como dura de la parte b y C-009 y C-010
  como duras de la c (y la spec 010 ya lo avisaba); la tabla las tenía como blandas. Faltaba C-012
  (RF-1 escribe cada número en el sistema del usuario). Hoy están todas hechas, así que no cambia el
  orden de nada.
- **Punto decimal** (desfasado: B8 decía «coma o punto según el idioma»): la suite escribe y lee el
  punto siempre (decisión de la propietaria del 2026-11-28, `NumberBox` de OGR-GUI, spec 012 RF-14). Al
  pegar, la coma es decimal cuando el separador es el tabulador o el punto y coma, la regla del CSV de la
  spec 011: así se pega desde una hoja de cálculo en español.
- **Gráficas embebidas con matplotlib** (decisión de la propietaria del 2026-12-06; desfasado: RF-1
  decía «gráfica XY de OGR-GUI», que es una ventana aparte y no se puede poner en un diálogo): una pieza
  común de los editores que pinta con los colores del tema y escribe los números con punto, como
  `ogr_ui.xy_chart`.
- **Ayuda de la resistencia de la gunita** (era duda abierta): sí. La spec 008 la dejó para este
  diálogo («una ayuda del diálogo (016), no del cálculo»): un campo f'c y un botón que pone
  τ = 0,2·√f'c MPa, la fórmula simplificada de la norma canadiense CSA A23.3 que cita la ayuda de teoría
  de la gunita del programa de túneles (35 MPa → 1,18 MPa). El valor se puede cambiar después.
- **Editor de distribución** (era duda abierta): una pieza que el programa pone donde quiera y un
  diálogo no modal que la contiene. El programa de taludes la abre junto al campo (captura 153); la
  tabla de orientaciones (RF-9) y el botón de cada parámetro (RF-12) abren el diálogo. La media del
  editor es el valor del dato.
- **Fisher en la tabla** (RF-9): la opción desviación o K es de la tabla entera, como en el programa de
  taludes (captura 172); la media de cada fila es su buzamiento y su dirección. El de túneles la pone
  por fila (`03`): no se toma, por ser una columna más que casi siempre repite el mismo valor.
- **Eficiencia** (RF-13): se ofrecen los tres métodos de la spec 008 (coseno, lineal y el binario de la
  primera versión del programa de túneles); el de partida, coseno.
- **Longitud del diagrama** (RF-14): un campo del editor, 15 m por defecto, la longitud de bulón por
  defecto del diálogo de patrones del programa de taludes (`03`); el programa la cambia.
- **Rango de la gráfica τ–σn** (RF-11): de 0 a 1000 kPa por defecto **[SIN FUENTE]**, en el sistema
  del usuario; el programa lo cambia y el usuario también.
- **Borrar una propiedad en uso** (caso límite): se impide con el motivo; reasignar sus juntas es una
  edición de la tabla (RF-6, asignar propiedad), que el programa puede deshacer.
- **Añadir una norma** (RF-21): se elige la de partida en una lista junto al botón (sin pregunta modal);
  la nueva se llama «New standard» / «Norma nueva» y, si ya existe, «… (2)» (spec 009, RF-6).
- **Órdenes, idioma y tema** (RF-22, RF-23): de B6, B7 y la lista por pieza, que la spec pedía sin un RF;
  como en las specs 014 y 015.
- **Fuera de alcance**: la presión de sostenimiento (spec 008, RF-18) no tenía editor en la spec; sus
  campos son de los diálogos de cargas de cada programa (análisis de interfaz, `03`, «Pressure
  Loading»).

## Cambio 2026-12-15: la primera tecla de una celda y el ángulo máximo de Barton-Bandis (B8, RF-24)

[PEDIDO 2026-12-15 por la propietaria: «impleméntalos».] Dos peticiones de OGR SupraBlock, en
`../../Promps/`:

1. **La primera tecla de una celda** (`2026_12_15_suprablock_pide_coreblock_primera_tecla_en_las_celdas.md`, su
   R01-07, prioridad alta; OGR InfraBlock, su R01-27, punto 1). En la tabla de orientaciones, con un clic en una
   celda y «70» tecleado quedaba «0» (y «125.5» quedaba «25.5», «-3» quedaba «3»): un buzamiento equivocado se
   calculaba sin aviso. Medido aquí con eventos reales en la `v0.1.9`. La tabla abre la celda con la primera
   tecla; Qt crea la caja, le da el foco y le pasa la tecla. La selección aplazada de B8 (puesta al tomar el
   foco, para ganar al cursor de un clic) llegaba después y seleccionaba lo tecleado, y la tecla siguiente lo
   sustituía.
   - B8 se precisa: una caja numérica selecciona su texto al entrar **salvo que ya se haya tecleado algo en
     ella desde que tomó el foco**. Con un clic en una casilla de un diálogo, con el tabulador, con doble clic
     o F2 en una celda, el valor queda seleccionado como antes.
   - Las otras dos cajas con la misma selección aplazada (la de ángulos de la estereográfica, spec 014, y la
     de porcentaje de la vista 3D, spec 015) hacen lo mismo, aunque no fallaban: no se abren con una tecla.
2. **El ángulo máximo de Barton-Bandis en el editor**
   (`2026_12_15_suprablock_pide_coreblock_tope_de_barton_bandis_en_el_editor.md`, su R01-04; OGR InfraBlock, su
   R01-17). OGR SupraBlock limita a 70° el ángulo de Barton-Bandis con una opción de sus ajustes (spec 005,
   RF-9, `max_angle`), pero el editor dibujaba la curva y la tangente sin él: con tensiones bajas enseñaba una
   curva que el cálculo ya no usa.
   - **RF-24** (opcional): DONDE el programa dé el ángulo máximo de Barton-Bandis con el que calcula (en
     grados, en (0°, 90°), o ninguno), EL SISTEMA dibujará la curva τ–σn y escribirá la cohesión y la fricción
     instantáneas con él, al crear el editor y cada vez que lo cambie, y redibujará al momento. Sin él, como
     hasta ahora (spec 005, RF-9). SI el valor no es ninguno ni un número en (0°, 90°), ENTONCES
     `ValueError`.

Decisiones del cambio:

- **El tope lo da el programa, sin valor por defecto en el núcleo.** OGR InfraBlock preguntaba (su R01-17) si
  el núcleo debería limitar por defecto. No: spec 005, RF-9 deja «por defecto, sin límite» como los programas
  de referencia, y los 96 casos de Miller (1988) que valida OGR SupraBlock se calcularon sin él. El editor
  dibuja lo que el programa calcula; cada programa decide su tope.
- **El ángulo máximo no es un dato de la propiedad**: no cambia lo que el editor devuelve ni emite `changed`.
  Una propiedad no deja de ser válida por él (spec 005 lo acepta siempre que esté en (0°, 90°)).
- **La selección al entrar no se repite si llegó una tecla** a la caja o a su línea (allí la manda Qt al abrir
  la celda). Descartada: no seleccionar en las celdas: con doble clic o F2 el usuario espera el valor
  seleccionado (B8).
- Compatible: solo añade un argumento por nombre (`max_angle`) y `set_max_angle`/`max_angle()`. Irá en la
  `v0.1.10`.

Validación: la primera tecla, con eventos reales (clic, «70», «125.5» y «-3» tecla a tecla con 20 ms entre
ellas), como pedía OGR SupraBlock; sin el arreglo falla. El ángulo máximo, contra la forma cerrada
τ = σn·tan(min(JRC·log₁₀(JCS/σn) + φr, θmax)) (Barton y Choubey 1977; Hoek 2007, cap. 4), con JRC 20, JCS
30000 kPa y φr 30°, donde el ángulo pasa de 70° por debajo de σn = 300 kPa, dentro del rango de la gráfica.

## Cambio 2026-12-15 (2): los pedidos abiertos de los dos programas (RF-25 a RF-30)

[PEDIDO 2026-12-15 por la propietaria: «podemos solventar el resto de avisos para coreblock», y su «Sí,
adelante» al plan.] Seis peticiones, en `../../Promps/`, que seguían abiertas:

1. **Bulones sin activo ni pasivo** (`2026_12_09_infrablock_pide_coreblock_editores_de_sostenimiento.md`, punto 1).
   En un túnel los bulones son siempre pasivos; OGR InfraBlock escondía desde fuera el desplegable y su
   etiqueta privada.
   - **RF-25** (opcional): DONDE el programa no use la aplicación activa, EL SISTEMA no mostrará la fila de
     la aplicación del editor de bulones y dará pasiva toda propiedad que devuelva.
2. **Lista de gunitas** (mismo pedido, punto 2). El programa de túneles tiene una lista de propiedades de
   gunita con nombre y color; OGR InfraBlock la hacía en su ventana alrededor del `ShotcreteEditor` común.
   - **RF-26** (ubicuo): EL SISTEMA tendrá un editor y un diálogo de propiedades de gunita: la lista con
     nombre y color de RF-10 (añadir, borrar, copiar valores a otra, subir, bajar, mostrar solo las usadas;
     una usada no se borra) y, de la elegida, los campos de RF-17.
   - Su dato es `ShotcreteProperty`: `key`, `name`, `colour`, `thickness` (m), `strength` (kPa),
     `unit_weight` (kN/m³) y `extra`, con los valores por defecto de la spec 008.
3. **`ColourButton` público** (mismo pedido, punto 3): se exporta en `ogr_coreblock.ui.editors`.
4. **Color por fila y aviso de filas borradas** (`2026_12_08_infrablock_pide_coreblock_color_de_fila.md`).
   - **RF-27** (opcional): DONDE el programa dé un color a cada fila de la tabla de orientaciones, EL SISTEMA
     pintará un cuadrado de ese color junto al número de la fila, que sigue escrito (B4: se distingue sin
     color). La tabla no guarda los colores con las filas: el programa los vuelve a dar cuando cambian.
   - **RF-28** (evento): CUANDO se borren filas de la tabla, EL SISTEMA dirá cuáles (sus índices desde 0,
     en orden) antes de avisar del cambio.
5. **Numerar desde otro número** (`2026_12_08_suprablock_pide_coreblock_tabla_numerada_y_paleta.md`, punto 1).
   - **RF-29** (opcional): DONDE el programa numere las juntas en todo el proyecto, EL SISTEMA numerará las
     filas de la tabla desde el número que le dé (por defecto 1). Solo cambia el número de la cabecera.
6. **La paleta sin Qt** (mismo pedido, punto 2). `BLOCK_PALETTE` y `block_colour` pasan a
   `ogr_coreblock.colours`, sin Qt, para que el núcleo de un programa dé color sin ventana;
   `ogr_coreblock.ui.colours` los sigue dando con el mismo nombre.
7. **Una caja no redondea el dato** (mismo pedido, punto 3; regla 6: OGR SupraBlock lo comunicó el
   2026-12-08 sin corregirlo). La caja enseña 8 decimales en la unidad del usuario y devolvía lo enseñado
   convertido: 15 m en pies volvía como 15,000000001464 m, y un diálogo aceptado sin tocar nada cambiaba el
   dato en la novena cifra. Lo que ya decía su documentación pasa a requisito:
   - **RF-30** (ubicuo): EL SISTEMA devolverá de cada caja numérica exactamente el valor interno que se le
     dio mientras no se edite su texto, también al cambiar las unidades.
8. **Editores ligeros de importar** (`2026_12_08_suprablock_pide_coreblock_editores_ligeros.md`, punto 1).
   Importar la caja numérica cargaba la estadística (scipy) y las gráficas (matplotlib): medido el
   2026-12-15, 1,6–2,1 s, cuando la ventana de OGR SupraBlock arranca en 0,47 s sin ellas. Requisito no
   funcional: importar `ValueBox`, `EditorDialog`, `Units` y `ColourButton` no carga scipy ni matplotlib; cada
   editor los carga cuando se importa él.

Decisiones del cambio:

- **`application=False`** en `BoltPropertiesEditor` y `BoltPropertiesDialog` (por defecto `True`, como hasta
  ahora). Pasiva también la propiedad que llegue activa: el editor devuelve lo que el programa puede usar.
  Descartado: dejar el desplegable deshabilitado: ocupa sitio y pide un motivo que no aporta nada.
- **`ShotcretePropertiesEditor` sobre `PropertyEditor`**, como el de bulones; el detalle es el
  `ShotcreteEditor` de RF-17. Descartado: un parámetro de lista en `ShotcreteEditor`: cambiaría lo que
  devuelve un editor ya publicado.
- **`set_row_colours(colours)`**: una secuencia con un `#rrggbb` o `None` por fila (la que falte, sin color).
  Descartado: una función número → color: la tabla tendría que llamarla al pintar, y un error del programa
  saldría al pintar la cabecera.
- **`rows_deleted`** se emite también si las filas las borra el programa con `delete_rows`. Solo lo emite el
  borrado: pegar o `set_rows` sustituyen la tabla y el programa ya sabe qué da.
- **`set_first_number(n)`**: entero ≥ 1; otro valor es `ValueError`. Afecta al número de la cabecera y a los
  motivos que citan una fila; no a los índices de la interfaz, que siguen desde 0.
- **La caja recuerda el valor interno cargado** y lo devuelve mientras el número enseñado sea el que dejó la
  carga. Si se teclea, vale lo tecleado convertido, como antes.
- **Importaciones diferidas**: el paquete `ogr_coreblock.ui.editors` da sus nombres al pedirlos (PEP 562) en
  vez de importar todos los módulos, y `Units` y `format_cell` pasan a `ui/editors/display.py`, que no carga
  la estadística; `model.py` los sigue dando con el mismo nombre (son los mismos objetos). Medido después:
  0,2 s. Lo comprueba un test que importa la caja en un proceso limpio. Descartado: diferir scipy dentro de
  `ogr_coreblock.statistics`: tocaría el cálculo de la spec 010 por un tiempo de arranque de la interfaz.
- Compatible: solo añade nombres y argumentos por nombre. Irá en la `v0.1.11`.

Validación: cada RF con su test que mueve el número (regla 7). RF-30 con los dos casos de OGR SupraBlock
(15 m en pies y 3 kPa en ksf vuelven idénticos). La importación ligera, con `sys.modules` en un proceso
nuevo.

## Cambio 2026-12-16: la lista de la propiedad con el tabulador y los nombres de las normas (RF-8, RF-31)

[PEDIDO 2026-12-16 por la propietaria, con la petición de OGR SupraBlock
`2026_12_16_suprablock_pide_coreblock_orientaciones_y_normas.md` en `../../Promps/` (su R01-14, prioridad media;
copia a OGR InfraBlock, que usa los dos editores).]

1. **La lista de la propiedad se abría sola al llegar con el tabulador.** Medido aquí con eventos reales en la
   `v0.1.12`: doble clic en la dirección de buzamiento de la fila 1, Tab, y la celda de la propiedad abría su editor
   con la lista desplegada, que se come las teclas del que tabula. RF-8 pedía abrirla «con un solo clic» y el
   editor la abría siempre que nacía, también con el tabulador. Además, la celda en edición seguía pintando su
   texto y su color bajo el editor, y se veían dos veces.
   - **RF-8** se precisa (evento): CUANDO se haga clic en una celda de propiedad o de lista, o se pulse en ella
     una tecla que la abra, EL SISTEMA abrirá su editor con la lista desplegada. CUANDO se llegue a ella con el
     tabulador (Tab o Mayús+Tab desde otra celda en edición), EL SISTEMA abrirá el editor con la lista cerrada;
     Alt+↓ o un clic la despliegan.
   - B4/UX: la celda que se está editando no pinta su texto ni su color bajo el editor; solo su fondo.
2. **Los nombres de las normas no cabían en su lista.** La lista tenía 220 px de mínimo y nada más: «Eurocode 7,
   Design Approach 1, Combination 1» y «… Combination 2» salían cortadas antes del número, iguales; en español,
   «Eurocódigo 7, enfoque 1, combinación 1» y «… 2».
   - **RF-31** (ubicuo): EL SISTEMA mostrará la lista de normas tan ancha como su nombre más largo en el idioma
     y la letra activos (nunca menos de 220 px) y cada nombre entero en su ayuda, también al añadir, importar o
     renombrar una norma y al cambiar de idioma.

Decisiones del cambio:

- **El editor sabe cómo nació por el aviso de cierre del anterior.** El tabulador cierra el editor activo con
  «editar el siguiente» o «el anterior», y Qt abre a continuación el de la celda nueva; el delegado anota ese
  aviso y el editor que nace justo después no despliega su lista (la nota se borra en ese mismo giro del bucle
  de eventos, aunque la celda nueva no tenga editor). Descartado: una vista propia que mire el disparador de
  cada edición: cambia la clase de la vista de una tabla publicada y la llamada de RF-8 (`edit` desde el clic)
  llega sin disparador, igual que la del tabulador.
- **La celda en edición pinta solo su fondo**, y el desplegable rellena el suyo. Descartado: solo rellenar el
  fondo del editor: depende del estilo, y en la revisión se vio el texto debajo con el estilo del programa.
- **El ancho de la lista se mide en el editor**, al llenarla (idioma incluido), al renombrar una norma y al
  cambiar la letra o el estilo, con el ancho de su entrada más larga más el marco y la barra. Descartado:
  esperar al ajuste de columnas común que se pide a OGR-GUI: es para tablas, y esta es una lista.
- Compatible: no cambia ningún nombre ni lo que devuelve un editor. Irá en la `v0.1.13`.

Validación: el tabulador con eventos reales (doble clic en la dirección de buzamiento, Tab: la propiedad en
edición con la lista cerrada; Alt+↓ la abre), como proponía OGR SupraBlock, y el clic de RF-8 como antes; sin
el arreglo falla. La celda en edición, dibujando la vista sin sus hijos: el color de la propiedad no aparece en
la celda editada y sí en otra con la misma propiedad. RF-31 en inglés y en español: cada nombre cabe en la
lista del diálogo a su tamaño mínimo, su ayuda es el nombre y el diálogo cabe en 1366 px.

## Cambio 2026-12-17: columnas y listas que se leen enteras (RF-32, RF-33)

[PEDIDO 2026-12-17 por la propietaria: «Sí, ponlo ahora», sobre el punto 4 del aviso de OGR-GUI de la `v0.2.3`
(`../../Promps/_completados/coreblock/2026_12_16_ogr_gui_avisa_coreblock_columnas_que_caben.md`), que nace de la
R01-14 de OGR SupraBlock.] Dependencia dura: `ogr-gui` `v0.2.3` (`ogr_ui.columns`), fijada en el `[gui]` desde
la `v0.1.13`.

Medido aquí el 2026-12-17 con la letra de Windows (Segoe UI, 9 pt) y `ogr_ui.testing.columns.cuts`, en inglés y
en español, con y sin el tema:

- A su tamaño, las celdas de las tres tablas (orientaciones, bulón de usuario, coeficientes de una norma) no se
  cortan: `ResizeToContents` las mide bien aquí.
- **Lo que se corta son los editores de las celdas.** El desplegable de la propiedad mide 88 px en una celda de
  109 px y necesita 132 px para «Joint Property 1» con su cuadrado y su flecha. Es el «Joi…y 1» de la revisión de
  OGR SupraBlock. Recibe el rectángulo del texto de la celda, que deja sitio al cuadrado de la celda, y la
  columna se mide por el texto, no por el desplegable. Una casilla numérica de una columna del programa mide 83
  px y necesita 95 px para «123456.75 kPa»: la celda enseña el número sin unidad, y la casilla le añade el sufijo.
- Las listas de propiedades (juntas, bulones, gunita) tienen 160 px de mínimo y cortan un nombre largo («A
  rather long name of a property of the user»: 237 px para 238).

- **RF-32** (ubicuo): EL SISTEMA dará a cada columna de las tablas de los editores (orientaciones, bulón de
  usuario, coeficientes de una norma) el ancho de su cabecera, de sus celdas y de lo que necesita el editor de
  sus celdas para enseñar su valor entero. Repartirá lo que sobre entre las columnas y, si falta sitio,
  desplazará la tabla sin cortar nada.
- **RF-33** (ubicuo): EL SISTEMA mostrará las listas de propiedades de los editores tan anchas como su nombre más
  largo, nunca menos de 160 px, con cada nombre entero en su ayuda, como la de normas (RF-31).

Decisiones del cambio:

- **`fit_columns` de `ogr_ui.columns`** en las tres tablas, y fuera lo que lo contradice: `ResizeToContents`,
  `Stretch`, `setStretchLastSection`, `resizeColumnsToContents` y los anchos a mano. Lo que sobra va a todas las
  columnas (el valor por defecto). La tabla de coeficientes sigue pidiendo como mínimo el ancho de sus
  columnas, para que el diálogo se abra sin barra, con el ancho que mide el ajuste.
- **El editor de una celda, como mínimo de su columna** (`floors` de `fit_columns`): el ajuste común mide las
  celdas y las casillas puestas en ellas, pero no el editor que el delegado abre al editar. Para cada columna
  con editor, el delegado crea su editor fuera de la tabla, con el valor de la fila de texto más largo entre las
  que mide el ajuste, y da lo que necesita (`widget_need`). Descartado: medir el editor solo al abrirlo: la
  columna cambiaría de ancho al editar, y toda la tabla bailaría.
- **El desplegable ocupa la celda entera**, no el rectángulo del texto: enseña su propio cuadrado, y el de la
  celda no se ve debajo (cambio del 2026-12-16).
- **`fit_list` de `ogr_ui.columns`** en las listas de propiedades y en la de normas. Sustituye al ajuste propio
  de RF-31, que hace lo mismo. `LIST_WIDTH` se mantiene como mínimo inicial.
- Compatible: no cambia ningún nombre ni lo que devuelve un editor. La cabecera de las tablas pasa a ser la de
  `ogr_ui.columns` (`FittedHeader`), que puede partir un título en dos líneas.

Validación: con `cuts` de `ogr_ui.testing.columns` y la letra de Windows, en inglés y en español. Las tres tablas
no cortan nada a su tamaño, ni estrechas (se desplazan). El desplegable de la propiedad y la casilla de la columna
del programa, abiertos, miden lo que necesitan. Un nombre largo cabe en la lista de propiedades y está en su
ayuda. Sin el cambio, fallan el desplegable, la casilla y la lista. Y pegar 1000 filas sigue tardando menos de
1 s.

## Cambio 2026-12-17 (2): a qué se aplica cada coeficiente (RF-34 a RF-36)

[PEDIDO 2026-12-17 por OGR SupraBlock (su R01-20, RF-2; parte A de
`../../Promps/2026_12_17_suprablock_pide_coreblock_normas_r01_20.md`), con la decisión de la propietaria del
2026-12-17 de pedirlo al núcleo. Copia a OGR InfraBlock: sin textos no le cambia nada. Aprobado por la
propietaria el 2026-12-17 («Aprobados, al plan»).]

La tabla de coeficientes (RF-16, RF-20) dice grupo, nombre, símbolo, «×» o «÷» y valor, pero no sobre qué
valor actúa cada coeficiente ni en qué roturas: que la resistencia del terreno divide la resistencia entera de
la cara con cualquier modelo, que la gunita no actúa en el vuelco, que un factor 0 anula una carga variable
favorable. Eso depende del programa (talud y túnel no usan igual la gunita ni el agua), así que el texto lo da
el programa y la tabla lo enseña.

- **RF-34** (opcional): DONDE el programa dé, por coeficiente, un texto de a qué se aplica, EL SISTEMA lo
  mostrará en la ayuda de su fila y, para la fila elegida, en una línea con ajuste de línea bajo la tabla, que
  se lee sin pasar el ratón; en el editor de normas y en la pestaña de coeficientes del editor de bulones.
- **RF-35** (evento): CUANDO cambie el idioma con el editor abierto, EL SISTEMA volverá a pedir cada texto al
  programa y lo mostrará en el idioma nuevo (RF-23).
- **RF-36** (no deseado): SI el programa no da textos, ENTONCES EL SISTEMA mostrará la tabla como antes de este
  cambio, sin la línea; SI no da el de un coeficiente, ENTONCES su fila no tendrá ayuda y la línea quedará
  vacía al elegirla.

UX:

- Sin fila elegida, la línea dice «Choose a partial factor to see what it acts on» / «Elige un coeficiente
  para ver a qué se aplica».
- Sin ensanchar el diálogo (RF-31, RF-32): la línea se parte en líneas y no pide ancho; no es una columna. El
  diálogo de normas y el de bulones se leen enteros a 1366 × 768, en inglés y en español (guía de interfaz).
- La línea es texto de nota, como el aviso del factor de sobredimensionamiento, y se puede seleccionar para
  copiarla.

Decisiones del cambio:

- **Una función por coeficiente, que devuelve el texto en el idioma activo**, y no un texto fijo: el texto se
  traduce en el programa (regla 2) y se vuelve a pedir al cambiar de idioma. Descartado: textos ya traducidos,
  que se quedarían en el idioma de cuando se abrió el editor.
- **La línea bajo la tabla, además de la ayuda**: la ayuda sola no se ve sin pasar el ratón, y RF-2 de la
  R01-20 lo pide visible. Descartado: una columna, que ensancha el diálogo (RF-32).
- Compatible: un argumento opcional nuevo en la tabla de coeficientes, el editor y el diálogo de normas y el
  editor y el diálogo de bulones; sin él, nada cambia. Dependencias sin cambio: no necesita nada nuevo de
  OGR-GUI.

Validación: sin textos, la tabla y los dos diálogos iguales que antes (sin línea, sin ayuda en las filas). Con
textos: la ayuda de cada fila es su texto; al elegir una fila, la línea dice el suyo; una clave sin texto deja
la fila sin ayuda y la línea vacía; al cambiar de idioma la función se vuelve a llamar y la línea cambia; en la
pestaña de bulones, las tres filas de anclajes. El diálogo de normas, con el texto más largo de los que pasará
OGR SupraBlock (su `R01-20_plan.md`), no es más ancho que sin textos y cabe en 1366 × 768.

## Cambio 2026-12-18: el número fuera de rango se queda en el cuadro (RF-37)

[PEDIDO 2026-12-18 por OGR SupraBlock (su R01-29, RF-2, «buzamiento negativo de la cara superior»), en
`../../Promps/2026_12_18_suprablock_pide_coreblock_numero_fuera_de_rango.md`; copia a OGR InfraBlock, que lo recibe
con la etiqueta. Encargado por la propietaria el 2026-12-18: «realiza los cambios necesarios para integrarlos».]

`ValueBox` decía bien que un número estaba fuera de rango mientras se escribía (RF-2), pero al salir del cuadro, o
con Intro, el texto cambiaba a otro valor: «-20» en un buzamiento de 0°–90° con 4° volvía a «4°» con el motivo
«Must be 0° or greater» aún puesto, y «150» con Intro se quedaba en «15°», el último número aceptable al teclear,
sin motivo. Reproducido aquí con la `v0.1.17`. El rango de Qt era el del dominio: Qt da por intermedio un número
fuera de él y, al perder el foco, pone el último valor aceptable con las señales bloqueadas.

- **RF-37** (evento): CUANDO un cuadro numérico pierda el foco o reciba Intro con un número bien escrito fuera de
  su rango, EL SISTEMA dejará en el cuadro el número escrito, con su borde rojo y su motivo, y el cuadro dará ese
  número (no otro) mientras siga escrito; el diálogo seguirá sin dejar aceptar ni aplicar (RF-2).
- Lo demás no cambia: las flechas y la rueda no salen del rango (desde un número fuera de él vuelven a su
  extremo); un valor puesto por el programa (`set_internal`, `set_range`) se recorta al rango; Escape deshace lo
  escrito desde que se entró en el cuadro (B8); un texto que no es un número se dice como antes.

Decisiones del cambio:

- **El rango de Qt amplio (±10¹⁵, el de los extremos infinitos) y el dominio solo en la comprobación**, como
  proponía la petición. Las flechas, la rueda y las cargas recortan al dominio por su cuenta, y la flecha se pone
  gris en el extremo. Descartado: cambiar el modo de corrección de Qt (`correctionMode`), que solo sabe volver al
  valor anterior o al extremo más cercano; ninguno de los dos es lo escrito.
- **Lo que el cuadro da es lo escrito, también fuera de rango.** Un editor que lea un cuadro con motivo recibe ese
  número: los del núcleo comprueban el motivo antes de aplicar (RF-2), y sus gráficas toleran el valor (probado
  escribiendo ±10⁶, −0,5 y 0 en todos los cuadros de los siete diálogos, con cada opción de sus desplegables: ninguna
  excepción). Un programa que lea un cuadro sin mirar su motivo verá ahora el número escrito en vez del último
  aceptable.
- Compatible: no cambia ningún nombre. Dependencias sin cambio.

Validación: con teclas reales, fuera de pantalla: «-20» y salir del cuadro deja «-20°» con «Must be 0° or
greater» y OK y Aplicar en gris; «150» e Intro, «150°» con «Must be 90° or less»; un número bueno lo quita todo.
La flecha arriba en 90° se queda en 90° (gris); una carga de 120° en 0°–90° enseña y da 90°; Escape vuelve a 4°;
un extremo abierto (φ < 90°) deja «90°» con «Must be less than 90°». Sin el cambio, los dos tests fallan.

## Cambio 2026-12-20: diálogos que no cambian de tamaño cuando cambia su contenido (RF-38)

[PEDIDO 2026-12-19 por OGR SupraBlock (su R01-39, «los diálogos cambian de alto y el botón OK se mueve», prioridad
baja), en `../../Promps/2026_12_19_suprablock_pide_ogr_gui_y_coreblock_dialogos_que_no_cambian_de_alto.md`, punto 2;
el punto 1 lo hizo OGR-GUI en su `v0.2.6` (aviso `../../Promps/2026_12_20_ogr_gui_avisa_coreblock_v0.2.6.md`). OGR
InfraBlock tiene el mismo defecto. Blanda: los dos programas lo arreglan con una copia local. Encargado por la
propietaria el 2026-12-20: «Si empieza».]

Un diálogo de Qt toma como mínimo el de su contenido y crece si ese mínimo pasa de su tamaño. `EditorDialog` ponía
el editor directamente en su diseño y se abría con `open_at_content_size`: cuando aparece una fila (otro criterio,
otro tipo de bulón), una nota o el motivo de un dato no válido, el diálogo se alargaba o se ensanchaba y OK se movía
bajo el puntero. OGR SupraBlock midió con la `v0.1.19`: «Propiedades de bulón» encogido a su mínimo, +156 px de alto al
elegir uno definido por el usuario; «Propiedades de junta», +140 px; «Cable», +15 px de ancho al tamaño de apertura;
el motivo de un dato no válido, +6 px. `JointPropertiesEditor` pide además +646 px de ancho mínimo la primera vez
que se enseña (medido aquí el 2026-12-20, fuera de pantalla).

- **RF-38** (ubicuo): EL SISTEMA abrirá cada diálogo de editor (`EditorDialog` y los suyos) con su contenido entero
  a la vista, al menos de 480 × 320 px y no más alto que la pantalla, y no lo dejará hacer más pequeño que eso;
  después, lo que cambie el contenido (pestañas, listas, casillas, opciones, una fila nueva, una nota, el motivo de
  un dato no válido, el idioma) no cambiará el tamaño del diálogo ni moverá sus botones: lo que no quepa se
  desplazará dentro de la zona del editor, y el motivo y los botones seguirán siempre a la vista, fuera de ella.

Decisiones del cambio:

- **La pieza de OGR-GUI**, `hold_buttons(self, editor, QSize(480, 320), reserve=self.reason_label)`, en lugar de
  `open_at_content_size` al enseñarse. Mide con cada página de las pestañas enseñada (lo que necesita
  `JointPropertiesEditor`), fija el mínimo en el del contenido entero y reserva una línea para el motivo al abrir.
  Descartado: copiar la subclase de OGR SupraBlock: sería la tercera copia de lo que ya está en OGR-GUI.
- **`dialog.editor` sigue siendo el editor**; la zona es `dialog.scroll` (`dialog.scroll.widget()` es el editor).
- **Fuera de este cambio: el mínimo de `JointPropertiesEditor` antes de enseñarse** (+646 px). Con la pieza ya no
  ensancha el diálogo; arreglarlo en su origen sería otro cambio de esta spec, pendiente del OK de la propietaria.
- Compatible: no cambia ningún nombre; un programa que todavía mete el editor en su propia zona (las copias locales)
  tiene que quitarla al subir la etiqueta, porque una segunda zona en el mismo diálogo es un `ValueError` de OGR-GUI.
  Publicado en la `v0.1.22` (PR #82 y #83).

Validación: los siete diálogos del núcleo, en inglés y en español, con la letra de la interfaz: al recorrer sus
pestañas, listas, casillas y opciones, el tamaño del diálogo y el sitio de OK no cambian, al tamaño de apertura y
encogido a su mínimo; abren sin barra y encogidos al máximo el contenido sigue entero a la vista; el motivo de un dato
no válido aparece sin mover OK. Un editor con una fila de 600 px que aparece en el diálogo encogido da una barra, OK
no se mueve y la fila se alcanza desplazando; un contenido más alto que la pantalla abre dentro de ella con la barra.
«Propiedades de junta» abre tan ancho como queda después de enseñar todas sus pestañas.

## Cambio 2026-12-23: la fila de la estadística en su sitio y la eficiencia en español (RF-39, RF-40)

[PEDIDO por OGR InfraBlock: 2026-12-22 (su R01-11), punto 2 de
`../../Promps/2026_12_22_infrablock_pide_ogr_gui_y_coreblock_botones_de_texto_y_fila_de_estadistica.md` (el punto 1 es de
OGR-GUI y sigue abierto); y 2026-12-21, en
`../../Promps/_completados/coreblock/2026_12_21_infrablock_pide_coreblock_metodos_de_eficiencia_en_espanol.md`. Blandas. Encargado por la propietaria el 2026-12-23: «Revisa los avisos […] que van referidos a CoreBlock, y realiza los
cambios necesarios para integrarlos».]

- **RF-39** (ubicuo): EL SISTEMA mostrará siempre en la tabla de orientaciones la elección de la estadística y la opción
  de Fisher. MIENTRAS el análisis sea determinista estarán en gris con su motivo («Solo en un análisis
  probabilístico»); la opción de Fisher, también con otra distribución («Solo con la distribución de Fisher»). La tabla
  queda a la misma altura en los tres casos (antes, 28 px más arriba o más abajo).
- **RF-40** (ubicuo): EL SISTEMA escribirá en español los métodos de eficiencia «Coseno (tracción/corte)» y «Lineal
  (tracción/corte)». El inglés no cambia.

Decisiones del cambio:

- **El motivo, en la ayuda emergente** además de en la barra de estado: un diálogo no tiene barra.
- **«Asignar propiedad a las filas seleccionadas:»** se queda como está: la petición solo lo mencionaba, y con el borde
  que pide a OGR-GUI para esos botones (su punto 1) dejará de leerse como un rótulo.

## Dudas abiertas

Ninguna.
