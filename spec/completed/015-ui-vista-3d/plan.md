# Plan 015 — Vista 3D de bloques

> Estado: aprobado por encargo (2026-12-07): la propietaria pidió adaptar la spec, planificarla y hacer
> todas sus tareas. Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-004, está hecha
(`spec/completed/`, «Hecho» en el roadmap); OGR-GUI `v0.2.0` (la etiqueta del extra `[gui]`) trae todo
lo que usa la vista. Última reevaluación de la spec: 2026-12-07, sin cambios en C-004 desde entonces.
No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **VTK pinta fuera de pantalla y Qt pinta la imagen**: un `vtkRenderWindow` con `SetOffScreenRendering(1)` del tamaño del lienzo (en píxeles físicos), leído con `vtkWindowToImageFilter` (RGBA) a un `QImage`; encima, con `QPainter`, lo que lleva texto o es de la interfaz (ejes, norte, cubo, etiquetas, títulos, mensajes). | El widget nativo de pyvistaqt (`QtInteractor`): con Qt sin pantalla no tiene contexto (comprobado: «Render window is not current»), así que los tests no probarían el camino real; además el texto de VTK no usa las fuentes ni el tema de Qt. | RF-1–RF-4, RF-13–RF-16, «Exactitud» |
| **Transparencia con OIT** (la que VTK usa por defecto) y **sin depth peeling**. | Depth peeling: en el PC de desarrollo, fuera de pantalla, el primer `Render()` no vuelve (comprobado con VTK 9.7). | RF-1 |
| **Una malla para todos los bloques** (`pyvista.PolyData` con un color RGB por cara) y otra para sus aristas; separar es mover sus puntos (cada punto sabe su bloque). | Un actor por bloque: 2000 actores, 137 ms por imagen (medido); con una malla, 3 ms. | RF-2, RF-8, «Rendimiento» |
| **Cuatro capas**: `model.py` (datos y opciones, sin Qt ni VTK), `camera.py` (cámara, vistas, encuadre, giro, proyección y rayos con numpy, sin Qt ni VTK), `mesh.py` (mallas de los bloques, puntos desplazados, rayo contra triángulos, anclas de las etiquetas, cajas, con numpy), `scene.py` (VTK sin Qt) y `canvas.py`/`overlay.py`/`widget.py` (Qt). | Todo en el widget: la cámara, la selección y las etiquetas no se podrían probar sin OpenGL. | todos |
| **La cámara es nuestra**: foco, dirección de mirada, arriba, distancia, paralela o cónica, escala paralela y ángulo de 30°; se copia a la `vtkCamera` antes de pintar. La proyección y el rayo de un píxel salen de las mismas fórmulas que usa VTK (ángulo vertical, aspecto del panel). | Leer la cámara de VTK: haría falta VTK (y OpenGL) para probar la selección y las etiquetas. | RF-5–RF-7, RF-10, «Exactitud» |
| **Vistas** con el azimut `front_trend` del programa: alzado, mirada horizontal hacia `front_trend`; perfil, hacia `front_trend − 90°`; planta, mirada (0, 0, −1) con arriba la horizontal de `front_trend`; perspectiva, azimut `front_trend + 30°` y 30° hacia abajo; cubo: mirada hacia el centro de la cara, arriba z (o el norte en «Top» y «Bottom»). | Planta con el norte arriba: el programa de túneles de referencia pone el eje del túnel vertical (captura 050). | RF-4, RF-5 |
| **Giro de plato**: el desplazamiento horizontal gira la mirada y el arriba alrededor de z; el vertical, alrededor del eje horizontal de la pantalla, sin dejar que el arriba apunte hacia abajo (la planta exacta es el tope). 0,4° por píxel. Desplazar: el punto bajo el cursor sigue al cursor a la profundidad del foco. Rueda: ×1,1 por paso (escala paralela o distancia). | Trackball libre: voltea la imagen y pierde la vertical. | RF-7 |
| **Encuadre**: conserva mirada y arriba; caja de los bloques visibles en su posición separada (y sus capas atadas); sin bloques, la de las superficies; en paralela, la escala que cabe en alto y en ancho con un margen de 10 %; en cónica, la distancia que mete la esfera de la caja en el menor de los dos ángulos. Se encuadra al cambiar la geometría (no al cambiar la separación). | Encuadrar todo: un bloque de 1 m dentro de una masa de 500 m no se vería (caso límite). | RF-6 |
| **Historial** por panel de hasta 50 cámaras: se apila al empezar un gesto, al cambiar de vista y al encuadrar; «Previous view» desapila. | Deshacer de la cámara en la pila del programa: la cámara no es del modelo. | RF-7 |
| **Selección y dato rápido con un rayo** contra los triángulos de los bloques visibles (Möller y Trumbore 1997, por lotes con numpy); el contexto no tapa (es translúcido). | `vtkCellPicker`: necesita OpenGL para probarse. | RF-9–RF-11 |
| **Separación** `separation ∈ [−1, 1]` en las opciones; desplazamiento de un bloque = (`separation` · L + arrastre) · d̂, con L la diagonal de la caja de los bloques en su sitio y d̂ su dirección; el arrastre (≥ 0, en metros) es estado del lienzo, que «Reset block translation» pone a 0 con la separación. Arrastre: t = (Δcursor · u)/|u|² con u la proyección en pantalla de d̂ por metro; si |u| < 2 px/m, t = Δy del cursor / (px por metro a la profundidad del bloque). | Separar en metros: el deslizador no serviría igual en bloques de 1 m y de 50 m. | RF-8, RF-9 |
| **Datos**: `Block3D(key, name, vertices, faces, colour=None, face_colours=None, direction=None, tip="", draggable=False)` con `Block3D.from_result(result, index=0, …)` (spec 004: todas las partes, un vértice repetido por parte); `Surface3D(key, name, vertices, faces, colour, opacity=None)`; `Segments3D(key, name, starts, ends, colours, width=3, block=None)`; `Arrows3D(key, name, origins, vectors, colour, block=None)`; `ScalarField3D(key, name, target, values, at="face", settings=ContourSettings, title="")`; `View3DData(blocks, surfaces, segments, arrows, fields, front_trend=0, title="")`. Metros y grados. | Arrays sueltos: el programa tendría que saber el orden; el `BlockResult` entero: la vista no debe saber de lotes ni de semiespacios. | RF-1–RF-3, RF-5, RF-17, RF-21 |
| **Validación al construir** (`__post_init__`): coordenadas finitas (N, 3), caras con ≥ 3 índices en rango, opacidad en [0, 1], dirección finita y no nula (se normaliza), número de valores igual al de caras o vértices del destino, claves únicas en `View3DData` y capas atadas a algo que existe; `ValueError` con el campo. Un bloque sin vértices es «no dibujable» (RF-18). | Dibujar lo que se pueda: un error del programa pasaría sin verse. | RF-17, RF-18 |
| **Opciones** `View3DOptions(layout="single", view="perspective", opacity=0.3, separation=0.0, show_context, show_edges, show_labels, show_segments, show_arrows, show_fields, hidden=())` con `to_dict`/`from_dict` (claves desconocidas o ausentes: las de por defecto). `view` es la vista de la disposición sencilla. | La cámara en las opciones: cambia con cada movimiento del ratón; se guarda la vista elegida, no la cámara. | RF-1, RF-5, RF-8, RF-12, RF-22 |
| **Colores**: los del programa; sin color, la paleta de Okabe e Ito (2008) por orden (`ui/colours.py`, `BLOCK_PALETTE`); estado nuevo `selection` (`#0063b1` claro, `#4cc2ff` oscuro) con contraste ≥ 3:1 con `canvas_bg` (test WCAG); fondo `canvas_bg`, aristas y texto `ink`, del tema activo al pintar. Valores escalares: `ContourSettings.colour_for` por cara; por vértice, una tabla de colores de VTK con las bandas de `band_colours()` (o 256 muestras en modo continuo) e interpolación de escalares antes del color, para que las bandas salgan nítidas; leyenda `ColourScaleLegend` del primer campo visible, junto a la vista. | Un color por estado calculado aquí: el resultado es del programa (fuera de alcance). | RF-2, RF-3, RF-10, RF-14 |
| **Etiquetas** (`label_anchors`): por bloque, los vértices proyectados; del contorno (envolvente convexa en pantalla), el más alejado del centro proyectado; la etiqueta, 6 px por fuera en esa dirección; en orden, una que toque a otra ya puesta no se dibuja. | Etiquetas de VTK (`vtkBillboardTextActor3D`): no usan la fuente del tema ni se apartan entre sí. | RF-2 |
| **Encima**: ejes abajo a la izquierda (E, N, Up proyectados), norte arriba a la izquierda (la componente en pantalla de (0, 1, 0); un punto si se mira hacia el norte), cubo arriba a la derecha (caras visibles de atrás adelante con su texto; acierto por polígono), nombre del panel abajo, título del programa arriba en el centro, mensajes en el centro. Todo con `tr()` y los colores del tema. | El `vtkCameraOrientationWidget`: necesita el interactor de VTK y no traduce. | RF-4, RF-5, RF-16, RF-18 |
| **Sin OpenGL** (RF-15): `scene.rendering_available()` pinta una vez en un proceso hijo (en Windows sin OpenGL, `SupportsOpenGL()` decía que sí y pintar tumbaba el proceso: primera CI, 2026-12-07); si no, el lienzo pinta el mensaje en el sitio de la imagen y todo lo demás (órdenes, selección, encima) sigue. `scene.set_rendering_allowed(False)` lo fuerza (tests sin OpenGL y programas que arrancan sin 3D). Los tests que pintan preguntan antes en un subproceso (`tests/_view3d.py`) y, si no, se omiten con su motivo. | Probar OpenGL en el proceso de los tests: un fallo del controlador lo tumbaría (el runner lo contaría como fallo). | RF-15, NFR «Tests» |
| **Ratón y teclado** en el lienzo: izquierdo en un bloque arrastrable → arrastre (RF-9); izquierdo fuera → giro; central o Mayús+izquierdo → desplazar; rueda → acercar; soltar sin moverse más de 3 px → clic (RF-10; en el cubo, su cara); doble clic en un panel de cuatro → maximizar; sobre un bloque → dato rápido (`QToolTip`) y `status_text`; Escape en un gesto → lo deshace y acepta la tecla, fuera de un gesto sigue al padre. | Menú contextual con el botón derecho también como gesto: el derecho abre el menú (B7). | RF-7, RF-9–RF-11, RF-20 |
| **Acciones** (`actions()` por clave, `fill_menu(menu)`, menú contextual con `popup`): `view_perspective`, `view_plan`, `view_front`, `view_side`, `four_views`, `zoom_fit`, `previous_view`, `show_context`, `show_edges`, `show_labels`, `show_segments`, `show_arrows`, `show_fields`, `show_all_blocks`, `hide_block` (solo en el menú contextual sobre un bloque), `reset_separation`, `copy`. Deshabilitadas con su porqué (`disabled_reasons.gate`): capas que no hay, «Previous view» sin historial, «Show all blocks» sin ocultos, «Reset» sin separar. | Botones propios en la vista: el programa no podría ponerlos en su cinta (B7). | RF-4–RF-7, RF-12, RF-13, RF-19 |
| **Controles** (`View3DWidget.controls`, visibles por defecto, `set_controls_visible`): deslizador «Separate blocks» de −100 a 100 % con su campo y «Opacity» de 0 a 100 % (`NumberBox`, seleccionan al entrar), con la leyenda de color a la derecha cuando hay un campo escalar. | Un diálogo de opciones: la separación se mueve mirando la vista (I-011 RF-14 la pone en el panel). | RF-1, RF-3, RF-8 |
| **Señales**: `selection_changed(str)`, `options_changed(View3DOptions)`, `status_text(str)`. `set_selection(key)` no emite. | Un estado de selección propio que el programa leyera: la selección es del programa (S-010 RF-11). | RF-10, RF-11, RF-22 |
| **Salida**: `render_image(width, height, transparent=False)` (una escena nueva del mismo tamaño, con las mismas cámaras escaladas, y lo de encima), `save_image(path, width, height, transparent=False)` (solo `.png`; otra, `ValueError`), `copy_to_clipboard()` al tamaño del lienzo. | `grab()`: solo al tamaño de la pantalla y sin fondo transparente. | RF-13 |
| **Tema e idioma**: como la 014: colores leídos al pintar; `changeEvent` (paleta, estilo) redibuja; un oyente de `on_language_changed` para todos los widgets vivos (`WeakSet`, saltando los borrados). | Un oyente por widget: queda colgado. | RF-14, RF-16 |

## Capas y archivos

Solo `ogr_coreblock/ui` importa Qt, VTK, pyvista y `ogr_ui` (`tests/test_layers.py`). El núcleo no
cambia.

- `ogr_coreblock/ui/view3d/__init__.py` — lo público.
- `ogr_coreblock/ui/view3d/model.py` — datos y opciones (sin Qt ni VTK).
- `ogr_coreblock/ui/view3d/camera.py` — cámara (numpy).
- `ogr_coreblock/ui/view3d/mesh.py` — mallas, separación, rayos, etiquetas (numpy).
- `ogr_coreblock/ui/view3d/scene.py` — VTK: actores, pintar a un array, disponibilidad.
- `ogr_coreblock/ui/view3d/overlay.py` — lo de encima con `QPainter`.
- `ogr_coreblock/ui/view3d/canvas.py` — `View3DCanvas`: paneles, ratón, teclado, imagen.
- `ogr_coreblock/ui/view3d/widget.py` — `View3DWidget`: lienzo, controles, leyenda, acciones, señales.
- `ogr_coreblock/ui/colours.py` — `selection` y `BLOCK_PALETTE`.
- `ogr_coreblock/ui/i18n/es.py` — el español.
- `ogr_coreblock/public.py` — las entradas de la spec 015 («type»).
- `tests/_view3d.py` — la pregunta por OpenGL en un subproceso (no es un archivo de tests).
- `AGENTS.md` — la fila de `ui/` cita `ui/view3d/`.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.2.0` (S-010, I-011).

## Modelo de datos

Ningún formato de fichero. Las opciones viajan como diccionario (`to_dict`), p. ej.
`{"layout": "single", "view": "perspective", "opacity": 0.3, "separation": 0.0, "show_context": true,
…, "hidden": ["b3"]}`; `from_dict` acepta uno con claves de menos (las de por defecto) o de más (se
ignoran).

## Validación numérica

No hay fórmulas de geotecnia. Lo que se prueba:

| Qué | Referencia | Tolerancia |
|---|---|---|
| Proyección de un punto y rayo de un píxel = los de VTK con la misma cámara (`vtkRenderer.WorldToDisplay` y `DisplayToWorld`), en paralela y en cónica, en los cuatro paneles | VTK (externa al código) | < 0,5 px |
| Direcciones de las vistas con `front_trend` = 0°, 45° y 200° | Solución cerrada (convenio de la spec 002) | 1e-12 |
| Bloque de `from_result` = vértices y caras de `block` (spec 004), volumen por la divergencia de sus caras = `volume` | Spec 004 y Goldman (1991) | 1e-9 relativo |
| Rayo contra triángulo | Möller y Trumbore (1997), casos cerrados (cubo unidad) | 1e-12 |
| Encuadre: todos los vértices visibles dentro del panel y el más externo a ≈ 10 % del borde | Solución cerrada | 1 px |
| Contraste del color de selección | WCAG 2.1 | ≥ 3:1 |

## Estrategia de tests

- Sin OpenGL y sin pintar (`tests/test_ui_view3d_model.py`, `test_ui_view3d_camera.py`,
  `test_ui_view3d_mesh.py`): cada `ValueError`, `from_result` contra la spec 004 (con dos partes y con
  un bloque no acotado), opciones y diccionario; vistas, encuadre, giro, desplazamiento, rueda,
  historial; rayos y selección, separación y arrastre, etiquetas sin solaparse.
- Con OpenGL (`test_ui_view3d_scene.py`, se omite sin él): proyección contra VTK, píxeles del fondo de
  cada tema, de un bloque opaco y de uno detrás de una superficie translúcida (mezcla), la opacidad y
  cada capa mueven la imagen (regla 7), la separación mueve los píxeles, la transparencia del PNG.
- Ventana (`test_ui_view3d_widget.py`, `test_ui_view3d_output.py`): con la escena desactivada
  (sin OpenGL forzado) para lo que no pinta —órdenes y su porqué en un menú (`ogr_ui.testing.menus`),
  menú contextual que no espera, ratón (giro, desplazar, rueda, clic, arrastre, Escape dentro de un
  diálogo), señales, dato rápido, cubo, cuatro vistas y maximizar, mensaje de RF-15, estado vacío—, y
  con OpenGL el PNG, el portapapeles y los tiempos (`TIMED`).
- Idioma y tema (`tests/test_ui_texts.py`, que ya recorre todo `ui`): el censo, el cambio de idioma
  rehace órdenes, cubo y nombres de panel; el cambio de tema redibuja con el fondo nuevo.
- Cada test restaura idioma, tema, portapapeles y `set_rendering_allowed` (regla 5) y cierra lo que
  abre.
- Capturas en los dos idiomas y temas con un script en el scratchpad (`QT_QPA_FONTDIR=C:/Windows/Fonts`).

## Riesgos

- **CI sin OpenGL 3.2** (Windows Server sin GPU, Linux sin EGL de Mesa, macOS virtual): los tests que
  pintan se omiten con su motivo; lo demás corre. Lo dirá la primera ejecución en la CI.
- **Rendimiento de la lectura de la imagen** en pantallas grandes (4K: 33 MB por imagen): medido a
  1366 × 768; si en 4K no llega, se pinta a media resolución durante el gesto.
- **Reglas sin fuente** (giro de 0,4°/px, perspectiva de partida, separación relativa, vértice de la
  etiqueta, Mayús para desplazar): marcadas **[SIN FUENTE]** en la spec.
- **pyvistaqt sin uso**: sigue en el extra; quitarlo lo decide la propietaria.

## Cambio del 2026-12-11: segmentos que se eligen, asas, reglas, nombres de panel y cámara (RF-23 a RF-37)

> Estado: **aprobado** (2026-12-11) por la propietaria. Sin código.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-11): la única dependencia dura, C-004, está hecha
(`spec/completed/`, «Hecho» en el roadmap); su cambio del 2026-12-08 no toca `BlockResult` ni lo que usa
`Block3D.from_result`. OGR-GUI `v0.2.1` (la etiqueta del extra `[gui]`) trae todo lo que se usa; no hace
falta nada nuevo. La spec se reevaluó el 2026-12-11 contra el código de la `v0.1.2`. No tiene blandas;
I-011 tiene este cambio como blanda suya.

### Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Datos nuevos, todos con valor por defecto y al final** (compatibles): `Segments3D` suma `pickable=False` y `tips=None` (un texto por segmento); una clase nueva `Handle3D(key, ends, constraint="free", surface=None, plane_point=None, plane_normal=None, snap=(), colour=None)` con `ends` como tuplas `(capa, índice, "start" \| "end")`, el punto del asa en el primer extremo y `snap` un subconjunto de `("blocks", "surfaces", "segments")`; `View3DData` suma `handles=()`, `panel_names={}` (vista → texto), `ruler_origin=(0, 0, 0)` y `ruler_unit=(1.0, "")` (factor desde el metro y símbolo; vacío, `tr("m")`). Validación en `__post_init__` como hoy (RF-36). | **Setters aparte en el widget** para nombres y reglas: otro camino de estado sin validar junto a los datos; los nombres y el origen dependen del modelo (del plunge, del eje), como `front_trend`, que ya está en los datos. **Asas dentro de `Segments3D`**: no podrían mover extremos de dos capas (el vértice B de la medida, una capa por segmento o no). | RF-23–RF-26, RF-32, RF-34, RF-36 |
| **`View3DOptions.show_rulers=False`**: la orden «Rulers in orthogonal views» la enciende; sin tocarla, la vista es la de hoy. | Encendida por defecto: cambiaría lo que ve S-010 sin pedirlo (el cambio es compatible); la referencia tampoco las enseña de entrada (captura 050). | RF-33, RF-22 |
| **El segmento bajo el cursor, en pantalla**: se proyectan los extremos de los segmentos que cuentan (`project`, ya probada contra VTK), la distancia del cursor a cada segmento proyectado por lotes con numpy; de los que quedan a menos de 5 px, el punto 3D del segmento más cercano al rayo (distancia entre dos rectas, Lumelsky 1985, recortada al segmento) y su profundidad a lo largo del rayo; está tapado si `hit` (Möller y Trumbore, la de hoy) da un bloque visible más cerca. Gana la menor distancia en pantalla. El mismo cálculo para el clic (capas `pickable`) y para el dato rápido (capas con `tips`), y `segment_at(pos)` público. | **Picking de VTK** (`vtkCellPicker`): necesita OpenGL para probarse, como en el plan de la 015. **Solo el punto medio** de cada segmento: un bulón largo visto de lado no se elegiría por su punta. | RF-24, RF-25 |
| **Una sola selección en el lienzo**: el estado es un bloque o `(capa, índice)`; señal nueva `segment_selection_changed(str, int)` (`""`, −1 al quitarlo) junto a `selection_changed(str)`; al pasar de uno a otro se emite primero la vacía del que se quita. `set_segment_selection(capa, índice)` y `set_selection(key)` no emiten y se quitan entre sí. `set_data` quita sin emitir el segmento que ya no existe o ya no es elegible. El segmento elegido se dibuja en la escena (VTK) como una línea más con el color `selection` y su grosor más 3 px, para que lo tapen los bloques como al resto. | Selección de segmento dibujada encima con `QPainter`: se vería a través de las cuñas. Una sola señal con un objeto «selección»: rompería a los programas que escuchan `selection_changed(str)`. | RF-23 |
| **Orden al pulsar** en `mousePressEvent`: cubo → asa (a 6 px de su punto proyectado) → segmento elegible (RF-24) → bloque (arrastre o clic) → giro; botón central o Mayúsculas, desplazar como hoy. | — (lo fija la spec). | RF-24, RF-26, RF-9 |
| **El arrastre de un asa es un gesto más** (`mode="handle"`) con el punto de partida P₀ y el anterior; cada movimiento calcula P (restricción y enganche), guarda el desplazamiento P − P₀ de los extremos del asa como estado del lienzo y emite `handle_moved(key, P)`; soltar emite `handle_released(key, P)` y deja el desplazamiento hasta el siguiente `set_data`; Escape, `set_data`, `set_options` con otra disposición y `maximize` lo cancelan: desplazamiento a cero y `handle_cancelled(key)`. | Que la vista cambie sus datos al soltar: los datos son del programa y son inmutables (`frozen`); el programa es quien decide si el bulón movido vale. | RF-29, RF-30 |
| **Restricción «superficie»** (módulo nuevo `handles.py`, numpy, sin Qt ni VTK): primero todas las intersecciones del rayo con los triángulos de la superficie (Möller y Trumbore, todas y no solo la primera); si hay, gana la más cercana en 3D al punto anterior. Si no hay, la distancia en pantalla del cursor a cada arista proyectada de la superficie; las que quedan a menos de 10 px y a 0,5 px de la mejor son «igual de cercanas», y en cada una se toma el punto más cercano en 3D al anterior (una arista que se proyecta en un punto, paralela a la mirada, entra entera: así se conserva la profundidad en el alzado a lo largo del túnel); el punto de la arista se pasa de pantalla a 3D con interpolación correcta en perspectiva. | **Proyectar el cursor sobre la superficie en 3D** (el punto de la superficie más cercano al rayo): en una vista de canto todos los puntos de la pared están a la misma distancia del rayo y no hay forma de elegir. **Solo la primera intersección**: la cabeza saltaría a la pared de delante del tubo. | RF-27 |
| **Restricciones «plano» y «libre»**: intersección del rayo con el plano (en paralela, la recta entera; en cónica, solo delante del ojo; paralelo al plano, el asa no se mueve); libre, el plano por P₀ con normal la dirección de mirada. | Umbral de «plano de canto»: descartado en la reevaluación (cifra sin fuente). | RF-27 |
| **Enganche**: los vértices de las clases que pide el asa, solo dibujados y en su sitio (bloques visibles con desplazamiento nulo; superficies con el contexto a la vista y opacidad > 0; extremos de capas de segmentos mostradas, no atadas a un bloque fuera de su sitio y que no mueve el asa); se proyectan, los de menos de 10 px y a 0,5 px del mejor se desempatan por la distancia 3D al punto anterior. Con 20 000 vértices es una proyección y un `argmin` por movimiento (≈ 1 ms). Se recuerda si el asa está enganchada para dibujarla más grande y llena. | Rejilla espacial de vértices: no hace falta con ese número; se añade solo si el test de tiempos no llega. | RF-28 |
| **Lo que se dibuja durante el arrastre**: la escena separa los actores de los segmentos (y del segmento elegido) de los demás; mover un asa marca solo esos como viejos, y los bloques, el contexto y los campos no se rehacen. | Rehacer toda la escena por movimiento, como el arrastre de un bloque hoy: con 2000 bloques y 5000 triángulos no se sabe si cabe en 33 ms; se mide en la primera tarea y, si cabe, esta separación se queda igual (es pequeña). | RF-29, «Rendimiento» |
| **Asas encima con `QPainter`** (como el cubo y las etiquetas): un cuadrado de 9 px (13 px y lleno si está enganchada) con borde de `ink`, en el color del asa o el de `selection`; el cursor `Qt.SizeAllCursor` al pasar a 6 px. No se dibuja el asa con algún segmento atado a un bloque fuera de su sitio ni la de una capa oculta; sobre su punto, el texto de RF-31 en `status_text`. | Cubos de VTK como en la referencia: su tamaño en pantalla cambiaría con el acercamiento y se taparían con las cuñas, y el asa debe poder agarrarse siempre. | RF-26, RF-28, RF-31 |
| **Reglas** (módulo nuevo `rulers.py`, numpy, sin Qt): con una cámara paralela, la coordenada del borde es lineal en el píxel, c(x) = f · [(foco − origen) · derecha + (x − w/2) · s] con s = escala / (h/2) metros por píxel (la misma de `ray`), y lo mismo con «arriba» en vertical; el paso es el menor de 1, 2, 5 × 10ⁿ (en la unidad del programa) cuyo espaciado en píxeles supera 60 y el ancho del texto más ancho más 8 px (el ancho lo mide quien pinta y se pasa como función); los decimales, max(0, −⌊log₁₀ paso⌋). `overlay.py` pinta dos bandas de 22 px con el fondo del tema, las marcas, los números (los de la vertical girados 90°) y el símbolo en la esquina; los ejes, el norte y el nombre del panel se dibujan en el rectángulo sin las bandas. | Reglas de VTK (`vtkAxisActor2D`): no usan la fuente ni el tema de Qt y no se probarían sin OpenGL, como el resto de lo de encima. | RF-32 |
| **Cuándo hay reglas**: `camera.matches_view(camera, front_trend)`: la cámara es paralela y su `view` es una de planta, alzado, perfil o una cara del cubo, y su dirección es la de esa vista (`view_direction` o `cube_direction`) a 10⁻⁶. El giro ya pone `view="free"`; desplazar y acercar la conservan. | Mirar solo la etiqueta `view`: una cámara del programa podría decir «planta» mirando de lado. | RF-33, RF-35 |
| **`set_camera(key, camera, remember=True)`** en el lienzo y el widget: valida (finita, dirección no nula ni paralela a «arriba», panel que existe), guarda una copia, apila la anterior si `remember`, cambia `view` a `"free"` si no `matches_view`, redibuja y emite `view_changed`. `camera(key)` sigue devolviendo la que usa la vista (no cambia, decisión de la spec). | Devolver copias desde `camera(key)`: rompe I-011 (fuera de este cambio). | RF-35, RF-36 |
| **`set_data(data, keep_cameras=False)`**: con `True` no encuadra ni toca las cámaras (las de paneles nuevos se crean como hoy). | Detectar cambios «pequeños» de la caja: cifra sin fuente, descartada en la reevaluación. | RF-37, RF-6 |
| **Nombres de panel**: `overlay.panel_name(view)` toma primero `data.panel_names[view]` (no vacío) y si no, el suyo; vale para la disposición de cuatro y para la sencilla (con la vista de la cámara). | — | RF-34 |
| **Orden nueva** `show_rulers` en el grupo de capas de `MENU_GROUPS`, marcable y siempre habilitada, con su consejo «Shown in the plan, front and side views and on the faces of the view cube, while they are not turned» / «Salen en la planta, el alzado y el perfil y en las caras del cubo, mientras no se giran». | Deshabilitarla sin paneles ortogonales: es una preferencia (decisión de la reevaluación). | RF-33, RF-19, B6 |
| **Señales nuevas en el widget**, reenviadas del lienzo como las de hoy: `segment_selection_changed`, `handle_moved`, `handle_released`, `handle_cancelled`; y `segment_at`, `set_segment_selection`, `set_camera`. | — | RF-23, RF-29, RF-30, RF-35 |

### Capas y archivos

Solo `ogr_coreblock/ui` cambia; el núcleo no se toca (`tests/test_layers.py`).

- `ogr_coreblock/ui/view3d/model.py` — `Segments3D.pickable`, `tips`; `Handle3D`; `View3DData.handles`,
  `panel_names`, `ruler_origin`, `ruler_unit`; `View3DOptions.show_rulers`; validación de RF-36. — RF-23,
  RF-25, RF-26, RF-32, RF-34, RF-36
- `ogr_coreblock/ui/view3d/camera.py` — `matches_view` y la validación de una cámara. — RF-33, RF-35
- `ogr_coreblock/ui/view3d/handles.py` (nuevo, numpy) — segmento bajo el cursor, restricciones, enganche. —
  RF-24, RF-27, RF-28
- `ogr_coreblock/ui/view3d/rulers.py` (nuevo, numpy) — coordenada de borde, paso y marcas. — RF-32
- `ogr_coreblock/ui/view3d/mesh.py` — `hit` con todas las intersecciones (opción), para RF-27.
- `ogr_coreblock/ui/view3d/scene.py` — segmentos aparte, con desplazamiento de asa y el elegido. — RF-23, RF-29
- `ogr_coreblock/ui/view3d/overlay.py` — asas, bandas de reglas, rectángulo interior, nombres del
  programa. — RF-26, RF-32, RF-34
- `ogr_coreblock/ui/view3d/canvas.py` — selección única, orden al pulsar, gesto de asa, cancelaciones,
  `set_camera`, `keep_cameras`, dato rápido de segmento. — RF-23–RF-31, RF-33, RF-35, RF-37
- `ogr_coreblock/ui/view3d/widget.py` — orden `show_rulers`, señales y métodos reenviados. — RF-19, RF-33
- `ogr_coreblock/ui/view3d/__init__.py` y `ogr_coreblock/public.py` — `Handle3D` («type»).
- `ogr_coreblock/ui/i18n/es.py` — los textos nuevos.
- `CHANGELOG.md`, «Sin publicar»: el cambio, compatible, con los nombres nuevos.
- Interfaz pública: solo se añade (campos con valor por defecto al final, métodos y señales nuevos). Va en
  la siguiente etiqueta (`v0.1.3`); S-010 no tiene que cambiar nada.

### Modelo de datos

Ningún formato de fichero. Las opciones ganan `"show_rulers": false` en el diccionario de RF-22; uno
guardado antes, sin la clave, la toma por defecto (`from_dict` ya lo hace).

### Validación

No hay fórmulas de geotecnia. Lo que se prueba, con referencia externa o solución cerrada (regla 1):

| Qué | Referencia | Tolerancia |
|---|---|---|
| Asas, segmento elegido, vértice enganchado y marcas de las reglas sobre el punto que proyecta VTK | VTK (`WorldToDisplay`), como en la 015 | < 1 px |
| Distancia y puntos más cercanos entre el rayo y un segmento | Lumelsky (1985), casos cerrados (segmentos paralelos, que se cruzan, extremos) | 1e-12 |
| Asa sobre un tubo prismático de sección cuadrada (4 caras, eje y): en perspectiva sigue la pared agarrada al pasar el cursor por delante de la otra; en el alzado que mira por el eje, recorre el contorno con su y exacta | Solución cerrada (planos x = ±a, z = ±a) | 1e-9 relativo |
| Asa sobre un plano inclinado y libre en la pantalla | Intersección recta-plano cerrada | 1e-9 relativo |
| Enganche: el vértice esperado entre dos a la misma distancia en pantalla (anillos del tubo en el alzado), el de un bloque separado excluido | Construcción cerrada | exacto |
| Reglas: con `front_trend` 0 en planta, los números son Este y Norte; con 30°, la rotación cerrada; con origen y factor (pies, 3,28084), lo mismo escalado; pasos 1-2-5 y su ancho | Solución cerrada | 1e-9 en la coordenada; el paso exacto |
| `matches_view` con las cuatro vistas, las seis caras y una cámara girada 1e-3 rad | Solución cerrada | 10⁻⁶ |

### Estrategia de tests

- Sin OpenGL y sin pintar: `tests/test_ui_view3d_model.py` (cada `ValueError` de RF-36, valores por
  defecto, diccionario con y sin `show_rulers`), `tests/test_ui_view3d_handles.py` (nuevo: segmento bajo el
  cursor y tapado, restricciones, enganche y su desempate), `tests/test_ui_view3d_rulers.py` (nuevo: marcas
  y pasos), `tests/test_ui_view3d_camera.py` (`matches_view`).
- Ventana (con la escena desactivada): `tests/test_ui_view3d_canvas.py` — señales de la selección única
  en los tres casos y elegir desde el programa sin emitir; orden al pulsar (cubo, asa, segmento, bloque,
  giro); arrastre de asa con sus señales, Escape, `set_data` y `maximize` que cancelan; asa oculta con
  bloque separado y su texto; dato rápido de segmento y el del bloque sin texto; `set_camera` con y sin
  historial y su `view`; `keep_cameras`; nombres del programa. `tests/test_ui_view3d_widget.py` — la orden
  de las reglas en el menú, marcable, nunca gris y con su consejo (`ogr_ui.testing.menus`), señales
  reenviadas.
- Con OpenGL: `tests/test_ui_view3d_scene.py` — el segmento elegido cambia los píxeles y lo tapa un bloque;
  `tests/test_ui_view3d_output.py` — las reglas y las asas en el PNG.
- Regla 7: `pickable`, `tips`, cada restricción, cada clase de enganche, el origen, el factor, el símbolo,
  `panel_names`, `show_rulers`, `remember` y `keep_cameras` tienen cada uno un test que cambia lo dibujado o
  lo emitido.
- Tiempos (`TIMED`): un paso de arrastre con enganche, con 200 bloques, 5000 triángulos y 2000 segmentos,
  en menos de 33 ms; `segment_at` con 2000 segmentos en menos de 5 ms.
- Idioma y tema (`tests/test_ui_texts.py`): el censo con los textos nuevos; la orden y el texto de RF-31
  cambian de idioma; las bandas toman el fondo del tema.
- Cada test restaura lo que cambia (regla 5) y no abre diálogos.
- Capturas en los dos idiomas y temas con un script en el scratchpad, para la lista por pieza.

### Riesgos

- **Rendimiento del arrastre**: rehacer solo los segmentos debería bastar; se mide en la primera tarea
  que dibuja el arrastre, antes de seguir.
- **La interpolación en perspectiva de las aristas** (restricción a la superficie sin intersección) es la
  parte más delicada; la prueba el tubo cuadrado en perspectiva y en paralela.
- **Tolerancias sin fuente** (5, 6 y 10 px; 60 px y 22 px de las reglas; 0,5 px de empate): marcadas en la
  spec; se ajustan en la demostración manual si la propietaria lo pide.
- **Orden de las señales**: un programa que escuche las dos señales de selección recibe primero la vacía;
  dicho en el docstring y en el CHANGELOG para S-010 e I-011.

## Cambio del 2026-12-11 (2): las reglas en los ejes del programa (RF-38)

> Estado: **aprobado** (2026-12-11) por la propietaria. Sin código.

Comprobación previa (regla 10): C-004, dura, hecha y sin cambios; la spec se escribió hoy contra el código
de la `v0.1.3` (`ui/view3d/rulers.py`, `overlay.draw_rulers`), que es su reevaluación.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **`View3DData.ruler_axes=None`** o tres pares `(nombre, vector)` en los ejes globales, validados en `__post_init__` (tres, nombre no vacío, finitos, unitarios y ortogonales a 10⁻⁹; `ValueError` con el campo). Al final y con valor por defecto: compatible. | Tres vectores sin nombre: el nombre lo pide la decisión de la spec. Normalizar los vectores que llegan: un eje mal dado es un error del programa (RF-17). | RF-38, RF-36 |
| **`rulers.edge_axis(dirección del borde, ejes)` → (nombre, signo)**: el eje de mayor \|coseno\| con la dirección del borde (derecha de la pantalla para la regla de abajo, arriba para la de la izquierda), el primero en un empate a 10⁻⁹, y el signo de ese coseno. `edge_coordinates` multiplica por ese signo el valor y el paso por píxel de cada borde: con el eje paralelo al borde, la cifra es f · (P − O) · eje exacta. `axis_ticks` ya acepta un paso por píxel negativo (las cifras crecen hacia la izquierda o hacia abajo). | Proyectar sobre el eje y no sobre el borde: con plunge depende de la profundidad (decisión de la spec). | RF-38 |
| **El nombre, en el extremo de cada regla hacia el que crecen sus cifras**, como «Z (m)», en la banda (girado en la vertical); las marcas que lo taparían no se numeran. La esquina deja de escribir el símbolo cuando hay ejes: va con cada nombre. | En la esquina de 22 × 22 px: no caben dos nombres con su unidad. | RF-38 |
| **El texto «%s (%s)»** pasa por `tr()` (el orden de nombre y unidad es del idioma); los nombres son del programa, ya traducidos. | — | RF-38, RF-16 |

Archivos: `ui/view3d/model.py` (campo y validación), `ui/view3d/rulers.py` (`edge_axis`, signo en
`edge_coordinates`), `ui/view3d/overlay.py` (nombres en los extremos), `ui/view3d/canvas.py` (pasar los
ejes), `ui/i18n/es.py`, `CHANGELOG.md`. Interfaz pública: solo se añade.

Validación: el caso de InfraBlock, cerrado. Trend 0 y plunge 0, ejes X = (1, 0, 0), Y = (0, 0, 1),
Z = (0, −1, 0): la regla vertical de la planta tiene signo −1 y numera la coordenada Z de los puntos que
`project` pone en ese píxel, a 1e-9, y crece hacia abajo; la horizontal del perfil, Z, crece hacia la
izquierda. Con trend 30 y plunge 10, los signos esperados (cosenos de 0,985) y la distancia a lo largo del
borde. Sin ejes, los tests de RF-32 sin tocar.

Tests: `test_ui_view3d_model.py` (cada `ValueError`), `test_ui_view3d_rulers.py` (signo, nombre, empate,
caso cerrado), `test_ui_view3d_canvas.py` (la imagen cambia con los ejes y el nombre sale en el extremo),
`test_ui_texts.py` (el texto nuevo). Riesgo: ninguno de rendimiento (un producto escalar por borde).

## Cambio del 2026-12-25: modo alámbrico y grosor de las aristas (RF-45 a RF-47)

Sin código. Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **`wireframe=False` y `edge_width=1.5`** al final de `View3DOptions`. | Un modo con tres valores (caras, caras y aristas, alámbrico): `show_edges` sobraría y es de la interfaz pública. | RF-45, RF-46 |
| **No crear los actores de las caras**, y las aristas con el actor de siempre. | La representación alámbrica de VTK sobre las caras: pinta cada arista compartida dos veces, con el color de su cara o de su valor. | RF-45 |
| **El contorno del contexto se calcula en `mesh.py`** (`outline`), con NumPy: las aristas de una sola cara, y las de dos caras que no están en el mismo plano. Se guarda por superficie. | `vtkFeatureEdges`: parte de vértices ya unidos y no se puede probar sin VTK. | RF-45 |
| **Un solo sitio dice si hay campos a la vista**: `View3DOptions.fields_shown`. Lo usan la escena y la leyenda del widget. | Repetir `show_fields and not wireframe`: la leyenda podría quedarse sin su dibujo. | RF-45 |
| **El bloque elegido, `max(4, edge_width + 2,5)`**: con 1,5 da los 4 px de antes. | 4 px fijos: con aristas de 4 o más dejaría de distinguirse por el grosor. | RF-46 |
| **Elegir por las caras aunque no se vean** | Elegir solo por las aristas: un blanco de 1,5 px (guía, Fitts). | RF-45 |

Archivos: `ui/view3d/model.py`, `mesh.py`, `scene.py`, `canvas.py`, `overlay.py`, `widget.py`, `ui/i18n/es.py`,
`CHANGELOG.md`. Tests: `test_ui_view3d_wireframe.py`; el grosor se compara entre valores, no con un número fijo, porque
depende de la tarjeta gráfica.

## Cambio del 2026-12-28: la vista no atiende avisos mientras se pinta (RF-48)

Sin código. Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una función de `scene.py` pinta la ventana** y es el único sitio que llama a VTK para pintar: la pantalla, el PNG, el portapapeles y el informe pasan por `Scene.render`. | Corregirlo en `paintEvent`: la imagen del informe no pasa por él. | RF-48 |
| **Se mira la clase de la ventana** (`vtkCocoaRenderWindow`), no el sistema. | `sys.platform`: el fallo es de esa clase, y así se prueba sin un Mac. | RF-48 |
| **La clase madre se llama por su nombre**, `vtkOpenGLRenderWindow.Render(window)`. | Quitar las condiciones con que VTK decide dar la vuelta al bucle: no se pueden tocar desde Python. | RF-48 |

Archivos: `ui/view3d/scene.py`, `CHANGELOG.md`. Tests: `test_ui_view3d_events.py`.

## Cambio del 2026-12-29: en Mac, lo que se sale de la vista no desaparece (RF-49 y RF-50)

> Estado: las caras, **aprobado** por la propietaria (2026-12-29). Las líneas («Ampliación a las líneas», abajo),
> **aprobado** el mismo día.

Sin código. Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Primero, medir en Mac el ensayo del recorte** (T57), con el corte justo en el borde de la vista y un poco por dentro. Si con ninguno sale siempre el talud, se para y se vuelve a la spec. | Implementar y medir al final: el ensayo solo se ha visto en Windows, que no tiene el fallo. | RF-49 |
| **Un módulo nuevo, `ui/view3d/clip.py`, solo con NumPy**: los planos de lo que se ve desde una cámara, y las caras recortadas por ellos. Se prueba sin VTK y sin Mac. | Los filtros de recorte de VTK: hasta 378 ms por imagen con 2000 bloques recortándolo todo y 81 solo con las caras que cruzan; el límite son 67. | RF-49 |
| **Cinco planos: los cuatro lados y el cercano.** El lejano no hace falta: queda detrás de todo. | Solo los cuatro lados: en perspectiva, las caras que siguen por detrás del ojo son las que faltan siempre. | RF-49 |
| **Las caras que caben enteras no se tocan; las que quedan fuera se quitan; las que cruzan se recortan por triángulos**, los mismos con que VTK pinta cada cara, preparados una vez al construir la escena. No son los de `vtkTriangleFilter` (T60). | Recortar el polígono entero: una cara cóncava daría un polígono mal formado. | RF-49, RF-50 |
| **Cada vista tiene sus caras recortadas**, porque cada una tiene su cámara; el aspecto (color, opacidad, tabla de colores) es el mismo objeto en todas. | Un recorte común a las cuatro vistas: cada una ve otra cosa. | RF-49 |
| **La profundidad se calcula con la escena entera**, sin recortar. | Con lo recortado: cambia el 0,9 % de los píxeles en perspectiva (ensayo). | RF-50 |
| **El valor de un campo en un corte se interpola en el triángulo**, y el color de una cara pasa a sus trozos. | Volver a calcular el campo: la vista no calcula nada. | RF-50 |
| **Solo con la ventana de VTK de macOS** (`vtkCocoaRenderWindow`), como RF-48; los tests lo activan a propósito en cualquier sistema. | `sys.platform`: no se podría probar fuera de un Mac. | RF-49, RF-50 |

Archivos: `ui/view3d/clip.py` (nuevo), `ui/view3d/scene.py`, `tests/_view3d.py`, `CHANGELOG.md`. Interfaz pública: no cambia.

Validación: el área proyectada de cada cara, calculada sin VTK, contra los píxeles que ocupa; casos cerrados (un cuadrado
cortado por un lado, por una esquina y con el ojo encima; una cara que tapa la vista). En Windows, la imagen con el recorte y
sin él. En Mac, la medida que hoy falla.

Riesgos: que el recorte no quite el fallo en Mac (T57 lo dice antes de escribir nada); que GitHub no dé máquina, como en las
tres medidas (se repite, con el sí de la propietaria); y el tiempo con cuatro vistas y 2000 bloques, sin medir (T61).

Tests: `test_ui_view3d_clip.py` (nuevo) y los tiempos en `test_ui_view3d_output.py`.

### Ampliación a las líneas

Sin código. Sustituye a la decisión de no recortar las líneas, tomada antes de saber que en Mac también faltan (T57). De T57
queda además decidido que **las caras se cortan 0,25 px por dentro de la vista**: en el borde exacto, una imagen cambiaba 552
píxeles entre repeticiones; por dentro, uno como mucho.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Primero, medir en Mac el ensayo de las líneas** (T63), con el corte por fuera de la vista y en el borde. Si con ninguno salen todas, se para y se vuelve a la spec. | Programarlo y medirlo al final: el ensayo solo se ha visto en Windows, que no tiene el fallo. | RF-49 |
| **Las líneas se recortan en `clip.py` con los mismos cinco planos**, como segmentos rectos: cada uno da otro segmento, con su color, o nada. | Los filtros de recorte de VTK: ya eran lentos con las caras. | RF-49 |
| **Todas las líneas se cortan a la misma distancia, por fuera de la vista**: la mitad del grosor de la más gruesa de la escena más 1 px. T63 dice si vale; si no, en el borde. **Vale** (medida de T63). | Cada una según su grosor: el borde del bloque elegido y la arista que tapa se mezclan (0,05 % de los píxeles, contra 0,003 %). | RF-50 |
| **Los contornos sin luz pasan a pintarse con las aristas de sus caras, como líneas, solo donde se recorta.** Enteras dan la misma imagen, píxel a píxel. | Recortar sus caras: saldría la línea del corte. | RF-50 |
| **Donde se recorta, las líneas del contexto van un poco detrás de las del bloque** (desplazamiento de profundidad de VTK para líneas: factor 0, 4 unidades). La arista que comparten sale entera del color del bloque, en Windows y en Mac. Aprobado con los ajustes de RF-50 (2026-12-29): no da siempre el color de hoy, como decía este plan; hoy depende de la cámara, y ningún desplazamiento fijo lo repite. | Dejarlas empatadas: al recortar, esa arista cambia de color a trozos. | RF-50 |
| **Las flechas se recortan como caras**: ya lo son. | — | RF-49 |

Las cifras son de un ensayo en Windows, fuera del repositorio: 60 segmentos, el bloque elegido, el modo alámbrico y los
contornos sin luz, de frente, en planta y en perspectiva.

Archivos: los mismos. Interfaz pública: no cambia.

Validación: casos cerrados del recorte de un segmento (cruza la vista, un extremo dentro, por detrás del ojo, fuera, por el
borde), a 1e-9; en Windows, la imagen con el recorte y sin él; en Mac, la línea proyectada sin VTK contra lo pintado.

Riesgos: que cortar por fuera no baste en Mac, porque la línea aún cruza el borde (T63); que en el borde se vea la punta de una
línea gruesa que llega inclinada (se mira en T63 y T59); y el tiempo con muchos segmentos, sin medir (T61).

Tests: los mismos archivos.
