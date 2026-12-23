# Tareas 004 — Poliedros convexos y teoría de bloques

> Estado: aprobadas y hechas (2026-12-06), todas seguidas.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): C-002, la única dependencia (dura),
está hecha.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_geometry_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un
  caso; `tests/test_geometry_batches.py` fija cuántas funciones hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de su fórmula (autor y año), el
  convenio (normal exterior, n · x ≤ d) y las unidades (m, m², m³, grados).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos y etiquetas: `Code` gana `EMPTY_BLOCK` (25), `FLAT_BLOCK` (26),
  `UNBOUNDED_BLOCK` (27), `EMPTY_JOINT_PYRAMID` (28), `INFINITE_BLOCK` (29) y
  `BLOCK_CODE_OUT_OF_RANGE` (30) (y en la T10, `LENGTH_NOT_FINITE` (31)); el subpaquete `ogr_coreblock/geometry/` con `FaceKind` y
  `BlockLayout` (tipos, índices, partes, `cut()`), y sus entradas en `public.py`. — RF-1, RF-3,
  RF-19
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los seis valores nuevos; la
    disposición por defecto (todo junta, índices 0…m − 1, una parte con todo +1); `ValueError` con
    longitudes que no casan, un tipo desconocido, una parte vacía o un valor de parte fuera de
    {−1, 0, 1}; `cut()` añade un semiespacio de tipo recorte (u otro dado) a todas las partes;
    `tests/test_layers.py` sigue en verde.

- [x] **T2** Pirámides: `PyramidResult` y `pyramid(normals, tol)` por las direcciones candidatas
  ±(aᵢ × aⱼ) y la dirección nula cuando las normales no generan el espacio. — RF-12, RF-17
  - Hecho cuando están en verde: el octante (tres normales de los ejes) no es vacío y su dirección
    lo cumple; las seis caras de un cubo dan vacía; un solo semiespacio, dos normales y tres
    normales coplanarias dan no vacía con su dirección; normales casi opuestas a un lado y otro de
    la tolerancia (regla 7 para `tol`); una normal NaN o nula da su código.

- [x] **T3** Códigos de semiespacios: `DigitsResult`, `CodeNumberResult`, `code_digits(codes,
  n_joints)`, `code_number(digits)` y `code_half_spaces(joint_normals, joint_ds, codes)`. — RF-11
  - Hecho cuando están en verde: 011 ↔ 3 y la enumeración de 2³ códigos en orden; ida y vuelta para
    n = 1…6; un código fuera de [0, 2ⁿ) da `BLOCK_CODE_OUT_OF_RANGE`; una junta vertical tiene U
    hacia su dirección de buzamiento; **validación**: §7.2 del manual de teoría de túneles (normales
    hacia dentro de la cuña ULL: +n₁, −n₂, −n₃, a 1e-4) y el convenio de Brady y Brown (2004, §9.2).

- [x] **T4** Finitud y removibilidad: `RemovabilityResult` y `removability(joint_normals, codes,
  ep_normals, tol)` con `finite`, `removable`, `reason` y la dirección que lo impide. — RF-13
  - Hecho cuando están en verde: tres juntas en posición general dan las ocho JP no vacías; con
    cuatro juntas aparece una JP vacía (`EMPTY_JOINT_PYRAMID`, finita y no removible); una JP que
    corta la EP da `INFINITE_BLOCK` con una dirección de JP ∩ EP; **validación**: Brady y Brown
    (2004, §9.2), techo con juntas 30/90, 60/45, 20/330: solo la JP 101 es removible.

- [x] **T5** Vértices de una parte convexa (`_hull.py`, privado): punto de referencia por mínimos
  cuadrados, cono de recesión (con `pyramid`), candidatos por ternas, tolerancia `rel_tol` × L,
  fusión de vértices y relleno con NaN; códigos `UNBOUNDED_BLOCK`, `EMPTY_BLOCK`. — RF-2, RF-15,
  RF-16, RF-17
  - Hecho cuando están en verde: el cubo da sus 8 vértices; un plano por un vértice del cubo no
    añade vértices (se funden); menos de cuatro semiespacios y el prisma de dos juntas de igual
    rumbo dan infinito con su dirección; dos semiespacios opuestos sin hueco dan vacío; el mismo
    cubo trasladado 10⁶ m da los mismos vértices relativos a 1e-9; un `rel_tol` que mueve la fusión
    de dos vértices a 1e-10 × L (regla 7).

- [x] **T6** Caras, aristas y redundantes de una parte: índices de cada cara en sentido antihorario
  visto desde fuera, aristas con sus dos caras, `redundant`, `FLAT_BLOCK`. — RF-2, RF-4, RF-16
  - Hecho cuando están en verde: en el cubo cada cara tiene 4 vértices con (v₁ − v₀) × (v₂ − v₀) en
    el sentido de su normal exterior; V − E + F = 2; un semiespacio que no toca, uno que toca solo
    en una arista y uno repetido son redundantes; dos semiespacios opuestos que dejan una lámina dan
    `FLAT_BLOCK`.

- [x] **T7** Medidas de una parte: área, centroide y normal de cada cara (vector área, Goldman
  1991), volumen (divergencia, Goldman 1991) y centro de gravedad (tetraedros desde la referencia,
  Mirtich 1996); los degenerados con volumen y áreas 0. — RF-5, RF-16
  - Hecho cuando están en verde: Σ A_f n_f = 0; el volumen coincide con `scipy.spatial.ConvexHull`
    en 10³ bloques aleatorios (1e-10 relativo); **validación**: cubo, tetraedro regular y tetraedro
    trirrectángulo (V = abc/6, centroide (a, b, c)/4, cara oblicua ½√(a²b² + b²c² + c²a²)) a 1e-12.

- [x] **T8** `BlockResult` y `block(normals, ds, layout=None, rel_tol)` para un bloque convexo, con
  la matriz `edge_length` y la `persistence`; `cut(normals, ds, cut_normals, cut_ds)`. — RF-2,
  RF-3, RF-6, RF-7, RF-18
  - Hecho cuando están en verde: el lote da lo mismo que bloque a bloque (`tests/test_package.py`);
    lotes con bloques válidos, vacíos, planos e infinitos mezclados no se afectan; la arista común
    de dos caras del cubo mide 1 y la de dos opuestas 0; persistencia de la cara del cubo √2;
    **validación**: cubo recortado por x + y + z ≤ 0 (V = 1/2, hexágono 3√3/4, a 1e-12).

- [x] **T9** Bloque compuesto: `block` con varias partes en la `BlockLayout`, fusión de medidas sin
  las caras de partición. — RF-19
  - Hecho cuando están en verde: un cubo partido en dos por un plano de partición da las mismas
    medidas que el cubo entero (volumen, centro, áreas, trazas, persistencia: 1e-12), y ningún
    área en el semiespacio de partición; un bloque en L (dos partes) da el volumen y las áreas de
    sus dos prismas; una parte vacía no cambia nada; todas vacías dan `EMPTY_BLOCK`; una infinita da
    `UNBOUNDED_BLOCK`.

- [x] **T10** Trazas sobre un conjunto, altura de vértice y extensión: `TraceResult`,
  `HeightResult`, `LengthResult`, `trace_lengths(edge_length, over)`, `apex_height(vertices,
  plane_normals, plane_ds)` y `extent(points, direction)`. — RF-6, RF-8, RF-9
  - Hecho cuando están en verde: en un tetraedro con dos caras libres, la suma y la mayor de la
    traza de cada junta sobre ellas; `over` mueve el resultado (regla 7); la altura sobre la base
    de una pirámide es la de su vértice y lo nombra; los NaN de relleno no cuentan; la extensión del
    cubo en (1, 1, 1)/√3 es √3; **validación**: V = A·h/3 y la base equilátera con h = r · tan β
    (I-005, «Analítica», 1e-12).

- [x] **T11** Ángulo entre trazas: `face_angle(face_normals, normals_g, normals_h)` con las
  direcciones que entran en la cara. — RF-20
  - Hecho cuando están en verde: las esquinas del cubo dan 90°; las de un tetraedro regular, 60°;
    un ángulo obtuso de un prisma triangular sale obtuso; dos caras paralelas dan `PARALLEL`.

- [x] **T12** Cruce de un segmento: `CrossingResult` y `segment_crossing(normals, ds, starts, ends,
  layout=None)` por Cyrus y Beck (1978), con partes. — RF-21
  - Hecho cuando están en verde: un segmento que atraviesa el cubo por el centro da longitud 1 y
    las caras de entrada y salida; uno que no lo toca da `hits` falso; uno que empieza dentro da
    entrada en t = 0 sin cara; en el cubo partido en dos la longitud es la misma y la partición no es
    cara de entrada ni salida; un segmento nulo da `VECTOR_ZERO`.

- [x] **T13** Validación con el §7 del manual de teoría de túneles: cuña de techo 011 recortada por
  el techo, colocada con su cara expuesta tan ancha como el techo (el manual no imprime los
  vértices: corregido al implementar). — RF-5, RF-8
  - Hecho cuando están en verde: volumen 3,375 m³, área de cada junta 5,5114 m², cara expuesta
    3,90 m² y altura de vértice 2,60 m, a media unidad de la última cifra impresa.

- [x] **T14** Validación con ORWA y con el manual de verificación de cuñas (problemas 5, 6 y 7). —
  RF-5, RF-6, RF-7, RF-20
  - Hecho cuando están en verde: ORWA 8262,8 m³, 1018,1 y 1026,0 m² (±0,05); de cada problema,
    volumen, áreas de las cuatro caras, longitud de la línea de intersección, trazas (la mayor
    sobre talud y cara superior), persistencias y ángulos entre trazas, a una unidad de la última
    cifra impresa. Si un problema no se reproduce con la definición de H de su manual, se para y
    se avisa (regla 6).

- [x] **T15** Lotes, invariancias y rendimiento: `tests/test_geometry_batches.py` (N = 0 y un caso
  inválido en medio para todas las funciones públicas de `ogr_coreblock.geometry`, número de
  funciones fijado) y las medidas de la spec (la mejor de tres). — RF-15, RF-18, RNF
  - Hecho cuando están en verde: giros y traslaciones de hasta 10 veces el tamaño a 1e-12 relativo
    y de 10⁶ m a 1e-8 del tamaño (cambio del 2026-12-06); 10⁴ tetraedros con dos recortes y todas sus medidas en menos de 1 s; 10⁴ × 20
    cruces en menos de 0,5 s.

- [x] **T16** ~~Reducción de cuñas de encaje~~ — RF-22, **retirado a la spec 013** el 2026-12-06
  (decisión en la spec). Queda la prueba de que la 004 reconoce una cuña de encaje.
  - Hecho cuando: `test_a_wedge_that_does_not_reach_the_crest_is_told_by_its_edges_and_by_the_crest`
    en verde.

- [x] **T17** Validación final — todos los RF.
  - Hecho cuando: cada RF vigente (1–9, 11–13, 15–21) tiene al menos un test en verde (lista RF → test al
    final de este archivo); cada caso de «Validación numérica» está en
    `tests/test_geometry_validation.py` con su fuente; los docstrings tienen la referencia de cada
    fórmula; la spec no dibuja, así que no hay lista UX; la suite entera pasa con `Failed: 0`.

## Cobertura de los RF

| RF | Tarea | RF | Tarea | RF | Tarea |
|---|---|---|---|---|---|
| RF-1 | T1 | RF-8 | T10, T13 | RF-16 | T5, T6, T7 |
| RF-2 | T5, T6, T8 | RF-9 | T10 | RF-17 | T2, T5 |
| RF-3 | T1, T8 | RF-10 | retirado | RF-18 | T8, T15 |
| RF-4 | T6 | RF-11 | T3 | RF-19 | T1, T9 |
| RF-5 | T7, T13, T14 | RF-12 | T2 | RF-20 | T11, T14 |
| RF-6 | T8, T10, T14 | RF-13 | T4 | RF-21 | T12 |
| RF-7 | T8, T14 | RF-14 | retirado | RF-22 | retirado (T16) |
| | | RF-15 | T5, T15 | | |

Todos los RF vigentes de la spec están en alguna tarea.

## Validación (2026-12-06)

Cerrada el 2026-12-06: hechas T1–T17. RF-22 se retiró a la spec 013 ese día (decisión razonada en
la spec, a petición de la propietaria). Llega a los programas con la etiqueta `v0.1.0`.

Suite entera: `Passed: 270  Failed: 0  Skipped: 0`. Archivos: `tests/test_geometry_blocks.py` (B),
`tests/test_geometry_theory.py` (T), `tests/test_geometry_validation.py` (V, los casos externos) y
`tests/test_geometry_batches.py` (L).

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | B `test_the_default_layout_is_one_part_of_joints`, `test_a_layout_keeps_kinds_sources_and_parts`, `test_a_layout_that_does_not_fit_is_a_programming_error` | verde |
| RF-2 | B `test_the_cube_has_its_eight_vertices`, `test_the_faces_of_the_cube_go_anticlockwise_seen_from_outside`, `test_euler_and_the_edges_of_their_two_faces`, `test_the_block_of_a_cube` | verde |
| RF-3 | B `test_a_cut_adds_a_clip_half_space_to_every_part`, `test_a_cut_is_one_more_half_space`; L `test_a_cut_does_not_move_what_it_does_not_cut`; V `test_the_cube_cut_through_its_centre` | verde |
| RF-4 | B `test_half_spaces_that_give_no_face_are_redundant`, `test_a_plane_through_a_vertex_adds_no_vertex` | verde |
| RF-5 | B `test_the_faces_close_the_block`, `test_the_volume_agrees_with_an_independent_convex_hull`, `test_the_centroid_is_the_mean_of_the_volume`; V `test_the_unit_cube`, `test_the_regular_tetrahedron`, `test_the_trirectangular_tetrahedron`, `test_the_roof_wedge_of_the_example_of_the_tunnel_theory_manual`, `test_the_default_wedge_of_orwa`, `test_the_wedges_of_the_verification_manual_of_the_slope_wedge_program` | verde |
| RF-6 | B `test_the_block_of_a_cube`, `test_the_traces_of_the_joints_on_the_free_faces`; V `test_three_joints_of_equal_dip_at_120_degrees_in_infrablock_spec_005`, `test_the_wedges_of_the_verification_manual…` | verde |
| RF-7 | B `test_the_block_of_a_cube`; V `test_the_wedges_of_the_verification_manual…` | verde |
| RF-8 | B `test_the_apex_height_of_a_pyramid_on_its_base`; V `test_the_volume_of_a_pyramid_on_a_flat_free_face_in_infrablock_spec_005`, `test_the_roof_wedge_of_the_example_of_the_tunnel_theory_manual` | verde |
| RF-9 | B `test_the_extent_of_a_block_in_a_direction`; V `test_the_roof_wedge_of_the_example…` | verde |
| RF-10 | retirado (spec 002, RF-16) | — |
| RF-11 | T `test_codes_and_digits_go_both_ways`, `test_a_code_out_of_range_is_flagged`, `test_the_half_spaces_of_a_code`, `test_a_vertical_joint_has_its_upper_side_towards_its_dip_direction`, `test_bad_joints_in_a_code`; V `test_the_digits_of_brady_and_brown_2004`, `test_the_wedge_ull_of_the_theory_manual_of_the_tunnel_program` | verde |
| RF-12 | T `test_an_octant_is_not_empty_and_its_direction_is_inside`, `test_the_six_faces_of_a_cube_leave_only_the_origin`, `test_cones_that_contain_lines_or_planes_are_not_empty`, `test_a_thin_cone_and_the_tolerance` | verde |
| RF-13 | T `test_three_joints_in_general_position_give_eight_joint_pyramids`, `test_four_joints_give_a_tapered_block`, `test_a_joint_pyramid_that_meets_the_excavation_pyramid_is_infinite`, `test_bad_data_in_removability`, `test_the_tolerance_moves_the_answer_of_removability` (regla 7); V `test_the_removable_roof_block_of_brady_and_brown_2004` | verde |
| RF-14 | retirado (a los programas y a la spec 013) | — |
| RF-15 | B `test_far_from_the_origin_the_vertices_keep_their_precision`, `test_the_relative_tolerance_merges_close_vertices`, `test_bad_options_are_programming_errors`; L `test_a_block_does_not_change_with_rotations_and_translations`, `test_a_block_far_from_the_origin_keeps_its_measures` | verde |
| RF-16 | B `test_half_spaces_with_no_common_point_are_empty`, `test_a_slab_of_no_thickness_is_flat`, `test_degenerate_blocks_have_no_volume_and_unbounded_ones_have_none_defined`, `test_a_batch_mixes_good_degenerate_unbounded_and_bad_blocks` | verde |
| RF-17 | B `test_unbounded_sets_say_where_they_go`, `test_a_batch_mixes…`, `test_empty_and_unbounded_parts`; T `test_cones_that_contain_lines_or_planes_are_not_empty` | verde |
| RF-18 | L `test_an_empty_batch_gives_empty_results`, `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; B `test_a_batch_mixes…`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |
| RF-19 | B `test_a_cube_in_two_parts_measures_as_the_whole_cube`, `test_a_block_in_the_shape_of_an_l`, `test_empty_and_unbounded_parts`, `test_a_segment_through_a_block_of_parts_ignores_the_partitions` | verde |
| RF-20 | B `test_the_angles_of_the_corners_of_a_cube_and_of_a_regular_tetrahedron`, `test_an_obtuse_angle_stays_obtuse`, `test_traces_that_do_not_meet_have_no_angle`, `test_the_tolerance_moves_the_answer_of_the_angle_between_traces` (regla 7); V `test_the_wedges_of_the_verification_manual…` (18 ángulos) | verde |
| RF-21 | B `test_a_segment_through_the_centre_of_the_cube`, `test_segments_that_miss_start_or_end_inside`, `test_a_segment_through_a_block_of_parts_ignores_the_partitions`, `test_a_null_segment_is_flagged` | verde |
| RF-22 | retirado a la spec 013; reconocer una cuña de encaje: B `test_a_wedge_that_does_not_reach_the_crest_is_told_by_its_edges_and_by_the_crest` | verde |
| Rendimiento | L `test_ten_thousand_cut_tetrahedra_with_all_their_measures_in_less_than_a_second` (0,32 s), `test_two_hundred_thousand_segments_cross_their_blocks_in_less_than_half_a_second` (0,17 s) | verde |

- Todos los casos de «Validación numérica» de la spec están en `tests/test_geometry_validation.py`
  con su fuente y pasan con su tolerancia: soluciones cerradas a 1e-12, el §7 del manual de túneles,
  ORWA, los problemas 5–7 del manual de verificación de cuñas (volumen, áreas, línea de intersección,
  trazas, persistencias y los 18 ángulos, todos a la tercera cifra decimal) y el ejemplo de Brady y
  Brown (2004).
- Sin Qt: `tests/test_layers.py` en verde. La spec no dibuja: no hay lista UX.

## Cambio del 2026-12-08: bloques compuestos de muchas partes (RF-23, RF-24)

> Estado: **aprobadas y hechas** (2026-12-08); la propietaria pidió hacerlas todas. Spec y plan aprobados el mismo día
> (plan, sección «Cambio del 2026-12-08»).

Mismas reglas: en orden, cada tarea ≤ 30 min, tests primero, `[x]` con la suite en verde, una cada
vez. Dependencias: C-002, dura, hecha y sin cambios desde el 2026-12-07 (comprobado otra vez el
2026-12-08). Los tests de T18 y T19 pasan ya con el código de hoy: son la red que protege los
cambios de T20 y T21, que no deben mover ningún número.

- [x] **T18** El abanico de solución cerrada: en los tests, un bloque compuesto de P triángulos de un
  P-gono regular de radio R (P par) entre z = 0 y z = h, con un tercer plano de junta que no corta
  (6 semiespacios por parte: tres juntas, el lado libre y dos particiones). Test de validación contra
  la solución cerrada del plan. — RF-19, RF-23
  - Hecho cuando: en `tests/test_geometry_blocks.py`, en verde con el código de hoy y P = 4, 60:
    volumen (P/2) R² sin(2π/P) h, áreas de las caras superior e inferior (P/2) R² sin(2π/P), de cada
    lateral 2R sin(π/P) h, persistencia de la cara superior 2R, centro (0, 0, h/2) y el tercer plano
    redundante, a 1e-12 relativo.
  - Hecho (2026-12-08): `fan_block` y
    `test_a_fan_of_triangles_measures_as_its_regular_polygon`, en verde con el código de la `v0.1.1`;
    además, la traza de la cara superior sobre cada lateral (la cuerda). Suite: 1024, 0 fallos.
- [x] **T19** La reunión de las partes como red: tests que comparan `block` de un bloque compuesto
  con lo que da reunir, como dice RF-19, `block` de cada parte sola (volumen sumado, centro
  ponderado, áreas y trazas por semiespacio sin las particiones, persistencia por fuerza bruta sobre
  los vértices de cada parte). — RF-23
  - Hecho cuando: en verde con el código de hoy: el abanico girado y con el plano superior inclinado;
    un bloque con partes de 5 y de 6 semiespacios; y un lote de N = 3 con valores distintos por caso
    y uno inválido en medio, cada caso igual que solo. Volumen, centro, áreas y trazas a 1e-12
    relativo; persistencia a 1e-15 (corrección de RF-23).
  - Hecho (2026-12-08): `_reunited` (cada parte con `block` sola, reunida en el test; persistencia
    por fuerza bruta con `math.dist`) y tres tests, en verde con el código de la `v0.1.1`. La
    persistencia difiere en la última cifra de la fuerza bruta (hasta 2,2e-16 relativo): RF-23 pasa
    de «exacta» a 1e-15, apuntado en la spec, y la igualdad bit a bit con la `v0.1.1` queda para T21.
    Suite: 1027, 0 fallos.
- [x] **T20** Las partes con el mismo número de semiespacios, juntas: `block` agrupa las partes por
  k, calcula cada grupo como N·G casos de una llamada a `convex_part`, en trozos de como mucho una
  constante privada (10⁵ casos), y reparte el resultado por partes para la fusión de hoy. — RF-23,
  RF-24
  - Hecho cuando: T18, T19 y los tests de la spec en verde sin tocarlos; un test nuevo baja la
    constante del trozo a unos pocos casos (y la restaura), y el lote de T19 da lo mismo troceado; y
    medido en la carpeta temporal, el abanico de 60 partes deja de pasar unos 20 ms en `convex_part`.
  - Hecho (2026-12-08): `_parts` y `_pad` en `polyhedra.py`, constante `_PIECE`;
    `test_the_parts_computed_in_pieces_measure_the_same` (trozos de 1 y de 5 casos, bit a bit). Medido
    (mejor de 7): el abanico de 60 partes hace 1 llamada a `convex_part` de 1,9 ms, y `block` sin la
    persistencia baja de unos 22 ms a 7,3 ms (100 partes: 17 ms). Frente a la `v0.1.1`, con N = 1 todo
    igual bit a bit; en lotes (N = 3 y N = 50) las áreas y los centros de cara cambian en la última
    cifra (hasta 4e-16 relativo y 3e-14 m): el relleno de las caras depende del lote más ancho, y con
    él el orden de algunas sumas. Dentro de RF-23 (1e-12). Suite: 1028, 0 fallos (el lote vacío, que
    falló la primera vez, va como un trozo vacío).
- [x] **T21** La persistencia solo sobre los puntos reales: `block` reúne los puntos reales de cada
  pareja (caso, cara) de todas las partes y `_persistence` mide las parejas por grupos de tamaño
  (potencias de 2), con la misma fórmula de la distancia. — RF-7, RF-23, RF-24
  - Hecho cuando: T18, T19 y los tests de la spec en verde sin tocarlos; la persistencia bit a bit igual a
    la de la `v0.1.1` en los abanicos de T18 y T19, comprobado en la carpeta temporal; un
    test con una cara sin puntos (0) y con un caso inválido (NaN); y medido en la carpeta temporal el
    abanico de 60 y de 100 partes.
  - Hecho (2026-12-08): `_persistence(case, face, points, n, m)` con grupos por potencias de 2 y
    trozos de como mucho `_PAIRS` parejas; `block` reúne solo los puntos reales de cada cara.
    `test_the_persistence_of_faces_without_points_and_of_bad_cases` (también con `_PAIRS` = 1, una
    cara cada vez). La persistencia es bit a bit la de la `v0.1.1` en los nueve bloques comparados
    (abanicos de 4, 60 y 100 partes, inclinados de 12 y 60, mixto de 10, lote de 3 con uno inválido y
    50 muestras). Medido (mejor de 7): `block` del abanico de 60 partes, 8,7 ms (antes 197 ms); de
    100, 21,9 ms (antes 815 ms). Suite: 1029, 0 fallos.
- [x] **T22** Los tiempos de RF-24: dos tests en `tests/test_geometry_batches.py`, en `TIMED`, el
  mejor de tres como los demás: el abanico de 60 partes en menos de 20 ms y el de 100 en menos de
  35 ms, con N = 1 y todas las medidas de `block`. Si no se cumplen, se para y se avisa con lo
  medido antes de vectorizar la fusión (riesgo del plan; sería una tarea más). — RF-24
  - Hecho cuando: los dos tests en verde en la serie de tiempos del runner, y el de 10⁴ tetraedros
    con dos recortes sigue por debajo de 1 s.
  - Hecho (2026-12-08): los dos tests, en `TIMED`, en verde en la serie de tiempos. Medido (mejor de
    tres): 8,6 ms con 60 partes y 22,0 ms con 100; 10⁴ tetraedros con dos recortes, 0,318 s (0,32 s
    en la validación del 2026-12-06). No hizo falta vectorizar la fusión. Suite: 1031, 0 fallos.
- [x] **T23** Documentación: el docstring de `block` (las partes de igual número de semiespacios van
  juntas), `CHANGELOG.md` en «Sin publicar» (compatible, sin nombres nuevos) y el primer punto de
  «Riesgos» del plan, que remite al cambio. — RF-23, RF-24
  - Hecho cuando: los tres textos escritos, sin nombres de la regla 9, y la suite en verde.
  - Hecho (2026-12-08): docstrings de `block` y de `_hull` (que ya no se llama una vez por parte),
    `CHANGELOG.md` en «Sin publicar» con los tiempos y las diferencias en la última cifra de los
    lotes, y el primer riesgo del plan. Suite: 1031, 0 fallos (con `tests/test_rule9.py` y
    `tests/test_release.py`).
- [x] **T24** Validación final del cambio: cada RF con su test y su resultado en una sección
  «Validación del cambio» de este archivo, la suite entera en verde (también `--serial`), el estado
  del cambio en la spec y en `spec/constitution/roadmap.md` como hecho («irá en la `v0.1.2`»). —
  RF-23, RF-24
  - Hecho cuando: el informe escrito con la salida de la suite y los tiempos medidos.

### Validación del cambio (2026-12-08, T24)

| RF | Test | Resultado |
|---|---|---|
| RF-19, RF-23 (referencia externa: solución cerrada del P-gono regular) | `test_geometry_blocks.py::test_a_fan_of_triangles_measures_as_its_regular_polygon` (P = 4 y 60) | volumen, áreas, trazas, persistencia 2R y centro a 1e-12: pasa |
| RF-23 | `test_a_composite_block_measures_as_its_parts_put_together` (abanico girado e inclinado de 12 partes) | a 1e-12, persistencia a 1e-15: pasa |
| RF-23 | `test_a_composite_block_with_parts_of_five_and_six_half_spaces` (dos grupos) | pasa |
| RF-23, RF-18 | `test_each_composite_block_of_a_batch_measures_as_on_its_own` (N = 3, uno inválido en medio) | pasa |
| RF-23 | `test_the_parts_computed_in_pieces_measure_the_same` (trozos de 1 y de 5 casos) | bit a bit: pasa |
| RF-7, RF-23 | `test_the_persistence_of_faces_without_points_and_of_bad_cases` (también una cara cada vez) | pasa |
| RF-24 | `test_geometry_batches.py::test_a_block_of_sixty_parts_with_all_its_measures_in_less_than_twenty_milliseconds` | 8,6 ms (< 20): pasa |
| RF-24 | `test_geometry_batches.py::test_a_block_of_a_hundred_parts_with_all_its_measures_in_less_than_thirty_five_milliseconds` | 22,0 ms (< 35): pasa |
| Rendimiento de la spec | `test_ten_thousand_cut_tetrahedra_with_all_their_measures_in_less_than_a_second` | 0,318 s (< 1): pasa |

- Suite entera: en paralelo, 1031 pasados, 0 fallos; en serie (`--serial`), 1031 pasados, 0 fallos,
  2 min 15 s. Los tests de validación de la spec (`tests/test_geometry_validation.py`) no se han
  tocado.
- Comparación con la `v0.1.1` en la carpeta temporal (todos los campos de `BlockResult` en nueve
  bloques: abanicos de 4, 60 y 100 partes, inclinados de 12 y 60, mixto de 10, lote de 3 con uno
  inválido y 50 muestras): con N = 1, todo igual bit a bit; en lotes, solo las áreas y los centros de
  cara cambian, en la última cifra (hasta 4e-16 relativo y 3e-14 m), porque el relleno de las caras
  depende del lote más ancho. La persistencia, bit a bit en todos.
- Correcciones al implementar: RF-23 pide la persistencia a 1e-15 frente a una fuerza bruta externa,
  no exacta (apuntado en la spec); la fusión no hizo falta vectorizarla.
- Falta por probar: la terna real de I-005 (ocho cuñas de una sección de 200 vértices) contra la
  `v0.1.2`, en la suite de OGR InfraBlock; los tiempos no corren en la integración continua (spec 001,
  RF-46).

Después, fuera de estas tareas y cuando la propietaria lo pida: la `v0.1.2`, con las suites de los
dos programas contra ella, y la respuesta a OGR InfraBlock en su prompt con la etiqueta (criterio de
finalización del cambio en la spec).

Cobertura: RF-23 en T18 a T21, T23 y T24; RF-24 en T20 a T24. Ningún RF de la spec queda sin tarea.

---

## Cambio del 2026-12-20: partes finas (RF-15, RF-16, RF-17)

Comprobación (regla 10): C-002 sigue hecha.

- [x] **T25** Test primero (`tests/test_geometry_blocks.py`): la aguja de 1 mm × 1 mm × 300 m y el tetraedro astilla
  de 718 m son bloques con sus volúmenes y áreas cerrados; la losa de 1e-10 m sigue plana y la de 1e-8 m no, salvo con
  `rel_tol` 1e-6. Luego, en `_hull`, una cara nula por 2A/P y una parte plana por 3V/S contra `rel_tol`·L. — RF-15,
  RF-16
  - Hecho cuando: la aguja y la astilla fallan sin el cambio y pasan con él; la suite entera en verde, con los tests de
    validación de la spec sin tocar.
  - Hecho el 2026-12-20. La losa es una prueba de que no se rompe lo plano: pasa también sin el cambio.
- [x] **T26** Test primero: la astilla de 1,5e-6 rad es no acotada por defecto y el prisma que es con `angle_tol`
  1e-6°, por `block`, `block_measures` y `scale_block`; una tolerancia fuera de [0°, 90°) es un `ValueError`. Luego el
  argumento en `convex_part`, `block`, `block_measures` y `scale_block`. — RF-17
  - Hecho cuando: el test falla sin el argumento y pasa con él.
  - Hecho el 2026-12-20.

### Validación del cambio del 2026-12-20

B `test_geometry_blocks.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-15, RF-16 (soluciones cerradas) | B `test_a_needle_and_a_long_sliver_are_blocks_not_planes` | pasa (sin el cambio, los dos planos) |
| RF-15, RF-16, regla 7 | B `test_a_block_no_thicker_than_the_tolerance_is_still_flat` | pasa |
| RF-17, regla 7 | B `test_the_angular_tolerance_of_unbounded_is_an_argument` | pasa |
| RF-15, RF-16 (referencia externa) | Las ocho cuñas con cola de OGR InfraBlock (`TAIL_WEDGES`), con la tolerancia por defecto y sin su paso fino | volumen a 1e-6 y longitud z a 1e-3 en las ocho |

Los tests de validación de la spec (`tests/test_geometry_validation.py`) no se han tocado y siguen en verde.

Publicado en la `v0.1.23` (2026-12-20, PR #84 y #85).

## Cambio del 2026-12-23: una llamada con pocas filas cuesta menos (RF-23, RF-25)

Comprobación (regla 10): C-002 sigue hecha; nada nuevo.

- [x] **T27** `geometry/_small.py` (`cross`, `pairs`) y las ternas guardadas en `_hull.py`; `_cone` y `_faces` los usan.
  Tests: los mismos bits que NumPy, un bloque solo y en lote a 1e-12, y el tiempo de una fila. — RF-23, RF-25
  - Hecho cuando: ningún resultado cambia contra la versión anterior y una fila baja de 1 ms.
  - Hecho el 2026-12-23.

### Validación del cambio del 2026-12-23

B `test_geometry_batches.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-23 | B `test_a_block_alone_and_in_a_batch_differ_only_in_the_last_figures`, `test_the_short_ways_of_the_geometry_give_the_bits_of_numpy` | verde |
| RF-25 | B `test_one_block_of_two_parts_with_all_its_measures_in_less_than_a_millisecond` | verde |
