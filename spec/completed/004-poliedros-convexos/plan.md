# Plan 004 — Poliedros convexos y teoría de bloques

> Estado: aprobado (2026-12-06). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): la única dependencia, C-002, es dura y
está hecha (`spec/completed/002-orientaciones-y-planos/`, «Hecho» en el roadmap, PR #2). No hay
blandas. Última reevaluación de la spec: 2026-12-06, sin cambios en C-002 desde entonces.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/geometry/`**, como dice la tabla de estructura de `AGENTS.md`, con un módulo para el poliedro y sus medidas, otro para la teoría de bloques, otro para las etiquetas y uno privado para el cálculo de una parte convexa. Reexporta sus nombres públicos. | Meterlo en `orientation/`: contradice `AGENTS.md` y mezcla planos sueltos con bloques. Un solo módulo: pasaría de 1000 líneas. | todos |
| **Un bloque son sus semiespacios**: normales exteriores (N, m, 3) y términos d (N, m), en metros. Recortar (RF-3) es añadir un semiespacio; el bloque se calcula entero cada vez. | Un objeto con topología que se recorta paso a paso (Sutherland–Hodgman en 3D): topología variable por muestra, imposible de vectorizar en lotes; y un error de un recorte se arrastra a los siguientes. | RF-1, RF-3, RF-18 |
| **Vértices por enumeración de ternas de planos**: el punto común a cada terna (la fórmula de la spec 002, RF-15, Goldman 1990) se queda si cumple todos los semiespacios dentro de la tolerancia; los que coinciden se funden. Vectorizado sobre N y sobre las C(m, 3) ternas. Un prototipo hace 10⁴ bloques de 6 planos en 0,24 s. | `scipy.spatial.HalfspaceIntersection` (Qhull): un bloque cada vez, necesita un punto interior por bloque (un programa lineal) y su tolerancia («joggle») no es la nuestra; 10⁴ bloques no caben en 1 s. El recorte incremental: ver arriba. | RF-2, RF-15, RF-18 |
| **Etiquetas como estructura del lote, no como datos**: un tipo `BlockLayout` con el tipo de cada semiespacio (`FaceKind`: junta, cara libre, recorte, partición), el índice del programa y las partes (matriz P × m de −1, 0, +1: no lo usa, lo usa como viene, lo usa dado la vuelta). Va como argumento con nombre, igual para todo el lote; por defecto, todo «junta», índices 0…m − 1 y una sola parte. | Etiquetas como arrays (N, m) del lote: se repetirían N veces y podrían discrepar entre muestras; RF-18 dice que son las mismas. Texto: no se compara en lotes. | RF-1, RF-18, RF-19 |
| **Bloque compuesto por partes que comparten la lista de semiespacios** (RF-19): una cara de partición se da una vez y cada parte la usa con su signo. Cada parte se calcula como bloque convexo con solo sus semiespacios (un bucle en Python sobre las P partes, vectorizado sobre N) y se funde: volúmenes y áreas sumados por semiespacio sin las particiones, centro ponderado, trazas sumadas (una junta partida por una partición da dos tramos que suman su traza), persistencia y altura sobre todos los vértices. | Una lista de bloques independientes que suma el programa: lo mismo dos veces (I-005 y S-004). Descomponer la sección en el núcleo: es geometría de I-005 e I-006 (decisión de la propietaria). | RF-19 |
| **Geometría de tamaño fijo con relleno** (como las curvas de la 003): vértices (N, P, 2m − 4, 3) con NaN; caras como índices (N, P, m, m − 1) con −1, en sentido antihorario visto desde fuera; aristas (N, P, 3m − 6, 2) con sus dos caras. Un bloque convexo es P = 1. | Listas de longitud variable: no son lotes (regla 3) ni pasan `tests/test_package.py`. Dar la geometría solo de los bloques pedidos (la RF-18 de antes): un argumento más y dos formas de resultado; ocupa poco (10⁴ bloques de 8 planos, unos 15 MB). | RF-2, RF-18 |
| **Tolerancia** (RF-15): el cálculo se hace respecto a un punto de referencia del bloque, el de mínimos cuadrados de los planos (mín Σ (nᵢ · x − dᵢ)², con la pseudoinversa si el sistema es singular), y la tolerancia es `rel_tol` × L, con L el diámetro de los vértices que cumplen los semiespacios con holgura `rel_tol` × máx \|dᵢ'\| en esas coordenadas. `rel_tol` = 1e-9 por defecto (constante pública `REL_TOL`) y argumento. | Tolerancia absoluta como `ON_PLANE_TOL_M` de la 002: no vale a la vez para aristas de 1e-3 m y de 1e3 m. Relativa a las coordenadas absolutas: con coordenadas UTM (10⁶ m) la tolerancia sería de 1 mm. Relativa a todos los candidatos: una terna casi paralela da un punto lejísimos y la tolerancia se dispara. | RF-15 |
| **Infinito antes que vacío**: un bloque es infinito si el cono {v : nᵢ · v ≤ 0} no es solo el origen (el mismo cálculo que las pirámides, abajo); se dice antes de buscar vértices, con la dirección. Después: vacío si ningún candidato cumple; plano si el volumen ≤ `rel_tol` × L³. Los degenerados dan volumen y áreas 0 (RF-16) y NaN en el resto. | Un programa lineal (SciPy `linprog`) por bloque para separar «vacío» de «infinito»: lento en lotes; ningún RF lo pide (riesgo anotado). | RF-16, RF-17 |
| **Pirámides por candidatos**: un cono {v : aᵢ · v ≤ 0} es solo el origen si no lo cumple ninguna de las direcciones ±(aᵢ × aⱼ) ni, cuando las normales no generan el espacio, su dirección nula. Es completo: un cono puntiagudo no nulo tiene una arista, intersección de dos de sus planos. Tolerancia angular: `DEFAULT_TOL_DEG` de la 002 (1e-4°). Un solo cálculo para la JP (RF-12), JP ∩ EP (RF-13) y el cono de recesión (RF-17). | Programación lineal: lenta en lotes y con su propia tolerancia. Tres cálculos distintos: tres sitios donde equivocarse. | RF-12, RF-13, RF-17 |
| **Finitud y removibilidad** (Brady y Brown 2004, §9.2, según Goodman y Shi 1985): finito ⇔ JP ∩ EP = {0}; removible ⇔ finito y JP ≠ {0}. El resultado lleva `finite`, `removable` y `reason` (0, `EMPTY_JOINT_PYRAMID` o `INFINITE_BLOCK`); `code` queda para los datos no válidos. | Dar el motivo en `code` con `valid` falso: un bloque no removible se ha calculado bien; mezclaría «dato malo» con «respuesta negativa». | RF-13 |
| **Códigos de semiespacios como enteros** con la junta 1 en el dígito más significativo (011 = 3); `code_digits` y `code_number` pasan de uno a otro y `code_half_spaces` da las normales exteriores de un código: para el dígito 0 (U) −n̂ y −d, para el 1 (L) +n̂ y +d, con n̂ la normal de la spec 002 (RF-4). Enumerar es `code_digits(arange(2ⁿ), n)`. | Cadenas «ULL»: no son lotes. Una función que devuelva la lista de códigos: no es un cálculo por lotes y la tabla pública no tiene ese tipo. | RF-11 |
| **Medidas**: área por el vector área de la cara, ½ Σ vₖ × vₖ₊₁ (Goldman 1991); volumen por el teorema de la divergencia, V = ⅓ Σ A_f (n_f · c_f) (Goldman 1991); centro de gravedad por la descomposición en tetraedros desde el punto de referencia (Mirtich 1996). | Volumen por Qhull sobre los vértices: otra tolerancia y un bloque cada vez; queda como comprobación cruzada en los tests. | RF-5 |
| **Trazas como matriz por pares** (N, m, m): longitud de la arista común de las caras i y j. `trace_lengths(edge_length, over=máscara)` da por cara la suma y la mayor sobre el conjunto. Persistencia: mayor distancia entre vértices de la cara. | Una función por programa (suma para túneles, máximo para taludes): la diferencia es una reducción. | RF-6, RF-7, RF-19 |
| **Altura de vértice y extensión sobre arrays**: `apex_height(vertices, plane_normals, plane_ds)` con el vértice que la da; `extent(points, direction)`. Los puntos con NaN (relleno) no cuentan. | Funciones que reciben el resultado del bloque entero: la tupla no se apila en lotes y la comprobación por lotes no la admite. | RF-8, RF-9 |
| **Ángulo entre trazas solo con normales**: en la cara f, la dirección de su traza con g que entra en la cara es u = ±(n_f × n_g) con n_h · u ≤ 0, y la de su traza con h es w = ±(n_f × n_h) con n_g · w ≤ 0; el ángulo interior es el de u y w (atan2, como la 002), en [0°, 180°]. | Medirlo sobre los vértices: depende de la tolerancia de fusión y falla si la arista es diminuta. | RF-20 |
| **Cruce de un segmento por recorte de Cyrus y Beck (1978)**: con P(t) = A + t (B − A), cada semiespacio acota t por arriba o por abajo; el intervalo es [máx de las entradas, mín de las salidas] ∩ [0, 1], con la cara que da cada extremo. Con partes: unión de los intervalos de cada parte; las caras de partición no son de entrada ni de salida. N bloques × M bulones se pasan como N·M casos (el bloque se difunde si N = 1). | Intersección con cada cara como polígono: más cara y con casos especiales en aristas y vértices. | RF-21 |
| **Códigos nuevos al final de `Code`** (uno solo para todo el núcleo): `EMPTY_BLOCK` (25), `FLAT_BLOCK` (26), `UNBOUNDED_BLOCK` (27), `EMPTY_JOINT_PYRAMID` (28), `INFINITE_BLOCK` (29), `BLOCK_CODE_OUT_OF_RANGE` (30) y, añadido al implementar, `LENGTH_NOT_FINITE` (31) para las trazas de un bloque que no las tiene. Los datos no finitos usan los de la 002 (`VECTOR_NOT_FINITE`, `VECTOR_ZERO`, `DISTANCE_NOT_FINITE`, `POINT_NOT_FINITE`). | Un `IntEnum` propio de la geometría: dos enumeraciones que traducir y comparar en los programas. | RF-13, RF-16, RF-17 |
| **Errores del programador, excepciones** (como la 002): una `BlockLayout` que no casa con m, tipos desconocidos, una parte sin semiespacios o un `rel_tol` fuera de (0, 1e-3] lanzan `ValueError`. | Códigos: no son de ningún caso. | RF-1, RF-15, RF-19 |
| **RF-22 retirado a la spec 013** (2026-12-06): la reducción de las cuñas de encaje es un escalado («scaled down», manual de cuñas con junta basal, §5) y depende del centro de la homotecia, que es duda de la 013. | Fijar aquí una regla de reducción: sin fuente (regla 1) y decidida dos veces. | RF-22 |

## Capas y archivos

Todo en el núcleo, sin Qt ni VTK (`tests/test_layers.py` lo comprueba) y sin textos.

- `ogr_coreblock/orientation/codes.py`: los seis códigos nuevos al final. — RF-13, RF-16, RF-17
- `ogr_coreblock/geometry/__init__.py`: reexporta los nombres públicos.
- `ogr_coreblock/geometry/layout.py`: `FaceKind` (`IntEnum`: `JOINT` 0, `FREE` 1, `CLIP` 2,
  `PARTITION` 3) y `BlockLayout` (tipos, índices, partes; valida con `ValueError`; `cut()` da la
  disposición con un semiespacio más). — RF-1, RF-3, RF-19
- `ogr_coreblock/geometry/results.py`: `BlockResult`, `HalfSpacesResult`, `PyramidResult`,
  `RemovabilityResult`, `DigitsResult`, `CodeNumberResult`, `TraceResult`, `HeightResult`,
  `LengthResult`, `CrossingResult`; todos con `valid` y `code`. — RF-2, RF-5…RF-9, RF-12, RF-13,
  RF-21
- `ogr_coreblock/geometry/_hull.py` (privado): una parte convexa por lotes: punto de referencia,
  tolerancia, cono de recesión, vértices, fusión, caras ordenadas, aristas, redundantes, medidas.
  — RF-2, RF-4, RF-5, RF-15…RF-17
- `ogr_coreblock/geometry/polyhedra.py`:
  - `block(normals, ds, layout=None, rel_tol=REL_TOL)` → `BlockResult` — RF-1, RF-2, RF-4…RF-7,
    RF-15…RF-19
  - `cut(normals, ds, cut_normals, cut_ds)` → `HalfSpacesResult` (con `BlockLayout.cut`) — RF-3
  - `trace_lengths(edge_length, over)` → `TraceResult` (suma y mayor) — RF-6
  - `apex_height(vertices, plane_normals, plane_ds)` → `HeightResult` — RF-8
  - `extent(points, direction)` → `LengthResult` — RF-9
  - `face_angle(face_normals, normals_g, normals_h, tol=DEFAULT_TOL_DEG)` → `AngleResult` de la 002 — RF-20
  - `segment_crossing(normals, ds, starts, ends, layout=None, rel_tol=REL_TOL)` → `CrossingResult` — RF-21
- `ogr_coreblock/geometry/blocktheory.py`:
  - `code_digits(codes, n_joints)`, `code_number(digits)` — RF-11
  - `code_half_spaces(joint_normals, joint_ds, codes)` → `HalfSpacesResult` — RF-11
  - `pyramid(normals, tol=DEFAULT_TOL_DEG)` → `PyramidResult` (vacía, dirección) — RF-12, RF-17
  - `removability(joint_normals, codes, ep_normals, tol=DEFAULT_TOL_DEG)` → `RemovabilityResult`
    — RF-13
- `ogr_coreblock/public.py`: una entrada por nombre, en la misma tarea que el nombre (cálculos con
  su ejemplo de un caso: un tetraedro aleatorio alrededor del origen; `BlockLayout` y `FaceKind`
  como tipos; `REL_TOL` como constante).

**Interfaz pública que cambia**: solo añade nombres y códigos (al final): compatible. Llega a los
programas con la `v0.1.0`.

## Modelo de datos

Ningún fichero ni tabla. Formas, con N bloques, m semiespacios y P partes:

| Campo de `BlockResult` | Forma | Relleno |
|---|---|---|
| `volume`, `valid`, `code` | (N,) | — |
| `centroid`, `unbounded_direction` | (N, 3) | NaN |
| `vertices` | (N, P, 2m − 4, 3) | NaN |
| `faces` (índices de vértice por semiespacio) | (N, P, m, m − 1) | −1 |
| `edges`, `edge_faces` | (N, P, 3m − 6, 2) | −1 |
| `face_area`, `persistence`, `redundant` | (N, m) | — |
| `face_centroid`, `face_normal` | (N, m, 3) | NaN |
| `edge_length` | (N, m, m) | — |

Unidades: m, m², m³, grados. Un programa guarda la `BlockLayout` en su proyecto si quiere: son
enteros.

## Validación numérica

Cada caso de la tabla de la spec en `tests/test_geometry_validation.py`, con su fuente en el
docstring y sin nombrar el programa de referencia (regla 9):

| RF | Referencia | Tolerancia |
|---|---|---|
| RF-2, RF-5, RF-7 | Cubo, tetraedro regular, tetraedro trirrectángulo (soluciones cerradas) | 1e-12 relativo |
| RF-3 | Cubo recortado por x + y + z ≤ 0: V = 1/2, hexágono de área 3√3/4 | 1e-12 relativo |
| RF-5, RF-8 | Manual de teoría de túneles, §7: 3,375 m³, 5,5114 m², 3,90 m², 2,60 m (la cuña colocada con su cara expuesta tan ancha como el techo: el manual no imprime los vértices) | media unidad de la última cifra |
| RF-5, RF-8 | V = A·h/3; base equilátera y h = r · tan β (I-005, «Analítica») | 1e-12 relativo |
| RF-5 | ORWA: 8262,8 m³, 1018,1 y 1026,0 m² | ±0,05 |
| RF-5, RF-6, RF-7, RF-20 | Manual de verificación de cuñas, problemas 5, 6 y 7 | una unidad de la última cifra |
| RF-11, RF-13 | Brady y Brown (2004), §9.2: convenio de dígitos y ejemplo de techo (solo 101 removible) | exacto |
| RF-11 | Manual de teoría de túneles, §7.2: normales de la cuña ULL | 1e-4 |
| RF-15 | Invariancia a giros y traslaciones (≤ 10 veces el tamaño: 1e-12; 10⁶ m: 1e-8 del tamaño L, cambio del 2026-12-06) | relativo |

Más los tests propios: el volumen coincide con `scipy.spatial.ConvexHull` de los vértices en 10³
bloques aleatorios (comprobación cruzada, no referencia), V = ⅓ Σ A_f h_f desde cualquier punto
interior, Σ A_f n_f = 0 (cara cerrada), Euler V − E + F = 2, y la regla 7 para `rel_tol`, `tol`,
`over` y la disposición.

## Estrategia de tests

Núcleo sin Qt; no hay ventana, idioma ni tema.

- `tests/test_geometry_blocks.py`: construcción, recorte, redundantes, degenerados, infinitos,
  medidas, trazas, altura, extensión, ángulos y cruces, con los casos límite de la spec.
- `tests/test_geometry_theory.py`: códigos, pirámides, finitud y removibilidad.
- `tests/test_geometry_validation.py`: los casos externos (no se toca para hacer pasar un cambio).
- `tests/test_geometry_batches.py`: todas las funciones públicas de `ogr_coreblock.geometry` con
  N = 0 y con un caso inválido en medio (como `tests/test_orientation_batches.py`), el número de
  funciones fijado y el rendimiento.
- `tests/test_orientation_batches.py`: solo la tabla de valores de `Code`.
- `tests/test_package.py`: comprueba sin cambios cada entrada nueva de `public.py`.

## Riesgos

- **Ternas en número cúbico**: C(m, 3) crece deprisa; con m = 12 son 220 ternas por parte. Una
  sección de túnel de 200 tramos no se da como un bloque de 200 planos sino como partes pequeñas
  (RF-19): lo dice el docstring. El objetivo de I-005 (todas las cuñas de una sección de 200
  vértices en 100 ms) depende de que el programa pase solo las partes que toca cada cuña.
- **Vacío con cono de recesión no nulo** se marca infinito (casos límite de la spec): separarlo
  pediría un programa lineal; ningún consumidor lo necesita hoy.
- **Pirámides en el límite** (una JP que es solo una semirrecta, juntas casi paralelas): dependen de
  la tolerancia angular; se prueban a ambos lados de ella.
- **Casos de verificación del programa de taludes**: la definición de su altura H (vertical o sobre
  la cara) se comprueba en el manual al escribir el test; si P5–P7 no se reproducen con la
  construcción natural, se para y se avisa (regla 6), sin ajustar nada al resultado.
- **El §7 de túneles se valida con lo que imprime el manual** (cuatro decimales): la tolerancia es
  la del impreso, no 1e-12.
- **ORWA**: los valores vienen de su informe, calculados por la propietaria con sus fórmulas; no se
  muestran en la pantalla de ORWA.
- **RF-22**: retirado a la spec 013 (ver «Decisiones»).
- **Normales exteriores frente a la spec 006**, que habla de normales hacia dentro: se resuelve en
  la reevaluación de la 006, no aquí.

## Correcciones al implementar (2026-12-06)

- **El §7 del manual de túneles no imprime los vértices** de la cuña (solo dice que salen del cap. 8
  de Goodman y Shi). El test la coloca como bloque máximo sobre el techo plano: las tres juntas por
  un vértice sobre el techo, con la altura que hace que la cara expuesta mida en el Este los 3 m del
  ancho del túnel. Da 3,375 m³, 5,5114 m², 3,90 m² y 2,60 m.
- **Cuñas de talud** (ORWA y problemas 5–7 del manual de verificación): las juntas y la cara del
  talud por el pie, y la cara superior por el punto de la traza de J1 en la cresta a la altura H. Es
  la definición de H de la ayuda de ORWA, y reproduce ORWA y los tres problemas a la tercera cifra
  decimal en todo: volumen, áreas, línea de intersección, trazas, persistencias y ángulos.
- **Código nuevo** `LENGTH_NOT_FINITE` (31): las trazas de un bloque sin aristas (`trace_lengths`).
- **Partes de un bloque compuesto**: deben tocarse solo en particiones, y cada partición debe ser
  toda la cara que comparten. La arista de una esquina entrante queda entre dos partes y no está en
  `edge_length` (solo une dos caras libres). Lo dice el docstring de `block`.
- **Traslación de 10⁶ m**: el error que queda (≈ 7e-10 relativo en volumen para bloques de 1 m) es
  el de escribir cada d ≈ 10⁶ m a 16 cifras; el punto de referencia no añade nada. A 4·10⁶ m sería
  ≈ 5e-9.
- **Rendimiento medido**: 10⁴ tetraedros con dos recortes y sus medidas, 0,32 s; 2·10⁵ cruces de
  segmento, 0,17 s.
- **Tolerancia a 10⁶ m, de 1e-9 a 1e-8 del tamaño** (cambio de la spec, 2026-12-06): en la CI de
  macOS las áreas se pasaban de 1e-9. Medido: redondear solo los d de entrada (medio ulp de
  d ≈ 10⁶ m) ya da errores de 1,09 veces la tolerancia de antes; el algoritmo no añade nada.
