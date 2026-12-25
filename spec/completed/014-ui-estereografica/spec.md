# Spec 014 — Widget de estereográfica

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas); la propietaria hizo la demostración manual el
> mismo día. Las decisiones de la reevaluación están al final, con su evidencia; las que no tienen
> fuente están marcadas **[SIN FUENTE]**.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-003 Proyección estereográfica (geometría) | este repositorio | **dura** | `003-proyeccion-estereografica` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock (`v0.2.0`): el
widget usa lo que ya trae (`tr()`, `add_translations`, temas y `theme_color`, `NumberBox`,
`disabled_reasons`, `testing.texts` y `testing.menus`); no necesita nada nuevo de OGR-GUI.

La necesitan (dependencia dura): I-004, I-011, S-010 (roadmap de Block; coincide con esta tabla).

Última reevaluación: 2026-12-25, para el cambio del mismo día (contra `ui/stereonet/` en la `v0.1.29` y cómo dan sus
intersecciones los dos programas): C-003 sigue hecha; no necesita nada nuevo de OGR-GUI. La anterior:

Última reevaluación: 2026-12-18, para el cambio del 2026-12-18 (contra `ui/stereonet/canvas.py` en la `v0.1.17`:
`_draw_labels`, `label_places` y `render_into`, y cómo pinta la red OGR SupraBlock con su R01-24); su dependencia
sigue hecha y no necesita nada nuevo de OGR-GUI. La anterior, 2026-12-07 (`/sdd-clarify` contra C-003, hecha —`project`, `unproject`,
`great_circle`, `small_circle`, `friction_cone`, `net`, `border_point`, `azimuth_line` y las
decisiones de su reevaluación, que dejaron aquí las letras del borde, la marca de dirección de
buzamiento y la regla para arrastrar un círculo máximo—; C-002 (`plane_normal`, `pole_from_plane`,
`plane_from_pole`, `plane_from_normal`, `line_vector`, `intersection_line`); C-011 (`set_statistics`
da los conos de confianza y de variabilidad de una familia); OGR-GUI `v0.2.0`; las specs que la
necesitan (S-010 RF-19 a RF-21, I-004 RF-9 a RF-11, I-011 RF-4, RF-5, RF-18 y RF-19) y el análisis de
interfaz de los dos programas de referencia: capturas 062–064 y menús del de taludes
(`../../SupraBlock/Referencias/`), capturas 042 y 053 y notas de sesión del de túneles
(`../../InfraBlock/Referencias/`)). C-003 está hecha (`spec/completed/`, «Hecho» en el roadmap).

## Contexto y objetivo

Los dos programas enseñan la estereográfica como resultado y como entrada: el de taludes, en una
pestaña con los planos de la cara, la cara superior y cada orientación etiquetada con su análisis
(«Joint 1 - Wedge 45/125»), polos, intersecciones y roturas en rojo, leyenda y menú contextual
(análisis de interfaz, `../../SupraBlock/Referencias/`, capturas 062–064); el de túneles, en vivo
dentro del diálogo de juntas y como vista propia, con las juntas y el eje del túnel y la
orientación de cada junta editable en la misma vista (`../../InfraBlock/Referencias/`, capturas 042
y 053, y notas). Es una pieza idéntica en los dos: va en `ogr_coreblock.ui` sobre la geometría de la
spec 003, con la apariencia de OGR-GUI.

El widget no calcula roturas ni guarda nada: dibuja lo que el programa le pasa, deja leer y editar
orientaciones y avisa al programa con señales (orientación editada, elemento pulsado, opciones
cambiadas, texto para la barra de estado).

## Usuarios / actores

- El geotécnico de taludes y de túneles, que mira y edita orientaciones.
- OGR SupraBlock y OGR InfraBlock, que colocan el widget en su ventana o en un diálogo y le pasan
  los datos.

## Historias de usuario

- H1: Como geotécnico quiero ver mis juntas, sus polos y sus intersecciones en la red, con nombre y
  orientación, para entender la cinemática de un vistazo.
- H2: Como geotécnico quiero cambiar la proyección, el hemisferio y la rejilla desde el menú
  contextual sin abrir diálogos.
- H3: Como geotécnico quiero arrastrar el polo o el círculo de una junta y ver su nueva orientación
  mientras la muevo, o teclearla en sus campos.
- H4: Como geotécnico quiero ver resaltadas las intersecciones y polos que dan rotura, con un
  símbolo además del color.
- H5: Como geotécnico quiero copiar la red como imagen para un informe.

## Requisitos funcionales (EARS)

La numeración es estable: los requisitos añadidos en la reevaluación llevan los números 18 a 21.

Contenido:

- **RF-1** (ubicuo): EL SISTEMA dibujará la red vista desde arriba (también en el hemisferio
  superior, spec 003 RF-3) con su círculo primitivo, marcas cada 10° (más largas cada 90°), las
  letras N, E, S, O (traducidas: «W» en inglés) y la proyección y el hemisferio escritos en una
  esquina con los nombres de la spec 003 («Equal angle» / «Igual ángulo»…).
- **RF-2** (ubicuo): EL SISTEMA dibujará los planos que le pase el programa como círculos máximos
  con su color y estilo de trazo, una marca corta hacia el centro en la proyección de su línea de
  máxima pendiente y, anclada allí, una etiqueta con su nombre y su orientación (p. ej. «J1
  45/125»), como dejó dicho la spec 003 (UX).
- **RF-3** (ubicuo): EL SISTEMA dibujará polos (rellenos con el color de su familia si la tienen),
  intersecciones de pares de planos (que calcula él, para que sigan a un plano que se arrastra) y
  líneas (eje del túnel, bulones, dirección de deslizamiento) con el símbolo y el color que se le
  pasen; una línea puede llevar además su trazo radial del centro al borde o su diámetro (spec 003,
  RF-16) y una etiqueta con su nombre y su orientación (p. ej. «Tunnel 45/0»); y nubes de polos (las
  muestras del probabilístico) como puntos pequeños.
- **RF-4** (ubicuo): EL SISTEMA dibujará conos de eje y semiángulo dados (de confianza y variabilidad
  de una familia, spec 011) y los dos conos de fricción (de polos y de planos), con la geometría de
  la spec 003.
- **RF-5** (ubicuo): EL SISTEMA resaltará los elementos marcados como «rotura» con un color de
  estado fijo por tema y un símbolo distinto (un anillo), y lo dirá en la leyenda.
- **RF-6** (ubicuo): EL SISTEMA mostrará una leyenda que se puede mover arrastrándola, con planos
  (nombre, color de borde, roturas, buzamiento y dirección de buzamiento con su unidad), familias
  (nombre y color de relleno) y símbolos, colocada al abrirse junto a la red sin taparla.

Opciones (menú contextual y diálogo de opciones):

- **RF-7** (ubicuo): EL SISTEMA ofrecerá en el menú contextual: mostrar u ocultar planos, polos,
  intersecciones y roturas; igual ángulo o igual área; hemisferio inferior o superior; leyenda;
  rejilla (ninguna, polar, ecuatorial, personalizada); copiar al portapapeles; opciones. El diálogo
  de opciones, no modal, tiene lo mismo y la orientación del eje de la rejilla personalizada
  (trend y plunge, spec 003 RF-13), con «Defaults» / «Por defecto».
- **RF-8** (ubicuo): EL SISTEMA usará por defecto igual ángulo, hemisferio inferior, rejilla oculta
  (y eje personalizado 000/00) y leyenda visible, como los programas de referencia.
- **RF-9** (evento): CUANDO cambie una opción, EL SISTEMA redibujará y emitirá una señal con las
  opciones nuevas, que se pueden escribir y leer como un diccionario para que el programa las
  guarde.

Lectura y edición:

- **RF-10** (estado): MIENTRAS el cursor esté sobre la red, EL SISTEMA emitirá para la barra de
  estado del programa la orientación bajo el cursor como plano (buzamiento/dirección de buzamiento
  del plano cuyo polo cae allí) y como línea (trend/plunge), precedida del nombre del elemento bajo
  el cursor si lo hay; y un texto vacío al salir de la red.
- **RF-11** (opcional): DONDE el programa marque un plano como editable, EL SISTEMA permitirá
  arrastrar su polo (el plano pasa a ser el de ese polo) o su círculo máximo (el plano gira lo menos
  posible para pasar por el punto bajo el cursor), mostrará la orientación nueva mientras se
  arrastra, con paso de 1° en buzamiento y dirección de buzamiento (sin paso con la tecla Ctrl), y
  emitirá la orientación al soltar.
- **RF-12** (opcional): DONDE el programa lo pida, EL SISTEMA mostrará junto a la red los campos de
  buzamiento y dirección de buzamiento de cada plano editable, con flechas de paso de 1°,
  sincronizados con el arrastre, y emitirá la orientación al cambiar un campo.
- **RF-13** (evento): CUANDO se pulse Escape durante un arrastre, EL SISTEMA lo cancelará y
  devolverá el plano a su orientación anterior, sin cerrar el diálogo que contenga el widget.
- **RF-14** (evento): CUANDO se haga clic en un plano, polo, intersección o línea, EL SISTEMA emitirá
  su identificador para que el programa seleccione lo mismo en sus otras vistas.

Salida y tema:

- **RF-15** (ubicuo): EL SISTEMA copiará la red al portapapeles como imagen y la exportará a PNG y
  SVG con la leyenda, al tamaño y resolución pedidos.
- **RF-16** (ubicuo): EL SISTEMA tomará fondos, trazos de la red, texto y colores de estado del tema
  claro u oscuro de OGR-GUI y redibujará al cambiar de tema; el color de rotura contrasta al menos
  3:1 con el fondo en los dos temas.
- **RF-17** (ubicuo): EL SISTEMA pasará todo texto visible por `tr()` con su traducción al español, y
  rehará sus textos al cambiar de idioma.

Añadidos en la reevaluación:

- **RF-18** (ubicuo): EL SISTEMA dará sus órdenes como acciones con nombre que el programa puede
  poner en su barra de menús (B7), las mismas que forman el menú contextual.
- **RF-19** (estado): MIENTRAS el programa no haya dado roturas (sin cálculo), EL SISTEMA dejará
  deshabilitada «Show failures» / «Mostrar roturas» y dirá por qué (B6).
- **RF-20** (no deseado): SI un plano, una línea, un cono o una intersección trae una orientación o
  un ángulo fuera de rango o no finito, o una intersección nombra un plano que no existe, ENTONCES
  EL SISTEMA lanzará `ValueError` al recibir los datos (error del programador, como en la spec 003
  RF-18); las muestras no válidas de una nube se omiten, y la intersección de dos planos paralelos
  no se dibuja.
- **RF-21** (estado): MIENTRAS no haya nada que dibujar, EL SISTEMA mostrará la red vacía con el
  texto «Add joints to see them here» / «Añade juntas para verlas aquí».

## Requisitos no funcionales

- **Rendimiento** (en el PC de desarrollo, la mejor de tres medidas): dibujar con 20 planos, 50
  intersecciones y 10⁴ polos a 800 × 800 px en menos de 100 ms; arrastre a 30 imágenes por segundo
  o más con 20 planos (cada paso del arrastre, con su dibujo, en menos de 33 ms).
- **Exactitud**: cada elemento se dibuja a menos de 1 píxel de la posición que da la spec 003 (test
  sobre la transformación y la geometría que se dibuja, no sobre la imagen).
- **Idiomas**: inglés y español.
- Tests sin pantalla, sin bloquear y sin dejar ventanas abiertas (spec 001).

## UX

Reglas de la guía de interfaz (`spec/constitution/guia-de-interfaz.md`) que aplican: B2 (cada
cambio recalcula y se ve), B3 (la orientación de las juntas, a mano en la propia vista), B4 (los
colores de familias y de estados, los mismos que en la vista 3D y las tablas, y nunca solo el
color), B6 (lo deshabilitado dice por qué: p. ej. «Show failures» sin cálculo), B7 (las órdenes del
menú contextual están también en el menú del programa), B8 (los campos seleccionan al entrar;
Escape cancela solo el arrastre o el campo), B9 (cada edición se puede deshacer en el programa), B12
(unidades: grados).

Lista por pieza (marcada al validar, 2026-12-07, con capturas en los dos idiomas y los dos temas a
1366×768):

- [x] La acción está en un menú y en el buscador de órdenes: cada orden es una acción con clave que el
      programa pone en su barra de menús (`fill_menu`, RF-18; `ogr_ui.testing.menus` sin ninguna
      inalcanzable); el buscador de órdenes es de cada programa.
- [x] Lo deshabilitado dice por qué: «Show failures» sin cálculo (`disabled_reasons.gate`), el eje de la
      rejilla fuera de la personalizada (consejo).
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color: colores de familia y de plano los da el programa; el de rotura sale de
      `ogr_coreblock/ui/colours.py` (lo usará la vista 3D) y va siempre con un anillo.
- [x] Cada número lleva su unidad o criterio: «Dip (°)», «Dip direction (°)», campos con «°», etiquetas
      en el convenio buzamiento/dirección y trend/plunge, que el texto de estado nombra.
- [x] Cambiar un dato recalcula y redibuja: el arrastre y los campos mueven el plano y sus
      intersecciones al momento.
- [x] Las entradas numéricas seleccionan al entrar y validan en línea (`NumberBox` de OGR-GUI).
- [x] Escape cierra solo el editor activo; todo se deshace: Escape cancela el arrastre o el campo y no
      el diálogo; el deshacer es del programa con las señales.
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9; `tests/test_rule9.py`).
- [x] La lista de OGR-GUI: textos por `tr()` sin nada fuera del censo; colores de `theme_color()` (y el
      de rotura con contraste ≥ 3:1); probada sin pantalla, sin `exec()` y sin dejar estado; diálogo
      con grupos con título, espacio en múltiplos de 4 px, campos con etiqueta, unidad y rango,
      `QDialogButtonBox` con «Restore Defaults» y Escape sin aplicar, como los diálogos de opciones de
      OGR-GUI; leyenda con números, unidad y lo que representa; no modal.

## Casos límite

- Red muy pequeña (en un diálogo, 200 px): etiquetas que no caben se ocultan sin solaparse; la
  leyenda no se dibuja si no cabe junto a la red sin taparla.
- Muchos planos con etiquetas cercanas: se separan o se abrevian (solo el nombre), sin taparse.
- Arrastrar un polo hasta el borde y más allá (pasa al lado opuesto: buzamiento 90° y dirección
  invertida); en igual área, el cursor más allá de √2 radios no mueve el plano.
- Plano horizontal (su círculo es el primitivo) y vertical (un diámetro).
- Hemisferio superior con planos etiquetados (la etiqueta sigue al plano).
- Sin datos: la red vacía dice qué hacer («Add joints to see them here» / «Añade juntas para
  verlas aquí»).
- Dirección de buzamiento que al redondear da 360°: se escribe 0°.

## Fuera de alcance

- Contornos de densidad, ventanas de familias y análisis cinemático sobre la red (las zonas que pida
  S-010 RF-21 se dibujan con conos y líneas de esta spec).
- Arrastrar una intersección para mover a la vez sus dos planos (ningún programa de referencia lo
  hace).
- Guardar las opciones en el proyecto (cada programa, con la señal de RF-9).
- Deshacer: lo gestiona la pila de deshacer de cada programa con las señales del widget.
- El buscador de órdenes y la barra de estado: son de cada programa (el widget les da sus acciones,
  RF-18, y su texto, RF-10).
- Agrupar nubes muy grandes (S-010: 30 000 bloques): lo hace el programa antes de pasarlas.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] La lista por pieza marcada, con capturas en los dos temas y los dos idiomas.
- [x] Demostración manual de la edición por arrastre y por campos (la propietaria, 2026-12-07).

## Decisiones de la reevaluación

[DECIDIDO 2026-12-07, en la reevaluación pedida por la propietaria; para su revisión]

- **Dibujo con QPainter** (era duda abierta). El widget dibuja con `QPainter` sobre un `QWidget`,
  como el lienzo de OGR Slip2D, y no con matplotlib: el arrastre a 30 imágenes por segundo, la
  exportación a SVG con `QtSvg` (ya en PySide6) y los colores del tema leídos al pintar salen
  directos. La fila «Gráficas 2D con matplotlib» de `tech-stack.md` es de las gráficas de los
  editores (su tabla de dependencias lo dice así: «Gráficas de los editores»); la estereográfica es
  un lienzo, no una gráfica de ejes. No añade dependencias.
- **Rejilla personalizada** (era duda abierta): el menú elige la rejilla (ninguna, polar,
  ecuatorial, personalizada) y el diálogo de opciones da el trend y el plunge de su eje, como el
  programa de taludes de referencia (captura 064: «Custom trend» y «Custom plunge» en su diálogo de
  opciones, a 0 por defecto).
- **Arrastrar una intersección** (era duda abierta): fuera de alcance; ningún programa de referencia
  lo hace.
- **Marca de dirección de buzamiento y etiqueta** (desfasado: la spec 003 las dejó aquí): una marca
  corta hacia el centro en la proyección de la línea de máxima pendiente, como en los dos programas
  de referencia (capturas 062 y 053); la etiqueta, anclada allí (RF-2).
- **Trazo de las líneas** (desfasado: la spec 003 añadió RF-16 y los programas lo piden, I-004 RF-9
  e I-011 RF-4, «el eje del túnel como trazo con un punto en su plunge»): una línea puede llevar su
  trazo radial o su diámetro (RF-3).
- **Intersecciones calculadas por el widget** a partir de los identificadores de sus dos planos
  (spec 002 RF-13), para que sigan al plano que se arrastra (B2); el programa no las recalcula
  durante el arrastre.
- **Polos con el color de su familia** (captura 062: la leyenda «Joint Sets» da el color de relleno
  de los polos); el borde, el del plano.
- **Barra de estado**: el widget no tiene una; emite el texto y el programa lo pone en la suya o, en
  un diálogo, en una etiqueta (RF-10).
- **Arrastre de un círculo máximo** **[SIN FUENTE]**: la normal gira lo menos posible para que el
  plano contenga la línea bajo el cursor (n′ = n − (n · l) l, normalizada, con n la normal al empezar
  el arrastre); ningún programa de referencia arrastra círculos, y la spec 003 dejó la regla aquí.
- **Tecla sin paso: Ctrl** **[SIN FUENTE]**: Alt abre el menú del programa en Windows al soltarla, y
  Mayúsculas suele restringir, no liberar.
- **Órdenes como acciones** (RF-18) y **«Show failures» sin cálculo** (RF-19): de B7 y B6 de la guía,
  que la spec ya citaba sin un RF que los pidiera.
- **Datos inválidos** (RF-20) y **estado vacío** (RF-21): el primero, como la spec 003 RF-18; el
  segundo estaba en «Casos límite» sin RF.
- **Leyenda que no cabe**: no se dibuja antes que tapar la red (caso límite), para cumplir RF-6 en un
  diálogo pequeño (I-004: la estereográfica del diálogo de juntas).

## Cambio 2026-12-18: un halo detrás de los rótulos (RF-22)

[PEDIDO 2026-12-18 por OGR SupraBlock (su R01-24, «la estereográfica se satura con muchas juntas»), en
`../../Promps/2026_12_18_suprablock_pide_coreblock_halo_de_los_rotulos.md`; copia a OGR InfraBlock, que lo recibe
con la etiqueta. Encargado por la propietaria el 2026-12-18: «realiza los cambios necesarios para integrarlos».]

Los rótulos ya no se pisan entre sí ni tapan un polo, una intersección, las letras del borde o la leyenda (RF-2,
`place_labels`). Pero un círculo máximo sí puede cruzar un rótulo, y el texto, sin fondo y del color de su plano,
no se lee cuando lo cruzan círculos de ese color: OGR SupraBlock midió, con la `v0.1.17` a 800 × 800 px, 6 de 8
rótulos cruzados en su tutorial de 4 juntas y 16 de 16 en un proyecto de 111.

- **RF-22** (ubicuo): EL SISTEMA pintará, detrás de las letras de cada rótulo, un halo del color del fondo del
  lienzo (`canvas_bg` del tema) de 2,5 px alrededor de su contorno, en la pantalla, en el PNG, en el SVG y en el
  portapapeles, de modo que lo que pase por debajo (un círculo máximo, una marca de buzamiento, la rejilla) no
  llegue a tocar las letras y se siga viendo a los lados del rótulo.

Decisiones del cambio:

- **Un halo sobre el contorno de las letras, no un rectángulo bajo la caja**: el rectángulo tapa el círculo en
  todo el ancho del rótulo, y el halo solo junto a las letras; el círculo sigue a la vista entre palabras y
  alrededor. El contorno sale del texto (`QPainterPath.addText`), en la resolución de Qt por defecto y escalado a
  la del dispositivo, porque el PNG y el SVG no se pintan con la de la pantalla.
- **El rótulo, en un píxel entero**: Qt pone ahí el texto de todos modos, y el contorno tiene que caer donde caen
  las letras; con la posición fraccionaria de antes el halo quedaba hasta 0,8 px corrido.
- **2,5 px** (la petición decía 2–3): con 2 px, el redondeo vertical de la letra de Windows dejaba algunos
  píxeles junto a la letra del color del círculo; con 2,5 px, ninguno.
- En el SVG el halo es un trazado y el rótulo sigue siendo un texto: quien lo abra puede leerlo y editarlo.
- Compatible: no cambia ningún nombre público ni el sitio de los rótulos. Dependencias sin cambio.

Validación: con la letra de Windows, en los dos temas, a 800 × 800 px, diez planos cercanos del mismo color
cuyos círculos cruzan los rótulos de los otros; los píxeles a un paso (arriba, abajo, a los lados) de la tinta de
las letras por los que la misma red sin rótulos tiene un círculo son todos del fondo (sin el halo, los 247 del tema
claro y los 230 del oscuro son del color del círculo).

## Cambio 2026-12-25: forma y tamaño de los símbolos (RF-23 a RF-25)

[PEDIDO 2026-12-24 por OGR SupraBlock (su R02-28), en
`../../Promps/2026_12_24_suprablock_pide_coreblock_simbolos_y_alambrico.md`, punto 1; copia a OGR InfraBlock, que usa
la misma pieza. Confirmado por la propietaria el 2026-12-25.]

El polo es siempre un cuadrado, y todos los símbolos miden 7 px. La forma de una intersección la da el programa
(`StereoIntersection.symbol`), no el usuario.

- **RF-23** (opcional): DONDE el usuario elija la forma (cuadrado, triángulo, círculo, rombo, aspa o cruz) o el tamaño
  (de 3 a 20 px) de los polos o de las intersecciones, EL SISTEMA los dibujará así en la red y en la leyenda, en la
  pantalla y en toda salida (RF-15). Por defecto, el polo es un cuadrado de 7 px y la intersección lleva la forma que
  le da el programa, a 7 px: el dibujo de antes.
- **RF-24** (ubicuo): EL SISTEMA ajustará al tamaño elegido lo que depende del símbolo: el anillo de rotura lo rodea
  entero, un clic en cualquier parte de su caja lo encuentra (y, como antes, a 6 px o menos de su centro), ningún
  rótulo lo tapa y la fila de la leyenda le deja sitio.
- **RF-25** (ubicuo): EL SISTEMA ofrecerá la forma y el tamaño en el diálogo de opciones de la estereográfica, y los
  llevará en las opciones que se escriben y leen como diccionario (RF-9). Unas opciones escritas antes de este cambio
  se leen con los valores por defecto. Una forma o un tamaño que no se admite es un `ValueError` (RF-20).

Decisiones del cambio:

- **Quién manda en la forma de una intersección: la opción, si el usuario elige una.** Entonces vale para todas. Sin
  elegir («Automatic» / «Automático», el valor por defecto) manda `StereoIntersection.symbol`, cada una la suya.
  Descartado: que la opción sea «triangle» por defecto y mande siempre: `StereoIntersection.symbol` dejaría de hacer
  nada (regla 7) y cambiaría el dibujo de un programa que ya lo use. Descartado: que mande siempre el dato: la opción
  no haría nada con un programa que lo dé.
- **Un polo de aspa o de cruz se traza con el color de su familia.** Esas formas no tienen relleno, que es donde va ese
  color (RF-3). Sin familia, es el del plano, como el borde.
- **Las líneas no cambian**: ni forma ni tamaño (no se pidió). La fila «Failure» de la leyenda tampoco.
- **De 3 a 20 px** **[SIN FUENTE]**: con menos no se distinguen las formas; con más, tapan la red de un diálogo.
- **Un rótulo junto a un símbolo grande** prueba primero su sitio de siempre y luego otro más lejos, para no
  desaparecer cuando el símbolo cae sobre su ancla.
- **Solo en el diálogo, no en el menú contextual** (RF-7): son cuatro valores que se eligen una vez.
- El widget no da hoy ninguna descripción accesible de su dibujo, así que no hay ninguna que cambiar. Los campos nuevos
  del diálogo sí llevan su nombre accesible.
- Compatible: cuatro campos nuevos al final de `StereonetOptions`, con valor por defecto.

Validación: con las opciones por defecto, la imagen es idéntica byte a byte a la de la `v0.1.29`; cada forma y cada
tamaño cambian la red y la leyenda; el área pintada de un cuadrado y de un círculo es la de su fórmula (l² y πd²/4).

## Dudas abiertas

Ninguna.
