# Tareas 011 — Importación de juntas

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-002 y C-010, las dependencias duras,
están hechas; no hay blandas.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_io_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea; los cálculos, con su
  ejemplo de un caso.
- Cada función pública tiene un docstring con la referencia de sus fórmulas y las unidades.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos y tipos: `Code` gana 95–104; `TraverseKind`, `DEFAULT_CONE_LEVELS`,
  `DEFAULT_MIN_BIAS`, `SetStatisticsResult`, `WeightResult` en `statistics`; el subpaquete
  `ogr_coreblock/io/` con `JointSource`, `OrientationFormat`, `JointSet`, `UserPlane`, `RowIssue`,
  `ImportSummary`, `JointImportError` y `JointImport` (sin métodos aún); sus entradas en `public.py`;
  la fila de `statistics/` en `AGENTS.md`. — RF-11, RF-15 (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los diez valores nuevos; los
    enums sin valor 0; los campos de los resultados y de los tipos son los del plan; `test_layers`
    sigue en verde con `io`.

- [x] **T2** `set_statistics`: media alineada por el eje principal, N, Σw, R̄, R, K, desviación y
  conos. — RF-8, RF-9, RF-15
  - Hecho cuando están en verde: la media de 10 planos del manual de verificación a 1e-4°; polos casi
    horizontales a los dos lados; K = (N − 1)/(N − R) a mano y con pesos normalizados; los conos con
    las fórmulas cerradas (K = 2 y 50) a 1e-10; N = 1 (NaN, válido), polos iguales (∞ y 0), sin polos
    (`NOT_ENOUGH_VALUES`); cantidad 0 no cuenta y no se comprueba; los niveles mueven los conos
    (regla 7) y uno fuera de (0, 1) da `PROBABILITY_INVALID`; cantidad y peso malos con su código; K
    de 10⁴ muestras de Fisher con K = 20 a ±5 %.

- [x] **T3** `terzaghi_weights`. — RF-10, RF-15
  - Hecho cuando están en verde: tres polos y una línea a mano; un tramo plano a mano; el ángulo
    mínimo limita el peso y lo mueve (regla 7); tipo de tramo, ángulo mínimo y orientaciones malas con
    su código; el lote, en `tests/test_io_batches.py` y `test_statistics_batches`.

- [x] **T4** El texto de datos: ajustes, tramos, columnas y filas; formatos global y de tramo,
  declinación, normalización, cantidad, tramo, familia; filas omitidas y avisos. — RF-1 (texto), RF-2,
  RF-3, RF-6, RF-10 (pesos de cada polo), RF-14 (filas de tramos que no se importan)
  - Hecho cuando están en verde, con textos sintéticos: los tres formatos globales dan el mismo plano;
    el formato de un tramo manda sobre el global; la declinación se suma a datos y tramos; un valor
    fuera de rango se normaliza con aviso; cantidad 0 y no entera; sin familia es 0; cada motivo de
    RF-6 con su línea y su código; un tramo de testigo orientado, de sondeo curvo y de clinorregla
    omite sus filas; los pesos de Terzaghi de cada polo.

- [x] **T5** El texto de vistas y el ZIP: familias y nombres, planos de usuario, varias vistas, el
  ZIP en memoria y sus límites, `views` aparte, `declination` y `min_bias` del programa, errores de
  RF-7. — RF-1, RF-3, RF-4, RF-7, RF-14
  - Hecho cuando están en verde, con archivos sintéticos: el ZIP con datos y vistas, el texto de datos
    solo, las vistas aparte; familias con nombre y sin él, y la que solo está en la columna; el plano
    de usuario sin declinación; aviso con varias vistas; cada motivo de `JointImportError` con lo que
    encontró (tipo, versión, formato, ZIP inseguro, demasiado grande, sin datos); la declinación y el
    ángulo mínimo dados por el programa mueven el resultado (regla 7).

- [x] **T6** `JointImport.set_statistics`, `without_duplicates` y `summary`; `not_imported`. — RF-11,
  RF-12, RF-13, RF-14
  - Hecho cuando están en verde: las estadísticas de cada familia con y sin pesos son las de
    `set_statistics` con sus polos; los duplicados se quitan y se cuentan, y el original no cambia; el
    resumen cuenta familias, polos, medidas, planos de usuario, omitidas y avisos, dice la declinación
    y las claves de lo que no se importa (columnas extra, ventanas, filtros, vistas, herramientas,
    informe, imágenes, tramos de testigo).

- [x] **T7** `read_joint_csv` (`JointImport.from_csv`; `OrientationFormat.STRIKE_LEFT` para el CSV). — RF-5, RF-6
  - Hecho cuando están en verde: cabeceras en inglés y en español; dip/dip direction, rumbo con las dos
    reglas y trend/plunge; coma, punto y coma y tabulador; coma decimal; BOM; filas vacías; sin
    cabecera con `orientation`; familias por nombre; cantidad; declinación; filas malas con su línea y
    código; columnas que no se reconocen en `not_imported`; sin columnas de orientación,
    `csv_columns_unknown`.

- [x] **T8** Validación con los archivos de muestra. — RF-1–RF-4, RF-8–RF-10 (NFR «Validación
  numérica»)
  - Hecho cuando están en verde (u omitidos con su motivo si no están los archivos): los cinco
    archivos con familias como sus informes; los dos sin familias por su media global; el tutorial de
    importación de túneles con su diferencia de 0,5° explicada; el plano de usuario del tutorial de
    análisis de rasgos; los ejemplos con testigos orientados omiten sus filas con su código.

- [x] **T9** Rendimiento y lotes: 10⁴ polos leídos y sus estadísticas en menos de 1 s (en `TIMED`); el
  lote vacío y el caso inválido de los dos cálculos. — RF-15, «Rendimiento»
  - Hecho cuando están en verde `tests/test_io_batches.py` y la suite entera.

- [x] **T10** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la suite entera pasa, la spec y el
    roadmap dicen «Hecho» y la carpeta pasa a `spec/completed/`.

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-002 y C-010 hechas (`spec/completed/`, «Hecho» en el roadmap).
Suite entera: `Passed: 678  Failed: 0  Skipped: 0`, en paralelo y en serie. Los archivos de muestra
estaban todos (ningún test de validación omitido).

Archivos de test: S = `test_statistics_sets.py`, E = `test_io_stereonet.py`, C = `test_io_table.py`,
V = `test_io_validation.py`, B = `test_io_batches.py`, L = `test_statistics_batches.py`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | E `test_a_data_text_alone_is_read_with_its_settings`, `test_an_archive_with_its_data_and_its_views` (miembros con cualquier nombre), `test_a_data_text_with_its_views_given_apart`, `test_the_views_given_apart_replace_those_of_the_archive`; V los siete archivos de muestra | verde |
| RF-2 | E `test_the_three_global_formats_give_the_same_plane`, `test_the_declination_is_added_to_every_azimuth`, `test_an_orientation_out_of_its_range_is_normalised_with_a_notice`, `test_a_traverse_data_format_overrides_the_global_one_and_weights_its_poles`; V `test_the_tutorial_of_sets_with_windows` (formatos mixtos, −5,5°), `test_the_example_of_joint_spacing` (53,9°), `test_the_files_without_sets_by_their_global_mean` (trend/plunge) | verde |
| RF-3 | E `test_the_quantity_the_traverse_and_the_set_columns`, `test_a_set_that_is_not_a_whole_number_leaves_the_pole_without_set_with_a_notice`, `test_an_archive_with_its_data_and_its_views`, `test_a_data_text_with_its_views_given_apart`, `test_only_the_first_view_state_is_read_and_the_others_are_said`; V `test_the_tutorial_of_multiple_joint_sets_of_the_slope_program` (nombres) | verde |
| RF-4 | E `test_an_archive_with_its_data_and_its_views` (sin declinación); V `test_the_tutorial_of_feature_analysis_and_its_user_plane` | verde |
| RF-5 | C `test_english_headers_with_commas`, `test_spanish_headers_semicolons_decimal_comma_bom_and_empty_rows`, `test_tabs_and_the_three_orientation_columns`, `test_the_strike_rule_moves_the_plane` (regla 7), `test_without_header_the_orientation_is_given`, `test_the_declination_is_added` | verde |
| RF-6 | E `test_unreadable_rows_are_skipped_with_their_line_and_code`; C `test_bad_rows_are_skipped_with_their_line_and_code_and_out_of_range_ones_noted`, `test_spanish_headers_semicolons_decimal_comma_bom_and_empty_rows` (filas vacías) | verde |
| RF-7 | E `test_a_file_that_is_not_read_says_why_and_what_it_found`, `test_an_unsafe_or_too_large_archive_is_refused_without_reading_it`; C `test_unknown_columns_are_said_and_without_orientation_nothing_is_read` | verde |
| RF-8 | S `test_the_mean_of_the_verification_problem`, `test_poles_near_the_horizontal_on_both_sides_are_brought_to_one_hemisphere`, `test_a_quantity_counts_the_pole_that_many_times`; V los cinco archivos con familias | verde |
| RF-9 | S `test_k_r_and_the_deviation_by_hand`, `test_the_cones_are_the_quantiles_of_fisher`, `test_the_levels_move_the_cones_and_a_bad_one_has_its_code` (regla 7), `test_one_pole_equal_poles_and_no_poles`, `test_a_pole_of_quantity_zero_does_not_count_and_is_not_checked`, `test_bad_data_of_a_counted_pole_have_their_codes`, `test_the_k_of_ten_thousand_fisher_samples`; V K y conos de 23 familias de seis archivos, con y sin pesos | verde |
| RF-10 | S `test_the_weights_along_a_line_by_hand`, `test_the_weight_over_a_plane_by_hand`, `test_the_minimum_bias_angle_limits_the_weight_and_moves_it` (regla 7), `test_bad_data_of_a_weight_have_their_codes`; E `test_a_traverse_data_format_overrides_the_global_one_and_weights_its_poles`, `test_a_televiewer_borehole_weights_as_a_line`, `test_the_declination_and_the_minimum_bias_angle_given_by_the_program_move_the_result` (regla 7); V las medias y K con pesos | verde |
| RF-11 | E `test_the_types_have_the_fields_of_the_plan`, `test_the_statistics_of_the_sets_with_and_without_weights`, `test_a_set_without_poles_has_no_statistics` | verde |
| RF-12 | E `test_duplicates_are_left_out_and_counted_and_the_import_does_not_change` | verde |
| RF-13 | E `test_the_summary_says_what_came_and_what_did_not` | verde |
| RF-14 | E `test_the_rows_of_oriented_core_curved_boreholes_and_clinorule_are_not_imported`, `test_the_summary_says_what_came_and_what_did_not`; V `test_the_oriented_core_and_curved_boreholes_are_not_imported_and_said` | verde |
| RF-15 | L `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; S `test_m_sets_at_once_are_each_set_alone`; B `test_the_calculations_of_the_spec_are_in_the_public_table`, `test_an_import_without_poles_or_sets_gives_empty_arrays`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |

«Validación numérica», «Seguridad» y «Rendimiento»:

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| Media de 10 planos: 65,4771/111,4391 | Manual de verificación del programa de redes estereográficas | 1e-4° | verde |
| Los 5 archivos con familias de la spec y el tutorial de túneles (23 familias; media, N, Σw, K y 8 conos, sin y con pesos) | Sus informes (el de túneles, con los números de la versión 8.022) | ±0,005°; ±0,5; media unidad de la 6.ª cifra | verde |
| Tutorial de importación de túneles: su informe de la versión 6.016 | Su informe | acimutes +0,5 ± 0,005°, buzamientos ±0,005° | verde |
| 2 archivos sin familias (114 y 60 polos) | Media global de sus informes | ±0,005° | verde |
| K de 10⁴ muestras de Fisher con K = 20 | Fisher (1953), spec 010 | ±5 % | verde |
| Conos | Función de distribución de Fisher (1953) | 1e-10 | verde |
| Terzaghi a mano (línea, plano, ángulo mínimo) | Terzaghi (1965) | 1e-12 | verde |
| ZIP con «..», ruta absoluta o 20 MB de ceros | «Seguridad» | rechazado sin extraer | verde |
| Leer 10⁴ polos y sus estadísticas con y sin pesos | «Rendimiento» | < 1 s | verde (0,07 s el mejor) |

Criterios de finalización: todos los RF con su test en verde y la suite entera en verde; la media del
manual a 1e-4°; las estadísticas de los cinco archivos con familias como sus informes y los tutoriales
leídos sin error; las muestras no se versionan (se buscan en `../Referencias/` y en las de los
programas; los textos y ZIP sintéticos de `test_io_stereonet.py` y los CSV de `test_io_table.py`
cubren la suite sin ellas).

Veredicto: **completa**. Queda para la propietaria revisar las decisiones de la reevaluación (spec,
«Decisiones»), en especial la marcada **[SIN FUENTE]** (clinorregla), y decidir si se pide una muestra
con rumbo de mano izquierda en los archivos del programa.

## Cambio del 2026-12-24: los proyectos de la versión 7 y el archivo de resultados (RF-1, RF-7, RF-16 a RF-19)

Comprobación (regla 10): C-002 y C-010 siguen hechas; sin blandas. Aprobadas por encargo de la propietaria.

- [x] **T11** La versión 7 en los textos de datos y de vistas. — RF-1
  - Hecho cuando: un proyecto sintético de la 7 da lo mismo que el de la 8, y la 6 y la 9 siguen dando `version_unknown`.
- [x] **T12** `io/_bson.py`. — RF-16, RF-19
  - Hecho cuando: cada tipo se lee y un documento cortado, con un tamaño falso, un tipo desconocido o demasiados niveles
    da su error.
- [x] **T13** `io/results.py` y `JointSource.RESULTS`; `SET_NAME_AMBIGUOUS`. — RF-16 a RF-19
  - Hecho cuando: están en verde los tests sintéticos de polos, familias, pesos, no importado, errores y límites.
- [x] **T14** Validación con las muestras y rendimiento. — RF-1, RF-16 a RF-18
  - Hecho cuando: salen las cifras de la spec y 10⁴ polos se leen con sus estadísticas en menos de 1 s.
- [x] **T15** Documentación (changelog, roadmap, módulos) y validación final. — todos
  - Hecho cuando: la suite entera está en verde y cada RF tiene su test.

### Validación del cambio del 2026-12-24

E `test_io_stereonet.py`, R `test_io_results.py`, V `test_io_validation.py` (las muestras, todas presentes), B
`test_io_batches.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-1 | E `test_a_project_of_version_7_is_read_like_one_of_version_8`; V `test_the_examples_of_version_7_are_those_of_version_8` (11 ejemplos; las mismas filas omitidas, 115, 356 y 650) | verde |
| RF-7 | E `test_a_file_that_is_not_read_says_why_and_what_it_found` (la 6 y la 9, sin tocar); R `test_the_project_of_version_9_and_other_binary_files_are_still_refused`; V `test_the_projects_of_version_9_are_still_refused` | verde |
| RF-16 | R `test_a_results_file_is_read_by_its_content`, `test_a_file_without_poles_gives_empty_arrays`, `test_the_declination_given_by_the_program_is_added` (regla 7), `test_a_set_that_is_not_in_the_list_is_added_and_a_repeated_name_is_not_guessed`, `test_an_orientation_out_of_its_range_is_normalised_but_the_rounding_of_the_radians_is_not_said`, `test_every_ordinary_type_of_bson_is_read`; V los dos tutoriales | verde |
| RF-17 | R `test_the_weights_of_the_file_move_the_statistics_of_its_sets` (regla 7), `test_a_weight_that_is_not_a_positive_number_is_not_defined_and_is_said`; V `test_the_poles_and_weights_of_the_results_file_are_those_of_the_project_of_version_8` | verde |
| RF-18 | R `test_what_the_file_brings_and_is_not_imported_is_said` | verde |
| RF-19 | R `test_a_results_file_that_is_not_read_says_why_and_what_it_found`, `test_a_damaged_results_file_says_so`, `test_an_unsafe_or_too_large_results_file_is_refused`, `test_the_options_that_a_results_file_cannot_use_are_refused` (regla 7), `test_a_pole_that_cannot_be_read_is_skipped_with_its_position_and_code`, `test_a_bson_document_that_is_cut_lies_or_is_too_deep_is_an_error` | verde |
| Rendimiento | B `test_ten_thousand_poles_of_a_results_file_in_less_than_a_second` | verde |

- **Los FS publicados del tutorial 8**, con este núcleo en OGR SupraBlock (fuera de la suite, 2026-12-24): 0,3415 / 0,3415 /
  0,8135 con todas las familias y 0,3568 / 0,3415 / 0,8804 con la 2, la 4 y la 6; publicados, 0,342 / 0,342 / 0,814 y 0,357
  / 0,342 / 0,880.
- **Archivos dañados** (fuera de la suite): unas 14 000 copias del tutorial 8 cortadas o con bytes cambiados al azar; todas
  se leen o dan un motivo de RF-19, ninguna otra excepción.

Publicado en la `v0.1.28` (2026-12-24, PR #92).

## Cambio del 2026-12-24: el ZIP dañado de un proyecto (RF-7)

- [x] **T16** `_archive` da `archive_damaged` con lo que la biblioteca no puede abrir o descomprimir. — RF-7
  - Hecho cuando: un ZIP cortado, con un archivo dañado, cifrado o de un método no admitido da ese motivo y el nombre de lo
    que falla, y miles de copias dañadas al azar no dan ninguna otra excepción.

Validación (2026-12-24), en `test_io_stereonet.py`; los dos fallan con el lector anterior:

| RF | Tests | Resultado |
|---|---|---|
| RF-7 | `test_a_damaged_archive_says_so_and_what_fails`, `test_an_archive_damaged_at_random_is_read_or_gives_its_error` (los cuatro métodos de compresión) | verde |

Fuera de la suite, 9682 copias dañadas al azar de cuatro proyectos de muestra: 9544 dan `archive_damaged`, 44
`archive_too_large` y 94 se leen, porque el byte cambiado no toca nada que se lea; ninguna otra excepción.

Publicado en la `v0.1.29` (2026-12-24, PR #93).
