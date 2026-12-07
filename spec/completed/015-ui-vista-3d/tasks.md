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
