# Tareas 014 — Widget de estereográfica

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-003, la dependencia dura, está hecha; no
hay blandas; OGR-GUI `v0.2.0` trae lo que se usa.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests son `tests/test_ui_*.py` (se omiten sin el extra `[gui]`), se escriben antes que el código
  y se ven en rojo; no nombran el programa de referencia (regla 9) y restauran idioma, tema y
  portapapeles (regla 5).
- Todo texto visible por `tr()` con su español en `ogr_coreblock/ui/i18n/es.py` en la misma tarea.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Traducciones y colores: `ogr_coreblock/ui/i18n/` registrado al importar `ogr_coreblock.ui`;
  `ogr_coreblock/ui/colours.py` con el color de rotura por tema y el contraste de WCAG. — RF-16, RF-17
  - Hecho cuando están en verde: el registro no cambia ninguna traducción de OGR-GUI; el contraste de
    blanco y negro es 21 y el del color de rotura con `canvas_bg` ≥ 3 en los dos temas.

- [x] **T2** Modelo: los tipos de datos, `StereonetData` y `StereonetOptions` con su validación,
  valores por defecto y diccionario. — RF-8, RF-9 (diccionario), RF-20
  - Hecho cuando están en verde: cada `ValueError` (orientación, ángulo, estilo, símbolo, trazo, clave
    repetida, plano inexistente); las opciones por defecto de RF-8; ida y vuelta por diccionario y uno
    antiguo con claves de menos y de más.

- [x] **T3** Escena: `build_scene` (planos, anclas y marcas, polos con familia, intersecciones, líneas
  y trazos, conos y conos de fricción, nubes, rejillas) contra la spec 003. — RF-2–RF-4, RF-7 (rejilla),
  NFR «Exactitud»
  - Hecho cuando están en verde: cada elemento igual a la función de la spec 003 a 1e-12; el polo de
    45/125 a tan 22,5° hacia 305°; plano horizontal y vertical; hemisferio superior; paralelos sin
    dibujar; nube con muestras malas; cada opción de la escena la mueve (regla 7).

- [x] **T4** Edición y texto sin Qt: polo y círculo arrastrados, paso de 1° y sin paso, más allá del
  borde, igual área más allá de √2; texto de estado. — RF-10, RF-11 (reglas)
  - Hecho cuando están en verde: los casos de la tabla de «Validación numérica» del plan para el
    arrastre; α que redondea a 360 da 0; el texto en inglés con el nombre del elemento.

- [x] **T5** Etiquetas: `place_labels` con ocho posiciones, nombre solo y ocultas. — RF-2, RF-3, casos
  límite
  - Hecho cuando están en verde: ningún par de rectángulos se toca en 30 planos casi iguales; a 200 px
    se abrevian u ocultan; ninguna tapa un obstáculo.

- [x] **T6** Lienzo: disposición (red, leyenda a un lado, sin sitio), transformación píxel ↔ disco,
  `render` con red, marcas, letras, rótulo de proyección, elementos, roturas, etiquetas y estado vacío.
  — RF-1–RF-5, RF-21, RF-16 (colores)
  - Hecho cuando están en verde: la ida y vuelta a 1e-9 px; los píxeles del fondo de cada tema y del
    color de rotura con «Show failures»; el estado vacío; las letras en español.

- [x] **T7** Leyenda: planos con roturas y unidades, familias, símbolos; arrastrarla; sin sitio. — RF-6
  - Hecho cuando están en verde: al abrirse no se solapa con la red; se mueve con el ratón; a 200 px no
    se dibuja; sus filas son las de los datos.

- [x] **T8** Ratón y teclado en el lienzo: arrastre de polo y de círculo, Ctrl, señales, Escape dentro
  de un diálogo, clic, texto de estado al moverse y al salir. — RF-10, RF-11, RF-13, RF-14
  - Hecho cuando están en verde: el plano arrastrado y sus intersecciones se mueven; `plane_edited` una
    vez al soltar; Escape restaura y el diálogo sigue abierto, y sin arrastre lo cierra; `item_clicked`
    con la clave; un plano no editable no se mueve.

- [x] **T9** Widget, acciones y menú: `StereonetWidget` con lienzo, `actions()`, `fill_menu`, menú
  contextual, opciones que se emiten, «Show failures» con su porqué. — RF-7, RF-9, RF-18, RF-19
  - Hecho cuando están en verde: cada acción cambia su opción y emite `options_changed`; todas en el
    menú de una ventana (`ogr_ui.testing.menus`) y ninguna gris sin porqué; el menú contextual no
    bloquea.

- [x] **T10** Campos: panel de planos editables, sincronía con el arrastre, selección al entrar,
  Escape, emisión. — RF-12, B8
  - Hecho cuando están en verde: un campo mueve el plano y emite; el arrastre actualiza el campo sin
    emitir dos veces; Escape en un campo cambiado lo devuelve y no cierra el diálogo.

- [x] **T11** Diálogo de opciones no modal: grupos, eje personalizado con su porqué, aplicar, por
  defecto. — RF-7, RF-8
  - Hecho cuando están en verde: abre con `show()`; Apply y OK cambian las opciones del widget; Restore
    Defaults vuelve a las de RF-8; trend y plunge grises con motivo salvo en la personalizada.

- [x] **T12** Salida: `render_image`, `save_image` (PNG y SVG) y `copy_to_clipboard`. — RF-15
  - Hecho cuando están en verde: el PNG tiene el tamaño y los puntos por pulgada pedidos y la leyenda;
    el SVG es un SVG con su tamaño; el portapapeles tiene la imagen; otra extensión, `ValueError`.

- [x] **T13** Idioma y tema: censo de textos, claves traducidas, cambio de idioma y de tema en vivo. —
  RF-16, RF-17
  - Hecho cuando están en verde: el censo vacío y ninguna clave sin traducir; al cambiar a español las
    acciones dicen su texto en español; al cambiar de tema el lienzo pide redibujar y pinta el fondo
    nuevo.

- [x] **T14** Rendimiento e interfaz pública: los dos tests de `TIMED`; `public.py` y el test que salta
  `ui` sin el extra; la fila de `ui/` en `AGENTS.md`. — NFR «Rendimiento», RF-18
  - Hecho cuando están en verde los dos tiempos y `tests/test_package.py`.

- [x] **T15** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la lista UX de la spec está marcada
    con capturas en los dos idiomas y temas, la suite entera pasa, la spec y el roadmap dicen «Hecho» y
    la carpeta pasa a `spec/completed/`.

Cambios hechos durante las tareas (la spec no cambia; el plan lo recoge):

- T6: la leyenda se pone a un lado solo si cabe entera allí (con las fuentes de sustitución de Qt sin
  pantalla mide 652 px y salía encima de la red).
- T13: un widget borrado por Qt mientras Python lo tenía paraba el cambio de idioma de los demás
  (OGR-GUI deja de llamar a los oyentes en el primero que falla); se salta (test propio).
- T15: en las capturas a 220 px el rótulo de la proyección tapaba la «S» y el borde (la red deja ahora
  una franja abajo para él) y una etiqueta podía tapar un polo (los símbolos son obstáculos de las
  etiquetas, y la etiqueta se separa de su ancla más que el símbolo). Un test para cada uno.

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-003 hecha (`spec/completed/`, «Hecho» en el roadmap); OGR-GUI `v0.2.0`
(la etiqueta del extra `[gui]`) trae todo lo que se usa.
Suite entera: `Passed: 819  Failed: 0  Skipped: 0`, en paralelo y en serie (antes de la spec, 750).

Archivos de test (todos `tests/test_ui_*.py`): M = `stereonet_model`, Sc = `stereonet_scene`,
C = `stereonet_canvas`, E = `stereonet_edit`, W = `stereonet_widget`, O = `stereonet_output`,
T = `texts`, Co = `colours`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | C `test_the_net_has_its_border_letters_and_caption`, `test_in_spanish_west_is_o`, `test_pixels_and_disc_go_and_come_back`, `test_in_a_small_net_the_caption_has_its_own_strip_below_the_net` | verde |
| RF-2 | Sc `test_every_element_is_where_spec_003_puts_it`, `test_the_dip_mark_points_to_the_centre`, `test_a_horizontal_and_a_vertical_plane`, `test_the_labels_say_the_name_and_the_orientation`; C `test_planes_and_named_lines_have_their_labels` | verde |
| RF-3 | Sc `test_every_element_is_where_spec_003_puts_it` (polos, intersecciones, líneas y trazos), `test_the_poles_of_a_set_are_filled_with_its_colour_and_failures_are_marked`, `test_a_cloud_leaves_out_its_bad_samples`, `test_an_unchanged_part_is_kept_when_a_plane_moves`; C `test_a_pole_is_filled_with_the_colour_of_its_set` | verde |
| RF-4 | Sc `test_every_element_is_where_spec_003_puts_it` (conos); M `test_the_friction_cones_are_cones_about_the_vertical` | verde |
| RF-5 | C `test_the_background_and_the_failures_take_the_colours_of_the_theme`, `test_the_legend_says_the_planes_their_failures_sets_and_symbols` (el anillo en «Symbols») | verde |
| RF-6 | C `test_the_legend_opens_beside_the_net_without_covering_it`, `test_in_a_small_net_the_legend_is_not_drawn`, `test_the_legend_says_the_planes_their_failures_sets_and_symbols`; E `test_the_legend_moves_when_dragged`; O `test_the_png_has_the_size_and_the_resolution_asked_and_the_legend` | verde |
| RF-7 | W `test_each_command_changes_its_option_redraws_and_says_so`, `test_the_context_menu_has_the_same_commands_and_does_not_wait`, `test_the_options_dialog_is_not_modal_and_applies_its_options`, `test_restore_defaults_and_the_axis_only_for_the_custom_grid`; Sc `test_the_grids_are_the_nets_of_spec_003` | verde |
| RF-8 | M `test_the_options_by_default_are_those_of_the_reference_programs`; W `test_the_checks_of_the_commands_follow_the_options`, `test_restore_defaults_and_the_axis_only_for_the_custom_grid` | verde |
| RF-9 | W `test_each_command_changes_its_option_redraws_and_says_so`; M `test_the_options_go_to_a_dictionary_and_back` | verde |
| RF-10 | Sc `test_the_status_text_reads_the_cursor_as_a_plane_and_as_a_line`; E `test_the_status_text_follows_the_cursor_and_is_empty_outside`, `test_dragging_a_pole_moves_its_plane_and_its_intersections_by_degrees` | verde |
| RF-11 | Sc `test_dragging_a_pole_gives_the_plane_of_the_pole_under_the_cursor`, `test_a_pole_dragged_past_the_border_goes_to_the_other_side`, `test_dragging_a_great_circle_turns_the_plane_the_least_to_the_cursor`; E `test_dragging_a_pole_moves_its_plane_and_its_intersections_by_degrees`, `test_with_ctrl_the_drag_has_no_step`, `test_dragging_the_great_circle_puts_it_through_the_cursor`, `test_a_plane_that_is_not_editable_does_not_move_and_a_click_sends_the_key` | verde |
| RF-12 | W `test_the_fields_show_the_editable_planes_and_move_them`, `test_a_drag_updates_the_fields_without_sending_twice`, `test_a_field_selects_its_text_on_entering_and_escape_undoes_only_the_field` | verde |
| RF-13 | E `test_escape_puts_the_plane_back_and_leaves_the_dialog_open` | verde |
| RF-14 | E `test_a_plane_that_is_not_editable_does_not_move_and_a_click_sends_the_key`; C `test_what_is_hit_is_where_spec_003_puts_it` | verde |
| RF-15 | O `test_the_png_has_the_size_and_the_resolution_asked_and_the_legend`, `test_the_svg_is_an_svg_of_the_size_asked_with_the_texts`, `test_another_extension_is_a_value_error`; W `test_copy_puts_the_net_on_the_clipboard` | verde |
| RF-16 | Co `test_the_contrast_ratio_is_that_of_wcag`, `test_the_failure_colour_stands_out_on_the_background_of_each_theme`; C `test_the_background_and_the_failures_take_the_colours_of_the_theme`; T `test_changing_the_theme_repaints_with_the_background_of_the_new_theme` | verde |
| RF-17 | T `test_importing_the_interface_registers_its_spanish_without_changing_ogr_gui`, `test_no_visible_text_is_outside_tr`, `test_every_key_has_its_spanish_and_none_is_left_in_english`, `test_changing_the_language_says_the_commands_and_the_dialog_in_it`, `test_a_widget_already_deleted_does_not_stop_the_others_from_changing_language`; C `test_in_spanish_west_is_o` | verde |
| RF-18 | W `test_every_command_can_be_put_in_the_menu_bar_of_the_program`, `test_the_context_menu_has_the_same_commands_and_does_not_wait`; `test_package.py` (las entradas de `public.py`) | verde |
| RF-19 | W `test_every_command_can_be_put_in_the_menu_bar_of_the_program`, `test_restore_defaults_and_the_axis_only_for_the_custom_grid`; C `test_the_background_and_the_failures_take_the_colours_of_the_theme` (sin cálculo, sin anillo) | verde |
| RF-20 | M `test_each_bad_value_of_a_plane_is_a_value_error_that_names_it`, `test_lines_cones_and_intersections_are_checked_too`, `test_the_data_checks_its_keys_and_the_planes_of_its_intersections`, `test_a_cloud_keeps_its_samples_as_arrays`; Sc `test_a_cloud_leaves_out_its_bad_samples`, `test_the_parallel_planes_have_no_intersection` | verde |
| RF-21 | C `test_an_empty_net_says_what_to_do` | verde |
| «Exactitud» | Sc `test_every_element_is_where_spec_003_puts_it` (1e-12 en el disco), `test_the_pole_of_45_125_in_equal_angle`; C `test_pixels_and_disc_go_and_come_back` (1e-12), `test_what_is_hit_is_where_spec_003_puts_it` | verde |
| «Rendimiento» | O (en `TIMED`) `test_twenty_planes_fifty_intersections_and_ten_thousand_poles_in_less_than_a_tenth_of_a_second` (≈ 25 ms), `test_a_drag_with_twenty_planes_runs_at_thirty_images_a_second_or_more` (≈ 0,5 s los 30 pasos) | verde |
| Regla 7 | Sc `test_each_option_of_the_scene_moves_it`; C `test_each_option_and_field_that_is_drawn_changes_the_picture` | verde |

Capturas (scratchpad de la sesión, `QT_QPA_FONTDIR=C:/Windows/Fonts`, 1366×768, en inglés y español y en
los temas claro y oscuro): la ventana con la red, la leyenda, los campos, el menú del programa y la
barra de estado; el diálogo de opciones; el menú contextual; la red en un diálogo de 220 px. Las dos
cosas que se vieron mal están arregladas (ver arriba).

Demostración manual con pantalla de la edición por arrastre y por campos: hecha por la propietaria
(2026-12-07). No queda nada pendiente: la carpeta pasa a `spec/completed/`.

---

## Cambio del 2026-12-18: un halo detrás de los rótulos (RF-22)

Comprobación (regla 10): C-003 sigue hecha; nada nuevo de OGR-GUI.

- [x] **T16** Test primero (`tests/test_ui_stereonet_canvas.py`): diez planos cercanos del mismo color a 800 × 800
  px, en los dos temas, con la letra de Windows; los píxeles a un paso de las letras por los que pasa un círculo en
  la misma red sin rótulos son del fondo. Luego el halo en `StereonetCanvas._draw_labels` (`HALO`, 2,5 px), con el
  rótulo en un píxel entero. — RF-22
  - Hecho cuando: el test falla sin el halo y pasa con él; los tests de antes de la red, sin tocar y en verde (el
    SVG sigue teniendo los rótulos como texto).
  - Hecho el 2026-12-18. Sin el halo, los 247 píxeles del tema claro y los 230 del oscuro son del color del
    círculo. Con 2 px quedaban 8 junto a las letras (el redondeo vertical de la letra); con 2,5 px, ninguno.

Suite entera (2026-12-18): `Passed: 1280  Failed: 0  Skipped: 0` en paralelo (9 procesos, 1 min 25 s) y en serie
(2 min 50 s), los 35 de tiempos incluidos.

---

## Cambio del 2026-12-25: forma y tamaño de los símbolos (RF-23 a RF-25)

Comprobación (regla 10): C-003 sigue hecha; nada nuevo de OGR-GUI. Tests en `tests/test_ui_stereonet_symbols.py`.

- [x] **T17** Los cuatro campos, su comprobación y su diccionario. — RF-23, RF-25
- [x] **T18** El dibujo, la leyenda, el anillo, el clic y los rótulos con lo elegido. — RF-23, RF-24
- [x] **T19** El grupo «Symbols» del diálogo, con su español. — RF-25
  - Hecho cuando: los tests nuevos fallan sin el cambio y pasan con él; los de antes de la red, sin tocar y en verde;
    la imagen por defecto, idéntica a la de la `v0.1.29`.
  - Hechas el 2026-12-25. Los 11 tests nuevos fallan con el paquete de la `v0.1.29`.

### Validación del cambio del 2026-12-25

Y `test_ui_stereonet_symbols.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-23 | Y `test_the_painted_area_is_that_of_the_shape_and_the_size_chosen`, `test_each_symbol_and_size_changes_the_net_and_the_legend`, `test_the_symbol_chosen_wins_over_that_of_each_intersection_and_automatic_leaves_it`, `test_a_pole_without_inside_takes_the_colour_of_its_set` | verde |
| RF-24 | Y `test_the_ring_of_a_failure_goes_round_the_whole_symbol`, `test_a_click_anywhere_on_a_large_symbol_finds_it`, `test_no_label_covers_a_large_symbol_nor_is_lost_because_of_it`, `test_the_legend_makes_room_for_a_large_symbol` | verde |
| RF-25 | Y `test_the_symbols_by_default_are_those_of_before_and_older_options_are_read`, `test_a_symbol_or_a_size_that_is_not_one_is_a_value_error_that_names_it`, `test_the_dialog_chooses_the_symbols_and_says_them_in_spanish` | verde |

Por defecto, comparado a mano con el paquete de la `v0.1.29`: dos redes, en tres tamaños y con dos juegos de opciones de
antes, dan la misma imagen byte a byte y la misma respuesta al clic en una rejilla de puntos.

Suites (2026-12-25, con el procesador ocupado entre el 75 y el 100 % por otros trabajos):

- **Este repositorio**, entera y en paralelo: 1370 pasados y 1 fallo, el tiempo de la regla 9 (3,20 s, con 3 s de tope), que
  ya fallaba al publicar la `v0.1.29`. En la pasada anterior falló también un tiempo de la spec 004 (37 ms, con 35 de tope).
  Tiempo de procesador de la regla 9, medido a solas: de 2,8 a 3,0 s en la rama y de 2,7 a 3,2 s en `main`.
- **OGR SupraBlock** en `9d76cee`, con este árbol (`--dev-core`, sin tiempos, en una copia aparte): 1844 pasados, 0 fallos.
- **OGR InfraBlock** en `f069658`, igual: 1587 pasados y 3 fallos, los tres también con el núcleo de `main`: un test que espera
  que no se lean las juntas de la versión 7 (se leen desde la `v0.1.28`; el programa fija la `v0.1.27`) y dos que comparan la
  versión del programa con la instalada en su entorno.

Publicado en la `v0.1.30` (2026-12-25), con `ogr-gui` `v0.2.11`; sus suites, en `CHANGELOG.md`.
