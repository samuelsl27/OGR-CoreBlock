# Tareas 005 — Resistencia de juntas

> Estado: aprobadas y hechas (2026-12-06–07), todas seguidas, con un commit por tarea.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): C-001, la única dependencia (dura),
está hecha.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_strength_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un
  caso; `tests/test_strength_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de su fórmula (autor y año), el
  convenio (σn de compresión positiva) y las unidades (kPa, kN, m², grados).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Modelos, parámetros y códigos: `Code` gana los quince códigos 32–46; el subpaquete
  `ogr_coreblock/strength/` con `StrengthModel`, `ParameterInfo`, `ModelInfo`, `MODELS`,
  `WAVINESS`, `HOEK_MAX_ANGLE` y la validación privada de modelo, parámetros y ondulación contra
  la tabla; sus entradas en `public.py`. — RF-5, RF-16, RF-18
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los quince valores nuevos;
    `MODELS` tiene los tres modelos con su fórmula y sus parámetros en el orden del plan, con los
    valores por defecto de RF-5 y unidades; la validación da a cada caso el código del primer dato
    malo (modelo 0 o 4, c < 0, φ = 90°, JCS = 0, b = 0, d < 0, i = 90°, NaN en cada casilla usada)
    y deja pasar NaN en la casilla que el modelo no usa; `tests/test_layers.py` sigue en verde.

- [x] **T2** Fórmulas de Mohr-Coulomb y de la curva potencial (`_criteria.py`, privado): τ y
  pendiente con la regla de signos y la ondulación. — RF-1, RF-3, RF-4, RF-7, RF-8
  - Hecho cuando están en verde: τ = c + σn tan φ; σn = 0 da c y c + a · d^b; σn < 0 da 0 con
    σt > 0 y d > 0; la ondulación de 5° suma σn · tan 5° (regla 7) y no cambia τ en σn = 0; la
    pendiente de la potencial con σn + d = 0 da ∞, a y 0 para b < 1, = 1 y > 1; ninguna τ < 0.

- [x] **T3** Fórmula de Barton-Bandis con sus límites (`_criteria.py`): θ, JRC = 0, σn ≥ JCS,
  marcas de 70° y JCS, `max_angle`, 90° → 70° y pendiente (Hoek 2007, ec. 11). — RF-2, RF-9,
  RF-10
  - Hecho cuando están en verde: σn = JCS y JRC = 0 dan σn · tan φr; σn = 2 · JCS da σn · tan φr y
    marca; un caso a 75° sin `max_angle` da la fórmula tal cual y marca, y con `max_angle` = 70° da
    σn · tan 70° (regla 7); σn → 0⁺ con θ ≥ 90° da σn · tan 70°; σn = 0 da τ = 0 sin avisos de
    NumPy; la pendiente coincide con la derivada numérica a 1e-6 lejos de los quiebros.

- [x] **T4** `StrengthResult` y `shear_strength(model, params, waviness, normal_stress,
  max_angle=…)`: validación, reparto por modelo, marcas y su entrada en `public.py`. — RF-17,
  RF-18, RF-19
  - Hecho cuando están en verde: un lote con los tres modelos da lo mismo que cada caso suelto; un
    σn NaN da `NORMAL_STRESS_NOT_FINITE` sin tocar los demás; un `max_angle` fuera de (0°, 90°) da
    `MAX_ANGLE_INVALID`; **validación**: §7 del manual de teoría de túneles (τ = 0,8186 t/m²), los
    96 FS de Miller (1988) a ±0,001 y τ = 15,1448 t/m² a 1e-4.

- [x] **T5** `ForceResult` y `shear_force(model, params, waviness, normal_force, area,
  in_contact, max_angle=…)`. — RF-6, RF-11, RF-12, RF-13
  - Hecho cuando están en verde: sin contacto S = 0 con c > 0 (regla 7 para `in_contact`); A = 0
    da S = 0, tracción 0 y σn = 0; A < 0 da `AREA_INVALID`; tracción σt · A, d · A y 0;
    **validación**: caso de partida de túneles (773, 383, 485, 208, 247 kN a ±1 kN; J1 de la cuña
    6 sin contacto, 0) y S = 4,5118 t del §7.

- [x] **T6** `InstantaneousResult`, `instantaneous(...)`, `StrengthCurveResult` y
  `strength_curve(..., points=101)`. — RF-14, RF-15
  - Hecho cuando están en verde: Mohr-Coulomb sin ondulación da cᵢ = c y φᵢ = φ; pendiente
    infinita da φᵢ = 90° y cᵢ = τ; σn < 0 da 0 y 0; la curva tiene `points` puntos (regla 7) y
    coincide con `shear_strength`; `stress_min` > `stress_max` da `STRESS_RANGE_INVALID`;
    **validación**: las 8 filas de la figura 9 de Hoek (2007), cap. 4.

- [x] **T7** Lotes y rendimiento (`tests/test_strength_batches.py`). — RF-17, RF-18, RF-19,
  «Rendimiento»
  - Hecho cuando están en verde: cuatro cálculos públicos; lote vacío da resultados vacíos; un caso
    inválido en medio no cambia los demás y tiene NaN y False; 10⁶ evaluaciones mezcladas de
    `shear_strength` en menos de 0,2 s (si no, se mide y se informa antes de optimizar).

- [x] **T8** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, los casos de «Validación numérica» citan su
    fuente, la suite entera pasa y la spec, el roadmap y `docs/consumidores.md` dicen lo que hay.

Todos los RF aparecen en alguna tarea: RF-1 (T2), RF-2 (T3), RF-3 (T2), RF-4 (T2), RF-5 (T1),
RF-6 (T5), RF-7 (T2), RF-8 (T2), RF-9 (T3), RF-10 (T3), RF-11–13 (T5), RF-14–15 (T6), RF-16 (T1),
RF-17 (T4, T7), RF-18 (T1, T4, T7), RF-19 (T4, T7).

## Validación (2026-12-07)

Cerrada el 2026-12-07: hechas T1–T8. Llega a los programas con la etiqueta `v0.1.0`.

Suite entera: `Passed: 320  Failed: 0  Skipped: 0` (en paralelo y en serie). Archivos:
`tests/test_strength_models.py` (M), `tests/test_strength_criteria.py` (C),
`tests/test_strength_validation.py` (V, los casos externos) y `tests/test_strength_batches.py` (L).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | C `test_mohr_coulomb_is_c_plus_sigma_tan_phi`; V `test_the_worked_example_of_the_tunnel_theory_manual`, `test_the_96_planar_cases_of_miller` (lineales) | verde |
| RF-2 | C `test_barton_bandis_is_sigma_tan_of_the_roughness_plus_phi_r`, `test_at_jcs_and_without_roughness_it_is_sigma_tan_phi_r`; V `test_the_96_planar_cases_of_miller`, `test_the_intermediate_values_of_the_first_planar_case_of_miller`, `test_the_instantaneous_cohesion_and_friction_of_hoek_figure_9` | verde |
| RF-3 | C `test_the_power_curve_is_c_plus_a_times_sigma_plus_d_to_the_b`, `test_at_zero_normal_stress_the_strength_is_the_intercept`; V `test_the_96_planar_cases_of_miller` (potencial) | verde |
| RF-4 | C `test_the_waviness_adds_sigma_tan_i_to_any_model` (regla 7); V `test_the_96_planar_cases_of_miller` (72 casos con ondulación) | verde |
| RF-5 | M `test_the_defaults_are_those_of_the_reference_programs` | verde |
| RF-6 | C `test_a_face_without_contact_resists_nothing_even_with_cohesion` (regla 7 para `in_contact`); V `test_the_hand_check_of_the_starting_case_for_tunnels` (J1 de la cuña 6) | verde |
| RF-7 | C `test_a_joint_in_tension_has_no_shear_strength_whatever_its_tensile_strength`, `test_a_face_pulled_apart_in_contact_resists_nothing` | verde |
| RF-8 | C `test_the_strength_is_never_negative` | verde |
| RF-9 | C `test_above_70_degrees_it_is_marked_and_not_limited_unless_asked`, `test_from_90_degrees_without_a_maximum_it_takes_70`, `test_at_zero_normal_stress_it_gives_zero_without_warnings`, `test_the_maximum_angle_moves_the_number_through_the_public_function` (regla 7); V `test_the_96_planar_cases_of_miller` (hasta 77,7°, sin limitar y marcados) | verde |
| RF-10 | C `test_above_jcs_the_roughness_term_is_zero_and_the_case_is_marked`, `test_at_jcs_and_without_roughness_it_is_sigma_tan_phi_r` | verde |
| RF-11 | C `test_the_force_of_a_face_in_contact_is_tau_at_n_over_a_times_a`; V `test_the_hand_check_of_the_starting_case_for_tunnels`, `test_the_force_of_the_worked_example_of_the_tunnel_theory_manual` | verde |
| RF-12 | C `test_the_tensile_force_is_sigma_t_or_d_times_the_area`, `test_a_face_without_contact_resists_nothing_even_with_cohesion` | verde |
| RF-13 | C `test_a_face_of_no_area_gives_zero_without_dividing` | verde |
| RF-14 | C `test_with_mohr_coulomb_the_instantaneous_parameters_are_c_and_phi`, `test_the_instantaneous_parameters_follow_the_numerical_tangent`, `test_an_infinite_slope_gives_90_degrees_and_tension_gives_zero`, `test_the_slope_is_the_derivative_of_the_curve`, `test_the_slope_of_the_power_curve_where_sigma_plus_d_is_zero`; V `test_the_instantaneous_cohesion_and_friction_of_hoek_figure_9` | verde |
| RF-15 | C `test_the_curve_has_the_points_asked_and_is_the_strength` (regla 7 para `points`), `test_a_range_of_stresses_that_goes_backwards_is_bad_data` | verde |
| RF-16 | M `test_there_are_three_models_and_none_is_zero`, `test_the_parameters_of_each_model_are_in_the_order_of_the_plan`, `test_every_parameter_has_its_symbol_unit_and_range`, `test_the_formulas_are_texts_with_their_symbols`, `test_the_limit_of_hoek_is_70_degrees` | verde |
| RF-17 | C `test_a_batch_of_the_three_models_gives_what_each_case_gives_alone`; L `test_an_empty_batch_gives_empty_results`, `test_every_calculation_of_the_spec_is_checked`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |
| RF-18 | M `test_a_model_that_is_not_one_of_the_three_has_its_code`, `test_each_bad_parameter_is_named_by_its_code`, `test_the_waviness_has_its_code_and_its_range`, `test_the_first_bad_datum_wins_and_the_index_is_the_case`, `test_the_slot_a_model_does_not_use_is_ignored`; C `test_a_bad_datum_has_its_code_and_does_not_touch_the_others`; L `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |
| RF-19 | C `test_a_batch_of_the_three_models_gives_what_each_case_gives_alone`; L `test_a_batch_of_mixed_models_is_the_same_as_one_batch_per_model` | verde |
| Rendimiento | L `test_a_million_mixed_strengths_in_less_than_a_fifth_of_a_second` (0,12 s con el procesador libre, 0,155 s con él ocupado al 62 %) | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_strength_validation.py`
  con su fuente y pasan con su tolerancia: la comprobación a mano del caso de partida de túneles
  (±1 kN), el §7 del manual de teoría de túneles (1e-4), las 8 filas de la figura 9 de Hoek (2007) a
  las cifras impresas y los 96 FS de Miller (1988) a ±0,001 (el mayor error, 0,0005: redondeo de la tabla; 4 casos por encima de 70°, marcados), con el valor
  intermedio τ = 15,1448 t/m² a 1e-4. Los casos cerrados y la ondulación de 5°, en
  `tests/test_strength_criteria.py`.
- Sin Qt: `tests/test_layers.py` en verde. La spec no dibuja: no hay lista UX.
- **Al implementar** (sin cambio de spec): la validación de parámetros y el reparto por modelo se
  hicieron con arrays de índices (`take`/`put`) y rangos cerrados (un extremo abierto pasa al
  siguiente número de coma flotante), porque con máscaras booleanas por parámetro 10⁶ casos tardaban
  0,23 s.

## Cambio 2026-12-17: una propiedad evaluada valor a valor (RF-20, RF-21)

Petición de OGR SupraBlock (su R01-22), decidida por la propietaria el 2026-12-17 (spec, «Cambio 2026-12-17»).

- [x] **T9** La spec y el plan: RF-20 y RF-21 nuevos, el rendimiento del evaluador; la excepción de la regla 3 de
  `AGENTS.md`. — RF-20, RF-21
- [x] **T10** Tests primero y código: las fórmulas escalares en `_criteria.py`, `JointStrength` en
  `strength/scalar.py`, su entrada en `public.py`. — RF-20, RF-21
  - Hecho cuando: `tests/test_strength_scalar.py` en verde (las dos formas punto a punto, los códigos, la
    regla 7 y los dos tests de tiempos) y los de validación sin cambios.
- [x] **T11** Validación del cambio.

### Validación del cambio (2026-12-17, T11)

| RF | Test (`tests/test_strength_scalar.py`) | Resultado |
|---|---|---|
| RF-20 | `test_mohr_coulomb_value_by_value_is_the_batch`, `test_barton_bandis_value_by_value_is_the_batch_across_its_limits` (σn = 0 de los dos signos, tracción, alrededor de 70°, 77,7°, 81°, 90° y JCS, JRC = 0, φr = 89°, cinco ángulos máximos, con ondulación y sin ella), `test_the_power_curve_value_by_value_is_the_batch_across_its_limits` (σn + d = 0 con b < 1, = 1 y > 1, a = 0, una potencia que desborda), `test_random_properties_value_by_value_are_the_batch` (2000 propiedades al azar, 40 tensiones cada una): τ, las dos marcas y S con A = 2,7 y A = 0, a 4 ulp por lo que tan amplifica el redondeo de θ; `test_on_the_development_machine_the_two_forms_give_the_same_bits` (en Windows, los mismos bits); `test_the_maximum_angle_and_the_waviness_move_the_number` (regla 7); `test_the_property_is_kept_as_given` | verde |
| RF-21 | `test_a_bad_property_is_refused_with_the_code_of_the_batches` (14 propiedades malas, el código de `shear_strength`), `test_more_than_one_property_is_refused`, `test_a_stress_force_or_area_that_is_not_a_number_is_refused_with_the_code_of_the_batches` | verde |
| Rendimiento | `test_a_hundred_thousand_strengths_of_barton_bandis_in_less_than_a_fifth_of_a_second` (0,08–0,09 s), `test_a_hundred_thousand_strengths_of_the_power_curve_in_less_than_a_fifth_of_a_second` (0,04 s) | verde |

- Tres errores metidos a propósito en las fórmulas escalares (el límite de 90° en 89°, el término de rugosidad
  de 1e-12 en σn ≥ JCS y la curva potencial por 1 + 1e-15, unas 4,5 ulp) ponen en rojo los tests de RF-20, y
  también log₁₀ por 1 + 1e-14 con la tolerancia final.
- La integración continua (Ubuntu) dio, con la primera tolerancia (4 ulp fijas), diferencias de hasta 227 ulp con
  Barton-Bandis a ángulos de hasta 89,7°: NumPy usa allí sus propias rutinas de tan y log₁₀. La tolerancia pasó a
  4 ulp por el condicionamiento de tan en θ (la spec, «Mismo valor»); en Windows siguen siendo los mismos bits.
- `shear` de una cara en contacto: ~0,25 µs con Barton-Bandis y ~0,15 µs con la curva potencial, frente a
  100–120 µs de `shear_force` con un caso, con el mismo número.
- La validación externa de las fórmulas no cambia (`test_strength_validation.py`, sin tocar). Suite entera:
  1265 pasados, 0 fallos (en paralelo, con los 35 tests de tiempos).
- Sin Qt: `tests/test_layers.py` en verde.
