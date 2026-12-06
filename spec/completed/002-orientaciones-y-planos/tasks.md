# Tareas 002 — Orientaciones y planos

> Estado: aprobadas (2026-12-06) y hechas el mismo día, todas seguidas a petición de la
> propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): C-001, la única dependencia (dura),
sigue hecha y sin cambios desde la reevaluación.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código, y cada caso de contraste externo va en
  `tests/test_orientation_validation.py`, con su fuente en el docstring del test y sin nombrar el
  programa de referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` **en la misma tarea**, con su ejemplo de
  un caso. `tests/test_package.py` comprueba entonces que funciona por lotes.
- Cada función pública tiene un docstring con la referencia de su fórmula (autor y año), el
  convenio de ejes y las unidades (grados, metros).
- Cada resultado es una tupla con nombre que lleva `valid` y `code`, con NaN en los casos
  inválidos; un error de un caso nunca interrumpe el lote.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos y lotes: `ogr_coreblock/orientation/` (con su `__init__.py`), `codes.py` con
  `Code` (`IntEnum`, la lista completa del plan con valores fijos) y `ogr_coreblock/_batch.py`.
  `_batch.py` hace tres cosas:
  - convierte las entradas a `float` con al menos una dimensión y las difunde a un N común;
  - lanza `ValueError` si las formas no son compatibles;
  - acumula los códigos (gana el del primer dato) y pone NaN en los casos inválidos.

  `Code` entra en `public.py` como tipo. — RF-7, RF-20
  - Hecho cuando están en verde en `tests/test_orientation_batches.py`:
    - `test_the_code_values_are_fixed`: el valor de cada miembro de `Code`;
    - los tests de `_batch.py`: escalar → N = 1, difusión de un escalar con un lote, N = 0,
      formas incompatibles → `ValueError`, el código del primer dato inválido gana, NaN en los
      inválidos.

- [x] **T2** Grados exactos y acimuts:
  - `orientation/_degrees.py`: seno, coseno y tangente en grados, exactos en los múltiplos de 90°;
    `atan2` en grados; el cero numérico 1e-12.
  - En `conventions.py`: normalizar acimut, diferencia con signo entre dos acimuts y acimut
    opuesto.

  — RF-6, RF-22
  - Hecho cuando están en verde en `tests/test_orientation_conventions.py`:
    - seno y coseno exactos (0 y ±1) en 0°, 90°, 180°, 270°, 360° y −90°;
    - normalización: −30° → 330°, 720,5° → 0,5°, 360° → 0°, −1e-14° → 0° (no 360°), un valor
      dentro del rango no cambia, NaN → `AZIMUTH_NOT_FINITE`;
    - diferencia en (−180°, 180°]: 359,9999° frente a 0° = 0,0001°; 10° frente a 190° = 180°;
    - acimut opuesto con módulo.

- [x] **T3** Plano ↔ normal: `plane_normal(dip, dip_direction)` y `plane_from_normal(normal)`.
  `plane_from_normal` lleva la normal hacia arriba, conserva el sentido de una normal horizontal,
  da α = 0° y la marca `horizontal` a una normal vertical, y conserva la α dada de un plano
  vertical. — RF-1, RF-2, RF-4, RF-5, RF-7, RF-8
  - Hecho cuando están en verde:
    - **casos cerrados:** 90/090 → (1, 0, 0) Este; 90/000 → (0, 1, 0) Norte; 00/000 → (0, 0, 1);
    - 90/α y 90/(α + 180°) dan normales opuestas y cada una vuelve a su α;
    - una normal hacia abajo da el mismo plano que su opuesta;
    - ida y vuelta a 1e-12° en un lote aleatorio que incluye los bordes;
    - **códigos:** buzamiento 95° y −5° → `DIP_OUT_OF_RANGE`, NaN en cada dato y vector nulo, con
      su código;
    - **validación:** normales de Wyllie y Mah (2004, ap. III) a ±5e-6 y de los 10 planos del
      manual de verificación de la estereografía a media unidad de la última cifra impresa (6 cifras
      significativas).

- [x] **T4** Línea ↔ vector y hemisferio inferior: `line_vector(trend, plunge)`,
  `line_from_vector(vector)` (con la marca `vertical`) y `to_lower_hemisphere(trend, plunge)`.
  — RF-1, RF-3, RF-5, RF-7, RF-8, RF-23
  - Hecho cuando están en verde:
    - **casos cerrados:** 000/00 → (0, 1, 0); 090/00 → (1, 0, 0); 000/90 → (0, 0, −1);
    - un plunge negativo se conserva (un vector hacia arriba da plunge < 0);
    - un vector vertical da trend 0° y `vertical`, pero (t, 90°) normalizado conserva t;
    - al hemisferio inferior: un plunge negativo pasa a la opuesta y un plunge 0° conserva el
      trend;
    - ida y vuelta a 1e-12° (plunge en [−90°, 90°], con 89,999999°);
    - plunge ±91° → `PLUNGE_OUT_OF_RANGE`.

- [x] **T5** Polo, rumbo y declinación: `pole_from_plane`, `plane_from_pole`,
  `strike_from_dip_direction(dip_direction, rule)`, `dip_direction_from_strike(strike, rule)` y
  `apply_declination(azimuth, declination)`. — RF-4, RF-5, RF-9, RF-10
  - Hecho cuando están en verde:
    - polo de polo = plano (1e-12°);
    - `rule="right"` frente a `"left"` dan rumbos que difieren 180° (regla 7), y una regla
      desconocida lanza `ValueError`;
    - declinación: 350° + 15° (Este) → 005°; −7° resta (Oeste); una declinación escalar vale
      para un lote;
    - **validación:** tabla 2.1 de la tesis de la estereografía (55/300 ↔ 210/55 mano derecha ↔
      030/55 mano izquierda ↔ polo 120/35) exacta, y Wyllie y Mah (2004, fig. 2.4: dirección de
      buzamiento 135° → rumbo N45E con la mano derecha).

- [x] **T6** Plano por un punto, normal orientada y proyección:
  - `plane_equation(normal, point)` → (n̂, d);
  - `normal_towards(normal, d, point)`, con la constante pública `ON_PLANE_TOL_M`;
  - `project_on_plane(vector, normal)` → componentes tangencial y normal.

  — RF-11, RF-17, RF-21
  - Hecho cuando están en verde:
    - el punto dado cumple n̂ · x = d;
    - **normal orientada:** con un punto a cada lado sale una normal en cada sentido; a 0,5e-9 m
      → `POINT_ON_PLANE`; a 2e-9 m es válido;
    - la suma de las dos componentes es el vector, y la tangencial es perpendicular a n̂;
    - **validación:** proyección del peso (0, 0, −1) sobre 60/030 → 030/60 (Tutorial 01 de
      túneles, cuña 9, ±0,5°) y sobre 45/000 → 000/45 (manual de teoría de túneles, §7.3,
      ±0,005°).

- [x] **T7** Buzamiento aparente: `apparent_dip(dip, dip_direction, direction)`, con difusión de
  β. — RF-12
  - Hecho cuando están en verde:
    - ψ(β = α) = δ, ψ(β = α ± 90°) = 0, ψ(β = α + 180°) = −δ;
    - un plano vertical da ±90° fuera de su rumbo y `APPARENT_DIP_UNDEFINED` en su rumbo
      (también con α y β que no son enteros);
    - **validación:** 45/141 en β = 180° → 37,8524° y 50/119 en β = 180° → 30,0182° (manuales de
      verificación de taludes, ±1e-4°).

- [x] **T8** Intersección de dos planos: `intersection_line(normal_1, normal_2, tol)` → vector
  unitario hacia abajo, trend y plunge. Lleva la constante pública `DEFAULT_TOL_DEG = 1e-4`. Una
  intersección horizontal sale con trend en [0°, 180°), y dos planos paralelos dan `PARALLEL` sin
  cortar el lote. — RF-13, RF-14
  - Hecho cuando están en verde:
    - n₁ × n₂ es perpendicular a las dos normales;
    - dos planos de igual rumbo dan intersección horizontal con trend en [0°, 180°), en los dos
      órdenes;
    - dos planos a 0,5° se cortan con la tol por defecto y dan `PARALLEL` con tol = 1° (regla 7);
    - una tol negativa lanza `ValueError`;
    - un lote con un par paralelo en medio da el resto igual que solo;
    - **validación:**
      - Tutorial 01 de túneles: 330/41 y 210/41 (±0,5°);
      - manual de teoría de túneles, §7.3: 030/40,89, 330/40,89 y 000/26,57 (±0,005°);
      - manuales de verificación de taludes: 175/43,2192, 320,75/47,8996 y 090/23,4919
        (±1e-4°);
      - Wyllie y Mah (2004), ap. III: i, g, g5, j y j5 (±1e-4 en el vector unitario, salvo el
        sentido);
      - Wyllie y Mah (2004), cap. 2: 200,5/20,5 y 029/27 (±1°).

- [x] **T9** Punto de tres planos: `three_plane_point(normals, ds, tol)` con la fórmula de los
  productos vectoriales. — RF-15
  - Hecho cuando están en verde:
    - en un lote aleatorio, el punto cumple las tres ecuaciones a 1e-9 m;
    - dos planos paralelos y tres planos por una misma recta (prisma) dan `NO_UNIQUE_POINT`;
    - la tol cambia el resultado (regla 7);
    - un caso singular en medio del lote no cambia los demás.

- [x] **T10** Ángulos: `angle_between_planes(normal_1, normal_2)`,
  `angle_between_lines(direction_1, direction_2, directed)` y
  `angle_line_plane(direction, normal)`, todos con `atan2`. — RF-16
  - Hecho cuando están en verde:
    - los rangos [0°, 90°] y [0°, 180°];
    - dos vectores opuestos dan 180° con sentido y 0° sin sentido, y dos a 120° dan 120° y 60°
      (regla 7);
    - una línea dentro del plano da 0° y una normal al plano da 90°;
    - la precisión cerca de 0° (dos vectores a 1e-9° dan 1e-9° con error relativo < 1e-6);
    - **validación:**
      - 52,8463° entre las normales de 45/141 y 45/219 (±1e-4°);
      - el ángulo del vértice del Tutorial 01 de túneles, 79,11° (±0,005°);
      - Wyllie y Mah (2004): 64° entre las líneas 54/240 y 40/140, y 86° entre los polos de
        78/305 y 20/163 (±1°).

- [x] **T11** Ejes locales, la matriz, vectores y puntos: `local_axes(trend, plunge)` → R
  (N × 3 × 3); `vectors_to_local` y `vectors_to_global`; `points_to_local` y `points_to_global`
  con origen. — RF-18
  - Hecho cuando están en verde:
    - **casos cerrados:** 000/00 → X Este, Y arriba, Z Sur; 000/90 → X Este, Y Norte, Z arriba;
      090/00 → X Sur, Y arriba, Z Oeste;
    - en un lote aleatorio: R Rᵀ = I, det R = +1 y X horizontal;
    - ida y vuelta de vectores y de puntos con origen a 1e-12;
    - **validación:** §7.2 del manual de teoría de túneles, n₁ = +R n(45/000),
      n₂ = −R n(45/060) y n₃ = −R n(45/300) (±1e-4).

- [x] **T12** Ejes locales, tensores y orientaciones; documentación:
  - `tensors_to_local` y `tensors_to_global` (σ' = R σ Rᵀ);
  - `planes_to_local`, `planes_from_local`, `lines_to_local` y `lines_from_local`;
  - el docstring del módulo `frames.py` con el convenio de cada programa (I-003 RF-2 y RF-3; S-002
    RF-1) y la nota sobre la página de sismo de la ayuda de túneles.

  — RF-18, RF-19
  - Hecho cuando están en verde:
    - el tensor conserva la traza y los valores propios;
    - con el eje 000/00 el tensor se permuta como los ejes, y su ida y vuelta es exacta a 1e-12;
    - ida y vuelta de planos y líneas a 1e-12°, con un pozo (p = 90°) cuyo trend cambia el
      resultado;
    - `test_the_frames_module_documents_each_programs_axes`: el docstring nombra a OGR InfraBlock
      (I-003) y a OGR SupraBlock (S-002) y describe X, Y, Z.

- [x] **T13** Lotes completos y rendimiento: comprobaciones sobre todas las funciones públicas
  de la spec (las entradas de cálculo de `public.py`), en `tests/test_orientation_batches.py`.
  — RF-20
  - Hecho cuando están en verde:
    - N = 0: cada cálculo devuelve arrays vacíos con la forma correcta;
    - un lote con casos inválidos intercalados da en los válidos lo mismo que cada caso solo, y
      en los inválidos `valid = False`, NaN y su código;
    - **rendimiento:** 10⁶ `plane_normal` y 10⁶ `intersection_line`, cada uno en menos de 0,5 s
      (la mejor de tres medidas).

- [x] **T14** Validación final — todos los RF.
  - Hecho cuando:
    - cada RF del 1 al 23 tiene al menos un test en verde (lista RF → test);
    - cada caso de «Validación numérica» de la spec está en
      `tests/test_orientation_validation.py` con su fuente;
    - las funciones públicas tienen docstring con la referencia de su fórmula y el convenio;
    - la spec no toca la interfaz, así que no hay lista UX que marcar;
    - la suite entera pasa con `Failed: 0`.

## Cobertura de los RF

| RF | Tarea | RF | Tarea | RF | Tarea |
|---|---|---|---|---|---|
| RF-1 | T3, T4 | RF-9 | T5 | RF-17 | T6 |
| RF-2 | T3 | RF-10 | T5 | RF-18 | T11, T12 |
| RF-3 | T4 | RF-11 | T6 | RF-19 | T12 |
| RF-4 | T3, T5 | RF-12 | T7 | RF-20 | T1, T13 (y todas) |
| RF-5 | T3, T4, T5 | RF-13 | T8 | RF-21 | T6 |
| RF-6 | T2 | RF-14 | T8 | RF-22 | T2 |
| RF-7 | T1, T3, T4 (y todas) | RF-15 | T9 | RF-23 | T4 |
| RF-8 | T3, T4 | RF-16 | T10 | | |

Todos los RF de la spec están en alguna tarea.

## Validación (2026-12-06)

Cerrada el 2026-12-06 por decisión de la propietaria: todas las tareas hechas y ninguna fuente
pendiente. Lo que queda fuera de esta spec es la etiqueta `v0.1.0`, con la que los programas la
reciben.

Suite entera: `Passed: 161  Failed: 0  Skipped: 0`, en paralelo y en serie. Los archivos son
`tests/test_orientation_*.py`: `conventions` (C), `planes` (P), `frames` (F), `batches` (B) y
`validation` (V, los casos externos).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | C `test_the_normal_of_a_plane_in_the_global_axes`, `test_the_vector_of_a_line_in_the_global_axes` | verde |
| RF-2 | C `test_the_normal_points_up_and_to_the_dip_direction`, `test_plane_to_normal_and_back` | verde |
| RF-3 | C `test_the_vector_of_a_line_in_the_global_axes`, `test_a_line_keeps_a_negative_plunge` | verde |
| RF-4 | C `test_the_normal_points_up…`, `test_a_vertical_plane_keeps_its_dip_direction`, `test_the_pole_of_a_plane`; V `test_normals_of_the_vector_example_of_wyllie_and_mah_2004`, `test_normals_of_the_verification_manual_of_the_stereonet_program`, `test_the_four_notations_of_one_plane…` | verde |
| RF-5 | C `test_plane_to_normal_and_back`, `test_line_to_vector_and_back`, `test_the_pole_of_the_pole_is_the_plane`, `test_a_normal_pointing_down…` | verde |
| RF-6 | C `test_an_azimuth_is_taken_modulo_360`, `test_a_valid_azimuth_does_not_change`, `test_a_tiny_negative_azimuth_is_zero_not_360`, `test_a_vertical_line_given_by_its_trend_keeps_it` | verde |
| RF-7 | B `test_the_code_values_are_fixed`, `test_the_code_of_the_first_invalid_datum_wins`; C `test_a_plane_out_of_range…`, `test_a_line_out_of_range…`, `test_a_null_or_not_finite_normal…`; P y F `*_reject_bad_data_*` | verde |
| RF-8 | C `test_a_vertical_normal_is_a_horizontal_plane…`, `test_a_vertical_vector_has_trend_zero…`, `test_a_horizontal_normal_keeps_its_sense…` | verde |
| RF-9 | C `test_strike_by_the_right_and_left_hand_rules` (regla 7), `test_an_unknown_strike_rule…`; V `test_the_four_notations_of_one_plane…`, `test_strike_and_dip_direction_in_wyllie_and_mah_2004_figure_2_4` | verde |
| RF-10 | C `test_the_declination_is_added_east_positive` | verde |
| RF-11 | P `test_the_equation_of_a_plane_through_a_point` | verde |
| RF-12 | P `test_the_apparent_dip_in_closed_form`, `test_a_vertical_plane_along_its_strike…`; V `test_apparent_dip_in_the_symmetric_wedges…` | verde |
| RF-13 | P `test_the_line_of_intersection_is_perpendicular…`, `test_planes_of_equal_strike…`, `test_the_intersection_of_two_vertical_planes…`; V los cinco `test_intersections_*` | verde |
| RF-14 | P `test_the_angular_tolerance_moves_the_result` (regla 7), `test_parallel_planes_do_not_stop_the_batch`, `test_an_invalid_tolerance…` | verde |
| RF-15 | P `test_the_point_of_three_planes_*`, `test_three_planes_without_a_single_point`, `test_the_angular_tolerance_moves_the_point…` (regla 7), `test_a_singular_case…` | verde |
| RF-16 | P `test_the_angles_stay_in_their_ranges`, `test_the_sense_of_the_lines_moves_the_angle` (regla 7), `test_angles_keep_their_precision_near_zero`; V `test_angle_between_normals…`, `test_apex_angle_in_tutorial_01…`, `test_angles_measured_on_the_stereonet…` | verde |
| RF-17 | P `test_the_tangential_and_normal_components_of_a_vector`; V los dos `test_sliding_direction_*` | verde |
| RF-18 | F `test_the_local_axes_in_closed_form`, `…right_handed…`, `test_a_shaft_keeps_its_trend`, `…to_local_and_back…`, `test_a_tensor_*`, `test_the_trend_of_a_shaft…`; V `test_normals_in_local_axes_in_the_theory_manual…` | verde |
| RF-19 | F `test_the_frames_module_documents_each_programs_axes` | verde |
| RF-20 | B `test_a_scalar_*`, `test_an_empty_batch_*`, `test_an_invalid_case_inside_a_batch…` (las 33 funciones); `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |
| RF-21 | P `test_the_normal_turned_towards_a_point`, `test_a_point_on_the_plane_leaves_the_normal_undetermined` | verde |
| RF-22 | C `test_the_difference_of_two_azimuths…`, `test_the_opposite_azimuth` | verde |
| RF-23 | C `test_to_the_lower_hemisphere`, `test_a_vertical_line_given_by_its_trend_keeps_it` | verde |
| Rendimiento | B `test_a_million_normals_and_a_million_intersections…`: 0,10 s y 0,21 s medidos | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_orientation_validation.py`
  con su fuente, y pasan con la tolerancia de la spec.
- Las funciones públicas tienen docstring con la referencia de su fórmula, el convenio y las
  unidades.
- La spec no toca la interfaz: no hay lista UX.
