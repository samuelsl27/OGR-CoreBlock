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
