# Tareas 008 — Sostenimiento: bulones, gunita y presión

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-004 y C-006, las dependencias duras,
están hechas; la blanda (C-009) se conecta como dice el plan.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_support_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un caso;
  `tests/test_support_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de sus fórmulas (autor y año), el convenio
  de direcciones (b̂ hacia la roca, normales exteriores) y las unidades (kN, kN/m, m, kPa, kN/m³).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos, tipos, tabla y resultados: `Code` gana los trece códigos 65–77; el subpaquete
  `ogr_coreblock/support/` con `BoltType`, `EfficiencyMethod`, `DeformationMode`, `BoltFailure`,
  `BOLT_PARAMETER_SLOTS`, `BOLT_PARAMETERS`, `BOLT_TYPES` (con los valores por defecto), las
  constantes de la gunita y los cinco resultados; sus entradas de tipo y constante en `public.py`.
  — RF-9, RF-15 y RF-20 (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los trece valores nuevos; los
    campos de los resultados son los del plan («Modelo de datos»); los valores por defecto son los de
    la spec (RF-9); `tests/test_layers.py` sigue en verde.

- [x] **T2** Validación de propiedades (privada) y `bolt_capacity`: anclado, inyectado con adherida
  parcial, cable, split set, swellex, usuario y simple; La = 0; su entrada en `public.py`. — RF-2,
  RF-3–RF-7, RF-19, RF-21
  - Hecho cuando están en verde: cada tipo contra su fórmula cerrada en los tres tramos (P < T con los
    tres modos, P > T sin stripping, adherida de 8 m y de 0 m, split set sin rotura) a 1e-12; el
    empate da rotura; la tabla de usuario interpolada y nula fuera; La = 0 da 0 en todos; parámetros,
    tipo, tabla y longitudes malos con su código sin tocar los demás casos; dividir los parámetros por
    un coeficiente divide la capacidad (RF-19); la placa, B, Lb y la tabla mueven el número (regla 7).

- [x] **T3** `force_diagram` y su entrada en `public.py`. — RF-8
  - Hecho cuando están en verde: el diagrama del inyectado de la figura de las ayudas (stripping,
    rotura, arrancamiento en ese orden desde la boquilla, placa en el origen, cero al final); el del
    swellex sin placa empieza en cero; el anclado es constante; una distancia fuera de [0, L] tiene su
    código.

- [x] **T4** `bolt_crossing` y su entrada en `public.py`. — RF-1, RF-2
  - Hecho cuando están en verde: el bulón del manual de verificación (boquilla en la cara del talud)
    da Lw = 4,1917 m y La = 12,8083 m por la junta 1 con su normal; una boquilla un poco fuera entra
    después; los cuatro motivos (no toca, empieza dentro o entra por una junta, termina dentro, sale
    por la cara libre); un bloque de dos partes convexas; `kinds` decide por dónde se entra (regla 7);
    datos malos con su código.

- [x] **T5** `bolt_forces`: modos de deformación, eficiencias, tabla de fuerza, direcciones, modos de
  fallo, sumas activa y pasiva, y su entrada en `public.py`. — RF-10–RF-15, RF-20
  - Hecho cuando están en verde: los seis modos con bulones construidos para cada uno (y el bloque
    estable y el que cae); las 24 casillas de la tabla 1 de las ayudas; «Cosine», «Linear» (la fórmula
    escrita, también con un bulón vertical) y el binario, recortadas a [0, 1]; la tracción va por b̂ y
    el corte por −ŝ; compresión solo en F con eficiencia y sin corte; la simple ignora eficiencia y
    corte; `efficiency`, `shear` y `active` mueven el número (regla 7); un bulón sin anclaje no aporta.

- [x] **T6** Gunita y presión: `shotcrete_force`, `pressure_force` y sus entradas en `public.py`.
  — RF-16–RF-18, RF-22
  - Hecho cuando están en verde: las trazas 10 + 12 m, 0,1 m y 100 → 220; un bloque de la 004 con una
    cara libre plana: perímetro = sus aristas con juntas, fuerza normal hacia la roca, peso γg t A; dos
    tramos con gunita no cuentan su arista común; presión normal p · A y con dirección; las sumas
    activa y pasiva; la máscara, el espesor, la resistencia, el peso, la dirección y `active` mueven
    el número (regla 7); datos malos con su código y las caras sin gunita o sin presión con normal NaN
    no lo son.

- [x] **T7** Validación externa (`tests/test_support_validation.py`). — NFR «Validación numérica»
  - Hecho cuando están en verde: los 18 FS de la tabla 2.1.5 del manual de verificación de cuñas en
    taludes con la geometría de la 004, `bolt_crossing`, `sliding_direction`, `bolt_forces` y la 006;
    el §7 del manual de teoría de túneles (e = 0,7071, 7,071 t, FS 0,933); la presión necesaria de la
    006 aplicada con `pressure_force` da el FS de diseño en el caso de partida de túneles.

- [x] **T8** Lotes y rendimiento (`tests/test_support_batches.py`). — RF-20, «Rendimiento»
  - Hecho cuando están en verde: seis cálculos públicos; lote vacío da resultados vacíos; un caso
    inválido en medio no cambia los demás y tiene NaN, `NONE` y −1; un lote con la propiedad por
    bloque y bulón es lo mismo que cada caso suelto; 10⁴ bloques × 20 bulones (cruce y fuerzas) en
    menos de 0,5 s.

- [x] **T9** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, los casos de «Validación numérica» citan su fuente,
    la suite entera pasa y la spec, el roadmap, el `CHANGELOG.md` y los avisos a los programas dicen lo
    que hay.

Todos los RF aparecen en alguna tarea: RF-1 (T4), RF-2 (T2, T4), RF-3 a RF-7 (T2), RF-8 (T3), RF-9
(T1), RF-10 a RF-14 (T5), RF-15 (T1, T5), RF-16 a RF-18 (T6), RF-19 (T2), RF-20 (T1, T5, T8), RF-21
(T2), RF-22 (T6).

## Validación (2026-12-07)

Cerrada el 2026-12-07: hechas T1–T9. Llega a los programas con la etiqueta `v0.2.0`. [Desfasado: no hubo
`v0.2.0`; llegó con la `v0.1.0`.]

## Cambio 2026-12-17: el eje de «Linear» y el bulón que se acorta (RF-11, RF-12, RF-15, RF-23)

Petición de OGR InfraBlock (su R01-18), decidida por la propietaria el 2026-12-17 (spec, «Cambio 2026-12-17»).

- [x] **T10** La spec: RF-11, RF-12 y RF-15 cambiados, RF-23 nuevo, las dos decisiones de la reevaluación
  apuntadas como resueltas. — RF-11, RF-12, RF-15, RF-23
- [x] **T11** Tests primero y código: `axis` por nombre en `bolt_forces` (la vertical si no se da, sus
  códigos), ẑ en `_efficiency`, eficiencia 0 y compresión para el bulón que se acorta con los tres
  métodos. — RF-12, RF-20, RF-21, RF-23
  - Hecho cuando: `test_the_linear_efficiency_takes_the_axis_of_the_excavation`,
    `test_the_axis_is_one_for_all_the_blocks_or_one_per_block`,
    `test_a_bolt_that_gets_shorter_gives_nothing_with_any_efficiency` y los códigos de `axis` en
    `test_each_bad_datum_of_the_forces_has_its_code` en verde, y los 18 FS de la validación sin cambios.
- [x] **T12** Validación del cambio.

### Validación del cambio (2026-12-17, T12)

| RF | Test | Resultado |
|---|---|---|
| RF-11, RF-23 | `test_a_bolt_that_gets_shorter_gives_nothing_with_any_efficiency` (A y C, los tres métodos, con y sin corte; sin eficiencia y la fuerza simple como antes; la binaria con un bulón que se alarga, 1) | verde |
| RF-12 | `test_the_linear_efficiency_takes_the_axis_of_the_excavation` (la fórmula de la ayuda con el eje del túnel, uno no unitario y la vertical por defecto; regla 7 para `axis`; los otros métodos no lo miran) | verde |
| RF-15 | el mismo de RF-23 (compresión); `test_the_failure_mode_of_a_bolt` sin cambios | verde |
| RF-20 | `test_the_axis_is_one_for_all_the_blocks_or_one_per_block` | verde |
| RF-21 | `test_each_bad_datum_of_the_forces_has_its_code` (eje nulo y no finito) | verde |

- Los 18 FS de la tabla 2.1.5 y el §7 del manual de teoría de túneles (`test_support_validation.py`), sin
  cambios: ninguno usa «Linear» ni un bulón que se acorta.
- **Falta por probar aquí**: los FS de la referencia de túneles (`W08` a 1e-4, `W11`), que necesitan la
  geometría y las capturas de OGR InfraBlock; los comprueba él al fijar la `v0.1.15`.


## Cambio 2026-12-20: sin eficiencia, un bulón en el modo F no aplica fuerza (RF-11, RF-15)

Petición de OGR SupraBlock (su R02-02), decidida por la propietaria el 2026-12-20 (spec, «Cambio 2026-12-20»).

- [x] **T13** La spec: RF-11 y RF-15 cambiados, la decisión del 2026-12-17 corregida para el modo F. — RF-11, RF-15
- [x] **T14** Tests primero y código: en `_applied` el modo F sin corte da nada con o sin eficiencia, y la marca
  de compresión de F deja de depender de la eficiencia; la verificación 2.2 de la rotura plana con su bulón a 25°
  y 60° en `test_support_validation.py`. — RF-11, RF-15
  - Hecho cuando: `test_the_table_of_the_applied_force_of_the_help` (la casilla F sin eficiencia ni corte, 0),
    `test_the_failure_mode_of_a_bolt` (compresión en F también sin eficiencia),
    `test_a_bolt_that_gets_shorter_gives_nothing_with_any_efficiency` (A y C sin eficiencia, como antes) y
    `test_a_bolt_in_mode_f_without_efficiency_does_not_push_the_planar_block` en verde, y los 18 FS de la
    tabla 2.1.5 sin cambios.
- [x] **T15** Validación del cambio.

### Validación del cambio (2026-12-20, T15)

| RF | Test | Resultado |
|---|---|---|
| RF-11 | `test_the_table_of_the_applied_force_of_the_help` (la casilla F sin eficiencia ni corte, 0; las otras 23 como la ayuda) y `test_a_bolt_in_mode_f_without_efficiency_does_not_push_the_planar_block` (V: la verificación 2.2 de rotura plana con el bulón a 25°, modo D, y a 60°, modo F, pasivo y activo; FS, motriz y resistente medidos en la referencia) | verde (antes del código, rojo en F: 0,7247) |
| RF-15 | `test_the_failure_mode_of_a_bolt` (compresión en F con y sin eficiencia; corte con corte; E sin eficiencia, tracción; fuerza simple y bloque quieto, como antes) y el mismo de V | verde |
| RF-23 | `test_a_bolt_that_gets_shorter_gives_nothing_with_any_efficiency` sin cambios (A y C sin eficiencia, tracción) | verde |

- Los 18 FS de la tabla 2.1.5 y el §7 del manual de túneles, sin cambios (modo D, y D o A/C).
- El guion de la revisión 02 de OGR SupraBlock (`verificar_R02_02.py nucleo`, con su `.venv` y este árbol por
  delante en `PYTHONPATH`) da lo mismo que su `R02_02_propuesta.txt` en FS, fuerzas y modo de deformación de las
  110 filas; difieren solo las diez filas que cambian (las dos de 60° sin eficiencia ni corte y la cuña de 50° a
  85°), en el modo de fallo, que pasa a `COMPRESSION` como pide la spec (el guion parcheaba solo la fuerza).
- **Falta por probar**: la captura de los dos casos de 60° en la referencia, el modo E y la cuña inclinada
  (pruebas a mano de la revisión 02 de OGR SupraBlock). Si dicen otra cosa, se cambia la spec.

Suite entera: `Passed: 486  Failed: 0  Skipped: 0` (en paralelo y en serie). Archivos:
`tests/test_support_properties.py` (P), `tests/test_support_bolts.py` (B),
`tests/test_support_surface.py` (S), `tests/test_support_validation.py` (V, los casos externos) y
`tests/test_support_batches.py` (L).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | B `test_the_bolt_of_the_verification_manual_crosses_joint_1`, `test_a_head_off_the_face_or_rounded_into_it_still_enters_by_the_face`, `test_a_bolt_through_a_block_of_two_convex_parts`; V `test_the_bolt_model_verification_of_the_slope_wedge_program` | verde |
| RF-2 | B `test_why_a_bolt_does_not_act` (los cuatro motivos), `test_the_kinds_of_the_faces_decide_where_a_bolt_may_enter_and_leave` (regla 7 para `kinds`), `test_without_anchored_length_no_bolt_holds_anything`, `test_a_bolt_without_anchorage_applies_nothing` | verde |
| RF-3 | B `test_a_simple_bolt_gives_its_force_wherever_the_joint_cuts_it`, `test_a_simple_bolt_ignores_efficiency_and_shear`; V (fila de la fuerza simple) | verde |
| RF-4 | B `test_a_mechanically_anchored_bolt_is_the_least_of_its_three_capacities_anywhere`; V (filas del anclado) | verde |
| RF-5 | B `test_a_grouted_dowel_with_its_plate_weaker_than_its_bar_has_the_three_modes`, `test_a_plate_stronger_than_the_bar_suppresses_stripping`, `test_the_bonded_length_is_measured_from_the_end_of_the_bolt` (regla 7 para Lb), `test_a_dowel_without_bond_holds_nothing`; V (inyectado al 100 % y de 8 m) | verde |
| RF-6 | B `test_cable_split_set_and_swellex_are_bonded_along_their_whole_length`; V (cable, split set, swellex) | verde |
| RF-7 | B `test_a_user_defined_bolt_interpolates_its_table_from_the_head_and_is_null_outside_it`, `test_the_failure_mode_of_a_bolt` | verde |
| RF-8 | B `test_the_diagram_of_a_grouted_dowel_is_that_of_the_figure_of_the_help`, `test_without_plate_the_diagram_starts_at_zero_and_an_anchored_bolt_is_flat`, `test_the_diagrams_of_several_properties_and_a_distance_outside_the_bolt` | verde |
| RF-9 | P `test_the_default_values_of_each_type_are_those_of_the_spec`; V (cada fila usa los valores por defecto) | verde |
| RF-10 | B `test_the_six_deformation_modes`, `test_a_falling_block_opens_every_joint_and_a_stable_one_has_no_mode`; V (modo D en el manual; D y A/C en el §7 de túneles) | verde |
| RF-11 | B `test_the_table_of_the_applied_force_of_the_help` (las 24 casillas; regla 7 para `efficiency` y `shear`) | verde |
| RF-12 | B `test_the_efficiency_by_each_method` (los cuatro métodos, E/F, recorte); V `test_the_worked_example_of_the_tunnel_theory_manual` (e = 0,7071) | verde |
| RF-13 | B `test_the_table_of_the_applied_force_of_the_help` (tracción por b̂, corte por −ŝ) | verde |
| RF-14 | B `test_the_sums_of_the_active_and_the_passive_bolts` (regla 7 para `active`) | verde |
| RF-15 | P `test_the_results_have_the_fields_of_the_plan`; B `test_the_failure_mode_of_a_bolt` (compresión, corte, diagrama, usuario) | verde |
| RF-16 | S `test_the_example_of_the_help_traces_of_10_and_12_m` (220 t), `test_the_shotcrete_on_the_slope_face_of_a_block_of_spec_004`, `test_faces_with_shotcrete_add_up_and_the_edge_between_them_is_not_sheared`, `test_the_mask_and_each_property_of_the_shotcrete_move_the_numbers` | verde |
| RF-17 | S los mismos (peso); P `test_the_defaults_of_shotcrete_are_those_of_the_slope_program` | verde |
| RF-18 | S `test_a_pressure_on_a_flat_face_is_p_times_its_area_normal_to_it`, `test_a_pressure_with_a_direction_and_the_active_and_passive_sums` (regla 7 para `direction` y `active`); V `test_the_support_pressure_of_spec_006_applied_as_a_pressure_gives_the_design_factor_of_safety` | verde |
| RF-19 | B `test_the_capacity_is_linear_in_the_parameters` | verde |
| RF-20 | L `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`, `test_a_property_per_bolt_spreads_to_every_block_and_the_options_per_block_and_bolt`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |
| RF-21 | B `test_each_bad_datum_of_a_bolt_has_its_code_and_the_others_are_kept`, `test_a_bad_table_has_its_code_only_for_a_user_defined_bolt`, `test_each_bad_datum_of_a_crossing_has_its_code`, `test_each_bad_datum_of_the_forces_has_its_code`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |
| RF-22 | S `test_each_bad_datum_of_the_shotcrete_has_its_code`, `test_each_bad_datum_of_a_pressure_has_its_code` | verde |
| Rendimiento | L `test_ten_thousand_blocks_with_twenty_bolts_in_less_than_half_a_second` (0,32 s, el mejor de cinco, con el procesador ocupado por otros trabajos) | verde |

- Los 18 FS de la tabla 2.1.5 del manual de verificación de cuñas en taludes salen con la geometría de
  la 004, `bolt_crossing`, `sliding_direction` de la 006, `bolt_forces` y `block_equilibrium`, todos a
  menos de 0,00005 de lo impreso (tolerancia ±0,0001). El §7 del manual de teoría de túneles: e =
  0,7071, 7,071 t y FS 0,933, el mismo si el bulón sale por la junta 1 (D) o por la 2 (A o C).
- Sin Qt: `tests/test_layers.py` en verde. La spec no dibuja: no hay lista UX.
- **Al implementar** (sin cambio de spec): el recuento de la tabla 2.1.5 es 18, no 17 (el inyectado de
  8 m tiene dos filas); corregido en la spec y en el plan. La comprobación de la tabla de usuario solo
  mira los bulones de usuario, para el rendimiento.
- **Queda para la propietaria** (spec, «Decisiones», marcadas **[SIN FUENTE]**): la frontera entre los
  modos A y C, el bulón que se acorta en una junta que se abre, la capacidad nula fuera de la tabla de
  usuario, el orden del empate de modos de fallo, el ŝ de los bulones activos y qué aristas corta cada
  tramo de gunita; y la anomalía de la fórmula lineal, que se implementa tal como la escriben las
  ayudas.

## Cambio del 2026-12-23: el diagrama de un bulón y su intersección en el espacio (RF-24 a RF-26)

Comprobación (regla 10): C-002, C-004 y C-005 siguen hechas; nada nuevo.

- [x] **T16** `support/drawing.py` (`bolt_diagram`, `intersection_mark`), sus resultados, `BOLT_FAILURE_COLOURS` y los
  nombres en `public.py`. — RF-24, RF-25, RF-26
  - Hecho cuando: las formas cerradas salen y los dos cálculos pasan los tests de lotes de la spec.
  - Hecho el 2026-12-23.

### Validación del cambio del 2026-12-23

D `test_support_drawing.py`, B `test_support_batches.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-24 | D `test_a_mechanically_anchored_bolt_is_a_horizontal_line_along_the_whole_bolt`, `test_a_swellex_strips_then_breaks_then_pulls_out`, `test_the_mode_a_bolt_acts_with_changes_its_diagram_only_in_shear_and_compression`, `test_the_diagram_is_square_to_the_bolt_in_its_plane_with_the_first_axis_that_gives_one`, `test_the_number_of_points_and_the_scale_move_the_strokes`, `test_what_cannot_be_drawn_says_why_and_leaves_the_rest`; B (todos) | verde |
| RF-25 | D `test_the_mark_is_a_cross_where_the_bolt_leaves_its_block`; B (todos) | verde |
| RF-26 | D `test_every_failure_mode_has_a_colour_of_its_own` | verde |
