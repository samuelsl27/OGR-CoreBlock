# Tareas 004 — Poliedros convexos y teoría de bloques

> Estado: aprobadas (2026-12-06), para hacerlas todas seguidas.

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

- [ ] **T1** Códigos y etiquetas: `Code` gana `EMPTY_BLOCK` (25), `FLAT_BLOCK` (26),
  `UNBOUNDED_BLOCK` (27), `EMPTY_JOINT_PYRAMID` (28), `INFINITE_BLOCK` (29) y
  `BLOCK_CODE_OUT_OF_RANGE` (30); el subpaquete `ogr_coreblock/geometry/` con `FaceKind` y
  `BlockLayout` (tipos, índices, partes, `cut()`), y sus entradas en `public.py`. — RF-1, RF-3,
  RF-19
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los seis valores nuevos; la
    disposición por defecto (todo junta, índices 0…m − 1, una parte con todo +1); `ValueError` con
    longitudes que no casan, un tipo desconocido, una parte vacía o un valor de parte fuera de
    {−1, 0, 1}; `cut()` añade un semiespacio de tipo recorte (u otro dado) a todas las partes;
    `tests/test_layers.py` sigue en verde.

- [ ] **T2** Pirámides: `PyramidResult` y `pyramid(normals, tol)` por las direcciones candidatas
  ±(aᵢ × aⱼ) y la dirección nula cuando las normales no generan el espacio. — RF-12, RF-17
  - Hecho cuando están en verde: el octante (tres normales de los ejes) no es vacío y su dirección
    lo cumple; las seis caras de un cubo dan vacía; un solo semiespacio, dos normales y tres
    normales coplanarias dan no vacía con su dirección; normales casi opuestas a un lado y otro de
    la tolerancia (regla 7 para `tol`); una normal NaN o nula da su código.

- [ ] **T3** Códigos de semiespacios: `DigitsResult`, `CodeNumberResult`, `code_digits(codes,
  n_joints)`, `code_number(digits)` y `code_half_spaces(joint_normals, joint_ds, codes)`. — RF-11
  - Hecho cuando están en verde: 011 ↔ 3 y la enumeración de 2³ códigos en orden; ida y vuelta para
    n = 1…6; un código fuera de [0, 2ⁿ) da `BLOCK_CODE_OUT_OF_RANGE`; una junta vertical tiene U
    hacia su dirección de buzamiento; **validación**: §7.2 del manual de teoría de túneles (normales
    hacia dentro de la cuña ULL: +n₁, −n₂, −n₃, a 1e-4) y el convenio de Brady y Brown (2004, §9.2).

- [ ] **T4** Finitud y removibilidad: `RemovabilityResult` y `removability(joint_normals, codes,
  ep_normals, tol)` con `finite`, `removable`, `reason` y la dirección que lo impide. — RF-13
  - Hecho cuando están en verde: tres juntas en posición general dan las ocho JP no vacías; con
    cuatro juntas aparece una JP vacía (`EMPTY_JOINT_PYRAMID`, finita y no removible); una JP que
    corta la EP da `INFINITE_BLOCK` con una dirección de JP ∩ EP; **validación**: Brady y Brown
    (2004, §9.2), techo con juntas 30/90, 60/45, 20/330: solo la JP 101 es removible.

- [ ] **T5** Vértices de una parte convexa (`_hull.py`, privado): punto de referencia por mínimos
  cuadrados, cono de recesión (con `pyramid`), candidatos por ternas, tolerancia `rel_tol` × L,
  fusión de vértices y relleno con NaN; códigos `UNBOUNDED_BLOCK`, `EMPTY_BLOCK`. — RF-2, RF-15,
  RF-16, RF-17
  - Hecho cuando están en verde: el cubo da sus 8 vértices; un plano por un vértice del cubo no
    añade vértices (se funden); menos de cuatro semiespacios y el prisma de dos juntas de igual
    rumbo dan infinito con su dirección; dos semiespacios opuestos sin hueco dan vacío; el mismo
    cubo trasladado 10⁶ m da los mismos vértices relativos a 1e-9; un `rel_tol` que mueve la fusión
    de dos vértices a 1e-10 × L (regla 7).

- [ ] **T6** Caras, aristas y redundantes de una parte: índices de cada cara en sentido antihorario
  visto desde fuera, aristas con sus dos caras, `redundant`, `FLAT_BLOCK`. — RF-2, RF-4, RF-16
  - Hecho cuando están en verde: en el cubo cada cara tiene 4 vértices con (v₁ − v₀) × (v₂ − v₀) en
    el sentido de su normal exterior; V − E + F = 2; un semiespacio que no toca, uno que toca solo
    en una arista y uno repetido son redundantes; dos semiespacios opuestos que dejan una lámina dan
    `FLAT_BLOCK`.

- [ ] **T7** Medidas de una parte: área, centroide y normal de cada cara (vector área, Goldman
  1991), volumen (divergencia, Goldman 1991) y centro de gravedad (tetraedros desde la referencia,
  Mirtich 1996); los degenerados con volumen y áreas 0. — RF-5, RF-16
  - Hecho cuando están en verde: Σ A_f n_f = 0; el volumen coincide con `scipy.spatial.ConvexHull`
    en 10³ bloques aleatorios (1e-10 relativo); **validación**: cubo, tetraedro regular y tetraedro
    trirrectángulo (V = abc/6, centroide (a, b, c)/4, cara oblicua ½√(a²b² + b²c² + c²a²)) a 1e-12.

- [ ] **T8** `BlockResult` y `block(normals, ds, layout=None, rel_tol)` para un bloque convexo, con
  la matriz `edge_length` y la `persistence`; `cut(normals, ds, cut_normals, cut_ds)`. — RF-2,
  RF-3, RF-6, RF-7, RF-18
  - Hecho cuando están en verde: el lote da lo mismo que bloque a bloque (`tests/test_package.py`);
    lotes con bloques válidos, vacíos, planos e infinitos mezclados no se afectan; la arista común
    de dos caras del cubo mide 1 y la de dos opuestas 0; persistencia de la cara del cubo √2;
    **validación**: cubo recortado por x + y + z ≤ 0 (V = 1/2, hexágono 3√3/4, a 1e-12).

- [ ] **T9** Bloque compuesto: `block` con varias partes en la `BlockLayout`, fusión de medidas sin
  las caras de partición. — RF-19
  - Hecho cuando están en verde: un cubo partido en dos por un plano de partición da las mismas
    medidas que el cubo entero (volumen, centro, áreas, trazas, persistencia: 1e-12), y ningún
    área en el semiespacio de partición; un bloque en L (dos partes) da el volumen y las áreas de
    sus dos prismas; una parte vacía no cambia nada; todas vacías dan `EMPTY_BLOCK`; una infinita da
    `UNBOUNDED_BLOCK`.

- [ ] **T10** Trazas sobre un conjunto, altura de vértice y extensión: `TraceResult`,
  `HeightResult`, `LengthResult`, `trace_lengths(edge_length, over)`, `apex_height(vertices,
  plane_normals, plane_ds)` y `extent(points, direction)`. — RF-6, RF-8, RF-9
  - Hecho cuando están en verde: en un tetraedro con dos caras libres, la suma y la mayor de la
    traza de cada junta sobre ellas; `over` mueve el resultado (regla 7); la altura sobre la base
    de una pirámide es la de su vértice y lo nombra; los NaN de relleno no cuentan; la extensión del
    cubo en (1, 1, 1)/√3 es √3; **validación**: V = A·h/3 y la base equilátera con h = r · tan β
    (I-005, «Analítica», 1e-12).

- [ ] **T11** Ángulo entre trazas: `face_angle(face_normals, normals_g, normals_h)` con las
  direcciones que entran en la cara. — RF-20
  - Hecho cuando están en verde: las esquinas del cubo dan 90°; las de un tetraedro regular, 60°;
    un ángulo obtuso de un prisma triangular sale obtuso; dos caras paralelas dan `PARALLEL`.

- [ ] **T12** Cruce de un segmento: `CrossingResult` y `segment_crossing(normals, ds, starts, ends,
  layout=None)` por Cyrus y Beck (1978), con partes. — RF-21
  - Hecho cuando están en verde: un segmento que atraviesa el cubo por el centro da longitud 1 y
    las caras de entrada y salida; uno que no lo toca da `hits` falso; uno que empieza dentro da
    entrada en t = 0 sin cara; en el cubo partido en dos la longitud es la misma y la partición no es
    cara de entrada ni salida; un segmento nulo da `VECTOR_ZERO`.

- [ ] **T13** Validación con el §7 del manual de teoría de túneles: cuña de techo 011 con los
  vértices del manual, recortada por el techo. — RF-5, RF-8
  - Hecho cuando están en verde: volumen 3,375 m³, área de cada junta 5,5114 m², cara expuesta
    3,90 m² y altura de vértice 2,60 m, a media unidad de la última cifra impresa.

- [ ] **T14** Validación con ORWA y con el manual de verificación de cuñas (problemas 5, 6 y 7). —
  RF-5, RF-6, RF-7, RF-20
  - Hecho cuando están en verde: ORWA 8262,8 m³, 1018,1 y 1026,0 m² (±0,05); de cada problema,
    volumen, áreas de las cuatro caras, longitud de la línea de intersección, trazas (la mayor
    sobre talud y cara superior), persistencias y ángulos entre trazas, a una unidad de la última
    cifra impresa. Si un problema no se reproduce con la definición de H de su manual, se para y
    se avisa (regla 6).

- [ ] **T15** Lotes, invariancias y rendimiento: `tests/test_geometry_batches.py` (N = 0 y un caso
  inválido en medio para todas las funciones públicas de `ogr_coreblock.geometry`, número de
  funciones fijado) y las medidas de la spec (la mejor de tres). — RF-15, RF-18, RNF
  - Hecho cuando están en verde: giros y traslaciones de hasta 10 veces el tamaño a 1e-12 relativo
    y de 10⁶ m a 1e-9; 10⁴ tetraedros con dos recortes y todas sus medidas en menos de 1 s; 10⁴ × 20
    cruces en menos de 0,5 s.

- [ ] **T16** Reducción de cuñas de encaje. — RF-22
  - **Bloqueada** hasta que la propietaria fije la regla de reducción (duda abierta de la spec);
    su «Hecho cuando» se escribe entonces, con un cambio de esta lista.

- [ ] **T17** Validación final — todos los RF.
  - Hecho cuando: cada RF (1–9, 11–13, 15–22) tiene al menos un test en verde (lista RF → test al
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
| RF-7 | T8, T14 | RF-14 | retirado | RF-22 | T16 |
| | | RF-15 | T5, T15 | | |

Todos los RF vigentes de la spec están en alguna tarea.
