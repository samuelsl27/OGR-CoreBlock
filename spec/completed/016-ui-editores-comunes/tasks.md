# Tareas 016 — Editores comunes

> Estado: aprobadas por encargo y hechas (2026-12-07), todas seguidas, a petición de la propietaria. La
> propietaria hizo la demostración manual (2026-12-08): la spec está completada.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-002, C-005, C-008, C-009, C-010 y C-012,
las dependencias duras de las tres partes, están hechas; OGR-GUI `v0.2.0` trae lo que se usa.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests son `tests/test_ui_editors_*.py` (se omiten sin el extra `[gui]`), se escriben antes que el
  código y se ven en rojo; no nombran el programa de referencia (regla 9) y restauran idioma, tema y
  portapapeles (regla 5); ningún diálogo se abre con `exec()`.
- Todo texto visible por `tr()` con su español en `ogr_coreblock/ui/i18n/es.py` en la misma tarea.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Datos sin Qt: `Units`, `JointRow`, `ExtraColumn`, `JointProperty`, `BoltProperty`, `Shotcrete`,
  `DistributionValue`, `parse_rows`, CSV del bulón de usuario y la gunita de CSA. — RF-1, RF-4, RF-7,
  RF-10, RF-13, RF-15, RF-17
  - Hecho cuando están en verde: la conversión de 30 000 kPa a MPa y de 240 kN a tonnes; cambiar de modelo
    y volver conserva los parámetros; los defectos de cada tipo de bulón; cada caso límite de pegar; ida y
    vuelta del CSV y su rechazo con una fila o distancias repetidas; 35 MPa → 1,183 MPa.

- [x] **T2** Piezas comunes: `ValueBox`, `EditorDialog`, motivos traducidos, oyente de idioma, menú de
  color; matplotlib en el extra. — RF-1–RF-4, RF-22, RF-23, B6, B8
  - Hecho cuando están en verde: la caja selecciona al entrar, Escape deshace solo el campo, el motivo en
    línea; el diálogo: Apply emite sin cerrar, OK gris con su motivo, Intro en una celda no acepta, Escape
    en una celda solo la cierra, Escape sin editor cierra sin aplicar.

- [x] **T3** Gráfica `Chart`: series, líneas verticales, mensaje sin datos, colores del tema, punto
  decimal, señal del cursor. — RF-11, RF-14, RF-18, RF-19, RF-23
  - Hecho cuando están en verde: lo pintado es lo pedido; el fondo cambia con el tema; sin datos, el
    mensaje; mover el ratón emite la x.

- [x] **T4** Tabla de orientaciones: modelo, columnas (y las del programa), color de la propiedad, desplegable
  al primer clic, añadir, añadir N, borrar, asignar propiedad, copiar y pegar con su informe, acciones con
  su porqué, diálogo. — RF-5–RF-8, RF-22
  - Hecho cuando están en verde: pegar el texto de una hoja en español; el informe de las filas malas;
    el desplegable abierto tras un clic; las acciones en un menú y ninguna gris sin porqué.

- [x] **T5** Editor de distribución: tipo, media, desviación con su porqué, relativos con absolutos, 3σ,
  densidad con límites y media, motivo junto al campo culpable y gráfica vacía, diálogo. — RF-18, RF-19
  - Hecho cuando están en verde: la densidad dibujada contra la uniforme y la normal truncada; 3σ; la
    desviación gris en uniforme; cada código en su campo.

- [x] **T6** Tabla de orientaciones en probabilístico: columnas de distribución de buzamiento y dirección
  (abren el editor de distribución) o de Fisher con desviación o K. — RF-9
  - Hecho cuando están en verde: cada modo enseña sus columnas; el valor de Fisher se edita y se lee; la
    celda de distribución abre el diálogo de T5 y escribe su resumen.

- [x] **T7** Propiedades de junta: lista (añadir, borrar con su porqué, copiar valores a otra, subir, bajar,
  solo las usadas), nombre único, color, modelo, parámetros con su unidad, ondulación, fórmula, aviso de
  cohesión. — RF-10, RF-2, B11
  - Hecho cuando están en verde: los defectos de cada modelo; cambiar y volver conserva; borrar una
    usada o la última se impide con su motivo; copiar valores; nombre repetido no deja aceptar.

- [x] **T8** Gráfica τ–σn y lectura del cursor; páginas del programa; distribución por parámetro y
  correlación c–φ en probabilístico. — RF-11, RF-12
  - Hecho cuando están en verde: la curva de Mohr-Coulomb y de Barton-Bandis contra su fórmula; el rango
    mueve la curva; c y φ instantáneas en el cursor; una página del programa guarda en `extra`; el
    botón de distribución y la correlación salen solo en probabilístico.

- [x] **T9** Propiedades de bulón: tipo con su dibujo, parámetros por tipo, longitud adherida entera,
  aplicación, eficiencia, corte, diagrama con el modo de cada tramo, pestaña de coeficientes de la norma. —
  RF-13, RF-14, RF-16, B11
  - Hecho cuando están en verde: el diagrama del bulón inyectado por defecto contra su fórmula; cada
    casilla y cada tipo cambia el diagrama o lo emitido (regla 7); los coeficientes de anclaje de la
    norma activa.

- [x] **T10** Bulón de usuario (tabla, gráfica, importar y exportar CSV) y gunita (con la ayuda f'c). —
  RF-15, RF-17
  - Hecho cuando están en verde: la tabla dibuja su gráfica; una fila sola no deja aceptar; ida y vuelta
    por archivo; la ayuda pone 1,183 MPa con 35 MPa.

- [x] **T11** Norma de diseño: lista, tabla de coeficientes (solo lectura en las predefinidas), aviso de
  sobredimensionamiento, añadir desde una, editar con validación, borrar, importar (con renombradas) y
  exportar. — RF-20, RF-21
  - Hecho cuando están en verde: las cuatro del Eurocódigo 7 con sus valores; añadir dos veces da «(2)»;
    un factor malo no deja aceptar; ida y vuelta por archivo; un archivo malo dice su motivo.

- [x] **T12** Idioma y tema en vivo, interfaz pública, tiempos: el censo de textos; los editores cambian de
  idioma y de tema sin perder lo editado; `public.py`; la fila de `ui/` en `AGENTS.md`; `TIMED`. — RF-23,
  NFR «Rendimiento»
  - Hecho cuando están en verde: censo vacío y ninguna clave sin traducir; un editor abierto en español y
    oscuro; `tests/test_package.py`; las gráficas < 100 ms y pegar 1000 filas < 1 s.

- [x] **T13** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la lista UX de la spec está marcada
    con capturas en los dos idiomas y temas, la suite entera pasa, la spec y el roadmap dicen su estado
    y, si no queda nada pendiente, la carpeta pasa a `spec/completed/`.

Cambios hechos durante las tareas: en el plan, «Cambios hechos durante las tareas».

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-002, C-005, C-008, C-009, C-010 y C-012 hechas (`spec/completed/`,
«Hecho» en el roadmap); OGR-GUI `v0.2.0` (la etiqueta del extra `[gui]`) trae todo lo que se usa.

Suite entera: `Passed: 1007  Failed: 0  Skipped: 0` en paralelo (1 min 13 s) y en serie (2 min 21 s); con el arreglo de la igualdad de `JointRow` (CI con Python 3.13), `Passed: 1008  Failed: 0  Skipped: 0` en paralelo (1 min 12 s), con los tiempos (antes de la spec, 902; 105
tests nuevos: 98 de los editores, 3 de idioma y tema en `test_ui_texts.py` y 4 de tiempos).
Tiempos medidos (mejor de cinco): curva τ–σn 31 ms, diagrama del bulón 41 ms, densidad 34 ms, pegar 1000
filas 10 ms.

| RF | Test que lo cubre (`tests/`) | Resultado |
|---|---|---|
| RF-1 | `test_ui_editors_model.py::test_units_show_and_take_values_in_the_system_of_the_user`, `…fields.py::test_a_value_box_shows_the_unit_of_the_user_and_gives_internal_values`, `…joint_properties.py::test_each_model_shows_its_parameters_with_the_defaults_of_the_core_and_their_units`, `…bolts.py::test_the_units_of_the_user_are_used_and_the_data_do_not_change`, `…distribution.py::test_the_density_is_shown_in_the_units_of_the_user`, `…orientations.py::test_the_program_adds_its_own_columns_in_the_units_of_the_user` | verde |
| RF-2 | `…fields.py::test_a_value_box_says_why_its_value_is_not_valid`, `…fields.py::test_ok_and_apply_are_grey_with_the_reason_while_a_field_is_bad`, `…joint_properties.py::test_a_bad_parameter_is_said_and_refused`, `…standards.py::test_a_standard_of_the_user_is_edited_and_a_bad_factor_or_name_is_refused_with_its_reason` | verde |
| RF-3 | `…fields.py::test_apply_emits_the_values_without_closing_and_ok_closes`, `…fields.py::test_in_a_table_enter_confirms_the_cell_and_escape_closes_only_the_cell`, `…fields.py::test_a_value_box_selects_its_text_on_entering_and_escape_undoes_only_it`, `…orientations.py::test_the_dialog_applies_the_rows_and_escape_in_a_cell_closes_only_the_cell` | verde |
| RF-4 | `…model.py::test_a_joint_property_keeps_the_parameters_of_every_model`, `…fields.py::test_apply_emits_the_values_without_closing_and_ok_closes`, `…orientations.py::test_the_table_shows_dip_direction_and_the_property_with_its_colour`, los seis `test_the_dialog_…` | verde |
| RF-5 | `…orientations.py::test_the_table_shows_dip_direction_and_the_property_with_its_colour`, `…::test_the_program_adds_its_own_columns_in_the_units_of_the_user` | verde |
| RF-6 | `…orientations.py::test_add_one_row_add_several_and_delete_the_selected`, `…::test_assign_a_property_to_the_selected_rows`, `…::test_copy_gives_the_selected_rows_as_a_spreadsheet_takes_them`, `…::test_pasting_from_a_spreadsheet_overwrites_from_the_current_cell_and_adds_rows`, `…::test_paste_reads_the_clipboard` | verde |
| RF-7 | `…model.py::test_pasting_reports_each_bad_row_and_keeps_the_good_ones` (y los otros tres de pegar), `…orientations.py::test_pasting_from_a_spreadsheet_overwrites_from_the_current_cell_and_adds_rows` | verde |
| RF-8 | `…orientations.py::test_the_property_drop_down_opens_with_one_click` (eventos de ratón reales) | verde |
| RF-9 | `…orientations.py::test_a_deterministic_table_has_no_statistics_and_hides_their_choice`, `…::test_the_distributions_of_dip_and_dip_direction_open_the_distribution_editor`, `…::test_fisher_takes_a_deviation_or_a_k_for_each_row_and_switching_keeps_the_dispersion`, `…::test_the_statistics_of_the_rows_are_kept_when_the_columns_change` | verde |
| RF-10 | `…joint_properties.py`: `test_the_list_shows_each_property_…`, `test_each_model_shows_its_parameters_…`, `test_changing_the_model_and_back_…`, `test_choosing_another_property_…`, `test_name_and_colour_…`, `test_add_delete_move_and_copy_values_…`, `test_the_last_property_cannot_be_deleted`, `test_show_only_used_hides_the_others` | verde |
| RF-11 | `…joint_properties.py`: `test_the_formula_of_the_model_is_shown_with_the_waviness`, `test_the_curve_of_mohr_coulomb_with_waviness_is_its_formula`, `test_the_curve_of_barton_bandis_is_its_formula` (Barton y Choubey 1977), `test_the_range_of_the_chart_moves_the_curve_…`, `test_the_instantaneous_cohesion_and_friction_under_the_cursor`; `…chart.py::test_moving_the_cursor_over_the_chart_says_where_it_is` | verde |
| RF-12 | `…joint_properties.py::test_a_page_of_the_program_keeps_its_data_in_the_property`, `…::test_in_a_probabilistic_analysis_each_parameter_has_its_distribution_and_c_phi_their_correlation` | verde |
| RF-13 | `…bolts.py`: `test_each_type_shows_its_parameters_…`, `test_each_type_draws_its_own_picture`, `test_a_simple_bolt_has_only_its_force_…`, `test_changing_the_type_and_back_…`, `test_every_option_changes_what_is_given`, `test_a_shear_capacity_not_used_is_grey_saying_why` | verde |
| RF-14 | `…bolts.py::test_the_diagram_of_a_grouted_dowel_is_its_formula_with_the_mode_of_each_stretch` (min(B·(L − x), T, P + B·x), spec 008), `…::test_the_diagram_follows_the_length_and_the_data` | verde |
| RF-15 | `…bolts.py`: `test_a_user_defined_bolt_has_a_table_…`, `test_a_table_with_one_row_or_repeated_distances_…`, `test_the_rows_of_the_table_are_added_deleted_edited_and_pasted`, `test_the_table_goes_to_a_csv_file_and_back`, `test_import_and_export_open_file_dialogs_that_do_not_wait`; `…model.py::test_the_table_of_a_user_bolt_goes_to_csv_and_back_…`, `…::test_a_csv_that_cannot_be_read_…` | verde |
| RF-16 | `…bolts.py::test_the_design_factors_tab_shows_the_anchorage_factors_of_the_active_standard` | verde |
| RF-17 | `…shotcrete.py` (los tres), `…model.py::test_shotcrete_shear_strength_from_its_compressive_strength_csa` (35 MPa → 1,183 MPa) | verde |
| RF-18 | `…distribution.py`: `test_the_editor_offers_the_eight_distributions_…`, `test_the_deviation_is_grey_…`, `test_the_absolute_limits_…`, `test_three_sigma_…`, `test_the_density_drawn_is_the_truncated_one_…` (uniforme y normal truncada), `test_a_mean_given_by_the_datum_is_grey_…` | verde |
| RF-19 | `…distribution.py::test_a_bad_distribution_is_said_next_to_its_field_and_the_chart_is_empty`, `…chart.py::test_an_empty_chart_says_why` | verde |
| RF-20 | `…standards.py::test_the_list_has_none_the_predefined_standards_and_those_of_the_user`, `…::test_a_predefined_standard_is_read_only_with_its_factors_and_the_over_design_warning` | verde |
| RF-21 | `…standards.py`: `test_add_from_a_chosen_standard_…`, `test_a_standard_of_the_user_is_edited_…`, `test_delete_a_standard_…`, `test_export_and_import_…_renamed`, `test_import_and_export_open_file_dialogs_…` | verde |
| RF-22 | `…orientations.py::test_commands_without_a_selection_are_grey_saying_why_and_all_are_in_a_menu`, `…joint_properties.py::test_add_delete_move_and_copy_values_with_their_reasons`, `…bolts.py::test_the_list_commands_are_in_a_menu_with_their_reasons`, `…standards.py::test_delete_a_standard_…` (`ogr_ui.testing.menus`) | verde |
| RF-23 | `test_ui_texts.py::test_an_open_editor_changes_language_without_losing_what_was_edited`, `…::test_the_tables_and_reasons_of_the_editors_change_language`, `…::test_an_open_editor_takes_the_new_theme`, `…chart.py::test_the_chart_takes_the_colours_of_the_theme` | verde |
| «Rendimiento» | `test_ui_editors_timing.py` (los cuatro, en `TIMED`) | verde |
| «Idiomas» | `test_ui_texts.py`: censo vacío, cada clave con su español | verde |

Lista UX de la spec, para los siete diálogos (orientaciones, propiedades de junta, bulones, bulón de
usuario, gunita, distribución y norma), mirando las capturas a 1366 × 768 en los dos idiomas y temas
(script en el scratchpad, con el catálogo de Qt como lo instalan los programas):

- [x] La acción está en un menú y en el buscador de órdenes: cada orden es una `QAction` con `fill_menu`
      (ninguna inalcanzable, `ogr_ui.testing.menus`); ponerla en el menú y el buscador del programa es
      del programa (S-003, S-009, S-012, I-004, I-009, I-012).
- [x] Lo deshabilitado dice por qué: órdenes con `gate`; desviación, 3σ, límites, eficiencia, corte,
      longitud adherida, media fija, coeficiente de correlación y normas predefinidas con su tooltip.
- [x] Los colores de las propiedades son los del programa, con su nombre al lado; las gráficas usan la
      paleta de Okabe e Ito con leyenda (el modo de fallo dice su nombre).
- [x] Cada número lleva su unidad (sufijo de la caja, título de la columna o del eje).
- [x] Cambiar un dato redibuja al momento (31–41 ms).
- [x] Las entradas seleccionan al entrar y validan en línea con su motivo.
- [x] Escape cierra solo el editor activo (celda, desplegable, campo con texto sin confirmar); deshacer es
      del programa (RF-4).
- [x] Se lee entero en español e inglés a 1366 × 768 en los dos temas: el mayor mínimo es 1004 × 443
      (bulones en español); ninguna nota ni botón cortados en las capturas finales.
- [x] Ningún nombre del programa de referencia (`tests/test_rule9.py`).
- [x] La lista de OGR-GUI: textos por `tr()` con su español, colores de `theme_color`, sin `exec()`, cabe
      en 1366 × 728, `QDialogButtonBox` con Esc que cierra sin aplicar, cada control mueve lo que se
      devuelve (regla 7), gráficas no modales. «Restaurar» no aplica (los editores no tienen valores de
      fábrica que restaurar más que los de una propiedad nueva).

Criterios de finalización: los RF en verde y la suite entera en verde (hecho); la lista por pieza marcada
con capturas (hecho); la demostración manual de pegar desde una hoja de cálculo y de editar un bulón de
usuario: hecha por la propietaria (2026-12-08). En `main` desde el PR #22, con el arreglo de la igualdad
de `JointRow` que pidió la CI con Python 3.13; llega a los programas con la etiqueta `v0.1.1`.

Veredicto: **completa**. No queda nada pendiente: la carpeta pasa a `spec/completed/`.

## Cambio del 2026-12-15: la primera tecla de una celda y el ángulo máximo de Barton-Bandis

- [x] **T14** Test primero, con eventos reales: en una `JointOrientationTable` mostrada, clic en la dirección de
  buzamiento y «70», «125.5» y «-3» tecla a tecla con `QTest.qWait(20)`; con doble clic y con la tecla de edición (F2; Intro en macOS), el valor
  seleccionado entero. Y las tres cajas con selección aplazada: con una tecla antes de la selección, queda lo
  tecleado; sin tecla, seleccionado. — B8
  - Hecho cuando: los dos tests fallan sin el arreglo («0°» en vez de «70°») y pasan con él.
- [x] **T15** `ui/entry_selection.py`, `EntrySelection`: la selección aplazada que se anula con una tecla en la
  caja o en su línea; la usan `ValueBox`, `AngleBox` (spec 014) y `PercentBox` (spec 015). — B8
  - Hecho cuando: los tests de T14 en verde y la suite entera en verde.
- [x] **T16** `JointPropertiesEditor` y `JointPropertiesDialog` con `max_angle=None`; `set_max_angle` redibuja la
  curva y la última tangente; `max_angle()`; `ValueError` fuera de (0°, 90°). — RF-24
  - Hecho cuando: la curva y la tangente con el tope y sin él coinciden con la forma cerrada y el tope mueve
    el número (regla 7).

### Validación del cambio del 2026-12-15

F `test_ui_editors_fields.py`, O `test_ui_editors_orientations.py`, J `test_ui_editors_joint_properties.py`.

| RF | Tests | Resultado |
|---|---|---|
| B8 (precisado) | O `test_a_cell_opened_by_a_key_keeps_that_key_and_one_opened_otherwise_selects_its_value` (clic: «70°», «125.5°», «-3°»; doble clic y tecla de edición, F2 o Intro en macOS: «125» seleccionado); F `test_a_box_entered_and_typed_at_once_keeps_what_was_typed` (`ValueBox`, `AngleBox`, `PercentBox`); F `test_a_value_box_selects_its_text_on_entering_and_escape_undoes_only_it` (sin cambios) | verde |
| RF-24 | J `test_the_largest_angle_of_barton_bandis_moves_the_curve_and_the_tangent` (curva a 1e-9 con y sin tope; tangente a 100 kPa: τ = 100·tan 70° = 274,75 kPa, cᵢ = 0, φᵢ = 70°; vuelve con None; `ValueError` con 0, 90, NaN y −5; el diálogo lo pasa) | verde |

Suite (2026-12-15), en paralelo con los tests de tiempos: `Passed: 1219  Failed: 0  Skipped: 0`.

Publicado en la `v0.1.10` (2026-12-15, PR #56). Respondido a OGR SupraBlock y OGR InfraBlock en
sus prompts del 2026-12-15.

## Cambio del 2026-12-15 (2): los pedidos abiertos de los dos programas

- [x] **T17** `BoltPropertiesEditor` y `BoltPropertiesDialog` con `application=False`: sin la fila de la
  aplicación ni la nota de pasivo, y pasivas las propiedades que llegan, las editadas y las nuevas;
  `application_shown()`. — RF-25
  - Hecho cuando: con `application=False` todas salen pasivas y la fila no se ve; con `True`, como antes.
- [x] **T18** `ShotcreteProperty` en `model.py`; `ShotcretePropertiesEditor` y `ShotcretePropertiesDialog` sobre
  `PropertyEditor` con el `ShotcreteEditor` como detalle; `ColourButton` en `ogr_coreblock.ui.editors`; los
  nombres en `public.py` y sus textos en español. — RF-26
  - Hecho cuando: editar, añadir, copiar valores y el motivo de un campo inválido van a la propiedad elegida,
    y una usada no se borra con su motivo.
- [x] **T19** `JointOrientationTable`: `set_row_colours` (cuadrado en la cabecera, rol `DecorationRole`),
  la señal `rows_deleted(list)` antes de `changed` y `set_first_number` (cabecera y motivos). — RF-27 a RF-29
  - Hecho cuando: el color, el aviso y el número se ven en la cabecera y en el orden pedidos, y un primer
    número que no es un entero ≥ 1 es `ValueError`.
- [x] **T20** `ogr_coreblock/colours.py` sin Qt con `BLOCK_PALETTE` y `block_colour`; `ui/colours.py` da los
  mismos objetos. — punto 6
  - Hecho cuando: importarlo no carga Qt ni la interfaz, y `tests/test_layers.py` sigue en verde.
- [x] **T21** `ValueBox` guarda el valor interno cargado y lo devuelve mientras enseñe lo que la carga
  enseñó. — RF-30
  - Hecho cuando: 15 m en pies y 3 kPa en ksf vuelven idénticos (el test falla sin el arreglo), y lo
    tecleado vale convertido.
- [x] **T22** Importaciones diferidas: `ui/editors/display.py` con `Units` y `format_cell`; el paquete da sus
  nombres al pedirlos. — punto 8
  - Hecho cuando: importar `ValueBox`, `EditorDialog`, `Units` y `ColourButton` no carga scipy ni matplotlib
    en un proceso limpio.

### Validación del cambio del 2026-12-15 (2)

B `test_ui_editors_bolts.py`, S `test_ui_editors_shotcrete.py`, O `test_ui_editors_orientations.py`,
F `test_ui_editors_fields.py`, C `test_colours.py` y `test_ui_colours.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-25 | B `test_without_the_application_the_row_is_not_shown_and_every_property_is_passive` | verde |
| RF-26 | S `test_the_shotcrete_properties_are_a_list_with_a_name_and_a_colour_and_the_editor_of_the_one_chosen`, `test_a_shotcrete_property_the_support_uses_cannot_be_deleted`, `test_the_dialog_applies_the_shotcrete_properties`, `test_the_colour_button_is_public` | verde |
| RF-27 | O `test_each_row_may_have_a_colour_beside_its_number` | verde |
| RF-28 | O `test_the_rows_deleted_are_told_before_the_change` | verde |
| RF-29 | O `test_the_rows_may_be_numbered_from_another_number` | verde |
| Paleta sin Qt | C `test_the_palette_without_qt_is_that_of_okabe_and_ito`, `test_the_palette_loads_neither_qt_nor_the_interface`, `test_the_interface_gives_the_palette_of_the_core` | verde |
| RF-30 | F `test_a_box_gives_back_the_datum_it_was_given_until_it_is_edited` (falla sin el arreglo: 15,000000001464 m) | verde |
| Importación ligera | F `test_the_box_and_the_dialog_load_neither_the_statistics_nor_the_charts` (0,2 s medido, antes 1,6–2,1 s) | verde |

Publicado en la `v0.1.11` (2026-12-15, PR #58). Respondido en los prompts de OGR InfraBlock y OGR SupraBlock
del 2026-12-15.

## Cambio del 2026-12-16: la lista de la propiedad con el tabulador y los nombres de las normas

- [x] **T23** Test primero, con eventos reales: doble clic en la dirección de buzamiento de la fila 1 y Tab: la
  propiedad en edición con la lista cerrada; Alt+↓ la abre; un clic en otra propiedad la abre como antes; Mayús+Tab
  y Tab otra vez: cerrada. — RF-8 (precisado)
  - Hecho cuando: falla sin el arreglo (la lista abierta tras el Tab) y pasa con él.
- [x] **T24** El delegado anota el aviso de cierre «editar el siguiente / el anterior» y el editor que nace después
  no despliega su lista; la celda en edición pinta solo su fondo y el desplegable rellena el suyo. — RF-8, UX
  - Hecho cuando: el test de T23 y el de la celda en edición (la vista dibujada sin sus hijos: un solo color en
    la celda editada, su cuadrado y su nombre en otra de la misma propiedad, en los dos temas) en verde; sin el
    arreglo, fallan. Con el tema, el desplegable pinta su fondo por la regla de `QComboBox` de la hoja de estilo
    (que apaga `autoFillBackground`); sin tema, porque lo rellena.
- [x] **T25** `DesignStandardEditor`: la lista tan ancha como su nombre más largo (mínimo `LIST_WIDTH`, 220 px) y
  cada nombre en su ayuda, al llenarla, al renombrar y al cambiar la letra o el estilo. — RF-31
  - Hecho cuando: en inglés y en español, con la letra de Windows, cada nombre cabe en el mínimo propio de la
    lista y en la lista del diálogo a su tamaño mínimo, su ayuda es el nombre, el diálogo cabe en 1366 px y un
    nombre de usuario más largo ensancha la lista.

### Validación del cambio del 2026-12-16

O `test_ui_editors_orientations.py`, N `test_ui_editors_standards.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-8 (precisado) | O `test_the_property_reached_with_tab_opens_with_its_list_closed` (falla sin el arreglo: la lista abierta tras el Tab); O `test_the_property_drop_down_opens_with_one_click` (sin cambios) | verde |
| UX: la celda bajo su editor | O `test_the_cell_being_edited_does_not_paint_itself_under_its_editor` (en los temas claro y oscuro de OGR-GUI; falla sin el arreglo: el cuadrado y el nombre debajo) | verde |
| RF-31 | N `test_the_list_of_standards_gives_each_name_whole` (inglés y español con Segoe UI 9 pt; mínimo del diálogo 807 px en inglés y 805 px en español; falla sin el arreglo) | verde |

Suite (2026-12-16), en paralelo con los tests de tiempos: `Passed: 1238  Failed: 8`; los 8 son tests de tiempos
(geometría, regla 9, estereográfica, resistencia, sostenimiento, el redibujo del bulón y el arrastre de la
estereográfica), con el procesador ocupado al 94 % por otros trabajos; ninguno toca lo cambiado. Sin los de
tiempos, `--skip-timed`: todos los demás en verde.

Serie después del PR #65 (`1b64fa9`), con los tests de tiempos: `Passed: 1246  Failed: 0`.

Publicado en la `v0.1.13` (2026-12-16, PR #64, #65 y #67). Respondido a OGR SupraBlock y OGR InfraBlock en
la petición del 2026-12-16 y en el aviso de la `v0.1.13`.

## Cambio del 2026-12-17: columnas y listas que se leen enteras

- [x] **T26** Test primero (`tests/test_ui_editors_columns.py`), con `ogr_ui.testing.columns` y la letra de
  Windows, en inglés y en español y con el tema: las tres tablas sin cortes a su tamaño mínimo; el desplegable de
  la propiedad y cada casilla numérica abiertos, tan anchos como necesitan; la tabla de coeficientes sin barra; un
  nombre largo entero en las tres listas de propiedades y en su ayuda. — RF-32, RF-33
  - Hecho cuando: falla sin el cambio (el desplegable, 88 px de 132; la tabla de coeficientes, con barra; la
    ayuda de la lista) y pasa con él.
- [x] **T27** `fit_columns` en `JointOrientationTable`, `UserBoltTable` y `FactorsTable`, sin `ResizeToContents`,
  `Stretch` ni `resizeColumnsToContents`. El delegado de orientaciones da el mínimo de cada columna con
  `editor_need` (`floors`, rehechos al cambiar las columnas) y pone el desplegable en la celda entera. La tabla de
  coeficientes pide como mínimo el ancho que mide el ajuste, también al mostrarse con el tema. — RF-32
  - Hecho cuando: los tests de T26 de las tablas en verde y pegar 1000 filas por debajo de 1 s.
- [x] **T28** `fit_list` en la lista de `PropertyEditor` (juntas, bulones, gunita) y en la de normas, en lugar del
  ajuste propio de RF-31. — RF-31, RF-33
  - Hecho cuando: el test de las listas de T26 y el de RF-31 en verde.

### Validación del cambio del 2026-12-17

C `test_ui_editors_columns.py`, N `test_ui_editors_standards.py`, T `test_ui_editors_timing.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-32 | C `test_the_table_of_orientations_cuts_nothing_and_the_editors_of_its_cells_show_their_value_whole` (falla sin el cambio: el desplegable de la propiedad, 88 px de 132), `test_the_table_of_a_user_bolt_and_that_of_the_factors_cut_nothing` (falla sin el cambio: la tabla de coeficientes con barra); T `test_pasting_a_thousand_rows_takes_less_than_a_second` | verde |
| RF-33 | C `test_the_lists_of_properties_give_each_name_whole` (falla sin el cambio: la ayuda) | verde |
| RF-31 | N `test_the_list_of_standards_gives_each_name_whole`, ahora con `fit_list` | verde |

Suite (2026-12-17), en paralelo con los tests de tiempos: `Passed: 1250  Failed: 0  Skipped: 0`.

Publicado en la `v0.1.14` (2026-12-17, PR #68). Respondido a OGR-GUI en su aviso de la `v0.2.3` y avisado
a OGR SupraBlock y OGR InfraBlock en el aviso de la `v0.1.14`.

## Cambio del 2026-12-17 (2): a qué se aplica cada coeficiente (RF-34 a RF-36)

Comprobación (regla 10): C-009, C-010 y C-012 siguen hechas; nada nuevo de OGR-GUI; spec y plan del cambio
aprobados por la propietaria el 2026-12-17.

- [x] **T29** Test primero (`tests/test_ui_editors_standards.py`): `FactorsTable` sin `factor_uses` como antes
  (sin línea, ayuda solo en «×»/«÷»); con textos, la ayuda de cada fila es el suyo, la línea `use_note` dice el
  de la fila elegida, una clave sin texto deja la fila sin ayuda y la línea vacía, sin fila el texto de
  «elige»; al cambiar de idioma las funciones se vuelven a llamar. Luego `factor_uses` en `FactorsTable`, su
  `use_note` (nota con ajuste de línea, seleccionable, sin pedir ancho, dos líneas de mínimo) y su
  traducción en `ui/i18n/es_editors.py`. — RF-34, RF-35, RF-36
  - Hecho cuando: los tests nuevos fallan sin el cambio y pasan con él; `test_ui_texts.py` en verde.
  - Hecho el 2026-12-18. Cuatro tests nuevos en `test_ui_editors_standards.py` (sin textos, con textos y una
    clave sin texto, otro idioma, las filas de anclajes), en rojo sin el cambio (`use_note` y `factor_uses` no
    existían). La línea se comprueba puesta en un widget con la tabla, como la pondrá el editor (T30): sin
    padre, Qt la da por oculta. Suite entera: `Passed: 1273  Failed: 0  Skipped: 0` (5 min 17 s).
- [x] **T30** Test primero: `DesignStandardEditor` y `DesignStandardDialog` con `factor_uses` enseñan la línea
  bajo la tabla y la pasan a la tabla; el diálogo con los textos más largos del borrador de OGR SupraBlock,
  en los dos idiomas y con la letra de Windows, no es más ancho que sin ellos y cabe en 1366 × 768;
  `BoltPropertiesEditor` y `BoltPropertiesDialog` igual en su pestaña de coeficientes (`test_ui_editors_bolts.py`,
  las tres filas de anclajes). Luego el argumento en los cuatro y la línea en su disposición. — RF-34, RF-36
  - Hecho cuando: esos tests en verde, los de antes de los dos editores sin tocar y en verde, y la suite
    entera en verde.
  - Hecho el 2026-12-18. Tres tests nuevos en `test_ui_editors_standards.py` (la línea bajo la tabla del
    editor, el idioma por el diálogo vivo, el ancho con el texto más largo del borrador de OGR SupraBlock en los
    dos idiomas: igual que sin textos y dentro de 1366 × 768) y uno en `test_ui_editors_bolts.py`, en rojo sin
    el cambio. **Anomalía previa (regla 6), arreglada porque RF-35 la cubre**: al cambiar de idioma, la tabla de
    la pestaña de coeficientes del editor de bulones se quedaba en el idioma en que se creó («Group»,
    «Anchorage» con la pestaña ya en español): `BoltPropertiesEditor.retranslate` no la retraducía; ahora sí, y el
    test lo comprueba. Suite entera: `Passed: 1277  Failed: 0  Skipped: 0` (1 min 28 s).
- [x] **T31** Validación del cambio — RF-34 a RF-36 y la lista UX (guía de interfaz)
  - Hecho cuando: la tabla RF → test → resultado de este cambio está en este archivo; capturas del diálogo de
    normas y del de bulones con textos, en inglés y en español, temas claro y oscuro, a 1366 × 768, en el
    scratchpad para la propietaria; la suite entera pasa; el roadmap y el `CHANGELOG.md` lo dicen.

### Validación del cambio del 2026-12-17 (2) (2026-12-18)

Dependencias (regla 10): C-009, C-010 y C-012 siguen hechas; nada nuevo de OGR-GUI. U
`tests/test_ui_editors_standards.py`, B `tests/test_ui_editors_bolts.py`, X `tests/test_ui_texts.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-34 | U `test_the_table_tells_what_each_factor_acts_on_in_its_tooltip_and_in_the_line_of_the_chosen_row`, `test_the_rows_of_the_anchorage_tell_what_they_act_on`, `test_the_editor_of_standards_puts_what_each_factor_acts_on_under_its_table`, `test_what_each_factor_acts_on_does_not_widen_the_dialog_of_standards`; B `test_the_design_factors_tab_tells_what_each_anchorage_factor_acts_on` | verde |
| RF-35 | U `test_the_texts_of_what_each_factor_acts_on_are_asked_again_in_another_language`, `test_the_editor_and_the_dialog_of_standards_ask_for_the_texts_again_when_the_language_changes`; B `test_the_design_factors_tab_tells_what_each_anchorage_factor_acts_on` (también la tabla traducida) | verde |
| RF-36 | U `test_without_what_each_factor_acts_on_the_table_is_as_before`, `test_the_table_tells_what_each_factor_acts_on_in_its_tooltip_and_in_the_line_of_the_chosen_row` (clave sin texto), `test_the_editor_of_standards_puts_what_each_factor_acts_on_under_its_table`; B el mismo de arriba (sin `factor_uses`); los tests de antes de los dos editores sin tocar | verde |
| Textos (regla 2) | X el censo de textos sin traducción, vacío | verde |

Lista UX (guía de interfaz), mirando las capturas (ocho: los dos diálogos, en inglés y en español, temas claro y
oscuro, con la letra de Windows, en el scratchpad de la sesión, `capturas/`):

- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro: el diálogo de normas mide 823 × 468
  (inglés) y 847 × 468 (español) a su tamaño mínimo, igual de ancho que sin textos (test); el de bulones, 976 y
  1068 de ancho. La línea del texto más largo (la gunita) se lee entera en dos líneas.
- [x] Ningún nombre del programa de referencia (regla 9): los textos los da el programa; los del núcleo, no.
- [x] Lo deshabilitado dice por qué; colores y estados: sin cambio (la línea es una nota, del color de las demás).
- No aplican: no hay acción nueva de menú, ni número, ni entrada nueva (la línea es de solo lectura,
  seleccionable).

Suite entera (2026-12-18, en paralelo, 11 procesos): `Passed: 1277  Failed: 0  Skipped: 0` (1 min 28 s). La
corrida final, tras escribir el `CHANGELOG.md` y el roadmap (7 procesos, procesador al 56 % por otros trabajos):
`Passed: 1276  Failed: 1`, el de tiempos de la regla 9 (3,25 s para 319 archivos, < 3 s pedido). Ese test va justo
en el límite en este equipo (3,10–3,55 s también en el árbol sin estos cambios, el 2026-12-17; repetido ahora:
3,30, 3,10 y 2,9x s) y no toca nada de este cambio. Veredicto: **completa**.

---

## Cambio del 2026-12-18: el número fuera de rango se queda en el cuadro (RF-37)

Comprobación (regla 10): C-002, C-005, C-008, C-009, C-010 y C-012 siguen hechas; nada nuevo de OGR-GUI.

- [x] **T32** Test primero (`tests/test_ui_editors_fields.py`), con teclas reales: «-20» y salir del cuadro, «150» e
  Intro, en un cuadro de 0°–90° con 4° dentro de un `EditorDialog`; las flechas, la carga, `set_range`, Escape y
  el extremo abierto. Luego `ValueBox`: el rango de Qt a ±`_BIG`, `stepBy` y `stepEnabled` en el dominio,
  `set_internal` que recorta al dominio y no guarda un dato recortado (RF-30). — RF-37, RF-2, B8
  - Hecho cuando: los dos tests nuevos fallan sin el cambio y pasan con él; los de antes de los editores, sin tocar
    y en verde; ningún editor del núcleo lanza una excepción con un número fuera de rango en sus cuadros.
  - Hecho el 2026-12-18. Los dos tests en rojo con el `ValueBox` de la `v0.1.17`. Guion aparte (no versionado):
    ±10⁶, −0,5 y 0 en cada cuadro de los siete diálogos de editores, con cada opción de sus desplegables (764
    escrituras): ninguna excepción; solo avisos de desbordamiento de NumPy con b = 10⁶ en la curva potencial, que
    la gráfica ya trata como curva no válida.

Suite entera (2026-12-18): `Passed: 1280  Failed: 0  Skipped: 0` en paralelo (9 procesos, 1 min 25 s) y en serie
(2 min 50 s), los 35 de tiempos incluidos.

---

## Cambio del 2026-12-20: diálogos que no cambian de tamaño cuando cambia su contenido (RF-38)

Comprobación (regla 10): C-002, C-005, C-008, C-009, C-010 y C-012 siguen hechas; lo nuevo de OGR-GUI
(`SteadyScrollArea`, `hold_buttons`) lo trae su `v0.2.6`, que fija el extra `[gui]` desde este cambio (T33).

- [x] **T33** El extra `[gui]` a `ogr-gui` `v0.2.6` (`pyproject.toml`, los dos README) y el `.venv` reinstalado desde
  la etiqueta. — RF-38 (dependencia)
  - Hecho cuando: la suite entera en verde con la `v0.2.6`, sin otro cambio.
  - Hecho el 2026-12-20: 1248 pasados, 0 fallos, sin los de tiempos.
- [x] **T34** Test primero (`tests/test_ui_editors_steady.py`, el criterio de OGR SupraBlock): los siete diálogos del
  núcleo, en inglés y en español, al tamaño de apertura y encogidos; abren enteros y de 480 × 320 px como poco; el
  motivo no mueve OK; la fila de 600 px; el contenido más alto que la pantalla; el tamaño que da el usuario. Luego
  `EditorDialog` con `hold_buttons(self, editor, QSize(480, 320), reserve=self.reason_label)` y sin
  `open_at_content_size`. — RF-38
  - Hecho cuando: los tests fallan sin el cambio y pasan con él; los de antes de los editores, sin tocar y en verde.
  - Hecho el 2026-12-20. Sin el cambio fallaban seis de ocho: «Propiedades de junta» +140 px de alto encogido con
    «Power curve», «Grouted dowel» +15 px de ancho al tamaño de apertura, el motivo +164 px, la fila de 600 px y el
    contenido más alto que la pantalla. El de «Propiedades de junta» tan ancha como tras enseñar sus pestañas y el del
    tamaño que da el usuario ya pasaban: quedan para que no vuelva.

### Validación del cambio del 2026-12-20

S `test_ui_editors_steady.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-38 | S `test_no_dialog_changes_its_size_nor_moves_ok_through_its_options`, `test_no_dialog_changes_its_size_nor_moves_ok_in_spanish` | pasa |
| RF-38 | S `test_every_dialog_opens_whole_at_least_480_by_320_and_cannot_be_made_smaller`, `test_joint_properties_open_as_wide_as_after_showing_every_tab`, `test_the_size_the_user_gives_is_kept_through_the_options` | pasa |
| RF-38, RF-2 | S `test_the_reason_of_a_bad_datum_leaves_the_buttons_where_they_were` | pasa |
| RF-38 | S `test_a_content_that_no_longer_fits_scrolls_and_the_buttons_stay`, `test_a_content_taller_than_the_screen_opens_inside_it_with_a_scroll_bar` | pasa |

Fuera de este cambio, como dice la spec: el mínimo de `JointPropertiesEditor` antes de enseñarse.

Publicado en la `v0.1.22` (2026-12-20, PR #82 y #83).

## Cambio del 2026-12-23: la fila de la estadística en su sitio y la eficiencia en español (RF-39, RF-40)

Comprobación (regla 10): C-008 y C-010 siguen hechas; nada nuevo de OGR-GUI.

- [x] **T35** `_show_statistics` apaga en vez de esconder, con su motivo; el test que pedía esconderla, cambiado a
  propósito. — RF-39
- [x] **T36** Las dos traducciones; sus claves fuera de `SAME_IN_SPANISH`. — RF-40
  - Hechas el 2026-12-23.

### Validación del cambio del 2026-12-23

O `test_ui_editors_orientations.py`, T `test_ui_texts.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-39 | O `test_the_choice_of_the_statistics_is_always_there_and_grey_with_its_reason`, `test_the_table_is_at_the_same_height_with_every_statistics` | verde |
| RF-40 | T `test_every_key_has_its_spanish_and_none_is_left_in_english` | verde |
