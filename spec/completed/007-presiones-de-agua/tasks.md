# Tareas 007 — Presiones de agua sobre una junta

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-004, la dependencia dura, está hecha; la
blanda (C-012) se conecta como dice el plan.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_water_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un caso;
  `tests/test_water_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de sus fórmulas (autor y año), el convenio
  de normales (exteriores) y las unidades (kN, kPa, m, kN/m³).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos, tipos y resultados: `Code` gana los diez códigos 55–64; el subpaquete
  `ogr_coreblock/water/` con `WATER_UNIT_WEIGHT`, `PressureResult`, `WaterForceResult`,
  `PolygonsResult`; sus entradas de tipo y constante en `public.py`. — RF-7, RF-15 (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los diez valores nuevos; los
    campos de los tres resultados son los del plan («Modelo de datos»); `WATER_UNIT_WEIGHT` es 9,81;
    `tests/test_layers.py` sigue en verde.

- [x] **T2** Presiones de los modelos: `water_table_pressure`, `water_surface_pressure` y
  `linear_pressure`, con sus códigos y sus entradas en `public.py`. — RF-2, RF-3, RF-5, RF-10,
  RF-12, RF-14
  - Hecho cuando están en verde: u = Hu γw (z_w − z) en puntos por encima y por debajo, recortada y
    nominal; Hu fuera de [0, 1], γw ≤ 0, cota NaN y punto infinito con su código sin tocar los demás
    casos; `hu`, `unit_weight`, `elevation` y `surface` mueven la presión (regla 7); un plano por
    tres y por cuatro puntos coplanarios reproduce un campo lineal (1e-12); valores no lineales y puntos
    alineados con su código.

- [x] **T3** Motor exacto privado (`_integrate.py`): triángulo con presión lineal recortado por u = 0
  (cuatro casos), ∫u, ∫u x y área mojada, en lotes. — RF-8, RF-11
  - Hecho cuando están en verde: los cuatro casos contra la integral cerrada (triángulo entero, uno,
    dos y ningún vértice positivo; un vértice o una arista justo en u = 0) a 1e-12; la suma de la
    parte positiva y la negativa es la integral sin recortar en 10⁴ triángulos al azar.

- [x] **T4** `water_force` con presión en los vértices: validación de polígonos, abanico, normal
  exterior por defecto y dada, `wet`, resultados y `total`, y su entrada en `public.py`. — RF-1, RF-6,
  RF-7, RF-8, RF-11, RF-13, RF-14, RF-17, RF-18
  - Hecho cuando están en verde: rectángulo vertical (U = γw b h²/2, centro a 2h/3), el mismo
    inclinado, nivel por encima de toda la cara, nivel por un vértice y por una arista, cara por encima
    (U = 0, centro NaN); presión constante = u₀ A; bloque sumergido: `total` = γw V hacia arriba; la
    fuerza va contra la normal exterior y `outward` le da la vuelta (regla 7); `wet` la anula (regla
    7); polígono no plano, no convexo, estrellado, con NaN en medio y presión NaN con su código;
    polígono vacío y de dos vértices sin código.

- [x] **T5** `face_polygons` y su entrada en `public.py`. — RF-16
  - Hecho cuando están en verde: las caras de un cubo y de un bloque de dos partes convexas salen con
    su cara y su parte, su área es `face_area` de la 004 y su normal por el orden de vértices es
    `face_normal`; las caras que no existen en una parte salen todo relleno.

- [x] **T6** `water_force` con una función: rejillas, evaluación con relleno NaN, subdivisión hasta
  `rel_tol` y `max_edge`, nivel máximo, `error`. — RF-3, RF-4, RF-9, RF-13
  - Hecho cuando están en verde: una superficie plana como función da lo mismo que la presión por cota
    en los vértices (1e-10); un paraboloide con integral cerrada: el error real es menor que el `error`
    dicho y baja al pedir más precisión (regla 7 para `rel_tol`); `max_edge` sube el nivel (regla 7);
    la función no recibe puntos de polígonos secos; una función que devuelve NaN da
    `PRESSURE_NOT_FINITE`; una que devuelve otra forma es un `ValueError`.

- [x] **T7** Validación externa (`tests/test_water_validation.py`). — NFR «Validación numérica»
  - Hecho cuando están en verde: Hoek (2007) sin y con grieta (U, V, FS 0,8184254 y 1,0654738); Wyllie
    y Mah (2004), apéndice III (1a), FS 1,1378 con sus fuerzas; manual de verificación de cuñas en
    taludes, §3, problemas 1–3 (16 FS) y §1, problemas 6 y 7 (fuerzas de agua).

- [x] **T8** Lotes y rendimiento (`tests/test_water_batches.py`). — RF-15, «Rendimiento»
  - Hecho cuando están en verde: cinco cálculos públicos; lote vacío da resultados vacíos; un caso
    inválido en medio no cambia los demás y tiene NaN, False y −1; un lote es lo mismo que cada caso
    suelto, también con función; 10⁴ caras por cota en menos de 0,1 s; una cara con una superficie suave
    en menos de 5 ms (si no, se mide y se informa antes de optimizar).

- [x] **T9** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, los casos de «Validación numérica» citan su fuente,
    la suite entera pasa y la spec, el roadmap, el `CHANGELOG.md` y `docs/consumidores.md` dicen lo que
    hay.

Todos los RF aparecen en alguna tarea: RF-1 (T4), RF-2 (T2), RF-3 (T2, T6), RF-4 (T6), RF-5 (T2), RF-6
(T4), RF-7 (T1, T4), RF-8 (T3, T4), RF-9 (T6), RF-10 (T2), RF-11 (T3, T4), RF-12 (T2), RF-13 (T4, T6),
RF-14 (T2, T4), RF-15 (T1, T8), RF-16 (T5), RF-17 (T4), RF-18 (T4).

## Validación (2026-12-07)

Cerrada el 2026-12-07: hechas T1–T9. Llega a los programas con la etiqueta `v0.2.0`.

Suite entera: `Passed: 433  Failed: 0  Skipped: 0` (en paralelo y en serie). Archivos:
`tests/test_water_pressure.py` (P), `tests/test_water_forces.py` (F), `tests/test_water_validation.py`
(V, los casos externos) y `tests/test_water_batches.py` (L).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | F `test_a_constant_pressure_is_the_pressure_times_the_area_at_the_centroid`; V `test_the_wet_wedge_of_wyllie_and_mah`, `test_the_average_water_pressures_of_priest` | verde |
| RF-2 | P `test_a_level_gives_the_hydrostatic_pressure_below_it_and_none_above`, `test_hu_the_unit_weight_and_the_level_move_the_pressure` (regla 7); F `test_a_vertical_rectangle_under_water_from_its_top_edge`, `test_an_inclined_rectangle_and_a_level_that_cuts_it`; V `test_the_ponded_wedge_of_the_slope_verification_manual` | verde |
| RF-3 | P `test_a_water_surface_takes_its_elevation_at_each_point` (regla 7 para `surface`); F `test_a_plane_water_surface_as_a_function_is_the_same_as_its_values_at_the_vertices`; V `test_the_ponded_and_full_wedges_of_the_slope_verification_manual` | verde |
| RF-4 | F `test_a_curved_water_surface_converges_and_its_error_is_told`, `test_the_function_gets_the_points_of_the_case_first_and_nothing_of_the_dry_faces`, `test_a_function_that_gives_nan_or_the_wrong_shape`; L `test_a_batch_with_a_function_and_every_option_is_the_same_as_each_case_alone` | verde |
| RF-5 | P `test_a_linear_pressure_through_three_or_four_points_is_that_plane_of_pressure`, `test_the_distribution_of_hoek_and_bray_is_linear_through_the_corners_of_the_joint`, `test_bad_points_or_values_of_a_linear_pressure_have_their_codes`; V `test_the_plane_failure_of_hoek_with_a_tension_crack` | verde |
| RF-6 | F `test_a_block_under_water_is_pushed_up_by_the_weight_of_the_water_it_displaces`, `test_the_outward_normal_turns_the_force_round` (regla 7); V `test_the_ponded_wedge_of_the_slope_verification_manual` (normal hacia dentro de la cara libre) | verde |
| RF-7 | L `test_the_results_have_the_fields_of_the_plan`; F `test_a_vertical_rectangle_under_water_from_its_top_edge` (U, centro, área, mojada, media, máxima), `test_an_inclined_rectangle_and_a_level_that_cuts_it` | verde |
| RF-8 | F `test_the_four_cases_of_a_triangle_cut_by_the_line_of_zero_pressure`, `test_the_engine_does_not_depend_on_where_the_triangle_is`, `test_the_positive_and_the_negative_parts_add_up_to_the_whole_integral`, `test_a_level_above_the_whole_face_and_a_face_above_the_level`; V `test_the_plane_failure_of_hoek_without_a_tension_crack` (distribución a trozos con un vértice más) | verde |
| RF-9 | F `test_a_curved_water_surface_converges_and_its_error_is_told` (regla 7 para `rel_tol`), `test_a_largest_edge_makes_the_subdivision_see_what_lies_between_its_points` (regla 7 para `max_edge`), `test_bad_options_of_the_subdivision_are_the_callers_mistake` | verde |
| RF-10 | P `test_the_contours_of_a_face_are_the_pressure_at_its_points`, `test_points_all_nan_are_padding_and_get_nan_without_a_code` | verde |
| RF-11 | P `test_a_level_gives_the_hydrostatic_pressure_below_it_and_none_above`; F `test_an_inclined_rectangle_and_a_level_that_cuts_it`, `test_a_level_above_the_whole_face_and_a_face_above_the_level` (`clipped`) | verde |
| RF-12 | P `test_each_bad_datum_of_a_level_or_a_surface_has_its_code`, `test_the_first_bad_datum_in_the_order_of_the_arguments_wins` | verde |
| RF-13 | F `test_a_dry_face_has_no_force_and_its_pressure_is_not_looked_at` (regla 7 para `wet`), `test_the_function_gets_the_points_of_the_case_first_and_nothing_of_the_dry_faces` | verde |
| RF-14 | P `test_a_tension_crack_filled_to_a_height_is_a_level_above_its_base`; F `test_a_tension_crack_filled_to_a_height_has_the_force_of_hoek_and_bray`; V `test_the_plane_failure_of_hoek_with_a_tension_crack` | verde |
| RF-15 | L `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`, `test_a_batch_with_a_function_and_every_option_is_the_same_as_each_case_alone`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |
| RF-16 | F `test_the_polygons_of_the_faces_of_a_block_of_convex_parts`, `test_a_block_of_convex_parts_under_water_is_pushed_up_by_its_volume_of_water`, `test_a_bad_block_gives_bad_polygons_and_indices_out_of_range_are_the_callers_mistake` | verde |
| RF-17 | F `test_empty_polygons_give_nothing_and_are_not_errors`, `test_each_bad_polygon_or_pressure_has_its_code`, `test_shapes_that_do_not_fit_are_the_callers_mistake` | verde |
| RF-18 | F `test_a_block_under_water_is_pushed_up_by_the_weight_of_the_water_it_displaces`; V todos (la suma entra en `active` de la 006) | verde |
| Rendimiento | L `test_ten_thousand_faces_under_a_water_table_in_less_than_a_tenth_of_a_second` (0,022 s), `test_one_face_under_a_smooth_water_surface_in_less_than_five_milliseconds` (1,7 ms) | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_water_validation.py` con su
  fuente y pasan con su tolerancia: Hoek (2007) con y sin grieta (U = 15,6910 MN, U y V a 1e-10 de sus
  fórmulas, FS 0,8184254 y 1,0654738 a 1e-7), Wyllie y Mah (2004), apéndice III (1a) (áreas, W, V, N1,
  N2, S, Q y FS 1,1378), y el manual de verificación de cuñas en taludes, §3 (1,9109 MN, 0,0981 MPa,
  D, R y los 16 FS, el más justo 0,27634 frente a 0,2763) y §1 (Priest). Las soluciones cerradas, en
  `tests/test_water_forces.py`.
- Dos erratas de las fuentes, con su evidencia en los tests (spec, «Decisiones»): la normal hacia dentro
  de la cara del talud del problema 1 del §3 (impresa −0,8663 por −0,8660) y el caso seco (1b) de Wyllie y
  Mah, cuyas N1, N2 y FS impresos no siguen sus propias ecuaciones (FS 1,7356 frente a 1,7360; se
  comprueba a ±5e-4). La del manual de rotura plana (zw, U y V del problema 1) no se usa.
- Sin Qt: `tests/test_layers.py` en verde. La spec no dibuja: no hay lista UX.
- **Al implementar** (sin cambio de spec): los puntos todo NaN de `water_*_pressure` y `linear_pressure`
  son relleno (NaN sin código), para dar tal cual los vértices de polígonos con relleno; la subdivisión
  suma punto a punto los triángulos pequeños de un solo signo y solo corta los que cruza la línea de
  presión nula (de 60 a 1,7 ms en la cara del test de rendimiento).
- **Proceso**: la primera medida del test de rendimiento con función (60 ms) no cumplía; se optimizó
  antes de seguir (rejillas en caché, sumas por puntos, matmul en lugar de einsum de tres operandos).
