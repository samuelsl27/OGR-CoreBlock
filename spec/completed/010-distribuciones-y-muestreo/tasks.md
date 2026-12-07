# Tareas 010 — Distribuciones, muestreo y resultados probabilísticos

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-001 y C-002, las dependencias duras,
están hechas; no hay blandas.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_statistics_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9). Toda prueba estadística con semilla fija.
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un caso;
  `tests/test_statistics_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de sus fórmulas y las unidades.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos y tipos: `Code` gana 82–94; el subpaquete `ogr_coreblock/statistics/` con
  `Distribution`, `DistributionInfo`, `DISTRIBUTIONS`, `DISTRIBUTION_SLOTS` y los resultados; sus
  entradas de tipo y constante en `public.py`. — RF-1, RF-22 (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los trece valores nuevos; la
    tabla tiene los ocho tipos de RF-1 en su orden con clave, si usan la desviación y si son solo
    positivos; el enum sin valor 0; los campos de los resultados son los del plan; `test_layers` sigue
    en verde.

- [x] **T2** `check_distribution` y `three_sigma`, con la madre e intervalo de cada caso. — RF-2, RF-3,
  RF-4, RF-5, RF-6, RF-7 (límites)
  - Hecho cuando están en verde: mínimo y máximo de RF-2; el valor fijo con los dos relativos a 0 y en
    Ninguna; la masa de la normal truncada; cada motivo de RF-6 con su código y los demás casos
    intactos; los parámetros que un tipo no usa pueden ser NaN; 3σ pone tres desviaciones (tres
    medias en la exponencial) y no cambia los tipos sin desviación.

- [x] **T3** `distribution_density` y `distribution_quantile`. — RF-2, RF-3, RF-4, RF-7
  - Hecho cuando están en verde: la densidad integra 1 en [mínimo, máximo] y es 0 fuera; la función de
    distribución de la triangular y de la exponencial truncada contra sus fórmulas cerradas (1e-12);
    la inversa es la inversa de la función de distribución y no sale de [mínimo, máximo], también
    con la truncación por la cola; el valor fijo da su escalón y su valor; u fuera de [0, 1] da
    `PROBABILITY_INVALID`.

- [x] **T4** `ks_statistic`. — RF-21
  - Hecho cuando están en verde: D de una muestra pequeña calculado a mano; D = 0 imposible y D ≤ 1;
    los valores NaN no cuentan y `count` lo dice; una muestra sin valores da `NOT_ENOUGH_VALUES`.

- [x] **T5** Fisher: `fisher_k`, `fisher_deviation`, `fisher_orientations`, `normalize_plane`. — RF-8,
  RF-9
  - Hecho cuando están en verde: θ = 81°/√K en los dos sentidos; con u₁ = 0 la orientación media y el
    ángulo 0; el ángulo de cada muestra es el de la fórmula; K muy grande sin pérdida de precisión y K
    muy pequeño casi uniforme; K o θ no positivos con su código; buzamientos negativos o mayores de 90°
    y direcciones que cruzan 0°/360° normalizados como en RF-9.

- [x] **T6** `Sampling` y sus variables, `SamplingError`, `SamplingMethod`, `DEFAULT_SEED`,
  `DEFAULT_CORRELATION`, `SampleResult`, sin correlación. — RF-10, RF-11, RF-12, RF-14, RF-23
  - Hecho cuando están en verde: cada motivo de RF-23 con su nombre; columnas y nombres (dos por
    orientación); Latin Hypercube con una muestra por estrato y Monte Carlo sin estratos; la misma
    semilla da las mismas muestras y otra semilla otras; una variable no cambia al añadir, quitar o
    reordenar las demás; la semilla del reloj sale en el resultado y la repite; una variable mala
    tiene su código y su columna NaN; N = 0, N = 1 y ninguna variable.

- [x] **T7** La correlación de Iman y Conover en `Sampling`. — RF-13, RF-23
  - Hecho cuando están en verde: con N = 1000 y ρ = −0,5 la correlación de rangos a ±0,05; cada
    columna tiene los mismos valores que sin correlación y conserva sus estratos; la primera variable
    no cambia; ρ = ±1 da rangos iguales u opuestos; N < 3, ρ = 0 o una variable fija: nada cambia.

- [x] **T8** `value_statistics`, `fs_statistics` y `reliability_index`. — RF-15, RF-16, RF-17, RF-20
  - Hecho cuando están en verde: conteos, media, desviación (n − 1), mínimo y máximo a mano; los
    infinitamente estables fuera de la media y contados aparte; NaN cuenta como inválido; las dos
    probabilidades a mano; los dos índices con sus fórmulas; todos inválidos o todos estables sin
    dividir por cero; el FS de diseño mueve las probabilidades (regla 7) y uno malo da su código; M
    conjuntos a la vez.

- [x] **T9** `histogram` y `percentiles`. — RF-18, RF-20
  - Hecho cuando están en verde: frecuencias absolutas y relativas, acumulada y bordes a mano; 30
    intervalos por defecto; el rango dado mueve el histograma (regla 7) y uno malo da su código;
    valores iguales; percentiles 0, 50 y 100 y la interpolación lineal; un percentil fuera de [0, 100]
    con su código.

- [x] **T10** `best_fit`. — RF-19, RF-20
  - Hecho cuando están en verde: cada candidata con la media, la desviación, el mínimo y el máximo de
    la muestra; su D es el de `ks_statistic`; gana el menor; NaN en las que no se pueden definir y en
    las solo positivas con valores negativos; valores iguales → Ninguna; sin valores →
    `NOT_ENOUGH_VALUES`.

- [x] **T11** Lotes y rendimiento: `tests/test_statistics_batches.py`. — RF-22, «Rendimiento»
  - Hecho cuando están en verde: todos los cálculos están en la lista; un lote vacío da resultados
    vacíos; un caso inválido no cambia los demás; 10⁴ × 20 en Latin Hypercube con una correlación en
    < 0,2 s, el resumen de 10⁵ en < 0,1 s y el mejor ajuste de 10⁵ en < 0,5 s (en `TIMED`).

- [x] **T12** Validación estadística y externa: `tests/test_statistics_validation.py`. — RF-2–RF-4,
  RF-8, RF-10, RF-13, RF-15, RF-17, RF-19
  - Hecho cuando están en verde: los puntos de «Validación numérica» de la spec (Monte Carlo y Latin
    Hypercube, momentos de cada tipo, Fisher, correlación, ajuste, Sau Mau Ping de Hoek 2007 e índice
    lognormal del tutorial de taludes).

- [x] **T13** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test → resultado en este archivo), la
    suite entera pasa, la spec queda en `spec/completed/`, el roadmap la marca «Hecho», el
    `CHANGELOG.md` la lista y los avisos a OGR SupraBlock y OGR InfraBlock están en la carpeta de
    prompts de Block.

Todos los RF están en alguna tarea.

## Validación (2026-12-07)

Dependencias (regla 10): C-001 y C-002, las duras, están hechas (`spec/completed/`, «Hecho» en el
roadmap). Suite entera: **Passed: 617, Failed: 0, Skipped: 0** (en paralelo, 13 procesos; 14 tests de
tiempos al final). La spec no toca la interfaz: no hay lista UX que marcar.

Archivos de test: D `tests/test_statistics_distributions.py`, F `tests/test_statistics_fisher.py`, S
`tests/test_statistics_sampling.py`, R `tests/test_statistics_summary.py`, V
`tests/test_statistics_validation.py`, L `tests/test_statistics_batches.py`.

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | D `test_the_distributions_are_the_eight_of_the_spec_in_its_order`, `test_the_table_cannot_be_changed`, `test_a_fixed_value_is_none_or_both_relative_limits_zero` (los parámetros que no usa) | verde |
| RF-2 | D `test_the_limits_are_the_mean_minus_and_plus_the_relative_ones`, `test_a_fixed_value_is_none_or_both_relative_limits_zero`, `test_the_mass_is_the_probability_of_the_parent_between_the_limits`, `test_the_inverse_is_the_inverse_of_the_distribution_function_and_stays_inside`; V `test_monte_carlo_samples_of_a_truncated_normal_have_its_mean_and_deviation` | verde |
| RF-3 | D `test_the_triangular_and_the_truncated_exponential_are_their_closed_forms`, `test_the_triangular_and_the_beta_accept_their_extreme_means`; V `test_untruncated_samples_recover_the_mean_and_deviation_they_were_given` (beta, gamma, triangular, exponencial) | verde |
| RF-4 | V `test_untruncated_samples_recover_the_mean_and_deviation_they_were_given` (lognormal) | verde |
| RF-5 | D `test_three_sigma_sets_the_relative_limits_to_three_deviations` | verde |
| RF-6 | D `test_each_reason_of_rf_6_has_its_code` (los ocho motivos), `test_bad_probabilities_and_bad_distributions_have_their_codes` | verde |
| RF-7 | D `test_the_mass_is_the_probability_of_the_parent_between_the_limits`, `test_the_density_integrates_one_between_the_limits_and_is_zero_outside`, `test_the_triangular_and_the_truncated_exponential_are_their_closed_forms`, `test_a_fixed_value_has_its_step_and_its_value` | verde |
| RF-8 | F `test_the_angular_deviation_is_81_degrees_over_the_root_of_k`, `test_a_dispersion_that_is_not_a_finite_positive_number_has_its_code`, `test_the_first_probability_zero_gives_the_mean_orientation`, `test_the_angle_with_the_mean_is_the_inverse_of_fisher`, `test_half_a_turn_of_the_second_probability_is_the_opposite_side_of_the_mean`, `test_a_very_large_k_keeps_the_precision_and_a_very_small_one_is_uniform_on_the_sphere`, `test_bad_mean_orientations_dispersions_and_probabilities_have_their_codes`; V `test_fisher_samples_have_their_k_their_mean_and_the_distribution_of_their_angle` | verde |
| RF-9 | F `test_sampled_planes_are_normalised_to_the_ranges_of_spec_002`, `test_a_plane_that_is_not_finite_has_its_code`; S `test_the_columns_are_named_and_an_orientation_has_two` (cruza 0°/360°) | verde |
| RF-10 | S `test_latin_hypercube_has_one_sample_per_stratum_and_monte_carlo_does_not`, `test_the_defaults_are_those_of_the_reference_programs`; V `test_latin_hypercube_samples_one_per_stratum_and_pass_the_test_of_their_distribution` | verde |
| RF-11 | S `test_the_same_seed_gives_the_same_samples_and_another_seed_others`, `test_a_variable_does_not_change_with_the_others_or_their_order`, `test_the_defaults_are_those_of_the_reference_programs` | verde |
| RF-12 | S `test_a_variable_seed_is_taken_from_the_clock_and_given_back_to_repeat_it` | verde |
| RF-13 | S `test_the_correlation_is_imposed_on_the_ranks_without_changing_any_value`, `test_a_correlation_of_one_gives_the_same_ranks_and_of_minus_one_the_opposite`, `test_the_correlation_moves_with_its_coefficient` (regla 7), `test_too_few_samples_no_correlation_or_a_fixed_variable_change_nothing`; V `test_the_rank_correlation_of_cohesion_and_friction_is_the_one_asked` | verde |
| RF-14 | S `test_the_columns_are_named_and_an_orientation_has_two`, `test_fixed_values_no_samples_one_sample_and_no_variable` | verde |
| RF-15 | R `test_the_probabilities_of_failure_and_of_sliding_by_hand`, `test_the_design_factor_of_safety_moves_the_probabilities` (regla 7), `test_a_bad_design_factor_of_safety_has_its_code`, `test_nothing_is_divided_by_zero`; V `test_the_probabilistic_sau_mau_ping_slope_of_hoek` | verde |
| RF-16 | R `test_the_statistics_of_the_valid_finite_values_and_the_counts_apart`, `test_the_infinitely_stable_blocks_do_not_enter_the_mean`, `test_nothing_is_divided_by_zero` | verde |
| RF-17 | R `test_the_reliability_index_with_both_hypotheses`, `test_the_factor_of_safety_statistics_carry_both_reliability_indices`; V `test_the_lognormal_reliability_index_of_the_probabilistic_tutorial_of_slopes` | verde |
| RF-18 | R `test_the_histogram_by_hand`, `test_thirty_intervals_by_default`, `test_a_range_moves_the_histogram_and_leaves_out_what_is_outside` (regla 7), `test_equal_values_a_bad_range_bad_intervals_and_no_values`, `test_percentiles_by_linear_interpolation`, `test_a_bad_percentile_or_no_values_have_their_codes` | verde |
| RF-19 | R `test_each_candidate_has_the_mean_deviation_and_limits_of_the_sample_and_its_statistic`, `test_a_candidate_that_cannot_be_defined_or_is_only_positive_with_negative_values_has_no_statistic`, `test_equal_values_are_a_fixed_value_and_no_values_are_not_enough`; V `test_each_kind_fitted_to_its_own_samples_is_not_rejected`, `test_the_best_fit_is_the_kind_or_one_that_contains_it`, `test_the_probabilistic_sau_mau_ping_slope_of_hoek` | verde |
| RF-20 | R `test_m_sets_at_once_are_each_set_alone`; los resúmenes no suponen que los valores sean FS: R `test_the_histogram_by_hand`, `test_percentiles_by_linear_interpolation`, `test_each_candidate_has_the_mean_deviation_and_limits_of_the_sample_and_its_statistic` (valores cualesquiera) | verde |
| RF-21 | D `test_the_statistic_of_a_small_sample_by_hand`, `test_nan_values_do_not_count_and_no_value_is_not_enough`, `test_the_statistic_is_between_zero_and_one_and_falls_with_a_good_sample` | verde |
| RF-22 | L `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |
| RF-23 | S `test_a_plan_that_makes_no_sense_is_refused_with_its_reason_and_name` (los ocho motivos y N negativo), `test_the_plan_cannot_be_changed`, `test_a_variable_that_defines_no_distribution_has_its_code_and_nan` | verde |

«Validación numérica» y «Rendimiento»:

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| Normal truncada φ 35 ± 5 en [15, 70] y 10 ± 4 en [6, 12], N = 10⁵ | Hoek (2007); Johnson, Kotz y Balakrishnan (1994) | 3σ/√N; ±2 % | verde |
| Media y desviación de los siete tipos sin truncar, N = 10⁵ | RF-3, RF-4; Law y Kelton (1991) | 3σ/√N; ±2 % | verde |
| Latin Hypercube: un estrato por muestra, K-S | McKay et al. (1979); Massey (1951) | exacto; < 1,63/√N | verde |
| Fisher K = 20, N = 10⁴ (Monte Carlo y Latin Hypercube) | Fisher (1953) | K ±5 %; 0,5°; K-S al 1 % | verde |
| Correlación −0,5, N = 1000 | Iman y Conover (1982) | ±0,05 | verde |
| Ajuste: su tipo no rechazado / elegido su tipo o uno que lo contiene | Massey (1951); Hoek (2007) | ≥ 95 de 100 | verde |
| Sau Mau Ping probabilístico: 1,3406; 0,2337; 6,6 %; beta D = 0,020 | Hoek (2007), cap. 8: 1,34; 0,23; 6,4 %; beta | ±0,01; ±0,01; ±1 %; < 0,023 | verde |
| Índice de fiabilidad lognormal −0,5857 | Tutorial probabilístico del programa de taludes | ±5·10⁻⁵ | verde |
| 10⁴ × 20 Latin Hypercube con una correlación | «Rendimiento» | < 0,2 s | verde (0,065 s el mejor de tres) |
| Resumen de 10⁵ (estadísticos, histograma, 3 percentiles) | «Rendimiento» | < 0,1 s | verde (0,005 s) |
| Mejor ajuste de 10⁵ | «Rendimiento» | < 0,5 s | verde (0,07 s) |

Criterios de finalización: todos los RF con su test en verde y la suite entera en verde; todas las
pruebas estadísticas con semilla fija; los infinitamente estables fuera de la media
(`test_the_infinitely_stable_blocks_do_not_enter_the_mean`).

Veredicto: **completa**. Queda para la propietaria revisar las decisiones de la reevaluación (spec,
«Decisiones»), en especial la marcada **[SIN FUENTE]** (mínimo negativo en una distribución solo
positiva). El contraste con el tutorial probabilístico de túneles pasa a I-012.
