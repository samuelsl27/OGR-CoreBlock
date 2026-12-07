# Tareas 013 — Escalado de bloques

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-004, la dependencia dura, está hecha; no
hay blandas.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_geometry_scaling_validation.py`, con su fuente en el docstring y sin nombrar el programa
  de referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea; los cálculos, con su
  ejemplo de un caso, y con su párrafo «Units:» (spec 012).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos y tipos: `Code` gana 105–107; `ScaleParameter`, `MeasuresResult`, `ScaleResult`,
  `LineScaleResult`; sus entradas en `public.py`; la fila de `geometry/` en `AGENTS.md`. — RF-5, RF-6
  (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los tres valores; los campos de
    los resultados son los del plan; el orden de `ScaleParameter`.

- [x] **T2** `block_measures`. — RF-1
  - Hecho cuando están en verde: las siete medidas de un tetraedro trirrectángulo con dos caras libres
    a mano; «longest» y «total» dan trazas distintas (regla 7); sin caras libres, traza y área 0 y
    altura NaN; peso NaN sin peso específico; longitud NaN sin dirección; un bloque compuesto; el bloque
    plano por defecto del programa de taludes y la cuña del §9 del manual de túneles.

- [x] **T3** `scaled_half_spaces`. — RF-2, RF-3
  - Hecho cuando están en verde: con las caras quietas por el centro, el bloque escalado es el
    homotético (vértices c + s (v − c)) y sus medidas × s, s², s³ a 1e-12; `moves` cambia el resultado
    (regla 7); s = 1 no cambia nada; centro NaN, fuera de una junta, y s fuera de (0, 1] con su código.

- [x] **T4** `scale_block`: el factor de cada parámetro, el menor, el que gobierna, el empate, los
  límites ausentes, los que ya cumplen, el parámetro nulo, las medidas del bloque escalado y los
  códigos de los límites. — RF-4–RF-8
  - Hecho cuando están en verde: cada uno de los siete parámetros (y cada semiespacio en traza y
    persistencia) gobierna cuando es el más restrictivo, con el s de la fórmula y el parámetro en su
    límite; sin límites, s = 1 y `NONE`; un límite ≤ 0 o infinito, un peso sin peso específico y una
    longitud sin dirección, con su código.

- [x] **T5** El caso no homotético (barrido y bisección) y la monotonía. — RF-4
  - Hecho cuando están en verde: un bloque con una cara fija que no pasa por el centro se escala hasta
    que el parámetro queda en su límite a 1e-9; el volumen, el peso, el área expuesta, la altura, la
    longitud y las medidas de las caras quietas crecen con s en 100 bloques aleatorios; donde la traza
    de una junta no crece, el factor es el mayor que cumple en una rejilla fina (cambiado en T5: la
    traza de una junta que se mueve no es monótona, como suponía la spec).

- [x] **T6** `scale_to_line`. — RF-9
  - Hecho cuando están en verde: el cubo unidad escalado desde (3; 0,5; 0,5) toca la recta x = 2,
    y = 0,5 con s = 1/2; con el centro dentro, `found` False; una recta que ya toca el bloque, s = 1;
    un bloque compuesto; centro, punto y dirección malos con su código.

- [x] **T7** Lotes y rendimiento: los cuatro cálculos en `tests/test_geometry_batches.py` (lote vacío,
  caso inválido); 10⁴ bloques con dos límites en menos de 2 s (en `TIMED`). — RF-10, «Rendimiento»
  - Hecho cuando están en verde `tests/test_geometry_batches.py` y la suite entera.

- [x] **T8** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la suite entera pasa, la spec y el
    roadmap dicen «Hecho» y la carpeta pasa a `spec/completed/`.

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-004 hecha (`spec/completed/`, «Hecho» en el roadmap).
Suite entera: `Passed: 750  Failed: 0  Skipped: 0`, en paralelo y en serie (antes de la spec, 723).

Archivos de test: S = `test_geometry_scaling.py`, V = `test_geometry_scaling_validation.py`,
B = `test_geometry_batches.py`.

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | S `test_the_measures_of_a_tetrahedron_with_one_free_face_by_hand`, `test_longest_and_total_trace_on_two_free_faces` (regla 7), `test_without_free_faces_weight_or_direction`, `test_the_measures_of_a_block_of_two_parts`, `test_an_invalid_block_has_its_code_and_nan`; V `test_the_default_planar_block_of_the_slope_program`, `test_the_roof_wedge_of_section_9_of_the_tunnel_manual` | verde |
| RF-2 | S `test_with_the_still_faces_through_the_centre_it_is_the_homothety`, `test_what_moves_changes_the_block` (regla 7), `test_the_scaled_half_spaces_are_those_of_the_result` | verde |
| RF-3 | S `test_a_factor_of_one_changes_nothing_and_bad_data_have_their_codes`, `test_bad_limits_have_their_codes` (centro fuera) | verde |
| RF-4 | S `test_the_factor_of_each_kind_of_limit_is_the_ratio_to_its_power`, `test_without_limits_or_with_loose_ones_the_block_is_not_scaled`, `test_a_parameter_that_is_zero_never_governs`, `test_a_limit_is_met_by_bisection_when_a_still_face_is_off_the_centre`, `test_the_measures_of_nested_blocks_grow_with_the_factor_in_a_hundred_random_blocks`, `test_a_trace_that_does_not_grow_with_the_factor_gets_the_largest_factor_that_fits` | verde |
| RF-5 | S `test_each_parameter_governs_when_it_is_the_most_restrictive` (los siete), `test_a_tie_goes_to_the_first_in_the_order`, `test_the_parameters_in_the_order_of_the_ties` | verde |
| RF-6 | S `test_the_results_have_the_fields_of_the_plan`, `test_the_scaled_half_spaces_are_those_of_the_result`, `test_the_factor_of_each_kind_of_limit_is_the_ratio_to_its_power` (medidas del bloque escalado) | verde |
| RF-7 | S `test_each_parameter_governs_when_it_is_the_most_restrictive` (límites por semiespacio y por bloque), `test_a_tie_goes_to_the_first_in_the_order`, `test_without_limits_or_with_loose_ones_the_block_is_not_scaled` | verde |
| RF-8 | S `test_bad_limits_have_their_codes` | verde |
| RF-9 | S `test_the_cube_scaled_from_outside_touches_a_line_at_one_half`, `test_a_line_the_block_already_touches_and_one_it_never_will`, `test_a_block_of_two_parts_reaches_the_line_with_its_second_part`, `test_bad_data_of_the_line_have_their_codes` | verde |
| RF-10 | B `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |

«Validación numérica» y «Rendimiento»:

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| Homotecia: medidas × s, s², s³; vértices c + s (v − c) | Solución cerrada | 1e-12 | verde |
| Factor = (límite/actual)^(1/k) de los siete parámetros | Tutorial de tamaño de cuña del programa de cuñas en taludes | 1e-12 | verde |
| Gobierna el menor; empate al primero | Ayudas de escalado de los tres programas | exacto | verde |
| Bloque plano por defecto: 27,67 m, 555,5 m³, 14 443,1 kN | Notas de sesión y captura 122 del programa de taludes | media unidad de la última cifra | verde |
| Cuña de techo del §9: 5,208 m³, 5,103 m² | Manual de teoría del programa de túneles | media unidad de la última cifra | verde |
| Escalado no homotético: la medida en su límite | La propia medida | 1e-9 | verde |
| Monotonía de las medidas de bloques encajados (100 bloques) | — | 1e-9 | verde |
| Traza no monótona: el mayor factor que cumple | Rejilla de 991 factores | 1e-12 | verde |
| Cubo desde (3; 0,5; 0,5) y la recta x = 2: s = 1/2; dos partes: 2/3 | A mano | 1e-12 | verde |
| 10⁴ bloques, dos límites | «Rendimiento» | < 2 s | verde (0,35 s) |

Criterios de finalización: todos los RF con su test en verde y la suite entera en verde; la homotecia
y los casos del programa de taludes y del manual de túneles con su fuente; cada uno de los siete
parámetros gobierna cuando es el más restrictivo (`test_each_parameter_governs_when_it_is_the_most_restrictive`).

Veredicto: **completa**. Queda para la propietaria revisar las decisiones de la reevaluación (spec,
«Decisiones»), sobre todo la retirada del bloque máximo a los programas, el centro del escalado como
dato del programa, las marcadas **[SIN FUENTE]** (qué se mueve en una rotura plana, el centro de las
cuñas de encaje, el factor lineal en túneles) y el hallazgo de T5: la traza y la persistencia de una
junta no siempre crecen con el factor cuando una cara fija no pasa por el centro.
