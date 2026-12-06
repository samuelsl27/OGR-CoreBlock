# Tareas 003 — Proyección estereográfica (geometría)

> Estado: aprobadas y hechas (2026-12-06), todas seguidas.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): C-002, la única dependencia (dura),
está hecha.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_stereonet_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un
  caso; `tests/test_orientation_batches.py` fija cuántas funciones hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de su fórmula (autor y año) y el
  convenio; coordenadas en radios del disco (R = 1).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Lotes de 2 componentes y códigos nuevos: `to_batch` admite la forma del caso (`(2,)`)
  además del entero; `Code` gana `SEMI_ANGLE_NOT_FINITE` (20), `SEMI_ANGLE_OUT_OF_RANGE` (21),
  `FRICTION_ANGLE_NOT_FINITE` (22), `FRICTION_ANGLE_OUT_OF_RANGE` (23) y `BEYOND_PROJECTION` (24). —
  RF-7, RF-10, RF-11, RF-15
  - Hecho cuando: `test_the_code_values_are_fixed` con los cinco valores nuevos y los tests de
    `to_batch` con puntos (N, 2) (escalar, N = 0, forma incompatible → `ValueError`) están en verde.

- [x] **T2** Proyección de un punto: `stereonet.py`, `DiscPointResult`, `project(vectors, method,
  hemisphere, keep_sense)` con la forma vectorial del plan y la validación de las opciones
  (`ValueError`). — RF-1, RF-2, RF-3, RF-4, RF-5, RF-15, RF-18
  - Hecho cuando están en verde: plunge 90° → (0, 0), 0° → r = 1 en la dirección del trend, 45° →
    0,414214 y 0,541196; Norte arriba y Este a la derecha; hemisferio superior = inferior girado
    180°; una línea hacia arriba va a su opuesta y, con `keep_sense`, al mismo punto con
    `other_hemisphere`; un vector NaN (p. ej. una intersección `PARALLEL`) da `VECTOR_NOT_FINITE`;
    método o hemisferio desconocidos → `ValueError`; regla 7 para método, hemisferio y
    `keep_sense`; **validación**: Amadei ec. 1, 2, 4, 8 y 12, tesis ec. 3.2.

- [x] **T3** Proyección inversa: `DiscLineResult`, `unproject(points, method, hemisphere)` por la
  proyección completa, con `outside`, `vertical` y `BEYOND_PROJECTION`. — RF-6, RF-7
  - Hecho cuando están en verde: centro → trend 0° y `vertical`; borde → plunge 0° con el trend de
    la dirección del punto; fuera del disco → línea del otro hemisferio y `outside`; igual área más
    allá de √2 → `BEYOND_PROJECTION`; inversa ∘ directa = identidad a 1e-10° dentro y fuera del
    disco y en los dos hemisferios; un punto NaN → `POINT_NOT_FINITE`; **validación**: Amadei ec. 1
    y 3 (Oa · Oa' = R²) y Brady y Brown (2004) ec. 9.1–9.2.

- [x] **T4** Círculo máximo como polilínea: `CurveResult`, `great_circle(normals, method,
  hemisphere, step)` con M = ⌈360 / paso⌉ + 1 muestras (+ 6 sitios para los cortes, como los conos:
  corregido al implementar). — RF-8, RF-17, RF-18
  - Hecho cuando están en verde: el plano vertical da un diámetro; el horizontal, el borde entero;
    cada punto, con la inversa, es una línea del plano (a 90° de su normal, 1e-10°); el polo está a
    90° de cada punto del círculo; el paso cambia M (regla 7) y un paso ≤ 0 → `ValueError`; una
    normal nula → `VECTOR_ZERO`.

- [x] **T5** Circunferencias exactas en igual ángulo: `CircleResult`, `great_circle_arc(normals,
  hemisphere)` y `small_circle_arc(axes, semi_angles, hemisphere)` por los dos extremos del cono
  en el plano vertical de su eje, con la marca `straight`. — RF-9
  - Hecho cuando están en verde: cada punto de `great_circle` en igual ángulo equidista del centro
    a 1e-9; un plano vertical → `straight`; un plano horizontal → centro (0, 0) y radio 1; un cono
    que pasa por el foco → `straight`; **validación**: Amadei ec. 9–11 (radio 1 / cos δ, centro a
    tan δ hacia α + 180° en el inferior y hacia α en el superior), ec. 5–6, paralelos de la red
    ecuatorial (radio tan φ, centro a 1 / cos φ) y de la polar (radio tan(φ/2)); tesis, fig. 3.4.

- [x] **T6** Conos como polilínea: `small_circle(axes, semi_angles, method, hemisphere, step)`,
  partido por el borde con NaN y continuado por el lado opuesto (M = ⌈360 / paso⌉ + 7). — RF-10,
  RF-17
  - Hecho cuando están en verde: θ = 0° da un punto; θ = 90° coincide con el círculo máximo del
    plano normal al eje; θ y 180° − θ dan el mismo conjunto de puntos; un cono de eje horizontal da
    dos tramos con NaN entre ellos y extremos en el borde; en igual ángulo cada punto equidista del
    centro de `small_circle_arc` (1e-9); θ fuera de [0°, 180°] → `SEMI_ANGLE_OUT_OF_RANGE`;
    **validación**: igual área, área encerrada = π (1 − cos θ) para varios ejes (Amadei §2.3,
    1e-6 relativo) y la proporción de 10⁵ direcciones uniformes en una corona (3σ).

- [x] **T7** Conos de fricción: `friction_cone(friction_angles, kind, method, hemisphere, step)` con
  `kind="poles"` (semiángulo φ) y `"planes"` (90° − φ), ambos de eje vertical. — RF-11
  - Hecho cuando están en verde: en igual ángulo el de polos es la circunferencia de radio tan(φ/2) y
    el de planos la de radio tan((90° − φ)/2); `kind` mueve el resultado (regla 7) y uno
    desconocido → `ValueError`; φ fuera de [0°, 90°] → `FRICTION_ANGLE_OUT_OF_RANGE`; un polo de un
    plano con buzamiento < φ cae dentro del de polos (Wyllie y Mah 2004, §2.6).

- [x] **T8** Redes: `NetResult`, `net(axes, interval, method, hemisphere, step)` con meridianos y
  paralelos. — RF-12, RF-13, RF-18
  - Hecho cuando están en verde: la red de eje 000/90 tiene meridianos radiales (diámetros) y
    paralelos concéntricos; la de 000/00, meridianos que pasan por N y S y paralelos centrados en
    el eje N–S; el intervalo cambia el número de curvas (regla 7) y uno ≤ 0 o > 90° →
    `ValueError`; **validación**: los meridianos de la red de eje 000/45 se juntan en el punto
    (0, tan 22,5°) en igual ángulo (ayuda de la estereografía, ±0,05 su lectura).

- [x] **T9** Borde y trazos radiales: `SegmentResult`, `border_point(azimuths)` y
  `azimuth_line(azimuths, hemisphere, diameter)`. — RF-14, RF-16
  - Hecho cuando están en verde: el punto del borde de 0°, 90°, 180° y 270° es N, E, S, O
    (exactos); el trazo radial va del centro al borde hacia el acimut en el inferior y hacia el
    opuesto en el superior; `diameter` lo prolonga al otro lado (regla 7); un acimut NaN →
    `AZIMUTH_NOT_FINITE`.

- [x] **T10** Rendimiento y lotes: las medidas de la spec en `tests/test_stereonet.py` (la mejor de
  tres) y el recuento de funciones de `tests/test_orientation_batches.py`. — RF-15, RNF
  - Hecho cuando están en verde: 10⁵ polos en menos de 50 ms, 1000 círculos máximos con paso de 1°
    en menos de 0,1 s y la red completa (intervalo 10°, paso 1°) en menos de 20 ms; N = 0 y un caso
    inválido en medio para todas las funciones nuevas (por el test que ya existe).

- [x] **T11** Validación final — todos los RF.
  - Hecho cuando: cada RF del 1 al 18 tiene al menos un test en verde (lista RF → test al final de
    este archivo); cada caso de «Validación numérica» está en `tests/test_stereonet_validation.py`
    con su fuente; los docstrings tienen la referencia de cada fórmula; la spec no dibuja, así que
    no hay lista UX; la suite entera pasa con `Failed: 0`.

## Cobertura de los RF

| RF | Tarea | RF | Tarea | RF | Tarea |
|---|---|---|---|---|---|
| RF-1 | T2 | RF-7 | T1, T3 | RF-13 | T8 |
| RF-2 | T2 | RF-8 | T4 | RF-14 | T9 |
| RF-3 | T2 | RF-9 | T5 | RF-15 | T1, T2, T10 |
| RF-4 | T2 | RF-10 | T1, T6 | RF-16 | T9 |
| RF-5 | T2 | RF-11 | T1, T7 | RF-17 | T4, T6 |
| RF-6 | T3 | RF-12 | T8 | RF-18 | T2, T4, T8 |

Todos los RF de la spec están en alguna tarea.

## Validación (2026-12-06)

Cerrada el 2026-12-06 por decisión de la propietaria: todas las tareas hechas y ninguna fuente
pendiente. Llega a los programas con la etiqueta `v0.1.0`.

Suite entera: `Passed: 198  Failed: 0  Skipped: 0`. Archivos: `tests/test_stereonet.py` (S),
`tests/test_stereonet_validation.py` (V, los casos externos) y `tests/test_orientation_batches.py`
(B, que recorre todas las funciones públicas de `ogr_coreblock.orientation`).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | S `test_north_is_up_and_east_is_right`; V `test_projection_of_a_line_in_amadei_equations_1_2_and_8` | verde |
| RF-2 | S `test_the_radius_of_the_two_projections`, `test_equal_area_keeps_areas`; V `…amadei_equations_1_2_and_8` | verde |
| RF-3 | S `test_the_upper_hemisphere_is_the_lower_turned_180_degrees`; V `test_upper_hemisphere_in_amadei_equation_4…` | verde |
| RF-4 | S `test_poles_and_intersections_project_with_their_codes`; V `test_pole_of_a_plane_in_amadei_equation_12` | verde |
| RF-5 | S `test_a_line_pointing_up_goes_to_its_opposite_or_is_marked` | verde |
| RF-6 | S `test_the_inverse_of_the_centre_and_of_the_border`, `test_inverse_after_projection_is_the_identity`, `test_the_pole_is_90_degrees_from_its_great_circle` | verde |
| RF-7 | S `test_outside_the_disc_is_the_other_hemisphere`; V `test_the_opposite_line_outside_the_circle…` | verde |
| RF-8 | S `test_a_great_circle_is_made_of_lines_of_its_plane`, `test_vertical_and_horizontal_planes`, `test_the_step_moves_the_curve…` | verde |
| RF-9 | S `test_the_polyline_lies_on_its_exact_circle`, `test_straight_projections_are_marked`; V `test_great_circle_in_amadei_equations_9_to_11…`, `test_cone_in_amadei_equations_5_and_6`, `test_small_circles_of_the_equatorial_and_polar_nets…` | verde |
| RF-10 | S `test_special_semi_angles`, `test_a_cone_across_the_horizon_is_split_at_the_border`, `test_a_semi_angle_out_of_range_is_rejected`; V `test_area_of_a_cone_in_equal_area_in_amadei_2_3` | verde |
| RF-11 | S `test_the_friction_cones` | verde |
| RF-12 | S `test_the_polar_net`, `test_the_equatorial_net`, `test_the_interval_moves_the_net…` | verde |
| RF-13 | V `test_custom_net_of_axis_000_45_in_the_stereonet_help` | verde |
| RF-14 | S `test_the_border_points` | verde |
| RF-15 | B `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch…`; `test_package::test_the_public_interface…` | verde |
| RF-16 | S `test_the_radial_line_of_an_azimuth` | verde |
| RF-17 | S `test_a_cone_across_the_horizon_is_split_at_the_border`, `test_the_step_moves_the_curve…` | verde |
| RF-18 | S `test_the_options_of_the_projection_move_the_point…`, `test_the_step_moves_the_curve…`, `test_the_interval_moves_the_net…`, `test_the_friction_cones` | verde |
| Rendimiento | S `test_the_projection_is_fast_enough`: 17 ms, 60 ms y 1,7 ms medidos | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_stereonet_validation.py`
  con su fuente, y pasan con su tolerancia.
- Sin Qt: `tests/test_layers.py` en verde.
- La spec no dibuja: no hay lista UX.
