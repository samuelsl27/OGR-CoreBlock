# Plan 006 — Equilibrio de bloque rígido

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): las dependencias duras, C-004 y C-005,
están hechas (`spec/completed/004-poliedros-convexos/` y `spec/completed/005-resistencia-de-juntas/`,
«Hecho» en el roadmap, PR #4 y #5). Última reevaluación de la spec: 2026-12-07, sin cambios en C-004
ni C-005 desde entonces. Las blandas (C-007, C-008, C-009) no están hechas; se conectan como dice
«Cómo llegan las blandas».

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/mechanics/`**, como dice la tabla de estructura de `AGENTS.md`: un módulo con los códigos de modo y de definición, uno privado con la cinemática y las fuerzas normales, uno con las funciones públicas y uno con los resultados. Reexporta lo público. | Meterlo en `strength/` o en `geometry/`: es otra spec y otra capa; `mechanics` usa las dos y ninguna la usa a ella. | todos |
| **Tres cálculos públicos**: `sliding_direction(normals, weight, active=0, *, seismic=0, seismic_direction=None)` (modo y dirección, RF-23), `block_equilibrium(normals, areas, model, params, waviness, weight, active=0, passive=0, *, seismic=0, seismic_direction=None, exposed=None, design_fs=1, max_angle=None)` (todo lo demás) y `mode_allowed(mode, faces, *, falls=True, lifts=True, stable=True, single=True, double=True)` (filtro, RF-19). Los dos primeros forman A igual (RF-1, RF-3). | Una función por paso (fuerzas normales, resistencias, FS…): cada programa repetiría la cadena y la regla de qué fuerzas da cada definición. Una sola función: la spec 008 necesita la dirección antes de formar P (eficiencia del bulón, §7 del manual de teoría de túneles). Un `active_force()` aparte: con el sismo en la dirección de deslizamiento necesita la cinemática; dentro de las dos funciones no se puede formar A de dos maneras. | RF-1–RF-23 |
| **Normales exteriores en la entrada** (`normals` (N, m, 3), de cualquier módulo no nulo), las de `face_normal` y `code_half_spaces` de la spec 004; dentro se usan sus opuestas unitarias n̂ᵢ, las de los manuales. La cara expuesta `exposed` (N, 3) es Σₖ aₖ · n̂ₖ con normales exteriores (m²): para una cara plana, `face_area · face_normal` de la spec 004. | Normales hacia dentro, como los manuales: cada programa tendría que darle la vuelta a lo que le da la spec 004, y un signo olvidado da un modo plausible pero falso. | RF-4, RF-17 |
| **El peso es un módulo** `weight` (N,) en kN (γ · V, con γ y V del programa), vertical hacia abajo; `active` y `passive` son vectores (N, 3) en kN con todo lo demás ya sumado (agua, cargas, gunita, bulones). | Recibir γ y V: el escalado (013) y el probabilístico (010) ya tienen W. Una lista de fuerzas con su clase: los programas y la 008 ya suman por clase (spec 008, RF-14); aquí basta la suma. | RF-1, RF-2, RF-14 |
| **Caída y levantamiento por A · ẑ** (cae si A · ẑ ≤ 0), en vez de A · W: es lo mismo con W > 0 y no depende de que W sea nulo. | A · W tal cual: con W = 0 un bloque empujado hacia arriba «caería». | RF-5 |
| **La cinemática, vectorizada por candidatas**: para cada bloque se calculan A · n̂ᵢ (N, m), las ŝᵢ (N, m, 3) y ŝᵢ · n̂ₖ (N, m, m), y las ŝᵢⱼ de los m(m − 1)/2 pares; cada candidata da una columna booleana (N, 2 + m + m(m − 1)/2) en el orden de RF-5, y el modo es la primera verdadera (`argmax`), estable si ninguna. Una candidata cuyo vector antes de normalizar mide ≤ 10⁻¹² · |A| no cuenta (RF-4, RF-16); un par con |n̂ᵢ × n̂ⱼ| ≤ 10⁻¹² tampoco (caras paralelas). Las desigualdades, exactas, como en los manuales. | Un bucle por bloque: 10⁴ bloques en 0,1 s no caben. Una tolerancia angular en las desigualdades: los manuales no la tienen y movería el modo de los casos de validación en el borde; solo se evita dividir por cero. | RF-4–RF-6, RF-16, RF-21 |
| **Sismo**: E = k · W · d̂ con d̂ = `seismic_direction` normalizada; una fila toda NaN, o `None`, es «la dirección de movimiento sin sismo»: se calcula el modo con A₀ = W · (0, 0, −1) + `active` y se toma su ŝ (si A₀ es estable o nula, ŝ₀ = A₀/|A₀|, que no cambia nada: la escala de A no mueve las desigualdades; con A₀ = 0, E = 0). Sin iterar (spec, «Decisiones»). | Iterar hasta un punto fijo: la dirección ya lo es. Pedir siempre un vector: la opción «Sliding Direction» del programa de túneles depende de cada bloque, y el programa tendría que llamar dos veces. | RF-3 |
| **Las fuerzas normales** de RF-7 en una función privada de (n̂, F, modo, caras), por índices; las de A (sin sostenimiento) y las de A + P (con sostenimiento) con la misma función. | Resolver un sistema por bloque: con una o dos caras activas las fórmulas cerradas de los manuales bastan y no se invierten matrices. | RF-7 |
| **Resistencias con `strength.shear_force`** (spec 005), una llamada por definición sobre las N · m caras aplanadas, con `in_contact` solo en las caras que deslizan; Jᵢ = Sᵢ · cos θᵢ con cos θᵢ = √(1 − (ŝ · n̂ᵢ)²) (1 en las caras que deslizan) y Tᵢ = tracción disponible · máx(0, ŝ · n̂ᵢ). La validación de la propiedad de junta es la de la spec 005 (`check_joints`) por cara; el bloque toma el código de su primera cara mala. | Repetir aquí Mohr-Coulomb: la 005 ya decide contacto, σn < 0, A = 0 y los tres modelos. Tracción con |ŝ · n̂ᵢ|: daría tracción en una cara contra la que el bloque empuja (spec, «Decisiones»). | RF-8, RF-10–RF-12 |
| **Las tres definiciones siempre**: FS sin sostenimiento (normales con A), con sostenimiento (normales con A + P, −P · ŝ en R) y de caída o levantamiento (−P · ŝ₀ + Σ Tᵢ(ŝ₀) sobre |A|); FS = máx con `argmax` sobre (sin, con, caída), que en un empate da el primero (RF-13). Las fuerzas del bloque (D, R, normales, tensiones, resistencias por cara) son las de la definición que gobierna; en caída, normales y cortes nulos y D = |A|. | Dar las fuerzas de las tres definiciones: el doble de salidas para un caso raro (los manuales informan las de la que gobierna). | RF-9–RF-13, RF-15, RF-20 |
| **Bloque estable**: modo `STABLE`, caras −1, dirección y trend/plunge NaN, normales, resistencias, D y R 0, los cuatro FS `numpy.inf`, gobierna `NONE`, presión necesaria 0. | NaN en el FS: lo contaría como inválido. Un número grande: contra RF-22. | RF-6, RF-22 |
| **Códigos de modo y de definición como `IntEnum`**: `FailureMode` (`NONE` 0 para un caso inválido, `STABLE` 1, `FALLS` 2, `LIFTS` 3, `SLIDING_ONE` 4, `SLIDING_TWO` 5) y `FsDefinition` (`NONE` 0, `UNSUPPORTED` 1, `SUPPORTED` 2, `FALLING` 3). Las caras que deslizan, `faces` (N, 2), índices de cara (−1 sin cara; en `SLIDING_ONE` solo la primera). | Un código por modo y junta («desliza sobre 2»): con m variable no cabe en una tabla fija; la interfaz compone el texto con el índice. | RF-5, RF-13, RF-20 |
| **Presión necesaria por bisección** sobre p ≥ 0 con P(p) = P − p · `exposed` como pasivo: si el FS del bloque con p = 0 ya llega al de diseño (o es estable), 0; si no, el extremo superior es la p que lleva el FS de caída al de diseño (lineal en p, si `exposed` · ŝ₀ > 0) o, si no la hay, la primera de las duplicaciones de |A|/|exposed| que llegue (hasta 2⁶⁰ veces); si ninguna llega o `exposed` es nulo, `PRESSURE_UNREACHABLE`. Después, 52 bisecciones del intervalo (precisión relativa de la coma flotante). Sin `exposed`, NaN y `PRESSURE_NOT_REQUESTED`. | Fórmula cerrada: solo con Mohr-Coulomb y sin σn < 0; con Barton-Bandis el FS no es lineal en p. Newton: con el corte de τ en σn = 0 la función tiene saltos. | RF-17, RF-18 |
| **El filtro, aparte** (`mode_allowed`): da `admitted` (N,) con `falls`, `lifts`, `stable` booleanos y `single` (booleano o (m,) por cara), `double` (booleano o (m, m) por par); no toca `valid`. Un modo o unas caras fuera de rango dan `FAILURE_MODE_UNKNOWN`. | Un argumento de `block_equilibrium` que ponga `valid` en falso: perdería el cálculo del bloque excluido y lo confundiría con un dato malo (spec, «Decisiones»). | RF-19 |
| **Códigos al final de `Code`**: `WEIGHT_INVALID` (47, NaN, infinito o negativo), `FORCE_NOT_FINITE` (48, `active` o `passive`), `SEISMIC_COEFFICIENT_INVALID` (49, NaN, infinito o negativo), `EXPOSED_FACE_NOT_FINITE` (50), `DESIGN_FS_INVALID` (51, no finito o ≤ 0), `PRESSURE_UNREACHABLE` (52) y `PRESSURE_NOT_REQUESTED` (53), motivos de la presión, y `FAILURE_MODE_UNKNOWN` (54). Normales y dirección sísmica usan `VECTOR_NOT_FINITE` y `VECTOR_ZERO` (spec 002), las áreas `AREA_INVALID` y las propiedades y `max_angle` los de la spec 005. El primero en el orden de los argumentos gana, como en todo el núcleo. | Un código genérico «fuerza inválida»: no dice cuál. Los motivos de la presión en `code`: invalidarían un bloque que sí tiene FS. | RF-18, RF-21 |
| **Trend/plunge con `orientation.line_from_vector`** (spec 002). | Calcularlo aquí: dos convenios que pueden discrepar. | RF-20 |

## Cómo llegan las blandas

- **C-007 (agua)**: la fuerza de cada cara es un vector normal a ella hacia el bloque; el programa
  (o la 007) la suma a `active`. Sin cambio aquí. La 006 decide el contacto (duda de la 007).
- **C-008 (sostenimiento)**: llama a `sliding_direction` con las mismas fuerzas activas para la
  eficiencia de los bulones, suma las fuerzas activas a `active` y las pasivas a `passive` y llama a
  `block_equilibrium`. La presión necesaria ya es la de la 008 (pasiva, normal a cada polígono).
- **C-009 (normas)**: factoriza los parámetros de junta, el peso, las fuerzas y las capacidades
  antes de llamar aquí; el cociente R/D es su factor de sobredimensionamiento (009, RF-14). Si
  necesita otra cosa (un divisor de R), es un argumento con nombre más, compatible.

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/mechanics/__init__.py` — reexporta lo público.
- `ogr_coreblock/mechanics/modes.py` — `FailureMode`, `FsDefinition`.
- `ogr_coreblock/mechanics/_kinematics.py` — candidatas y elección (RF-4, RF-5), fuerzas normales
  (RF-7), sobre arrays ya validados.
- `ogr_coreblock/mechanics/equilibrium.py` — `sliding_direction`, `block_equilibrium`,
  `mode_allowed`: validación, A con el sismo, las tres definiciones, la presión necesaria.
- `ogr_coreblock/mechanics/results.py` — `ModeResult`, `EquilibriumResult`, `FilterResult`.
- `ogr_coreblock/orientation/codes.py` — los ocho códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 006, con un ejemplo de un bloque de tres
  caras con propiedades al azar dentro de rango.
- `tests/test_layers.py` ya comprueba que `mechanics` no importa Qt.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.1.0`; S-004, S-005 e I-005
  calculan con ella; la 008 usa `sliding_direction`.

## Modelo de datos

No cambia ningún formato de fichero ni tabla. Unidades internas: kN, kPa, m², grados.

`EquilibriumResult` (todo con N delante): `mode`, `faces` (N, 2), `direction` (N, 3), `trend`,
`plunge`, `force` (A, (N, 3)), por cara (N, m) `normal_force`, `normal_stress`, `shear_resistance`
(Jᵢ) y `tensile_resistance` (Tᵢ), `driving_force`, `resisting_force`, `fs_unsupported`,
`fs_supported`, `fs_falling`, `fs`, `governing`, `required_pressure`, `pressure_code`, `valid`,
`code`. `ModeResult`: `mode`, `faces`, `direction`, `trend`, `plunge`, `force`, `valid`, `code`.
`FilterResult`: `admitted`, `valid`, `code`. Un caso inválido: NaN en los reales, `NONE` en modo y
definición, −1 en caras, False en `admitted`, y `pressure_code` igual a `code`.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Modo, dirección, FS, normales, D y R de las cuñas de túnel | Caso de partida del programa de referencia de túneles (`04`): 5 cuñas y la estable | FS ±0,002; direcciones ±0,5°; fuerzas ±2 kN |
| Presión necesaria | Mismo caso, cuñas sobre caras planas: 3 (0), 6 (26; y 42 con FS de diseño 1,5), 9 y 10 (5 kPa) | ±1 kPa |
| Las tres definiciones con un bulón pasivo | §7 del manual de teoría de túneles: 0,776, 0,700, 0,933 y la dirección (0, −0,7071, −0,7071) en sus ejes | ±0,001; 1e-4 |
| Cuña de talud con cohesión | ORWA: FS 1,751 con la geometría de la spec 004 | ±0,001 |
| Cuñas simétricas | Kovari y Fritz (1976), problema 1 del manual de verificación de cuñas en taludes | FS a 1e-9 de la fórmula; buzamiento de la intersección ±0,001° |
| Sismo horizontal | Kumsar et al. (2000), problema 2 (T27–T31) y 4 | 1e-9 de su fórmula y ±0,001 de 1; 2,0203 y 0,9872 ±0,0001 |
| Rotura real | Kumsar et al. (2000), problema 3: 0,7123 | ±0,0001 |
| Sismo en la dirección de deslizamiento y agua | Problema 5 (monte Mayuyama): 1,9577, 1,0822, 0,9608, 0,9678, 1,0659 con su peso y sus áreas | ±0,0001 |
| Agua, cohesión, carga externa y deslizamiento sobre una junta | Priest (1993), problemas 6 y 7: FS, modo, N, D, R | FS ±0,0001; fuerzas ±1 kN |
| Bulón pasivo de fuerza simple | Mismo manual, §2, problema 1: FS 1,014 con la geometría de la spec 004 | ±0,001 |
| Caso por defecto del programa de taludes | FS 0,989, D 4212,42 y R 4164,35 kN con W = 6385,71 kN | ±0,001; ±0,02 kN |
| Identidades | Cerradas: P = 0 → FS sin = con sostenimiento; métodos A y B iguales cuando valen 1, B < A por encima y B > A por debajo; un sismo sobre ŝ no cambia el modo ni ŝ | 1e-12 relativo |

La tracción en las caras que se separan (RF-8, RF-12) no tiene referencia externa con σt > 0
(todos los casos publicados tienen σt = 0): se comprueba con un caso cerrado (un bloque que cae
entre caras de tracción conocida: FS = Σ σt Aᵢ sen θᵢ / W) y se dice en el test.

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_mechanics_modes.py` (cinemática: casos cerrados de una, dos y tres
  caras, caída, levantamiento, estable, A en el plano, A nula, caras paralelas, sismo en ŝ),
  `tests/test_mechanics_equilibrium.py` (normales, resistencias, las tres definiciones, empates,
  identidades, presión necesaria, filtro, códigos), `tests/test_mechanics_validation.py` (los casos
  externos, con su fuente en el docstring y sin nombrar el programa de referencia, regla 9) y
  `tests/test_mechanics_batches.py` (cuántos cálculos hay, lote vacío, un caso inválido no cambia
  los demás, rendimiento).
- Regla 7: `passive` (mueve el FS con sostenimiento y la presión), `active` (mueve modo y D),
  `seismic` y `seismic_direction` (mueven el FS; vector frente a «deslizamiento»), `exposed` y
  `design_fs` (mueven la presión), `max_angle` (mueve el FS de un bloque con Barton-Bandis), y
  cada argumento del filtro (excluye lo suyo).
- `tests/test_orientation_batches.py`: los ocho códigos nuevos en `CODE_VALUES`.
- `tests/test_package.py` comprueba los tres cálculos en lotes por sus entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Bordes de la cinemática**: con A casi en el plano de una junta o casi normal a una
  intersección, el modo de una muestra del probabilístico puede cambiar con el redondeo. Es el
  comportamiento de los manuales (desigualdades exactas); si los programas lo ven en sus histogramas,
  es un cambio de spec.
- **Presión necesaria no monótona** en p (σn < 0 quita la cohesión de golpe; Barton-Bandis): la
  bisección da una p con el FS de diseño, no siempre la menor. En los casos de los manuales (presión
  contra el movimiento y hacia las juntas) es monótona.
- **Tracción con σt > 0** sin referencia externa (ver «Validación numérica»).
- **Rendimiento con presión necesaria**: 52 evaluaciones de la resistencia por bloque; si no cabe en
  1 s para 10⁴ bloques, se mide y se informa antes de optimizar.
- **El programa de taludes no escribe la tracción en sus FS**: si OGR SupraBlock tiene que
  reproducirlo con σt > 0, sería una opción más (compatible).
