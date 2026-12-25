# Plan 014 — Widget de estereográfica

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-003, está hecha
(`spec/completed/`, «Hecho» en el roadmap); OGR-GUI `v0.2.0` (la etiqueta del extra `[gui]`) trae todo
lo que usa el widget. Última reevaluación de la spec: 2026-12-07, sin cambios en C-003 desde entonces.
No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Dibujo con `QPainter`** en un `QWidget` propio (`StereonetCanvas`), con una sola función `render(painter, rect)` que usan la pantalla, el PNG, el SVG (`QSvgGenerator`) y el portapapeles. | matplotlib (la duda de la spec): el arrastre a 30 imágenes por segundo pide redibujar solo lo que cambia, y el tema y la exportación a SVG salen directos con Qt; un `QGraphicsScene`: un objeto por polo, 10⁴ objetos no caben en 100 ms. | RF-1–RF-6, RF-15, «Rendimiento» |
| **Tres capas sin Qt y una con Qt**: `model.py` (los datos y las opciones, `dataclass` congeladas que se validan al construirse), `scene.py` (la geometría en el disco unidad con las funciones de las specs 002 y 003, por lotes, y las reglas de edición y de etiquetas) y `canvas.py`/`widget.py` (pintar, ratón, teclado, acciones). | Todo en el widget: la geometría y las reglas de arrastre no se podrían probar sin pintar; la exactitud se prueba sobre la escena (NFR «Exactitud»). | todos |
| **Datos**: `StereoPlane(key, name, dip, dip_direction, colour, style="solid", show_pole=True, editable=False, failed=False, failures=(), family=None)`, `StereoIntersection(key, planes, name="", colour=None, symbol="triangle", failed=False)`, `StereoLine(key, name, trend, plunge, colour, symbol="cross", trace="none", failed=False)`, `StereoCone(key, name, trend, plunge, semi_angle, colour, style="solid")` con `StereoCone.friction(key, name, phi, kind, colour)`, `StereoCloud(key, name, dips, dip_directions, colour)`, `StereoFamily(key, name, colour)` y `StereonetData(planes, intersections, lines, cones, clouds, families, failures_computed=False)`. Unidades internas: grados. | Pasar arrays sueltos: el programa tendría que saber el orden; pasar las intersecciones calculadas: no seguirían al plano arrastrado (B2). | RF-2–RF-6, RF-19, RF-20 |
| **Validación al construir** (`__post_init__`): orientaciones finitas y en rango (spec 002), semiángulo en [0°, 180°], φ en [0°, 90°], estilo, símbolo y trazo de su lista, claves únicas y planos de las intersecciones existentes, en `StereonetData`; `ValueError` con el campo. Las muestras de una nube que la spec 002 da por no válidas se omiten. | Dibujar lo que se pueda y callar: un dato malo del programa pasaría sin verse. | RF-20 |
| **Opciones**: `StereonetOptions(show_planes, show_poles, show_intersections, show_failures, method, hemisphere, legend, grid, grid_trend, grid_plunge)` con los valores por defecto de RF-8 y `to_dict`/`from_dict` (claves desconocidas o ausentes: las de por defecto). El intervalo de la rejilla es fijo, 10° (spec 003, RF-12): no es una opción que nadie pida (regla 7). | Un diccionario suelto: sin valores por defecto ni validación. | RF-7–RF-9 |
| **Escena** (`build_scene(data, options)`): un lote por clase de elemento (todos los círculos máximos en una llamada a `great_circle`, todos los polos y anclas en una a `project`, las intersecciones con `intersection_line` y `project`, los conos con `small_circle`, la rejilla con `net`, los trazos con `azimuth_line`); el lienzo la convierte a píxeles una vez por tamaño y la guarda; durante un arrastre solo se rehacen los planos y las intersecciones. | Recalcular todo en cada `paintEvent`: 10⁴ polos convertidos en cada movimiento del ratón no caben en 33 ms. | RF-2–RF-4, «Rendimiento» |
| **Ancla y marca** de un plano: la proyección de su línea de máxima pendiente (α, δ) (spec 003, UX); la marca, de 6 px, va del ancla hacia el centro (−(sen α, cos α) en el inferior, + en el superior, también en un plano vertical, cuyo ancla es el centro). | Hacia el polo: en un plano vertical el polo está en el borde y la marca cruzaría la red. | RF-2 |
| **Etiquetas** (`place_labels`): en orden, cada una prueba ocho posiciones alrededor de su ancla (primero hacia el centro), dentro del área de la red y sin tocar las ya puestas, las letras ni la leyenda; si ninguna vale, prueba el nombre solo; si tampoco, no se dibuja. | Etiquetas fijas: se tapan (caso límite «Muchos planos»); separación por fuerzas: lenta y no determinista. | RF-2, RF-3, casos límite |
| **Rotura**: un anillo del color de rotura alrededor del símbolo (polo, intersección, línea) y, en un plano, su círculo con el doble de grosor y un anillo en su ancla; la leyenda lleva el anillo en «Symbols». Con «Show failures» apagado se dibujan como los demás. Color de rotura por tema en `ogr_coreblock/ui/colours.py` (`state_colour("failure", theme)`), para que la vista 3D (spec 015) use el mismo (B4): `#c62828` claro y `#ff6b6b` oscuro, con contraste ≥ 3:1 con `canvas_bg` (test con la fórmula de WCAG 2.1). | Solo color: B4 lo prohíbe; el `error` de OGR-GUI: es el color de un mensaje, no un estado, y la vista 3D necesita más estados (los añade la 015 en el mismo módulo). | RF-5, RF-16 |
| **Leyenda** pintada en el mismo lienzo, en un rectángulo a la derecha de la red (o debajo, si deja una red mayor); la red cede sitio hasta el 60 % del lado menor; si aun así no cabe, no se dibuja. Se mueve arrastrándola; su desplazamiento se guarda en el lienzo. Columnas con unidad: «Dip (°)», «Dip direction (°)». | Un widget aparte: no saldría en el PNG ni en el SVG (RF-15) sin componerlo. | RF-6, RF-15 |
| **Arrastre**: sobre un plano editable, el polo (si se ve) o el círculo a menos de 6 px; el polo bajo el cursor da el plano con `unproject` y `plane_from_normal` (fuera de la red, la línea del otro hemisferio: el polo pasa al lado opuesto; en igual área más allá de √2, el movimiento no cuenta); el círculo, con la regla de giro mínimo de la spec. Paso de 1° en δ y α (α 360 → 0) salvo con Ctrl. Señales `plane_moving` en cada paso y `plane_edited` al soltar si cambió. Escape restaura y acepta la tecla; fuera de un arrastre la tecla sigue al padre (el diálogo se cierra como siempre). | Arrastrar con un `QDrag`: es para soltar en otro sitio, no para editar; capturar Escape siempre: el diálogo no se cerraría nunca con Escape (B8). | RF-11, RF-13 |
| **Clic**: pulsar y soltar sin moverse más de 3 px sobre un elemento emite `item_clicked(key)` (polos y círculos, la clave del plano). Prioridad del acierto: leyenda, polos y puntos, círculos. | Selección con estado en el widget: la selección es del programa (S-010 RF-11), que la muestra pasando otros datos. | RF-14 |
| **Texto de estado** (`status_text`): «J1 — Plane (dip/dip direction): 45.0/125.0 · Line (trend/plunge): 305.0/45.0», con `format_number` de OGR-GUI (punto decimal) y un decimal; vacío al salir. El programa lo conecta a su barra de estado. | Escribir en `window().statusBar()`: en un diálogo no hay barra, y el widget no debe saber dónde está. | RF-10 |
| **Campos** (`set_fields_visible(True)`): un panel a la derecha con una fila por plano editable (nombre, `NumberBox` de buzamiento [0, 90] y de dirección [0, 360] con vuelta, paso 1°, un decimal, sufijo «°»). Seleccionan todo al entrar; Escape en un campo cambiado vuelve al valor de entrada y acepta la tecla, y en uno sin cambiar deja que el diálogo la reciba. El arrastre los actualiza sin señales; un campo cambiado mueve el plano y emite `plane_edited`. | Una tabla: es la del editor de juntas (spec 016a); aquí bastan los planos editables, como en el panel del programa de túneles (captura 053). | RF-12, B8 |
| **Acciones** (`actions()`: `{clave: QAction}`) con textos por `tr()`: `show_planes`, `show_poles`, `show_intersections`, `show_failures`, `equal_angle`, `equal_area`, `lower_hemisphere`, `upper_hemisphere`, `legend`, `grid_none`, `grid_polar`, `grid_equatorial`, `grid_custom`, `copy`, `options`; grupos exclusivos para proyección, hemisferio y rejilla. `fill_menu(menu)` pone las mismas en un menú del programa y el menú contextual se construye igual (y se abre con `popup`, que no bloquea). «Show failures» sin cálculo, con `disabled_reasons.gate` y el motivo. | Un menú contextual propio con otras acciones: el programa no podría ponerlas en su barra (B7). | RF-7, RF-18, RF-19 |
| **Diálogo de opciones** no modal (`show()`), con grupos «Visibility», «Projection», «Hemisphere», «Grid» (con trend y plunge del eje, deshabilitados con su porqué si la rejilla no es la personalizada), `QDialogButtonBox` con OK, Cancel, Apply y Restore Defaults (textos del catálogo de Qt que instala OGR-GUI). | Un diálogo modal (`exec()`): prohibido en código que corre un test y bloquea la red (AGENTS.md). | RF-7, RF-8 |
| **Tema e idioma**: los colores se leen al pintar con `current_theme()` y `theme_color()` (`canvas_bg`, `ink`, `grid_minor`, `muted`) y el de rotura de `colours.py`; `changeEvent` (paleta o estilo) pide redibujar. Los textos se rehacen con un único oyente de `on_language_changed` por módulo que recorre los widgets vivos (un `WeakSet`), para no dejar oyentes de widgets cerrados (regla 5). | Un oyente por widget: queda colgado al cerrarse. | RF-16, RF-17 |
| **Traducciones** en `ogr_coreblock/ui/i18n/es.py` (fuera del censo de `ogr_ui.testing.texts`, que salta `i18n/`), registradas con `add_translations("es", …)` al importar `ogr_coreblock.ui`; un test comprueba que no cambia ninguna de OGR-GUI. | Un `.ts` de Qt: la suite usa diccionarios (OGR-GUI). | RF-17 |
| **Exportación**: `render_image(width, height, dpi=96)` (`QImage` con sus puntos por metro), `save_image(path, width, height, dpi=96)` por la extensión (`.png`, `.svg`; otra, `ValueError`), `copy_to_clipboard()` al tamaño del lienzo. | `grab()`: solo al tamaño de la pantalla y sin SVG. | RF-15 |
| **Interfaz pública**: `ogr_coreblock.ui.stereonet` exporta los tipos de datos, las opciones, `StereonetWidget`, `StereonetCanvas` y `StereonetOptionsDialog`; `public.py` los declara como «type» y el test de la interfaz pública los salta sin el extra. | Dejarlos fuera de `public.py`: los programas no sabrían qué pueden usar (spec 001, RF-7). | RF-18 |

## Capas y archivos

Solo `ogr_coreblock/ui` importa Qt y `ogr_ui` (capas de `AGENTS.md`; lo comprueba
`tests/test_layers.py`). El núcleo no cambia.

- `ogr_coreblock/ui/__init__.py` — registra las traducciones al importar.
- `ogr_coreblock/ui/i18n/__init__.py`, `ogr_coreblock/ui/i18n/es.py` — el español.
- `ogr_coreblock/ui/colours.py` — colores de estado por tema y el contraste de WCAG.
- `ogr_coreblock/ui/stereonet/__init__.py` — lo público.
- `ogr_coreblock/ui/stereonet/model.py` — datos y opciones (sin Qt).
- `ogr_coreblock/ui/stereonet/scene.py` — escena, edición, texto de estado y etiquetas (sin Qt).
- `ogr_coreblock/ui/stereonet/canvas.py` — `StereonetCanvas`: pintar, disposición, acierto, ratón,
  teclado, leyenda, exportación.
- `ogr_coreblock/ui/stereonet/widget.py` — `StereonetWidget`: lienzo + campos, acciones, menú,
  diálogo, señales.
- `ogr_coreblock/ui/stereonet/options_dialog.py` — `StereonetOptionsDialog`.
- `ogr_coreblock/public.py` — las entradas de la spec 014; `tests/test_package.py` salta las de `ui`
  sin el extra.
- `AGENTS.md` — la fila de `ui/` cita la spec 014.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.2.0` (S-010, I-004, I-011).

## Modelo de datos

Ningún formato de fichero. Las opciones viajan como diccionario (`to_dict`), por ejemplo
`{"show_planes": true, …, "method": "equal_angle", "hemisphere": "lower", "legend": true, "grid":
"none", "grid_trend": 0.0, "grid_plunge": 0.0}`; `from_dict` acepta uno antiguo con claves de menos
(toman su valor por defecto) o de más (se ignoran).

## Validación numérica

No hay fórmulas nuevas: la geometría es la de las specs 002 y 003, ya validadas contra Priest (1985)
por las notas de Amadei, Brady y Brown (2004) y Wyllie y Mah (2004). Lo que se prueba aquí:

| Qué | Referencia | Tolerancia |
|---|---|---|
| Polos, anclas, intersecciones, líneas, círculos, conos, rejilla y trazos de la escena = los de las funciones de la spec 003 con los mismos datos | Spec 003 (solución cerrada) | 1e-12 en el disco; < 1 px en pantalla (NFR) |
| Píxel ↔ disco: ida y vuelta | Identidad | 1e-9 px |
| Arrastre del polo: el plano nuevo es `plane_from_pole` del polo bajo el cursor; más allá del borde, buzamiento > 90° − ε con la dirección opuesta | Spec 002, RF-5; spec 003, RF-7 | 1e-9° sin paso, 1° con paso |
| Arrastre del círculo: el plano nuevo contiene la línea bajo el cursor | Regla de la spec (giro mínimo) | 1e-9 (n′ · l) |
| Polo de 45/125 en igual ángulo a tan 22,5° hacia 305° | Notas de Amadei, ec. 12 (Priest 1985) | 1e-12 |
| Contraste del color de rotura | WCAG 2.1, «contrast ratio» | ≥ 3:1 |

## Estrategia de tests

- Sin pintar (`tests/test_ui_stereonet_model.py`, `tests/test_ui_stereonet_scene.py`): validación de
  los datos (cada `ValueError`), opciones y su diccionario, la escena contra la spec 003 elemento a
  elemento, la familia y la rotura en la escena, las reglas de arrastre y de paso, las etiquetas sin
  solaparse en un caso denso y en 200 px, el texto de estado, y que cada campo y cada opción mueven la
  escena o el dibujo (regla 7).
- Ventana, sin pantalla (`tests/test_ui_stereonet_canvas.py`, `tests/test_ui_stereonet_edit.py`,
  `tests/test_ui_stereonet_output.py`): la disposición y la transformación, lo que se pinta (píxeles
  del fondo y del color de rotura), el estado vacío, la leyenda (sitio, arrastre, sin sitio), el ratón
  (arrastre de polo y de círculo con y sin Ctrl, Escape dentro de un diálogo, clic, texto de estado),
  los campos (sincronía, selección al entrar, Escape), las acciones (en un menú de una ventana con
  `ogr_ui.testing.menus`; «Show failures» con su porqué), el diálogo (no modal, aplicar, por defecto),
  la exportación (PNG con su tamaño y resolución, SVG, portapapeles).
- Idioma y tema (`tests/test_ui_texts.py`, en el lienzo): el censo de `ogr_ui.testing.texts` sobre
  `ogr_coreblock/ui` sin textos sueltos, cada clave traducida, el registro sin pisar OGR-GUI, el
  cambio de idioma rehace las acciones, el cambio de tema redibuja con el fondo del tema.
- Rendimiento (`TIMED`): 20 planos, 50 intersecciones y 10⁴ polos a 800 × 800 en < 100 ms; 30 pasos de
  arrastre con su dibujo en < 1 s.
- Cada test restaura idioma, tema y portapapeles (regla 5) y cierra lo que abre.
- Capturas para la validación en los dos idiomas y temas con un script en el scratchpad
  (`QT_QPA_FONTDIR=C:/Windows/Fonts`).

## Riesgos

- **Fuentes sin pantalla**: con `offscreen` y sin `QT_QPA_FONTDIR`, Qt puede no tener fuentes y los
  textos miden 0; los tests de etiquetas comparan rectángulos, que siguen sin solaparse, y las
  capturas de la validación se hacen con las fuentes de Windows.
- **Reglas sin fuente** (arrastre del círculo, Ctrl): marcadas **[SIN FUENTE]** en la spec para la
  revisión de la propietaria.
- **Rendimiento del pintado de 10⁴ polos en Python**: se convierten una vez por tamaño a un
  `QPolygonF` y se pintan con `drawPoints`; si no basta, se pinta la nube en una imagen guardada.

## Cambio del 2026-12-25: forma y tamaño de los símbolos (RF-23 a RF-25)

Sin código. Comprobación (regla 10): C-003 sigue hecha; nada nuevo de OGR-GUI.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Campos `pole_symbol` («square»), `pole_size` (7), `intersection_symbol` (`None`) e `intersection_size` (7)** en `StereonetOptions`, al final. `None` es «la del dato». | Un diccionario de símbolos: `to_dict` dejaría de dar valores sueltos y habría que comprobarlo dentro. | RF-23, RF-25 |
| **`None` y no una palabra** para «la del dato»: no se confunde con una forma de `SYMBOLS`. | «auto» en `SYMBOLS`: lo aceptarían también las líneas y las intersecciones. | RF-23 |
| **El tamaño, por parámetro** en `_point` y `_ring`; `SYMBOL_SIZE` queda para las líneas y los valores por defecto. | Un tamaño común en el lienzo: polos e intersecciones pueden medir distinto. | RF-23, RF-24 |
| **El clic**: a 6 px del centro o dentro de la caja del símbolo; entre varios, el centro más cercano. | Un círculo de radio mayor: o deja fuera las esquinas o responde fuera del símbolo. | RF-24 |
| **El radio del anillo**: el mayor de `t/2 + 3` y `t/√2 + 1,5`. Con 7 px da los 6,5 de antes. | Solo `t/2 + 3`: desde unos 8 px lo cortan las esquinas del cuadrado. | RF-24 |
| **`legend_rows()["symbols"]`** lleva también el tamaño, y la columna y la fila crecen solo si no cabe. | Dibujar la leyenda siempre a 7 px: no diría lo que se ve en la red. | RF-23, RF-24 |

Archivos: `ui/stereonet/model.py`, `canvas.py`, `scene.py` (`place_labels`), `options_dialog.py`, `ui/i18n/es.py`,
`CHANGELOG.md`. Tests: `test_ui_stereonet_symbols.py` y el censo de textos de `test_ui_texts.py`.
