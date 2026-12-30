# Tareas 015 — Vista 3D de bloques

> Estado: aprobadas por encargo y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-004, la dependencia dura, está hecha; no
hay blandas; OGR-GUI `v0.2.0` trae lo que se usa.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests son `tests/test_ui_view3d_*.py` (se omiten sin el extra `[gui]`), se escriben antes que el
  código y se ven en rojo; los que pintan con VTK se omiten sin OpenGL (`tests/_view3d.py`); no nombran
  el programa de referencia (regla 9) y restauran idioma, tema, portapapeles y
  `set_rendering_allowed` (regla 5).
- Todo texto visible por `tr()` con su español en `ogr_coreblock/ui/i18n/es.py` en la misma tarea.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Colores: `selection` y `BLOCK_PALETTE` en `ui/colours.py`. — RF-10, RF-14, B4
  - Hecho cuando están en verde: el contraste de `selection` con `canvas_bg` ≥ 3 en los dos temas; la
    paleta tiene los ocho colores de Okabe e Ito.

- [x] **T2** Modelo: `Block3D`, `Surface3D`, `Segments3D`, `Arrows3D`, `ScalarField3D`, `View3DData`,
  `View3DOptions` con su validación y su diccionario. — RF-1, RF-3, RF-17, RF-22
  - Hecho cuando están en verde: cada `ValueError` (coordenada, cara, opacidad, dirección, valores,
    clave repetida, capa sin destino); las opciones por defecto; ida y vuelta por diccionario y uno
    con claves de menos y de más.

- [x] **T3** Bloque desde la spec 004: `Block3D.from_result`. — RF-21, RF-18
  - Hecho cuando están en verde: el cubo y un tetraedro dan los vértices y caras de `block`; un bloque
    de dos partes trae las dos; el volumen de sus caras es `volume`; uno no acotado no tiene
    geometría.

- [x] **T4** Cámara: vistas con `front_trend`, cubo, proyección y rayo, encuadre, giro de plato,
  desplazar, rueda, historial. — RF-4–RF-7
  - Hecho cuando están en verde: las direcciones de la tabla del plan; el encuadre deja todo dentro
    con su margen; girar no voltea en planta; desplazar deja el punto bajo el cursor; ida y vuelta
    píxel ↔ rayo.

- [x] **T5** Mallas: malla de bloques con colores, desplazamiento por separación y arrastre, rayo
  contra triángulos (selección), cajas para encuadrar, anclas de etiquetas sin solaparse. — RF-2,
  RF-6, RF-8–RF-11
  - Hecho cuando están en verde: el rayo elige el bloque de delante, salta los ocultos y no ve el
    contexto; separar mueve cada bloque por su dirección y deja quieto el que no tiene; el arrastre
    sigue al cursor y, de frente, al movimiento vertical; ninguna etiqueta toca otra.

- [x] **T6** Escena VTK: actores (bloques, aristas, selección, contexto, segmentos, flechas, campos),
  pintar a un array del tamaño pedido, fondo transparente, disponibilidad y `set_rendering_allowed`;
  `tests/_view3d.py`. — RF-1–RF-3, RF-13–RF-15, «Exactitud»
  - Hecho cuando están en verde (con OpenGL): la proyección de la cámara = la de VTK a 0,5 px; el
    fondo de cada tema; el color de un bloque; un bloque detrás del contexto mezcla los dos colores; la
    opacidad y cada capa cambian la imagen; el PNG transparente tiene alfa 0 en el fondo.

- [x] **T7** Lienzo y encima: paneles (uno o cuatro), imagen, ejes, norte, cubo, etiquetas, nombres de
  panel, título, estado vacío y bloques sin dibujar, mensaje sin OpenGL. — RF-2, RF-4, RF-5, RF-15,
  RF-18
  - Hecho cuando están en verde: los cuatro paneles en su sitio con su nombre; el cubo dice sus caras
    en español; el mensaje sin OpenGL y el de vacío; «2 bloques sin dibujar».

- [x] **T8** Ratón y teclado: giro, desplazar, rueda, clic y selección, clic en el cubo, arrastre de
  un bloque, doble clic que maximiza, dato rápido, Escape. — RF-4, RF-7, RF-9–RF-11, RF-20
  - Hecho cuando están en verde: cada gesto mueve la cámara como en T4; `selection_changed` con la
    clave y vacía en el vacío; el bloque arrastrado sale y no entra; Escape restaura y el diálogo sigue
    abierto, y sin gesto lo cierra.

- [x] **T9** Widget: acciones, menú, menú contextual con «Hide block», controles (deslizador y
  opacidad), leyenda de color, señales, opciones. — RF-1, RF-3, RF-5, RF-6, RF-8, RF-12, RF-19, RF-22
  - Hecho cuando están en verde: cada acción cambia su opción o su vista y emite `options_changed`;
    todas en el menú de una ventana (`ogr_ui.testing.menus`) y ninguna gris sin porqué; el deslizador
    mueve la separación; la leyenda aparece con un campo.

- [x] **T10** Salida: `render_image`, `save_image` y `copy_to_clipboard`. — RF-13
  - Hecho cuando están en verde: el PNG tiene el tamaño pedido y lo de encima; transparente, alfa 0
    en el fondo; el portapapeles tiene la imagen; otra extensión, `ValueError`.

- [x] **T11** Idioma y tema en vivo: el censo de textos, cambio de idioma (órdenes, cubo, paneles),
  cambio de tema. — RF-14, RF-16
  - Hecho cuando están en verde: censo vacío y ninguna clave sin traducir; en español las órdenes, el
    cubo y los paneles; al cambiar de tema el lienzo redibuja con el fondo nuevo.

- [x] **T12** Rendimiento e interfaz pública: los tiempos de `TIMED`; `public.py`; la fila de `ui/` en
  `AGENTS.md`. — NFR «Rendimiento»
  - Hecho cuando están en verde los tiempos (primera imagen < 1 s, giro < 33 ms con 200 bloques y
    < 67 ms con 2000, separar < 100 ms) y `tests/test_package.py`.

- [x] **T13** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la lista UX de la spec está marcada
    con capturas en los dos idiomas y temas, la suite entera pasa, la spec y el roadmap dicen su estado
    y, si no queda nada pendiente, la carpeta pasa a `spec/completed/`.

Cambios hechos durante las tareas (la spec no cambia salvo el texto de RF-18; el plan lo recoge):

- T5: la etiqueta va centrada sobre su lado (no solo a la derecha o a la izquierda del vértice).
- T6: la transparencia es la OIT de VTK: con depth peeling el primer `Render()` fuera de pantalla no
  volvía (comprobado antes del plan).
- T12: el contorno del bloque en pantalla no hace falta calcularlo: el vértice más alejado del centro
  siempre está en él, y así las etiquetas de 2000 bloques se calculan de una vez; la escena solo se
  reconstruye cuando cambia algo que no es la cámara, y los bloques se buscan por clave con un índice
  (con 2000 bloques, de 137 ms a 30 ms por imagen).
- T13: el texto de RF-18 es «Blocks not drawn (empty or unbounded): 2» (sin plural que traducir).
- Tras la primera CI del PR (2026-12-07): en Windows sin OpenGL, VTK decía tenerlo y el proceso se
  caía al pintar (RF-15 no se cumplía): la vista pregunta ahora, una vez, a un proceso hijo
  (`scene.rendering_available`), como hacían ya los tests. En macOS el contexto translúcido no salía con
  multimuestreo: se quita y suaviza FXAA; y tampoco sin él con el renderizador por software de Apple, que no
  mezcla con la translucidez independiente del orden de VTK: el proceso hijo prueba si mezcla y, si no, la
  vista usa la mezcla simple. Los tiempos (de un PC con tarjeta gráfica) se omiten con
  OpenGL por software, y el test de tema mira un píxel lejos del mensaje.

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-004 hecha (`spec/completed/`, «Hecho» en el roadmap); OGR-GUI `v0.2.0`
(la etiqueta del extra `[gui]`) trae todo lo que se usa.
Suite entera: `Passed: 881  Failed: 0  Skipped: 0`, en paralelo y en serie (antes de la spec, 819; 58
tests nuevos de la vista y 4 de colores y textos). Una ejecución en paralelo y otra en serie fallaron
cada una en un test de tiempos ajeno a la spec (`test_runner.py`, `test_strength_batches.py`,
`test_ui_stereonet_output.py`) con el PC ocupado; repetidas, en verde.

Archivos de test (todos `tests/test_ui_*.py`): M = `view3d_model`, Ca = `view3d_camera`, Me = `view3d_mesh`,
Sc = `view3d_scene` (con OpenGL), C = `view3d_canvas`, W = `view3d_widget`, O = `view3d_output` (con
OpenGL), T = `texts`, Co = `colours`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | Sc `test_a_block_behind_the_translucent_context_mixes_with_it_and_the_opacity_moves_it`, `test_each_layer_changes_the_picture` (contexto); W `test_the_slider_separates_the_blocks_and_reset_puts_them_back` (opacidad) | verde |
| RF-2 | Sc `test_the_background_is_that_of_the_theme_and_a_block_shows_its_colour`, `test_each_layer_changes_the_picture` (aristas); Me `test_one_mesh_for_all_the_blocks_with_their_colours`, `test_the_label_goes_outside_the_vertex_farthest_from_the_centre_and_none_overlaps`; C `test_the_labels_are_drawn_beside_their_blocks_without_covering_each_other` | verde |
| RF-3 | Sc `test_each_layer_changes_the_picture` (segmentos, flechas atadas, campo por vértice y por cara); M `test_surfaces_segments_arrows_and_fields_are_checked_too`; W `test_the_legend_of_a_field_beside_the_view` | verde |
| RF-4 | Ca `test_the_faces_of_the_cube_are_looked_at_from_outside`, `test_the_cube_axes_and_north_on_the_screen`; C `test_the_cube_says_its_faces_and_takes_the_view_of_the_face_clicked`; O `test_the_png_has_the_size_asked_and_what_is_drawn_over_the_picture` | verde |
| RF-5 | Ca `test_the_views_look_where_the_program_says`; C `test_the_four_views_are_in_their_places_with_their_names`, `test_a_double_click_on_a_panel_of_four_leaves_it_alone`; W `test_the_view_commands_and_the_four_views` | verde |
| RF-6 | Ca `test_fitting_keeps_the_direction_and_leaves_a_tenth_round_everything`; C `test_with_no_blocks_the_view_says_so_and_counts_those_it_cannot_draw` (encuadre al contexto); W `test_the_view_commands_and_the_four_views` («Zoom to fit») | verde |
| RF-7 | Ca `test_turning_keeps_up_up_and_never_turns_the_picture_over`, `test_panning_keeps_the_point_under_the_cursor_and_the_wheel_zooms`, `test_the_history_gives_back_the_cameras_in_order`; C `test_dragging_off_a_block_turns_the_view_and_the_middle_button_pans`, `test_the_wheel_zooms` | verde |
| RF-8 | Me `test_separating_moves_each_block_along_its_direction_and_leaves_the_others`; W `test_the_slider_separates_the_blocks_and_reset_puts_them_back`; Sc `test_separating_and_selecting_move_the_pixels` | verde |
| RF-9 | Me `test_dragging_follows_the_cursor_along_the_direction_and_end_on_the_vertical`; C `test_a_block_is_dragged_out_along_its_direction_and_never_in` | verde |
| RF-10 | Me `test_a_line_of_sight_meets_the_front_block_and_skips_the_hidden_ones`; C `test_a_click_chooses_a_block_and_a_click_in_the_void_lets_it_go`; Sc `test_separating_and_selecting_move_the_pixels`; Co `test_the_selection_colour_stands_out_on_the_background_of_each_theme` | verde |
| RF-11 | C `test_the_data_tip_follows_the_cursor`; W `test_a_click_and_the_data_tip_reach_the_program` | verde |
| RF-12 | W `test_each_layer_command_changes_its_option_and_says_so`, `test_the_context_menu_has_the_same_commands_and_does_not_wait` (ocultar y mostrar todos), `test_a_click_and_the_data_tip_reach_the_program` (`set_block_visible`); Sc `test_each_layer_changes_the_picture` | verde |
| RF-13 | O `test_the_png_has_the_size_asked_and_what_is_drawn_over_the_picture`, `test_a_transparent_png_has_no_background_but_keeps_the_block_and_the_cube`, `test_another_extension_is_a_value_error`, `test_copy_puts_the_view_on_the_clipboard`; Sc `test_a_transparent_picture_has_no_background` | verde |
| RF-14 | Sc `test_the_background_is_that_of_the_theme_and_a_block_shows_its_colour`; T `test_the_3d_view_repaints_with_the_background_of_the_new_theme`; Co `test_the_selection_colour_stands_out_on_the_background_of_each_theme` | verde |
| RF-15 | C `test_without_opengl_the_view_says_so_and_the_rest_works`; T `test_the_3d_view_changes_language_in_its_commands_controls_and_panels` (el mensaje en español) | verde |
| RF-16 | T `test_no_visible_text_is_outside_tr`, `test_every_key_has_its_spanish_and_none_is_left_in_english`, `test_the_3d_view_changes_language_in_its_commands_controls_and_panels`; C `test_the_four_views_are_in_their_places_with_their_names`, `test_the_cube_says_its_faces_and_takes_the_view_of_the_face_clicked` | verde |
| RF-17 | M `test_each_bad_value_of_a_block_is_a_value_error_that_names_it`, `test_surfaces_segments_arrows_and_fields_are_checked_too`, `test_the_data_checks_its_keys_and_what_its_layers_are_tied_to`, `test_the_options_by_default_and_their_checks` | verde |
| RF-18 | C `test_with_no_blocks_the_view_says_so_and_counts_those_it_cannot_draw`; M `test_the_data_counts_the_blocks_it_cannot_draw`, `test_a_block_with_no_vertices_is_not_drawable` | verde |
| RF-19 | W `test_every_command_can_be_put_in_the_menu_bar_of_the_program_and_none_is_grey_without_why`, `test_the_context_menu_has_the_same_commands_and_does_not_wait` | verde |
| RF-20 | C `test_escape_undoes_the_gesture_and_leaves_the_dialog_open` | verde |
| RF-21 | M `test_a_block_of_spec_004_keeps_its_vertices_faces_and_volume`, `test_a_block_of_two_parts_brings_both_and_colours_by_half_space`, `test_an_unbounded_block_of_spec_004_has_no_geometry` | verde |
| RF-22 | M `test_the_options_go_to_a_dictionary_and_back`; W `test_each_layer_command_changes_its_option_and_says_so`, `test_the_options_go_round_as_a_dictionary` | verde |
| «Exactitud» | Sc `test_the_camera_projects_and_casts_rays_as_vtk_does` (< 0,5 px en los cuatro paneles, en paralela y en cónica); Ca `test_a_ray_goes_through_the_point_it_comes_from` | verde |
| «Rendimiento» | O (en `TIMED`) `test_the_first_picture_in_less_than_a_second` (≈ 0,12 s), `test_turning_two_hundred_blocks_runs_at_thirty_images_a_second_or_more` (≈ 11 ms por imagen), `test_turning_two_thousand_blocks_runs_at_fifteen_images_a_second_or_more` (≈ 30 ms), `test_separating_two_hundred_blocks_takes_less_than_a_tenth_of_a_second` (≈ 20 ms) | verde |
| Regla 7 | Sc `test_each_layer_changes_the_picture`, `test_a_block_behind_the_translucent_context_mixes_with_it_and_the_opacity_moves_it`, `test_separating_and_selecting_move_the_pixels` | verde |

Capturas (scratchpad de la sesión, `QT_QPA_FONTDIR=C:/Windows/Fonts`, 1366×768, en inglés y español y en
los temas claro y oscuro): la ventana con la cuña bajo el talud (selección, bulones, flecha, presión de
agua con su leyenda, deslizador y opacidad) y las cuatro vistas de cuñas alrededor de una excavación;
los PNG exportados, opaco y transparente.

Demostración manual con pantalla (girar, separar, arrastrar y elegir un bloque con el ratón, cuatro
vistas, temas e idiomas): hecha por la propietaria (2026-12-07). No queda nada pendiente: la carpeta pasa a
`spec/completed/`.

**Pendiente aparte (decisión de la propietaria, 2026-12-07: fusionar y apuntarlo).** En la CI de macOS
(máquina virtual con el renderizador por software de Apple) la superficie translúcida del contexto no se
dibuja, aunque el proceso hijo, con la misma ventana, dice que la translucidez mezcla: fallan
`test_a_block_behind_the_translucent_context_mixes_with_it_and_the_opacity_moves_it` y
`test_each_layer_changes_the_picture` («show_context»). No se reproduce en Windows ni en Linux (llvmpipe).
Falta diagnosticarlo en la CI y comprobarlo en un Mac con tarjeta gráfica. En Windows fallan a veces dos
tests de tiempos anteriores a esta spec (`test_ui_stereonet_output.py`, `test_statistics_batches.py`),
igual que en `main` antes de ella.

**Cambio del 2026-12-07, para publicar la `v0.1.0`.** Con el renderizador por software de Apple, y
solo con él, esos dos tests omiten con su motivo lo que comprueba el contexto translúcido
(`tests/_view3d.py`, `translucency_drawn`); lo demás que comprueban sigue corriendo. Sigue pendiente
el diagnóstico y la comprobación en un Mac con tarjeta gráfica.

**Precisado el 2026-12-29: el contexto sale unas veces sí y otras no.** Doce rondas en macOS 15 y 26 (2026-12-28): dos
escenas idénticas, cada una en su ventana, dan imágenes distintas, y lo único que cambia es la superficie translúcida. En
los programas abiertos con pantalla en esas mismas máquinas el talud sí se ve. Es un defecto del dibujo con ese
renderizador, no de los tests, y sigue sin diagnosticar: falta saber si depende de la ventana o de su primera imagen, si
una imagen de informe puede salir sin el talud y si pasa en un Mac con tarjeta gráfica. Corregido solo en los tests, que lo
daban por ausente siempre: `test_each_layer_changes_the_picture` compara allí sin contexto, y
`test_with_flat_fields_a_face_has_exactly_the_colour_of_its_value_in_the_legend` comprueba el efecto de la luz en una cara
vista de lado, sin contexto, además de a través de él. En `test_ui_view3d_wireframe.py`, el color de las líneas se mira en
las de 4 px: las de 1,5 px cubren en macOS un solo píxel, y el suavizado no deja en ellas ninguno de su color.

**Medido el 2026-12-29 en GitHub, en una máquina con macOS 15 y otra con 26** (v0.1.33, 12 ventanas de 6 imágenes por cada
forma de pintar). La hoja falta entera; en las imágenes guardadas, el bloque y sus aristas salen bien:

- **No es la transparencia.** También falta con la hoja opaca (en la primera imagen de 1 de cada 12 ventanas), sin bloque
  y con todas las formas de mezclar probadas. Tampoco lo quitan el suavizado, el desplazamiento de profundidad, el
  `Render` propio de VTK ni esperar a que OpenGL termine.
- **Depende de la ventana y de la primera imagen.** Pintando como el programa faltó en las 6 imágenes en 15 de 36
  ventanas con macOS 15 y en 26 de 36 con macOS 26; en otras 3 y 1 faltó al principio y salió después.
- **Varía mucho de un proceso a otro:** con macOS 26, de 12 de 12 ventanas a 2 de 12 con el mismo código.

La suite entera pasa en esa máquina con macOS 15 (una ronda: 1318 pasados, 0 fallos, 58 omitidos).

**Segunda medida del 2026-12-29** (una sola máquina, con macOS 26; 12 ventanas de 6 imágenes por proceso):

- **Falta solo en las primeras ventanas de cada proceso.** En cuanto sale en una, sale en todas las siguientes.
- **Va con las caras grandes que se salen de la vista.** Con la hoja de los tests, de una sola cara mayor que la vista,
  faltó en algún momento en los 9 procesos (y en 25 de los 26 de la primera medida). Con la hoja entera dentro de la
  vista, o partida en 20 × 20 caras, en ninguno de los 3. En una ventana faltó solo parte de la hoja.
- **No la quitan** otro color, otra luz, otro orden, otro tamaño de ventana ni un solo hilo en VTK. OpenGL no da error.
- **En las 72 imágenes de informe** hechas con la vista del programa (12 vistas, un talud en perspectiva que se sale de la
  vista) hay talud. La cuenta no vería que faltase una parte.
- **VTK solo, sin este paquete,** la dibujó siempre (12 ventanas), con una cara opaca mayor que la vista.

Queda como un defecto acotado, sin causa conocida, visto solo con el renderizador por software de Apple (2026-12-30: se pierde lo
que se sale de la vista; lo arregla el recorte de RF-49 y los tests ya no omiten nada por esto). El programa no
cambia. Sigue sin comprobarse en un Mac con tarjeta gráfica; si allí faltase, lo primero que probar es partir las caras.

**Tercera medida del 2026-12-29: a una imagen de informe sí le puede faltar el talud.** Corrige la conclusión anterior: aquel
talud era pequeño (7 m, con un bloque de 1 m) y las imágenes se hicieron al final. Esta vez, un talud de 70 m, desde la
primera imagen de cada proceso y comparando la imagen entera con la de Windows
(https://github.com/samuelsl27/OGR-CoreBlock/actions/runs/52524307857; respondieron 3 máquinas de 6):

| Imágenes con el talud incompleto o sin él | macOS 26 (ARM, una máquina) | macOS 15 (Intel, dos) |
|---|---|---|
| Informe, perspectiva | 36 de 36 (falta entero) | 0 de 42 y 0 de 54 |
| Informe, frente | 8 de 36 (al principio de cada proceso) | 0 de 42 y 0 de 54 |
| Informe, planta | 4 de 36 (igual) | 0 de 42 y 0 de 54 |
| Informe, perspectiva, caras partidas en 20 × 20 | 18 de 18 (faltan trozos) | incluidas arriba |

- **Son las caras que cruzan el borde de lo que se ve.** Con las caras partidas faltan solo unas cuantas, y las demás salen
  bien. Partirlas no basta; lo que queda por probar es recortarlas a la vista antes de dárselas a VTK.
- **No es todo el renderizador por software de Apple:** es el mismo en las máquinas Intel con macOS 15, y allí no falta nada.
  En ellas, 2 de 30 procesos pasaron de 120 s y no cuentan.
- **Sigue sin comprobarse en un Mac con tarjeta gráfica,** que es donde lo usaría casi todo el mundo.

El programa sigue sin cambiar; el arreglo, si se aprueba, llevará su spec.

## Cambio del 2026-12-11: segmentos que se eligen, asas, reglas, nombres de panel y cámara (RF-23 a RF-37)

> Estado: **aprobadas** (2026-12-11) por la propietaria. Spec y plan aprobados el mismo día (plan,
> sección «Cambio del 2026-12-11»).

Mismas reglas: en orden, cada tarea ≤ 30 min, tests primero, `[x]` con la suite en verde, una cada vez.
Dependencias (regla 10, comprobado otra vez el 2026-12-11): C-004, dura, hecha y sin cambios desde la
reevaluación de hoy; OGR-GUI `v0.2.1`. Los tests de la 015 no se tocan: protegen lo que ya hace la vista.

Datos y geometría (sin Qt ni OpenGL):

- [x] **T14** Datos: `Segments3D.pickable` y `tips`; `Handle3D` (extremos, restricción, plano, superficie,
  enganche, color); `View3DData.handles`, `panel_names`, `ruler_origin`, `ruler_unit`;
  `View3DOptions.show_rulers=False`. — RF-23, RF-25, RF-26, RF-32, RF-34, RF-36, RF-22
  - Hecho cuando: en `tests/test_ui_view3d_model.py`, cada `ValueError` de RF-36 que es de los datos
    (textos que no son tantos como los segmentos, asa sin extremos o con capa, índice o extremo que no
    existen, claves de asa repetidas, superficie que no existe, normal nula o no finita, clase de enganche
    desconocida, origen o factor no finitos, factor ≤ 0, nombre de una vista que no existe) y los valores
    por defecto; un diccionario de opciones sin `show_rulers` da `False` y con ella la conserva; los
    datos de la 015 construidos como antes dan lo mismo.
  - Hecha el 2026-12-11: seis tests nuevos en `tests/test_ui_view3d_model.py`. Suite con `--skip-timed`:
    `Passed: 1007  Failed: 0  Skipped: 30`. Entera: fallan 3 a 7 tests de tiempos de otras specs (geometría,
    regla 9, estereográfica, resistencia, sostenimiento), que ya fallaban antes de tocar código, con solo
    texto cambiado: la máquina está más lenta desde las 8:00 (decenas de procesos `python` ajenos a esta
    sesión). Se repite la serie de tiempos con la máquina libre antes de cerrar el cambio (T33).
- [x] **T15** Cámara: `matches_view` (paralela y mirando como su vista o su cara del cubo, a 10⁻⁶) y la
  validación de una cámara que fija el programa. — RF-33, RF-35, RF-36
  - Hecho cuando: en `tests/test_ui_view3d_camera.py`, las cuatro vistas con `front_trend` 0°, 30° y
    200° y las seis caras cuentan; la perspectiva, una cámara girada 1e-3 rad y una de planta en cónica
    no; `orbit` las deja sin contar y `pan` y `zoom` las conservan; una cámara no finita, de dirección
    nula o paralela a «arriba», `ValueError`.
- [x] **T16** Reglas, el cálculo (`ui/view3d/rulers.py`): coordenada de cada borde, paso 1-2-5 × 10ⁿ por
  60 px y por el ancho del texto (una función que se pasa), decimales y marcas. — RF-32
  - Hecho cuando: `tests/test_ui_view3d_rulers.py` (nuevo) en verde: planta con `front_trend` 0 da Este y
    Norte; con 30°, la rotación cerrada; alzado, la cota en vertical; origen y factor 3,28084 con su
    escala; el paso exacto para varios anchos de panel y de texto (también 7 cifras UTM), sin dos números
    solapados; decimales con paso 0,5 y 0,02. A 1e-9.
- [x] **T17** El segmento bajo el cursor (`ui/view3d/handles.py`): distancia en pantalla a cada segmento
  proyectado, punto más cercano al rayo (Lumelsky 1985) y tapado por un bloque (`hit`). — RF-24
  - Hecho cuando: `tests/test_ui_view3d_handles.py` (nuevo): los casos cerrados de Lumelsky (paralelos,
    que se cruzan, el más cercano en un extremo) a 1e-12; a 4 px cuenta y a 6 no; de dos, el más cercano;
    uno detrás de un bloque opaco no cuenta y delante sí; en paralela y en cónica.
- [x] **T18** Restricciones «plano», «libre» y «superficie» con intersecciones: `hit` devuelve todas
  (opción) y, de ellas, la más cercana en 3D al punto anterior. — RF-27
  - Hecho cuando: en `tests/test_ui_view3d_handles.py`: plano inclinado y libre contra la intersección
    cerrada a 1e-9; plano paralelo a la mirada y plano detrás del ojo en cónica, el asa no se mueve; en un
    tubo cuadrado (x = ±a, z = ±a, eje y) visto en perspectiva, el asa en la pared del fondo sigue en ella
    cuando el cursor pasa por delante de la pared cercana, a 1e-9.
- [x] **T19** Restricción «superficie» sin intersección: aristas proyectadas a menos de 10 px, empate a
  0,5 px, el punto más cercano en 3D al anterior, con interpolación correcta en perspectiva; una arista
  que se ve como un punto entra entera. — RF-27
  - Hecho cuando: en el tubo cuadrado visto en el alzado que mira por el eje (paralela), la cabeza recorre
    el contorno con su y exacta (1e-9) al pasar por una esquina y por los cuatro lados; en perspectiva,
    junto a la silueta, cae en la arista correcta (contra el punto que proyecta `project`, < 0,5 px); a
    11 px de la silueta no se mueve.
- [x] **T20** Enganche: vértices de las clases pedidas, solo dibujados y en su sitio, sin los del propio
  asa, a menos de 10 px, empate por la distancia 3D al punto anterior; se dice si está enganchada. — RF-28
  - Hecho cuando: en `tests/test_ui_view3d_handles.py`: engancha a un vértice de bloque, de superficie y
    de segmento solo si su clase está pedida; no a un bloque oculto ni separado, ni a una capa oculta, ni
    a la superficie con el contexto oculto u opacidad 0, ni a los extremos que mueve; de dos anillos del
    tubo en el mismo píxel, el más cercano al asa; sin vértice cerca, el punto de la restricción.

El lienzo (sin OpenGL: la escena desactivada):

- [x] **T21** Selección única: estado bloque o (capa, índice), `segment_selection_changed`, clic en un
  segmento elegible, en un bloque y en el vacío con sus señales en orden, `set_segment_selection` y
  `set_selection` que no emiten y se quitan entre sí, `segment_at`, y `set_data` que quita sin emitir el
  segmento que ya no existe o ya no es elegible. — RF-23, RF-24
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`, los tres casos de RF-23 con la lista de señales
    emitidas en su orden; un segmento no elegible delante de un bloque deja elegir el bloque; los tests
    de selección de la 015 siguen en verde sin tocarlos.
- [x] **T22** Dato rápido de un segmento: el texto del segmento bajo el cursor (capas con `tips`) en
  `QToolTip` y `status_text`; uno sin texto deja el del bloque. — RF-25
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`: sobre un segmento con texto, su texto; sobre uno
    sin texto delante de un bloque, el del bloque; fuera, vacío; `pickable` no influye.
- [x] **T23** El gesto del asa: orden al pulsar (cubo, asa a 6 px, segmento, bloque, giro), cursor de
  mover en cuatro direcciones sobre un asa, arrastre con desplazamiento de sus extremos, `handle_moved`
  y `handle_released` con el punto, Escape que devuelve y emite `handle_cancelled`. — RF-24, RF-26,
  RF-29, RF-30, RF-9
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`, con eventos de ratón: el orden de los cinco casos;
    el cursor cambia; un asa con los dos extremos de un segmento lo traslada entero y otra con un extremo
    de dos capas (el vértice B) mueve los dos; las señales con su punto; Escape deja los extremos donde
    estaban y no cierra el diálogo que contiene la vista.
- [x] **T24** Cancelar y esconder: `set_data`, `set_options` con otra disposición y `maximize` cancelan un
  arrastre de asa; un asa con algún segmento atado a un bloque fuera de su sitio no se dibuja ni se
  agarra, y sobre su punto `status_text` dice el texto de RF-31. — RF-30, RF-31
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`: las tres cancelaciones emiten `handle_cancelled`;
    con la separación a 0,3, a −0,3 y con un bloque arrastrado, el asa no se agarra y el texto sale; con
    los bloques en su sitio vuelve.

Dibujo:

- [x] **T25** Escena: los segmentos como actores aparte (rehacer solo esos al mover un asa), con el
  desplazamiento del asa y el segmento elegido en el color de selección y 3 px más grueso. Se mide el
  paso del arrastre antes de seguir. — RF-23, RF-29, «Rendimiento»
  - Hecho cuando: en `tests/test_ui_view3d_scene.py` (con OpenGL): el segmento elegido cambia los píxeles
    en el color de selección y un bloque delante lo tapa; mover un asa no rehace los actores de los
    bloques; medido en la carpeta temporal un paso de arrastre con 200 bloques, 5000 triángulos y 2000
    segmentos (si pasa de 33 ms, se para y se avisa con lo medido).
  - Medido el 2026-12-11 a 1366×768 con 200 bloques, 5000 triángulos, 2000 segmentos y enganche a las tres
    clases: un paso (mover el asa, rehacer los segmentos, pintar la imagen y lo de encima) en 15,4 ms (el
    mejor de tres; 16,7 y 40,3 los otros), sin rehacer los demás actores.
- [x] **T26** Encima: asas (cuadrado de 9 px; 13 px y lleno si está enganchada; color del asa o de
  selección) y nombres de panel del programa en la disposición de cuatro y en la sencilla. — RF-26,
  RF-28, RF-31, RF-34
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py` y `test_ui_view3d_output.py`: el asa pinta su
    color en su punto proyectado (< 1 px contra VTK con OpenGL) y más grande enganchada; la oculta de
    T24 no pinta; el nombre del programa sale en su panel y uno vacío vuelve al de la vista.
- [x] **T27** Reglas, el dibujo: bandas de 22 px con el fondo del tema, marcas, números (los de la vertical
  girados) y símbolo; ejes, norte y nombre del panel dentro; solo donde `matches_view` y con
  `show_rulers`. — RF-32, RF-33
  - Hecho cuando: en `tests/test_ui_view3d_output.py`: con `show_rulers` la imagen cambia en las bandas
    de planta, alzado y perfil y no en la perspectiva ni en una planta girada; desplazar y acercar las
    conservan y elegir la vista las devuelve; las marcas sobre el píxel que proyecta VTK (< 1 px, con
    OpenGL); los ejes no quedan bajo la banda.

Cámara, datos y widget:

- [x] **T28** `set_camera(key, camera, remember=True)` y `set_data(data, keep_cameras=False)` en el lienzo
  y el widget. — RF-35, RF-36, RF-37, RF-6
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`: la cámara fijada es la que se usa (una copia),
    `remember` apila o no para «Previous view», `view_changed` se emite; una cámara que dice «plan» y no
    mira como la planta cuenta como girada (sin reglas, sin nombre); panel inexistente, `ValueError`; con
    `keep_cameras=True` las cámaras no cambian y sin él se encuadra como hoy.
- [x] **T29** Widget: la orden `show_rulers` en el grupo de capas, marcable, siempre habilitada y con su
  consejo; las señales y los métodos nuevos reenviados. — RF-19, RF-33, RF-23, RF-29, RF-30, RF-35
  - Hecho cuando: en `tests/test_ui_view3d_widget.py`: la orden está en el menú del programa y en el
    contextual (`ogr_ui.testing.menus`, ninguna inalcanzable), nunca gris, cambia `options_changed`; cada
    señal nueva llega al widget.
- [x] **T30** Textos en español: la orden y su consejo, el texto de RF-31 y el símbolo «m» en
  `ui/i18n/es.py`; el censo. — RF-16 de la 015, RF-31, RF-32, RF-33
  - Hecho cuando: `tests/test_ui_texts.py` en verde sin nada fuera del censo; al cambiar de idioma con la
    vista abierta cambian la orden y el texto de RF-31.

Cierre:

- [x] **T31** Tiempos e interfaz pública: los dos tests de `TIMED` (paso de arrastre con enganche < 33 ms;
  `segment_at` entre 2000 < 5 ms); `Handle3D` en `__init__.py` y `public.py`; docstrings con el orden de
  las señales; `CHANGELOG.md` en «Sin publicar» (compatible, con los nombres nuevos). — «Rendimiento»,
  RF-23, RF-26
  - Hecho cuando: los dos tests en verde en la serie de tiempos del runner, `tests/test_public.py` en verde
    y los textos escritos sin nombres de la regla 9.
- [x] **T32** Capturas y lista por pieza: un talud con bulones elegibles y un túnel con la cabeza de un
  bulón sobre el tubo, la medida con su vértice compartido y las reglas, en los dos idiomas y los dos
  temas a 1366×768, con un script en el scratchpad. — UX del cambio
  - Hecho cuando: la lista por pieza de la spec revisada otra vez con lo nuevo, con las capturas.
- [x] **T33** Validación final del cambio: cada RF de RF-23 a RF-37 con su test y su resultado en una
  sección «Validación del cambio» de este archivo; la suite entera en verde (también `--serial`); el
  estado en la spec y en `spec/constitution/roadmap.md` como hecho. — RF-23 a RF-37
  - Hecho cuando: el informe escrito con la salida de la suite y los tiempos medidos.

Después, fuera de estas tareas y cuando la propietaria lo pida: la demostración manual con pantalla
(criterio de finalización del cambio), la `v0.1.3` con las suites de los dos programas contra ella, y la
respuesta a OGR InfraBlock en su prompt con la etiqueta.

## Validación del cambio del 2026-12-11

Archivos de test: M `test_ui_view3d_model.py`, Ca `test_ui_view3d_camera.py`, R `test_ui_view3d_rulers.py`
(nuevo), Hd `test_ui_view3d_handles.py` (nuevo), C `test_ui_view3d_canvas.py`, Sc `test_ui_view3d_scene.py`,
W `test_ui_view3d_widget.py`, O `test_ui_view3d_output.py`, T `test_ui_texts.py`. Los tests de la 015 no se
han tocado.

| RF | Tests | Resultado |
|---|---|---|
| RF-23 | C `test_a_block_or_a_segment_is_chosen_and_the_one_let_go_says_so_first`, `test_new_data_without_the_chosen_segment_lets_it_go_without_a_word`; Sc `test_the_chosen_segment_is_drawn_in_the_colour_of_the_selection_and_a_block_in_front_hides_it`; M `test_segments_can_be_chosen_and_carry_a_tip_each_by_default_neither` | verde |
| RF-24 | Hd `test_the_nearest_points_of_a_line_and_a_segment_as_lumelsky` (Lumelsky 1985, 1e-12), `test_a_segment_is_under_the_cursor_within_five_pixels_and_the_nearest_wins`, `test_a_segment_behind_an_opaque_block_does_not_count_and_one_in_front_does`; C `test_a_handle_is_taken_before_a_segment_and_after_the_cube_and_the_cursor_says_so` (orden al pulsar) | verde |
| RF-25 | C `test_the_data_tip_of_a_segment_and_of_the_block_behind_one_without_text` | verde |
| RF-26 | C `test_a_handle_is_taken_before_a_segment_and_after_the_cube_and_the_cursor_says_so`, `test_the_handles_are_drawn_where_they_are_larger_and_filled_when_snapped`; M `test_a_handle_by_default_and_its_constraints` | verde |
| RF-27 | Hd `test_on_a_plane_and_free_the_handle_goes_where_the_line_of_sight_meets_its_plane` (cerrada, 1e-9), `test_on_a_tube_the_handle_keeps_to_the_wall_it_was_taken_on` (cerrada, 1e-9), `test_on_a_tube_seen_along_its_axis_the_head_goes_round_the_section_at_the_same_chainage` (y exacta a 1e-9), `test_beside_the_outline_of_a_tube_in_perspective_the_handle_goes_to_the_edge_seen_nearest` | verde |
| RF-28 | Hd `test_a_handle_snaps_only_to_the_classes_it_asks_for_and_to_what_is_drawn_in_place`, `test_a_handle_goes_to_the_vertex_seen_nearest_and_of_two_in_the_same_pixel_to_the_nearer`, `test_where_a_handle_goes_snapped_or_on_its_constraint`; C `test_the_handles_are_drawn_where_they_are_larger_and_filled_when_snapped` | verde |
| RF-29 | C `test_dragging_a_handle_moves_its_ends_by_its_displacement_and_says_where_it_is` (bulón trasladado, final girado, vértice B común); Sc `test_moving_a_handle_builds_only_the_segments_again` | verde |
| RF-30 | C `test_escape_puts_the_ends_back_and_leaves_the_dialog_open`, `test_new_data_a_new_layout_or_a_maximized_panel_let_a_handle_go` | verde |
| RF-31 | C `test_a_handle_of_a_bolt_tied_to_a_block_out_of_place_is_not_taken_and_says_why` (separación ±0,05 y arrastre); T `test_the_3d_view_says_why_a_handle_cannot_be_taken_in_the_language_chosen` | verde |
| RF-32 | R `test_in_plan_looking_north_the_rulers_are_east_and_north`, `test_with_another_azimuth_an_origin_and_feet_the_rulers_turn_move_and_scale`, `test_the_step_is_one_two_or_five_wide_enough_for_sixty_pixels_and_its_numbers`, `test_the_numbers_have_the_decimals_of_the_step_and_go_down_the_vertical_ruler`; C `test_the_marks_of_the_rulers_fall_on_the_coordinate_they_say` | verde |
| RF-33 | Ca `test_a_camera_counts_as_its_view_only_while_it_looks_like_it`; C `test_the_rulers_are_in_the_orthogonal_panels_and_not_in_the_perspective`, `test_turning_a_panel_takes_its_rulers_away_and_choosing_its_view_gives_them_back`; W `test_the_command_of_the_rulers_is_in_the_menus_never_grey_and_says_where_they_are`; M `test_the_rulers_are_off_by_default_and_an_older_dictionary_keeps_them_off` | verde |
| RF-34 | C `test_the_program_names_the_panels_and_an_empty_name_is_the_view_s_own`; M `test_the_data_checks_its_handles_names_and_rulers` | verde |
| RF-35 | C `test_the_program_sets_the_camera_of_a_panel_with_or_without_the_history`; Ca `test_a_camera_of_the_program_is_checked_and_put_square`; W `test_the_new_signals_and_commands_reach_the_program` | verde |
| RF-36 | M `test_each_bad_value_of_a_handle_is_a_value_error_that_names_it`, `test_the_data_checks_its_handles_names_and_rulers`, `test_segments_can_be_chosen_and_carry_a_tip_each_by_default_neither`; Ca `test_a_camera_of_the_program_is_checked_and_put_square`; C `test_the_program_sets_the_camera_of_a_panel_with_or_without_the_history` (panel inexistente) | verde |
| RF-37 | C `test_new_data_keeping_the_cameras_does_not_frame_again`; W `test_the_new_signals_and_commands_reach_the_program` | verde |
| Compatibilidad | M `test_data_of_spec_015_built_as_before_is_the_same`; los 13 archivos de tests de la 015, sin tocar | verde |
| «Rendimiento» | O (en `TIMED`) `test_dragging_a_handle_with_snapping_runs_at_thirty_images_a_second_or_more` (paso de arrastre con enganche a las tres clases, 200 bloques, 5000 triángulos, 2000 segmentos, 1366×768: ≈ 15 ms, medido en T25), `test_the_segment_under_the_cursor_among_two_thousand_in_less_than_five_milliseconds` (≈ 2 ms) | verde |
| «Exactitud» | Las asas, el segmento elegido y las marcas de las reglas se dibujan y se eligen con `project` y `ray`, que Sc `test_the_camera_projects_and_casts_rays_as_vtk_does` compara con VTK (< 0,5 px); C `test_the_marks_of_the_rulers_fall_on_the_coordinate_they_say` (< 1e-6 px contra `project`) | verde |
| Regla 7 | `pickable`, `tips`, cada restricción, cada clase de enganche, el origen, el factor, el símbolo (en las capturas), `panel_names`, `show_rulers`, `remember` y `keep_cameras`: cada uno con un test de arriba que cambia lo dibujado o lo emitido | verde |

Suite (2026-12-11): sin los tests de tiempos, `Passed: 1043  Failed: 0  Skipped: 32`. Entera, en serie:
`Passed: 1066  Failed: 9`, todos tests de tiempos de otras specs (geometría, regla 9, resistencia,
sostenimiento, editores, estereográfica) que no pasan por el código de este cambio; los de la vista 3D, los
seis, en verde. Esos tiempos ya fallaban esta mañana con solo texto cambiado, antes de tocar código (el
runner midió el procesador al 63 % ocupado por procesos ajenos a la sesión). **Falta** repetir la serie de
tiempos con la máquina libre antes de publicar.

Capturas (scratchpad de la sesión, `QT_QPA_FONTDIR=C:/Windows/Fonts`, 1366×768, en inglés y español y en
los temas claro y oscuro): un túnel cuadrado en cuatro vistas con reglas, la cabeza de un bulón suelto
arrastrada sobre el techo en el alzado y la medida A-B-C con su vértice común; el mismo con los nombres de
panel de un pozo (planta «Front», alzado «Top»); un talud con tres bulones elegibles y uno elegido. Lista
por pieza revisada otra vez con lo nuevo:

- [x] En un menú y en el buscador: «Rulers in orthogonal views» es una acción más del grupo de capas, en el
      menú del programa y en el contextual (`menus.unreachable` vacío); las asas y la selección se manejan
      con el ratón, y el programa tiene sus órdenes propias (I-011: «Move Spot Bolts...»).
- [x] Lo deshabilitado dice por qué: la orden de las reglas nunca está gris y su nombre y su consejo dicen
      dónde salen; un asa que no se puede mover lo dice en la barra de estado (RF-31).
- [x] Colores y formas: el segmento elegido, más grueso y en el color de selección; el asa enganchada, más
      grande y llena; el color de cada asa es del programa (la referencia: roja al principio, azul al final).
- [x] Cada número con su unidad: las reglas con el símbolo en su esquina.
- [x] Cambiar un dato redibuja: arrastrar un asa, ≈ 15 ms por paso.
- [x] Escape cancela solo el arrastre del asa, sin cerrar el diálogo.
- [x] Se lee en español e inglés a 1366×768, claro y oscuro (capturas).
- [x] Ningún nombre del programa de referencia (`tests/test_rule9.py` en verde).
- [x] La lista de OGR-GUI: textos por `tr()` y en el censo («m», igual en los dos idiomas, en
      `SAME_IN_SPANISH`), colores del tema en bandas y asas, probado sin pantalla y sin `exec()`.

Visto en las capturas y **no** cambiado (anterior a este cambio): la etiqueta de un bloque puede quedar
pegada al rótulo de un eje (en el alzado del túnel, «8» junto a «E»), y un asa en el borde de un panel puede
quedar junto a su nombre. Si molesta, es una mejora aparte.

Queda, fuera de estas tareas: la demostración manual con pantalla de la propietaria (criterio de
finalización del cambio), la serie de tiempos con la máquina libre, la `v0.1.3` con las suites de los dos
programas contra ella y la respuesta a OGR InfraBlock en su prompt.

## Cambio del 2026-12-11 (2): las reglas en los ejes del programa (RF-38)

> Estado: **aprobadas** (2026-12-11) por la propietaria, que pidió hacerlas todas.

- [x] **T34** Datos: `View3DData.ruler_axes` con su validación. — RF-38, RF-36
  - Hecho cuando: en `tests/test_ui_view3d_model.py`, cada `ValueError` (no tres, nombre vacío, no finito,
    no unitario, no ortogonal) y `None` por defecto; los datos de antes, iguales.
- [x] **T35** El cálculo: `rulers.edge_axis` y el signo en `edge_coordinates`. — RF-38
  - Hecho cuando: en `tests/test_ui_view3d_rulers.py`, el caso cerrado de InfraBlock (planta: −1 y Z exacta
    a 1e-9, crece hacia abajo; perfil: Z crece hacia la izquierda), trend 30 y plunge 10 con sus signos, el
    empate al primero y, sin ejes, lo de antes.
- [x] **T36** El dibujo: el nombre con la unidad en el extremo de cada regla, sin marcas debajo, y la
  esquina sin símbolo cuando hay ejes; el texto en `es.py`. — RF-38, RF-16
  - Hecho cuando: en `tests/test_ui_view3d_canvas.py`, con ejes la imagen cambia en los extremos de las
    bandas y no hay número bajo el nombre; `tests/test_ui_texts.py` en verde con el texto nuevo en los dos
    idiomas.
- [x] **T37** Validación del cambio (2): RF-38 con sus tests, captura del túnel de InfraBlock con X, Y, Z en
  los dos idiomas, suite entera, `CHANGELOG.md` y estados de la spec y del roadmap. — RF-38
  - Hecho cuando: el informe escrito con la salida de la suite.

Después, cuando la propietaria lo pida: la `v0.1.4` y la respuesta a OGR InfraBlock en su aviso.

### Validación del cambio del 2026-12-11 (2)

| RF | Tests | Resultado |
|---|---|---|
| RF-38 | R `test_each_ruler_takes_the_axis_most_aligned_with_its_edge_and_its_sign` (trend 0 y plunge 0, trend 30 y plunge 10, empate al primero), `test_with_the_tunnel_axes_the_plan_and_the_side_number_z_exactly` (Z exacta a 1e-9 en la planta, hacia abajo, y en el perfil, hacia la izquierda; sin ejes, lo de RF-32; con plunge, la distancia a lo largo del borde con el signo de Z); C `test_with_the_program_s_axes_each_ruler_has_the_name_of_its_axis_at_the_end_its_numbers_grow_to` | verde |
| RF-36 (ampliado) | M `test_the_axes_of_the_rulers_are_none_by_default_and_checked` | verde |
| Textos | T `test_every_key_has_its_spanish_and_none_is_left_in_english` («%s (%s)», igual en los dos idiomas) | verde |

Suite (2026-12-11): sin los tests de tiempos, `Passed: 1047  Failed: 0  Skipped: 32`. Entera, en paralelo:
`Passed: 1064  Failed: 15`, todos tests de tiempos de otras specs (el runner midió el procesador al 47 %
ocupado por procesos ajenos a la sesión); los seis de la vista 3D en verde. Captura del túnel de InfraBlock
(trend 0) en cuatro vistas con los ejes X, Y, Z, en los dos idiomas y temas: la planta numera X (crece a la
derecha) y Z (crece hacia abajo), el alzado X e Y y el perfil Z (crece hacia la izquierda) e Y, cada
nombre con «(m)» en el extremo de su regla.

## Cambio del 2026-12-15: cada cambio de la escena repinta la vista

- [x] **T38** Test primero: la vista enseñada, sin VTK, cuenta los `Paint` del lienzo tras `set_data`,
  `set_options` (opacidad, aristas), `set_selection`, `set_segment_selection`, `reset_drags`, `maximize`, el
  clic en un bloque, el arrastre de un bloque y Escape; varios cambios seguidos; oculta. — RF-22, RF-10, RF-9,
  RF-20
  - Hecho cuando: el test falla sin el arreglo (0 repintados tras `set_data`) y pasa con él.
- [x] **T39** `_stale()` pide `update()`; fuera la línea muerta tras el `return`. — RF-22
  - Hecho cuando: el test de T38 en verde y la suite entera en verde.

### Validación del cambio del 2026-12-15

| RF | Tests | Resultado |
|---|---|---|
| RF-22, RF-10, RF-9, RF-20 | W `test_every_change_of_the_scene_paints_the_view_once_and_a_hidden_view_does_not_paint` (un repintado por cambio y por varios seguidos; ninguno oculta; sin el arreglo, 0) | verde |

Suite (2026-12-15), en paralelo con los tests de tiempos: `Passed: 1219  Failed: 0  Skipped: 0`.

Publicado en la `v0.1.10` (2026-12-15, PR #56). Respondido a OGR SupraBlock y OGR InfraBlock en
el prompt del 2026-12-15.

## Cambio del 2026-12-15 (2): el color por defecto de un asa y las cámaras con otro frente

- [x] **T40** Un asa sin color se dibuja con la tinta del tema (`overlay.draw_handles`), no con el de
  selección. — RF-26
  - Hecho cuando: el borde del cuadrado de un asa sin color es la tinta y el de una con color, el suyo; el test
    falla sin el cambio.
- [x] **T41** `set_data` con otro `front_trend`: cada panel en su vista para el nuevo rumbo, la cámara vieja en
  su historial y `view_changed`; con el mismo rumbo, como antes; con `keep_cameras`, nada. — RF-6, RF-37
  - Hecho cuando: las cuatro vistas miran como `view_direction` para el nuevo rumbo; el test falla sin el
    cambio.

### Validación del cambio del 2026-12-15 (2)

C `test_ui_view3d_canvas.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-26 | C `test_a_handle_without_a_colour_is_drawn_in_the_ink_of_the_theme_not_the_selection` | verde |
| RF-6, RF-37 | C `test_new_data_with_another_front_put_each_panel_in_its_view_for_it`, `test_new_data_keeping_the_cameras_does_not_frame_again` (sin cambios) | verde |

Publicado en la `v0.1.11` (2026-12-15, PR #59). Respondido en los prompts de OGR InfraBlock y OGR SupraBlock
del 2026-12-15.

## Cambio del 2026-12-16: qué encuadra la vista y el encuadre al cambiar de tamaño

- [x] **T42** Test primero: la opción del objetivo de encuadre, «el bloque» por defecto, validada, por el
  diccionario y desde uno guardado sin ella. — RF-39, RF-22
  - Hecho cuando: el test falla sin la opción.
- [x] **T43** Test primero y código: con un contexto mucho mayor que los bloques, sus vértices caen dentro del
  panel con «todo» y fuera con «el bloque», tras `set_data`, una vista y una cara del cubo; «todo» encuadra
  también los segmentos que se dibujan y, sin contexto mostrado, solo los bloques. — RF-39, RF-6
  - Hecho cuando: el test falla sin el cambio y pasa con él.
- [x] **T44** Test primero y código: «Encuadrar» y «Encuadrar todo» en las acciones y en el menú contextual,
  traducidas; cada una encuadra su objetivo, lo deja en la opción y emite las opciones; «Encuadrar todo»
  deshabilitada con su motivo sin contexto y con el contexto oculto. — RF-19, RF-39
  - Hecho cuando: el test falla sin la orden y pasa con ella; los textos tienen su traducción.
- [x] **T45** Test primero y código: al cambiar de tamaño (de 1400 × 900 a 700 × 1000), una cámara tal como la
  dejó un encuadre se encuadra otra vez (ningún vértice fuera de su panel, en una vista y en las cuatro); una
  girada, desplazada, acercada o fijada por el programa conserva su punto mirado y lo que cabe en el lado corto
  (las dos proyecciones; en un panel que sigue apaisado la perspectiva no cambia); el historial no cambia; un
  tamaño cambiado sin atender se adapta antes de encuadrar y de pintar. — RF-40
  - Hecho cuando: el test falla sin el cambio (algún vértice fuera) y pasa con él; la suite entera en verde.
- [x] **T46** Test primero y código: un programa que adapta él mismo las cámaras en un filtro del cambio de
  tamaño las lee como estaban y la vista no las adapta otra vez; cada cámara recuerda su tamaño y leerla no la
  adapta. — RF-40
  - Hecho cuando: el test falla con la primera versión (adaptar al leer) y pasa con el cambio; la suite de OGR
    SupraBlock, con su compensación de R01-09, en verde contra él.

### Validación del cambio del 2026-12-16

M `test_ui_view3d_model.py`, K `test_ui_view3d_camera.py`, C `test_ui_view3d_canvas.py`, W `test_ui_view3d_widget.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-39, RF-22 | M `test_what_the_view_frames_is_the_block_by_default_and_goes_round_as_a_dictionary` | verde |
| RF-39, RF-6, RF-5, RF-4 | C `test_all_frames_the_blocks_with_the_surroundings_shown_and_the_block_only_the_blocks` (un entorno de 40 × 30 × 20 m: dentro con «todo» y fuera con «el bloque» tras `set_data`, una vista y una cara del cubo; el entorno oculto; los segmentos dibujados y ocultos), `test_changing_the_target_alone_moves_no_camera_and_each_fit_says_its_target` | verde |
| RF-19, RF-39 | W `test_zoom_to_fit_frames_the_block_and_zoom_to_fit_all_the_surroundings_too` (en el menú y en el contextual, cada una deja y emite su objetivo, deshabilitada con su motivo sin entorno y con él oculto, «Encuadrar todo» en español) | verde |
| RF-40 | K `test_a_camera_kept_through_a_new_size_keeps_what_fits_in_the_short_side` (la semialtura del lado corto en paralela; en perspectiva, la razón de distancias de `fit` para la misma esfera; apaisado a apaisado, sin cambio); C `test_a_new_size_frames_again_a_camera_as_the_framing_left_it` (de 1400 × 900 a 700 × 1000, una vista y cuatro, los dos objetivos: ningún vértice fuera, historial igual y sin `view_changed`), `test_a_new_size_keeps_the_focal_point_and_the_short_side_of_a_camera_moved_by_hand` (girada a mano y fijada por el programa, paralela y perspectiva), `test_a_size_changed_while_hidden_is_taken_before_a_fit_and_before_painting`, `test_a_program_that_brings_its_cameras_to_the_new_size_itself_is_not_brought_twice` (T46) | verde |

Los tres tests de RF-40 del lienzo fallan con la adaptación al tamaño anulada; los demás, sin la opción o sin la
orden. Suite (2026-12-16), en paralelo con los tests de tiempos: `Passed: 1242  Failed: 0  Skipped: 0`.

Fuera de este cambio, como dice la spec: órdenes del programa en el menú contextual (el punto 3 de la petición).

Publicado en la `v0.1.12` (2026-12-16, PR #61 y #62).

## Cambio del 2026-12-20: la cara de un bloque delante del contexto en su mismo plano (RF-41)

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T47** Test primero (`tests/test_ui_view3d_scene.py`): un cubo y un prisma de contexto que comparte con él la
  cara superior y una lateral, ocho giros en perspectiva, a 1 m, a 1000 m y con un campo por vértice en el contexto;
  dentro de cada cara compartida, la imagen igual a la de la escena sin esas caras del contexto. Luego, en
  `Scene._build`, el modo común siempre y el desplazamiento relativo de cada superficie del contexto
  (`CONTEXT_OFFSET`). — RF-41
  - Hecho cuando: el test falla sin el cambio y pasa con él; los tests de antes de la escena, sin tocar y en verde.
  - Hecho el 2026-12-20. Sin el cambio, del 31 al 99,9 % de los píxeles de las caras compartidas difieren según el
    lado (con la tarjeta gráfica del PC de desarrollo); con él, 0 % en los 24 casos.

### Validación del cambio del 2026-12-20

S `test_ui_view3d_scene.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-41 | S `test_a_block_face_in_the_plane_of_the_context_is_drawn_in_front_of_it` | verde |

Publicado en la `v0.1.20` (2026-12-20, PR #77 y #78).

## Cambio del 2026-12-20 (2): un programa congelado pregunta a un proceso hijo si VTK dibuja (RF-15)

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T48** Test primero (`tests/test_ui_view3d_scene.py`): con hijos simulados, el programa congelado lee el informe
  (ok, sin OpenGL, sin palabra, un programa que no existe), lo borra con su carpeta y por defecto se lanza a sí mismo
  con `--opengl-probe`; `probe_main` como hijo da lo mismo que el hijo de Python y pasa al padre el motivo de una
  prueba que se para o que falla. Luego `PROBE_OPTION`, `probe_main` y el camino congelado de `_probe`, con los dos
  nombres en `ogr_coreblock.ui.view3d` y en `public.py`. — RF-15
  - Hecho cuando: los tests fallan sin el cambio y pasan con él; los de antes de la vista, sin tocar y en verde.
  - Hecho el 2026-12-20. En la integración continua de Windows (sin OpenGL 3.2) los dos hijos se caen dentro de VTK y
    el padre sigue: los dos dejan la vista sin VTK, cada uno con su motivo; el test compara la respuesta, no el motivo.

### Validación del cambio del 2026-12-20 (2)

S `test_ui_view3d_scene.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-15 | S `test_a_frozen_program_asks_a_child_and_reads_its_report_not_this_process`, `test_the_child_of_a_frozen_program_says_what_the_child_of_python_says_here` | verde |

Publicado en la `v0.1.21` (2026-12-20, PR #80 y #81).

## Cambio del 2026-12-23: rótulos por un punto, contornos planos y leyenda de los segmentos (RF-42 a RF-44)

Comprobación (regla 10): C-004 y C-008 siguen hechas; nada nuevo de OGR-GUI.

- [x] **T49** `Block3D.label_point`, `place_by_points`, `hidden_points` y `point_anchors` en `mesh.py`, su dibujo en
  `overlay.py` y `View3DCanvas.point_labels`. — RF-42
- [x] **T50** `View3DOptions.flat_fields` en `Scene._build` y `readable_colour` en `ui/colours.py`. — RF-43
- [x] **T51** `View3DData.segment_legend` y su dibujo; los rótulos la dejan libre. — RF-44
  - Hecho cuando: los tests nuevos pasan y los de antes de la vista, sin tocar, también.
  - Hechas el 2026-12-23.

### Validación del cambio del 2026-12-23

E `test_ui_view3d_labels.py`, S `test_ui_view3d_scene.py`, V `test_ui_view3d_canvas.py`, M `test_ui_view3d_model.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-42 | E (los diez) | verde |
| RF-43 | S `test_with_flat_fields_a_face_has_exactly_the_colour_of_its_value_in_the_legend`, `test_flat_fields_leave_the_view_without_values_and_the_surfaces_with_them_as_they_are`; M `test_flat_fields_are_an_option_off_by_default_that_is_kept` | verde |
| RF-44 | V `test_the_legend_of_the_segments_says_each_colour_while_they_are_shown`; E `test_a_label_leaves_the_legend_of_the_segments_free` | verde |

## Cambio del 2026-12-25: modo alámbrico y grosor de las aristas (RF-45 a RF-47)

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI. Tests en `tests/test_ui_view3d_wireframe.py`.

- [x] **T52** Los dos campos, su comprobación y su diccionario. — RF-46, RF-47
- [x] **T53** El contorno de una superficie y la escena: sin caras, con el grosor elegido y la selección. — RF-45, RF-46
- [x] **T54** La orden, la leyenda, los porqués y lo que ya no tapa una cara. — RF-45, RF-47
  - Hecho cuando: los tests nuevos fallan sin el cambio y pasan con él; los de antes de la vista, sin tocar y en verde;
    la imagen por defecto, idéntica a la de la `v0.1.29`.
  - Hechas el 2026-12-25. Los 11 tests nuevos fallan con el paquete de la `v0.1.29`.

### Validación del cambio del 2026-12-25

A `test_ui_view3d_wireframe.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-45 | A `test_the_outline_leaves_out_the_diagonals_of_the_flat_faces`, `test_in_wireframe_there_are_no_faces_and_the_edges_behind_are_seen`, `test_the_wireframe_draws_the_edges_whatever_show_edges_says`, `test_the_surroundings_are_lines_that_an_opacity_of_zero_hides`, `test_no_values_are_painted_in_wireframe_and_the_block_keeps_its_edges`, `test_in_wireframe_a_block_is_chosen_by_its_inside_and_hides_no_bolt_nor_label` | verde |
| RF-46 | A `test_each_width_paints_wider_edges_with_faces_and_without`, `test_the_chosen_block_is_told_from_the_others_at_every_width` | verde |
| RF-47 | A `test_the_wireframe_is_off_and_the_edges_as_before_by_default_and_older_options_are_read`, `test_the_command_says_why_the_edges_and_the_contours_are_grey_and_gives_them_back`, `test_the_command_is_in_spanish` | verde |

Por defecto, comparado a mano con el paquete de la `v0.1.29`: un bloque con contexto, flecha y campo por caras y por
vértices, en tres vistas, con cuatro juegos de opciones de antes y con selección y sin ella, da la misma imagen byte a byte.

Suites (2026-12-25, con el procesador ocupado entre el 75 y el 100 % por otros trabajos):

- **Este repositorio**, entera y en paralelo: 1370 pasados y 1 fallo, el tiempo de la regla 9 (3,20 s, con 3 s de tope), que
  ya fallaba al publicar la `v0.1.29`. En la pasada anterior falló también un tiempo de la spec 004 (37 ms, con 35 de tope).
  Tiempo de procesador de la regla 9, medido a solas: de 2,8 a 3,0 s en la rama y de 2,7 a 3,2 s en `main`.
- **OGR SupraBlock** en `9d76cee`, con este árbol (`--dev-core`, sin tiempos, en una copia aparte): 1844 pasados, 0 fallos.
- **OGR InfraBlock** en `f069658`, igual: 1587 pasados y 3 fallos, los tres también con el núcleo de `main`: un test que espera
  que no se lean las juntas de la versión 7 (se leen desde la `v0.1.28`; el programa fija la `v0.1.27`) y dos que comparan la
  versión del programa con la instalada en su entorno.

Publicado en la `v0.1.30` (2026-12-25), con `ogr-gui` `v0.2.11`; sus suites, en `CHANGELOG.md`.

## Cambio del 2026-12-25 (2): el sentido del giro con el ratón (RF-7)

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T55** El giro vertical sigue al cursor, como el horizontal. — RF-7
  - Hecho cuando: los tests fallan sin el cambio y pasan con él; la velocidad, el giro horizontal y los topes, iguales.
  - Hecha el 2026-12-25. Los tres tests fallan con el `orbit` de la `v0.1.30`, en el arrastre vertical.

### Validación del cambio del 2026-12-25 (2)

| RF | Tests | Resultado |
|---|---|---|
| RF-7 | `test_ui_view3d_camera.py::test_turning_keeps_up_up_and_never_turns_the_picture_over`, `test_ui_view3d_scene.py::test_dragging_turns_the_eye_the_way_vtk_does`, `test_ui_view3d_canvas.py::test_dragging_off_a_block_turns_the_view_and_the_middle_button_pans` | verde |

Publicado en la `v0.1.31` (2026-12-25); sus suites, en `CHANGELOG.md`.

## Cambio del 2026-12-28: la vista no atiende avisos mientras se pinta (RF-48)

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T56** En macOS, la ventana de VTK se pinta con su clase madre, sin la vuelta al bucle de avisos. — RF-48
  - Hecho cuando: con una ventana que atiende avisos como la de macOS, el test falla sin el cambio y pasa con él, en la
    pantalla y en una imagen; en Windows y en Linux se llama a VTK como antes.
  - Hecha el 2026-12-28. Sin el cambio, el test dice «an event was attended while painting (screen)».

### Validación del cambio del 2026-12-28

A `test_ui_view3d_events.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-48 | A `test_no_event_is_attended_while_the_view_paints_on_the_screen_and_to_an_image`, `test_only_the_window_of_macos_is_painted_by_its_parent_class` | verde en Windows |
| RF-48 | A `test_on_macos_the_loop_of_the_system_does_not_run_while_the_view_paints` | verde en macOS 26 y 15; sin el cambio, falla (macOS 26) |

En Mac (2026-12-28, máquinas de GitHub con pantalla, macOS 15.8 y 26.7), cierres a los 35 s de abrir:

| Programa | Antes | Con el cambio |
|---|---|---|
| OGR SupraBlock, instalado, proyecto inicial (tres vistas) | la 0.1.1 se cierra | 0 de 8 y 0 de 8 |
| OGR SupraBlock, instalado, proyecto de una vista | sin repetir | 0 de 8 y 0 de 8 |
| OGR InfraBlock, desde el código, por tres de sus vistas 3D | 3 de 4 y 3 de 4 (0.1.1) | 0 de 8 y 0 de 8 (`main`) |

La integración en macOS 15 da 1310 pasados, 3 fallos y 58 omitidos. Los fallos no son de este cambio: las mismas pruebas,
tres veces en cada sistema, fallan también con la `v0.1.32`. Son `test_ui_editors_orientations.py` (el proceso acaba en
`test_the_property_reached_with_tab_opens_with_its_list_closed`), `test_ui_view3d_wireframe.py`
(`test_the_surroundings_are_lines_that_an_opacity_of_zero_hides`) y, unas veces sí y otras no, `test_ui_view3d_scene.py`
(`test_with_flat_fields_…` o `test_each_layer_changes_the_picture`: 6 de 6 rondas con la `v0.1.32`, 3 de 6 con el cambio).

Suite entera de este repositorio (2026-12-28, en paralelo, 6 procesos): 1372 pasados, 3 fallos y 1 omitido (el de macOS). Los
fallos: la versión de los metadatos, porque el `.venv` tiene instalada la `v0.1.31`; el tiempo de la regla 9 (3,33 s, con 3 de
tope), que ya fallaba; y un tiempo de la estereográfica (1152 ms, con 1000 de tope), que repetido seis veces en `main` y seis
en la rama falla tres y dos veces, siempre por poco.

## Cambio del 2026-12-29: en Mac, lo que se sale de la vista no desaparece (RF-49 y RF-50)

> Estado: T57, aprobada y hecha (2026-12-29). Las demás, rehechas para cubrir también las líneas: **aprobadas** por la
> propietaria el mismo día. Una cada vez, tests primero, en este orden: T63, T58, T64, T59, T60, T61, T62.

Comprobación (regla 10): C-004 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T57** Medir en Mac el ensayo del recorte, sin tocar el programa, desde una rama temporal. — RF-49
  - Con el sí de la propietaria para lanzarla. Compara, en las mismas máquinas, sin recorte, con el corte en el borde y con
    el corte un poco por dentro; y mira las líneas y un bloque que se sale de la vista.
  - Hecho cuando: al menos una máquina en la que sin recorte falta talud no pierde nada con uno de los cortes, en las cuatro
    vistas y desde la primera imagen. Si no, **se para** y se vuelve a la spec.
  - Hecha el 2026-12-29: con cualquiera de los dos cortes no falta ninguna cara. **Faltan líneas** que se salen de la vista:
    según el plan, se vuelve a la spec antes de seguir (abajo, «Medida de T57»).
- [x] **T63** Medir en Mac el ensayo del recorte de las líneas, sin tocar el programa, desde una rama temporal. — RF-49
  - Con el sí de la propietaria para lanzarla. Segmentos, borde del bloque elegido, modo alámbrico y contornos sin luz, con
    aristas de 1,5, 3 y 10 px; sin recorte, con el corte por fuera de la vista y en el borde.
  - Hecho cuando: en al menos una máquina en la que sin recorte faltan líneas no falta ninguna con uno de los cortes, en
    perspectiva, de frente y en planta y desde la primera imagen. Si no, **se para** y se vuelve a la spec.
  - Hecha el 2026-12-29: con los tres cortes probados salen todas. Vale el del plan, por fuera de la vista (abajo, «Medida de
    T63»). De paso salen dos ajustes de RF-50, en la spec.
- [x] **T58** `clip.py`: los planos de una cámara y el recorte de las caras, con sus valores y colores. — RF-49, RF-50
  - Hecho cuando: los casos cerrados y los casos límite de la spec dan el área exacta (1e-9), en paralelo y en perspectiva.
  - Hecha el 2026-12-29: `test_ui_view3d_clip.py`, 11 pruebas. Las áreas, contra la geometría de cada caso y, con 120 triángulos
    al azar, contra la intersección de semiplanos de SciPy. La escena aún no lo usa: la imagen es la de antes. Suite entera:
    1385 pasados, 1 omitido y 1 fallo ajeno, la versión de los metadatos (el `.venv` tiene instalada la `v0.1.31`).
- [x] **T64** `clip.py`: el recorte de las líneas, con su color. — RF-49, RF-50
  - Hecho cuando: los casos cerrados del plan dan los extremos exactos (1e-9), en paralelo y en perspectiva.
  - Hecha el 2026-12-29: 6 pruebas más en `test_ui_view3d_clip.py`: los casos cerrados del plan y 3000 líneas al azar contra la
    proyección de la imagen. El color va por el número de la línea de la que sale cada trozo. La escena aún no lo usa: la
    imagen es la de antes. Suite entera: 1390 pasados, 1 omitido y 2 fallos ajenos: la versión de los metadatos y el límite de
    3 s de la regla 9 (3,29 s; sin este cambio, de 3,03 a 3,38 s en cinco de seis veces y 6,12 s en la otra).
- [x] **T59** La escena pinta en cada vista sus caras y sus líneas recortadas, con la profundidad de la escena entera. — RF-49,
  RF-50
  - Hecho cuando: con el recorte activado a propósito, la imagen es la de antes en las cuatro vistas: menos del 0,01 % de los
    píxeles distintos sin líneas que se salgan, menos del 0,05 % con ellas y ninguna apartada más de 1 px, sin contar la arista
    que comparten un bloque y el contexto; sin activarlo, en Windows y Linux se pinta lo mismo que hoy, sin preparar nada.
  - Hecha el 2026-12-29: 8 pruebas más en `test_ui_view3d_clip.py`. En Windows cambia el 0,0007 % de los píxeles con las caras
    y el 0,032 % con las líneas, y ninguna línea se aparta más de 1 px. Suite entera: 1399 pasados, 1 omitido y 1 fallo ajeno,
    la versión de los metadatos. Con el recorte a la fuerza pasan también las demás pruebas de la vista, con sus tiempos.
  - **Qué es un píxel distinto** (confirmado por la propietaria, 2026-12-30): el que cambia más de 1 nivel de 255. El ensayo del que
    salieron los límites contaba solo los de más de 8, y ni la spec ni el plan lo decían. Con el recorte, hasta el 25 % de los
    píxeles cambia justo 1 nivel, que no se ve: VTK redondea la luz de una cara según el triángulo que pinta. Sin recorte pasa
    lo mismo al mover la cámara una centésima de milímetro (0,2 % de los píxeles).
- [x] **T60** Campos, transparencia, fondo transparente, separación de bloques, flechas, bloque y segmento elegidos, alámbrico y
  contornos sin luz. — RF-50
  - Hecho cuando: cada uno da la imagen de antes con los límites de T59, ninguno enseña la línea ni la punta del corte, y la
    arista que comparten un bloque y el talud sale entera del color del bloque.
  - Hecha el 2026-12-30: 8 pruebas más en `test_ui_view3d_clip.py`. **Salió un fallo de T58 y T59, corregido**: un campo en los
    vértices cambiaba de color en las caras cortadas (hasta el 90 % de los píxeles), porque VTK no pinta las caras con los
    triángulos de su `vtkTriangleFilter`. Ahora los da `clip.py` (`paint_triangles`), con la regla de VTK 9.7. Si otra versión
    de VTK la cambia, falla `test_a_field_on_faces_of_any_shape_gives_the_picture_of_before`.
  - Con seis fallos puestos a propósito, cada uno lo caza al menos una prueba. Suite entera: 1404 pasados, 1 omitido y 4 fallos
    ajenos: la versión de los metadatos y tres tiempos (geometría, regla 9 y estereográfica), que repetidos a solas pasan.
  - **Dos precisiones a los límites** (confirmadas por la propietaria, 2026-12-30): las flechas, largas y finas, llevan el de las líneas
    (0,05 %; llegan al 0,024 %); y con contornos suaves no cuenta un paso de su paleta, de 3 niveles de 255 como mucho.
  - Junto a la arista que comparten un bloque y el talud puede quedar algún píxel suelto del color del talud (en una de 60
    imágenes); la arista sale siempre del color del bloque.
- [x] **T61** Los tiempos de «Rendimiento», con el recorte activado; y, para saberlo, con cuatro vistas y con 2000 segmentos. —
  RF-50
  - Hecho cuando: 200 bloques en menos de 33 ms y 2000 en menos de 67, a solas en el PC de desarrollo.
  - Hecha el 2026-12-30: 16 ms con 200 bloques y 41 con 2000 (sin recorte, 14 y 32). Tres pruebas nuevas: dos de tiempos en
    `test_ui_view3d_output.py` y `test_only_the_view_that_moves_is_cut_again`. Tabla abajo, «Medida de T61».
  - **La primera medida, de cerca, pasaba del límite** (hasta 71 ms con 2000 bloques). Ahora el recorte solo trabaja con lo que
    cruza cada plano, y una vista que no se mueve no se recorta otra vez. Da lo mismo que antes, bit a bit, en 288 recortes
    de caras y 96 de líneas.
  - Suite entera: 1410 pasados, 1 omitido y 1 fallo ajeno, la versión de los metadatos. Con el recorte a la fuerza pasan también
    las demás pruebas de la vista. Los tiempos en un Mac no se han medido.
- [x] **T62** La medida en Mac con el cambio, y las pruebas que hoy no miran el talud en Mac vuelven a mirarlo. — RF-49
  - Con el sí de la propietaria para lanzarla. Hecho cuando: ninguna cara ni línea incompleta en macOS 26 y 15, la suite entera
    pasa en macOS, y `CHANGELOG.md` dice qué cambia y que en un Mac con tarjeta gráfica no se ha probado.
  - Medida el 2026-12-30 (abajo, «Medida de T62»): con el recorte no falta ninguna cara ni línea en las cinco máquinas. Las pruebas
    miran otra vez el talud en Mac, y `test_nothing_that_leaves_the_view_is_missing_in_the_system_of_the_test` compara lo pintado
    con la geometría, sin VTK: pasa en macOS 26 y 15. `CHANGELOG.md`, escrito.
  - La suite, en Mac: la primera vez falló en dos pruebas que pedían dos imágenes iguales hasta el último píxel; allí la misma escena
    pintada dos veces no lo es. Corregidas con el criterio de T59 (más de 1 nivel), **pasa entera: 1345 pasados y 0 fallos en macOS
    26 y en macOS 15**.
  - **Una prueba fallaba a veces en Mac**, `test_the_surroundings_are_lines_that_an_opacity_of_zero_hides`: compara dos imágenes que
    deben ser iguales, y con el límite de las caras (0,01 %) falló una de diez en macOS 15, por 11 píxeles de 38 400. Ahora esta y las
    parecidas llevan el límite de las líneas (0,05 %), a 900×600 como en T59; los fallos que vigilan cambiarían del 0,66 al 0,82 %.
  - **No lo causa el recorte.** Con la misma comparación en 60 procesos en cada sistema, a 240×160 macOS dibuja la escena de una de dos
    maneras, que se distinguen en un tramo de 11 píxeles de una línea (hasta 61 niveles). La menos frecuente sale en 12 de 120 comparaciones con el
    recorte apagado y en 12 de 120 con el del programa. A 900×600, ninguna diferencia en 240 comparaciones.
  - Con ese límite, las pruebas de la vista 3D pasan diez de diez en macOS 15. En macOS 26 las diez repeticiones no se hicieron: GitHub
    no dio máquina en tres intentos. Allí consta la suite entera, con las comparaciones de antes, más estrictas.
  - En el PC de desarrollo: 1407 pasados, 1 omitido y 5 fallos, ninguno de la vista 3D: los metadatos instalados y cuatro límites de
    tiempo. Tres de ellos fallan igual en `main`; el cuarto, el de los pernos, pasó al repetirlo, tres de tres.

### Medida de T62 (2026-12-30)

El programa con su propio recorte, sin guiones por medio, y con él apagado, en las escenas de T57 y T63. Cinco máquinas de GitHub:
dos con macOS 26 ARM, dos con macOS 15 ARM y una con macOS 15 Intel, todas con «Apple Software Renderer». Imágenes incompletas,
sumando las cuatro ARM:

| Escena | Sin recorte | Con el recorte del programa |
|---|---|---|
| Talud en perspectiva | 72 de 72 | 0 de 72 |
| Talud de frente | 13 de 72 | 0 de 72 |
| Talud en planta | 7 de 72 | 0 de 72 |
| Cuatro vistas en una imagen | 96 de 96 | 0 de 96 |
| Lámina delante del bloque | 117 de 288 | 0 de 288 |
| Bloque que se sale de la vista, en perspectiva | 48 de 48 | 0 de 48 |
| Segmentos de 4 px (perspectiva, frente y planta) | 144 de 144 | 0 de 144 |
| Lo mismo, con uno elegido (7 px) | 144 de 144 | 0 de 144 |
| Borde del bloque elegido | 0 de 144 | 0 de 144 |
| Modo alámbrico, aristas de 1,5, 3 y 10 px | 49 de 432 | 0 de 432 |
| Contornos sin luz | 39 de 144 | 0 de 144 |

- En la Intel no falta nada, ni con recorte ni sin él, como en las medidas anteriores.
- Cuenta como incompleta la imagen a la que le falta más del 1 % del talud o del bloque, o más del 2 % de una línea. No cuentan
  los textos ni el suavizado de las aristas finas, que en Mac son otros, con recorte y sin él.
- **La misma escena pintada dos veces no es idéntica** en las ARM: con el recorte cambian más de 1 nivel 2 píxeles de 540 000 como
  mucho, y hasta 2700 cambian justo 1.
- Sin medir: un Mac con tarjeta gráfica, y los tiempos en Mac.

### Medida de T61 (2026-12-30)

Un paso de giro con su dibujo, a 1366×768, en el PC de desarrollo y a solas, con unos 5000 triángulos de contexto: la mediana de 30
pasos, la mejor de dos veces. En ms, sin recorte y con él. «De cerca» es acercar la cámara 1,5, 2, 3 o 5 veces: el peor caso.

| Escena | Encuadrada | De cerca, el peor |
|---|---|---|
| 200 bloques (límite 33) | 14 y 16 | 15 y 19 (5 veces) |
| 2000 bloques (límite 67) | 32 y 41 | 39 y 59 (1,5 veces) |
| 2000 bloques y 2000 segmentos | 40 y 44 | 41 y 48 (3 veces) |
| Cuatro vistas, 200 bloques | 25 y 25 | 24 y 27 (3 veces) |
| Cuatro vistas, 2000 bloques | 84 y 105 | 112 y 117 (3 veces) |

- Las cuatro vistas y los 2000 segmentos no tienen límite en la spec. Con 2000 bloques, las cuatro vistas ya pasaban de 67 ms
  sin el recorte.
- Con segmentos y con cuatro vistas, de cerca solo se ha medido a 3 veces.
- En las mismas condiciones los tiempos cambian de una vez a otra hasta un 30 %.

### Medida de T57 (2026-12-29)

Con el recorte del ensayo puesto por un guion entre el programa y VTK, sin tocar el programa. Tres máquinas de GitHub de las
cinco pedidas (macOS 26 ARM, macOS 15 ARM y macOS 15 Intel, una de cada; las otras dos no llegaron a arrancar), todas con
«Apple Software Renderer». Cada imagen se compara con la de Windows sin recorte; se cuenta como incompleta si le falta más del
1 % del talud, o si a través del bloque se ve su interior. Imágenes incompletas:

| Escena | macOS 26 ARM, sin recorte | macOS 15 ARM, sin recorte | Las dos, cortando en el borde | Las dos, 0,25 px por dentro |
|---|---|---|---|---|
| Talud en perspectiva | 18 de 18 | 18 de 18 | 0 de 36 | 0 de 36 |
| Talud de frente | 4 de 18 | 3 de 18 | 0 de 36 | 0 de 36 |
| Talud en planta | 2 de 18 | 1 de 18 | 0 de 36 | 0 de 36 |
| Cuatro vistas en una imagen | 24 de 24 | 24 de 24 | 0 de 48 | 0 de 48 |
| Lámina delante del bloque | 26 de 72 | 26 de 72 | 0 de 144 | 0 de 144 |
| Bloque que se sale de la vista, en perspectiva | 12 de 12 | 12 de 12 | 0 de 24 | 0 de 24 |

- De lado el talud está de canto y no se ve: no dice nada. Un bloque que se sale, de frente y en planta, sale siempre entero.
- El bloque que se sale pierde un triángulo de la cara de delante y se ve hueco (39 % de los píxeles): el fallo no es solo del
  contexto.
- En macOS 15 Intel no falta ninguna cara, ni con recorte ni sin él. Con tan pocas máquinas, parece que falla en las ARM, no solo
  en macOS 26, como apuntaba la tercera medida.
- **Corte elegido: 0,25 px por dentro.** Los dos sirven, pero en el borde una imagen del bloque cambia 552 píxeles entre
  repeticiones; por dentro, como mucho 1 en las caras.
- **Las líneas gruesas también faltan** en las dos máquinas ARM, siempre (12 de 12 imágenes en cada una) y con cualquier corte
  de caras, porque el ensayo no las recorta: de tres segmentos de 4 px, de frente faltan los dos que cruzan la vista de lado
  a lado, y en perspectiva el que sigue por detrás del ojo. En planta no falta ninguno. En Intel y en Windows salen todos. Las
  aristas y contornos de 1,5 px salen, con una arista más tenue en perspectiva. Afecta a lo que se pinta grueso: segmentos
  (pernos) y, por su grosor, quizá las aristas del bloque elegido (4 px), que no se han mirado.
- Sin saber: si recortar las líneas las devuelve (sin ensayar) y qué pasa en un Mac con tarjeta gráfica.

### Medida de T63 (2026-12-29)

Con el ensayo puesto por un guion entre el programa y VTK, sin tocar el programa. Cuatro máquinas de GitHub de las cinco pedidas:
tres con macOS 26 (ARM) y una con macOS 15 Intel; la de macOS 15 ARM no llegó a arrancar. Todas con «Apple Software Renderer».
Cada línea se busca donde la geometría, calculada sin VTK, dice que está; cuenta como incompleta la imagen en la que falta más del
2 % de alguna de las que Windows enseña. Imágenes incompletas, sumando las tres máquinas con macOS 26:

| Escena | Sin recorte | Cortando por fuera | En el borde | 0,25 px por dentro |
|---|---|---|---|---|
| Segmentos de 4 px (perspectiva, frente y planta) | 108 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Lo mismo, con uno elegido (7 px) | 108 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Borde del bloque elegido | 2 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Modo alámbrico, aristas de 1,5 px | 1 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Modo alámbrico, aristas de 3 px | 0 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Modo alámbrico, aristas de 10 px | 36 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |
| Contornos sin luz (perspectiva, frente y planta) | 23 de 108 | 0 de 108 | 0 de 108 | 0 de 108 |

- En la máquina Intel no falta ninguna, ni con recorte ni sin él.
- **El grosor también sale mal hoy**, en las cuatro máquinas: en perspectiva, las aristas de 3 px ocupan cuatro veces lo que en
  Windows, y los segmentos de 4 px, casi el doble en Intel. Con el recorte, entre 0,80 (las de 1,5 px) y 1,08 veces.
- **Corte elegido: por fuera, el del plan.** Entre repeticiones cambian como mucho 2 píxeles; en el borde, 3; por dentro, 61.
- **La arista que comparten el bloque y el talud** sale con el recorte entera del color del bloque, en las cuatro máquinas y en
  Windows. Sin él es de uno o de otro según la cámara, y en Mac a veces a trozos.
- Los contornos sin luz más de cerca no enseñan ninguna línea del talud de frente ni en planta: ahí no dicen nada.
- Sin medir: las líneas en macOS 15 ARM (la medida de T57 sí las vio faltar allí) y un Mac con tarjeta gráfica.
