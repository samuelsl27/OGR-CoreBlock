# Tareas 006 — Equilibrio de bloque rígido

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-004 y C-005, las dependencias duras,
están hechas; las blandas (C-007, C-008, C-009) se conectan como dice el plan.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_mechanics_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un
  caso; `tests/test_mechanics_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de sus fórmulas (autor y año), el
  convenio de normales (exteriores) y las unidades (kN, kPa, m², grados).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos, tipos y resultados: `Code` gana los ocho códigos 47–54; el subpaquete
  `ogr_coreblock/mechanics/` con `FailureMode`, `FsDefinition`, `ModeResult`, `EquilibriumResult`,
  `FilterResult`; sus entradas de tipo en `public.py`. — RF-20, RF-22 (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los ocho valores nuevos; los
    valores de `FailureMode` y `FsDefinition` son los del plan; los campos de los tres resultados
    son los del plan («Modelo de datos»); `tests/test_layers.py` sigue en verde.

- [x] **T2** Cinemática privada (`_kinematics.py`): candidatas, desigualdades en el orden de RF-5
  para m caras, candidatas nulas y caras paralelas, y fuerzas normales de RF-7. — RF-4, RF-5,
  RF-6, RF-7, RF-16
  - Hecho cuando están en verde: una cara (plano de 30° con el bloque encima) desliza sobre ella con
    N = W cos 30° y D = W sen 30°; A hacia arriba sin caras que la paren se levanta; cuña simétrica desliza por la
    intersección con N₁ = N₂; A empujando contra una cara es estable; A = 0 es estable; dos caras
    paralelas no dan par; A en el plano de una cara desliza sobre ella; ningún modo con D ≤ 0 en
    10⁴ casos al azar; con tres caras el par elegido es el de RF-5.

- [x] **T3** `sliding_direction(normals, weight, active=0, *, seismic=0, seismic_direction=None)`:
  validación (normales, peso, fuerza, sismo), A con el sismo en un vector o en la dirección sin
  sismo, trend/plunge, y su entrada en `public.py`. — RF-1, RF-3, RF-5, RF-23, RF-21
  - Hecho cuando están en verde: cada dato malo con su código (normal nula, peso negativo, fuerza
    NaN, sismo negativo, dirección infinita) sin tocar los demás casos; un sismo sobre ŝ no cambia
    modo ni ŝ en 10⁴ casos al azar; el sismo en un vector mueve A (regla 7); **validación**: modos y
    direcciones del caso de partida de túneles (±0,5°), la dirección del §7 del manual de teoría y
    los buzamientos de la intersección del problema 1 del manual de verificación (±0,001°).

- [x] **T4** `block_equilibrium` sin sostenimiento: validación de áreas y propiedades por cara,
  normales, resistencias con la spec 005 (contacto, Jᵢ, Tᵢ), D, R, FS sin sostenimiento, estable
  con infinito, y su entrada en `public.py`. — RF-8, RF-9, RF-10, RF-6, RF-22, RF-20, RF-21
  - Hecho cuando están en verde: una cara sin contacto no aporta cohesión; un bloque estable da
    `inf` en los cuatro FS y `isfinite` lo separa; una propiedad mala da el código de la 005 de su
    primera cara; `max_angle` mueve el FS de un bloque con Barton-Bandis (regla 7); **validación**:
    caso de partida de túneles (FS, N, D, R), ORWA (1,751), Kovari y Fritz (problema 1, a 1e-9),
    problema 2 estático (1,6325), problema 3 (0,7123), problema 4 estático (2,0203), caso por
    defecto de taludes (0,989; 4212,42; 4164,35).

- [x] **T5** Las tres definiciones: P en las normales con sostenimiento, −P · ŝ, FS de caída con la
  tracción sobre ŝ₀, el mayor y cuál gobierna con su orden de empate, y las fuerzas del bloque de
  la definición que gobierna. — RF-2, RF-11, RF-12, RF-13, RF-14, RF-15, RF-9
  - Hecho cuando están en verde: P = 0 da FS sin = con sostenimiento y gobierna «sin»; un bloque
    que cae sin nada da 0; la tracción de un bloque que cae da Σ σt Aᵢ sen θᵢ / W (caso cerrado);
    métodos A y B iguales a FS = 1, B < A por encima y B > A por debajo; `passive` mueve el FS
    (regla 7); **validación**: §7 del manual de teoría (0,776; 0,700; 0,933) y el bulón simple del
    manual de verificación (1,014).

- [x] **T6** Sismo y fuerzas activas en `block_equilibrium` (mismo A que `sliding_direction`). —
  RF-1, RF-3, RF-14
  - Hecho cuando están en verde: `block_equilibrium` y `sliding_direction` dan el mismo modo y ŝ en
    10³ casos al azar con sismo; `seismic_direction` vector frente a «deslizamiento» cambia el FS
    (regla 7); **validación**: problema 2 sísmico (T27–T31, FS = 1), problema 4 sísmico (0,9872),
    problema 5 (1,9577; 1,0822; 0,9608; 0,9678; 1,0659) y Priest (1993), problemas 6 y 7 (FS,
    modo, N, D, R).

- [x] **T7** Presión necesaria: `exposed` y `design_fs`, extremo superior por la caída o por
  duplicación, bisección, `PRESSURE_UNREACHABLE`, `PRESSURE_NOT_REQUESTED`, 0 si ya cumple o es
  estable. — RF-17, RF-18
  - Hecho cuando están en verde: `exposed` nulo o a favor del movimiento da `PRESSURE_UNREACHABLE`;
    sin `exposed`, NaN y `PRESSURE_NOT_REQUESTED`; con la presión hallada el FS del bloque es el de
    diseño a 1e-9; `design_fs` mueve la presión (regla 7); un `design_fs` ≤ 0 da su código;
    **validación**: cuñas 3, 6 (26 y 42 kPa), 9 y 10 (5 kPa) del caso de partida de túneles.

- [x] **T8** `mode_allowed` y su entrada en `public.py`. — RF-19
  - Hecho cuando están en verde: cada argumento excluye su modo (regla 7); `single` y `double` por
    cara y por par; un modo 0 o 9, o una cara fuera de rango, dan `FAILURE_MODE_UNKNOWN`; no toca el
    cálculo.

- [x] **T9** Lotes y rendimiento (`tests/test_mechanics_batches.py`). — RF-21, RF-22, «Rendimiento»
  - Hecho cuando están en verde: tres cálculos públicos; lote vacío da resultados vacíos; un caso
    inválido en medio no cambia los demás y tiene NaN, `NONE`, −1 y False; un lote de bloques es lo
    mismo que cada bloque suelto; 10⁴ bloques de tres caras en menos de 0,1 s sin presión y en menos
    de 1 s con ella (si no, se mide y se informa antes de optimizar).

- [x] **T10** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, los casos de «Validación numérica» citan su
    fuente, la suite entera pasa y la spec, el roadmap y `docs/consumidores.md` dicen lo que hay.

Todos los RF aparecen en alguna tarea: RF-1 (T3, T6), RF-2 (T5), RF-3 (T3, T6), RF-4 (T2), RF-5
(T2, T3), RF-6 (T2, T4), RF-7 (T2), RF-8 (T4), RF-9 (T4, T5), RF-10 (T4), RF-11–RF-15 (T5), RF-16
(T2), RF-17–RF-18 (T7), RF-19 (T8), RF-20 (T1, T4), RF-21 (T3, T4, T9), RF-22 (T1, T4, T9), RF-23
(T3).

## Validación (2026-12-07)

Cerrada el 2026-12-07: hechas T1–T10. Llega a los programas con la etiqueta `v0.1.0`.

Suite entera: `Passed: 383  Failed: 0  Skipped: 0`. Archivos: `tests/test_mechanics_modes.py` (M),
`tests/test_mechanics_equilibrium.py` (E), `tests/test_mechanics_validation.py` (V, los casos
externos) y `tests/test_mechanics_batches.py` (L).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | M `test_the_weight_points_down_and_the_other_active_forces_add_to_it` (regla 7 para `active`); V `test_the_wedges_of_priest` (agua y carga), `test_the_wedge_of_mount_mayuyama` (agua) | verde |
| RF-2 | E `test_a_passive_force_into_the_plane_adds_its_friction`, `test_a_passive_force_that_pulls_a_face_open_takes_its_cohesion`; V `test_the_worked_example_of_the_tunnel_theory_manual`, `test_the_simple_bolt_of_the_verification_manual_of_the_slope_wedge_program` | verde |
| RF-3 | M `test_a_seismic_force_along_a_vector_is_k_times_the_weight`, `test_a_seismic_force_along_the_sliding_direction_changes_neither_mode_nor_direction`, `test_a_stable_block_takes_the_seismic_force_along_its_active_force`; E `test_the_seismic_force_and_its_direction_move_the_factor_of_safety` (regla 7); V `test_the_seismic_wedges_of_kumsar_aydan_and_ulusay`, `test_the_wedge_of_mount_mayuyama` | verde |
| RF-4 | M `test_a_block_on_one_plane_slides_down_it`, `test_a_symmetric_wedge_slides_along_its_line_with_equal_normal_forces`, `test_the_first_valid_candidate_in_the_order_of_rf_5_is_chosen_with_three_faces`, `test_parallel_faces_give_no_line_of_intersection` | verde |
| RF-5 | M `test_a_block_pushed_up_off_its_planes_lifts_and_one_pulled_down_falls`, `test_a_force_in_the_plane_of_a_joint_slides_on_it`, `test_the_first_valid_candidate_in_the_order_of_rf_5_is_chosen_with_three_faces`; V `test_the_modes_and_directions_of_the_starting_case_for_tunnels`, `test_the_plunges_of_the_symmetric_wedges_of_the_slope_verification_manual` | verde |
| RF-6 | M `test_a_block_pushed_against_a_plane_is_stable`, `test_no_force_is_stable`; E `test_a_stable_block_has_an_infinite_factor_of_safety`; V cuña 1 del caso de partida de túneles | verde |
| RF-7 | M `test_a_block_on_one_plane_slides_down_it`, `test_the_normal_forces_of_two_faces_balance_the_force_across_the_line`; V `test_the_factors_of_safety_and_forces_of_the_starting_case_for_tunnels`, `test_the_wedges_of_priest` | verde |
| RF-8 | E `test_a_face_the_block_leaves_gives_no_cohesion`, `test_the_tensile_strength_of_the_faces_a_falling_block_leaves` (caso cerrado: ninguna referencia publicada tiene σt > 0) | verde |
| RF-9 | E `test_a_block_on_a_plane_has_the_factor_of_safety_of_plane_failure`, `test_a_passive_force_into_the_plane_adds_its_friction` (fuerzas de la definición que gobierna); V D y R del caso de partida de túneles, de Priest y del caso por defecto de taludes | verde |
| RF-10 | E `test_a_block_on_a_plane_has_the_factor_of_safety_of_plane_failure`; V `test_the_default_wedge_of_orwa`, `test_the_symmetric_wedges_of_kovari_and_fritz`, `test_the_static_wedges_of_kumsar_aydan_and_ulusay`, `test_the_default_wedge_of_the_slope_program` | verde |
| RF-11 | E `test_a_passive_force_into_the_plane_adds_its_friction`, `test_without_passive_force_supported_and_unsupported_are_the_same`; V `test_the_worked_example_of_the_tunnel_theory_manual` | verde |
| RF-12 | E `test_the_tensile_strength_of_the_faces_a_falling_block_leaves`; V `test_the_worked_example_of_the_tunnel_theory_manual` (0,776) | verde |
| RF-13 | E `test_without_passive_force_supported_and_unsupported_are_the_same` (empate), `test_a_passive_force_that_pulls_a_face_open_takes_its_cohesion`; V `test_the_worked_example_of_the_tunnel_theory_manual` | verde |
| RF-14 | E `test_methods_a_and_b_agree_at_one_and_part_either_side` | verde |
| RF-15 | E `test_a_block_that_falls_with_nothing_holding_it_has_zero`; V cuña 8 del caso de partida de túneles | verde |
| RF-16 | M `test_the_chosen_direction_never_has_a_driving_force_of_zero_or_less` | verde |
| RF-17 | E `test_the_pressure_found_brings_the_block_to_the_design_factor_of_safety` (regla 7 para `design_fs`), `test_a_block_that_already_meets_the_design_needs_no_pressure`, `test_a_pressure_against_a_block_without_a_falling_bound_is_found_by_doubling`; V `test_the_support_pressures_of_the_starting_case_for_tunnels` | verde |
| RF-18 | E `test_a_pressure_that_cannot_help_is_unreachable`, `test_without_an_exposed_face_no_pressure_is_asked`, `test_bad_design_data_have_their_codes` | verde |
| RF-19 | E `test_by_default_every_mode_passes`, `test_each_argument_excludes_its_mode` (regla 7), `test_single_and_double_by_face_and_by_pair`, `test_a_mode_or_a_face_out_of_range_is_unknown`, `test_the_filter_comes_from_the_result_of_the_equilibrium` | verde |
| RF-20 | M `test_the_results_have_the_fields_of_the_plan`; E `test_a_block_on_a_plane_has_the_factor_of_safety_of_plane_failure` | verde |
| RF-21 | M `test_each_bad_datum_has_its_code_and_does_not_touch_the_others`, `test_shapes_that_do_not_fit_are_the_callers_mistake`; E `test_each_bad_datum_of_a_face_has_its_code`; L `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`, `test_a_batch_with_every_option_is_the_same_as_each_block_alone`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |
| RF-22 | E `test_a_stable_block_has_an_infinite_factor_of_safety`; L `test_stable_blocks_are_infinite_and_told_apart_in_a_batch` | verde |
| RF-23 | M `test_the_weight_points_down_and_the_other_active_forces_add_to_it`; V `test_the_modes_and_directions_of_the_starting_case_for_tunnels`, `test_the_direction_of_the_worked_example_of_the_tunnel_theory_manual`; E `test_the_equilibrium_moves_as_sliding_direction_says` | verde |
| Rendimiento | L `test_ten_thousand_blocks_in_less_than_a_tenth_of_a_second` (0,035 s), `test_ten_thousand_blocks_with_their_support_pressure_in_less_than_a_second` (0,30 s) | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_mechanics_validation.py`
  con su fuente y pasan con su tolerancia: ORWA (1,7506), el caso de partida de túneles (modos,
  direcciones, FS, normales, D, R y las presiones de las cuñas 3, 6, 9 y 10), el §7 del manual de
  teoría de túneles (0,776; 0,700; 0,933), los problemas 1–7 del manual de verificación de cuñas en
  taludes (Kovari y Fritz, Kumsar et al., Priest) y su bulón simple (1,014), y el caso por defecto de
  taludes (0,989; 4212,42; 4164,35). Las identidades, en `tests/test_mechanics_equilibrium.py`.
- Dos valores impresos del §7 (A · n̂₁ = −6,4434 y la normal con sostenimiento 1,4434) se comparan a
  2e-4 y no a 1e-4: el manual multiplica por sus normales redondeadas a 0,7071.
- Sin Qt: `tests/test_layers.py` en verde. La spec no dibuja: no hay lista UX.
- **Al implementar** (sin cambio de spec): un valor por cara (escalar o una fila de 4 parámetros) se
  extiende a todas las caras; una fuerza escalar solo se admite si es 0 (el valor por defecto).
- **Proceso**: los tests de T6 (sismo y fuerzas activas en `block_equilibrium`) pasaron a la primera:
  el sismo ya estaba en `_active_force`, escrito en T3 para `sliding_direction` y compartido.
