# Plan 005 — Resistencia de juntas

> Estado: aprobado (2026-12-06). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): la única dependencia, C-001, es dura y
está hecha (`spec/completed/001-esqueleto-runner-y-reglas/`, «Hecho» en el roadmap, PR #1). No hay
blandas. Última reevaluación de la spec: 2026-12-06, sin cambios en C-001 desde entonces.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/strength/`**, como dice la tabla de estructura de `AGENTS.md`: un módulo con los modelos y sus parámetros, uno privado con las fórmulas, uno con las funciones públicas y uno con los resultados. Reexporta sus nombres públicos. | Un solo módulo: mezcla la tabla de parámetros (que lee la interfaz) con las fórmulas. Ponerlo en `mechanics/`: la 006 es otra spec y otra capa. | todos |
| **Una propiedad de junta son tres arrays**: el modelo (entero por caso, `StrengthModel`: 1 Mohr-Coulomb, 2 Barton-Bandis, 3 curva potencial), los parámetros (N, 4) en el orden fijo de cada modelo —(c, φ, σt, ·), (JRC, JCS, φr, ·), (a, b, c, d)— y la ondulación (N,). La casilla que un modelo no usa se ignora. | Un objeto o una tupla con nombre por propiedad: no se apila en lotes ni pasa la comprobación de `tests/test_package.py`, que llama con arrays posicionales. Una función por modelo: la 006 tendría que repartir las caras por modelo; con el modelo como dato, un lote mezcla modelos (RF-19). Diez arrays con nombre (c, φ, JRC…): diez argumentos en cada llamada, la mayoría sin uso. | RF-1–RF-4, RF-17, RF-19 |
| **El modelo 0 no existe** (los valores empiezan en 1): un array de modelos sin rellenar da `STRENGTH_MODEL_UNKNOWN` en vez de calcular Mohr-Coulomb en silencio. | Empezar en 0: un cero por defecto pasaría por un modelo válido. | RF-18 |
| **Cuatro cálculos públicos**: `shear_strength(model, params, waviness, normal_stress)` (τ y marcas), `shear_force(model, params, waviness, normal_force, area, in_contact)` (S, tracción disponible y σn), `instantaneous(model, params, waviness, normal_stress)` (τ, pendiente, φᵢ, cᵢ) y `strength_curve(model, params, waviness, stress_min, stress_max, points=101)` ((N, M) tensiones y τ). Los cuatro aceptan `max_angle` con nombre (por caso; sin él, ninguno). | Que la 006 calcule S con τ: repetiría en la 006 la regla del contacto y de A = 0 (RF-6, RF-13). Una función que lo dé todo: cuatro usos distintos (equilibrio, diálogo, gráfica) con salidas distintas. | RF-6, RF-11–RF-15 |
| **El contacto es un dato** (`in_contact`, booleano por caso) de `shear_force`: sin contacto S = 0 aunque haya cohesión; la tracción disponible se da siempre y la 006 la usa en las caras separadas. | Deducir el contacto de N > 0: una cara que desliza con N = 0 exacto (A en su plano) está en contacto y conserva c · A; la 006 sabe qué caras deslizan. | RF-6, RF-12 |
| **Una sola regla de signos para los tres modelos**: con σn < 0, τ = 0 y pendiente 0; con σn ≥ 0, τ del modelo más σn · tan i, recortada a ≥ 0. Con σn = 0, τ = c (Mohr-Coulomb), c + a · d^b (potencial) y 0 (Barton-Bandis). | Seguir la curva hasta −σt o −d: descartado por la propietaria (spec, «Decisiones»). | RF-4, RF-7, RF-8 |
| **Barton-Bandis por el ángulo θ** = φr + JRC · log₁₀(JCS/σn), con: JRC = 0 → θ = φr (evita 0 · ∞ en σn = 0); σn ≥ JCS → término de rugosidad 0 y marca `beyond_jcs`; θ > 70° (antes de limitar) → marca `beyond_angle_limit`; con `max_angle`, θ = mín(θ, max_angle); sin él, θ ≥ 90° → 70° (`HOEK_MAX_ANGLE`). La pendiente es la ec. 11 de Hoek (2007) donde θ varía y tan θ donde está fijo (limitado, σn ≥ JCS o JRC = 0); en σn = 0, la de la rama limitada. | Evaluar tan() sin más: pasado 90° da τ negativa o infinita. Limitar siempre a 70°: se aparta del programa de referencia en 3 casos de Miller (decisión de la propietaria). | RF-2, RF-9, RF-10, RF-14 |
| **Ondulación sumada fuera del modelo**: τ = τ_modelo + σn · tan i y pendiente + tan i, después de cualquier límite de θ. | Sumar i al ángulo (Patton): fuera de alcance; no reproduce los 72 casos con ondulación de Miller. | RF-4 |
| **Instantáneos analíticos** (Hoek 2007, ec. 10–12): pendiente del modelo más tan i; φᵢ = arctan(pendiente), con pendiente infinita → 90°; cᵢ = τ − σn · pendiente, y cᵢ = τ si σn = 0 (evita 0 · ∞). Potencial: a · b · (σn + d)^(b − 1), con σn + d = 0 → ∞ si b < 1, a si b = 1 y 0 si b > 1. | Derivada numérica: depende del paso y falla en los quiebros (70°, JCS); queda como comprobación en los tests. | RF-14 |
| **Curva τ(σn)** con `points` tensiones equiespaciadas entre `stress_min` y `stress_max` (por defecto 101), de la misma función que el cálculo (con sus límites y su σn < 0). | Que la interfaz llame a `shear_strength` en su malla: la 016 lo puede hacer igual, pero la RF-15 lo pide y así los dos programas dibujan lo mismo. | RF-15 |
| **Descripción de los modelos como constante**: `MODELS` (modelo → `ModelInfo` con la fórmula en texto Unicode y sus parámetros en orden) y `WAVINESS`, cada parámetro un `ParameterInfo` (identificador en inglés, símbolo, unidad, mínimo, máximo, si los extremos entran, valor por defecto). Los rangos de validación salen de esta misma tabla. | Textos traducidos en el núcleo: contra la regla 2. Rangos escritos aparte: dos sitios que pueden discrepar. | RF-5, RF-16, RF-18 |
| **Fórmulas de las ayudas en `MODELS`**: «τ = c + σn·tan φ», «τ = σn·tan(JRC·log₁₀(JCS/σn) + φr)», «τ = c + a·(σn + d)^b», y la ondulación «+ σn·tan i» aparte (la interfaz la añade si i > 0). | Una sola fórmula con la ondulación dentro: la mayoría de propiedades tienen i = 0. | RF-16 |
| **Códigos al final de `Code`** (uno solo para todo el núcleo), uno por dato que nombra el parámetro: `STRENGTH_MODEL_UNKNOWN` (32), `COHESION_INVALID` (33, también la c de la potencial), `TENSILE_STRENGTH_INVALID` (34), `JRC_INVALID` (35), `JCS_INVALID` (36), `RESIDUAL_FRICTION_ANGLE_INVALID` (37), `POWER_A_INVALID` (38), `POWER_B_INVALID` (39), `POWER_D_INVALID` (40), `WAVINESS_INVALID` (41), `NORMAL_STRESS_NOT_FINITE` (42), `NORMAL_FORCE_NOT_FINITE` (43), `AREA_INVALID` (44), `MAX_ANGLE_INVALID` (45), `STRESS_RANGE_INVALID` (46). «Invalid» es NaN, infinito o fuera de rango. El φ de Mohr-Coulomb usa los de la 003 (`FRICTION_ANGLE_NOT_FINITE`, `FRICTION_ANGLE_OUT_OF_RANGE`), con el rango [0°, 90°) de esta spec. El primero en el orden de los argumentos gana, como en todo el núcleo. | Separar «no finito» y «fuera de rango» por parámetro: 30 códigos para una diferencia que a la interfaz no le sirve. Un código genérico «parámetro inválido»: la RF-18 pide que nombre el parámetro. | RF-18 |
| **Marcas, no códigos**, para los casos fuera del rango de Hoek (`beyond_angle_limit`, `beyond_jcs`): el caso se calcula y es válido. | Darles código y NaN: invalidarían muestras enteras del probabilístico por una junta casi descargada. | RF-9, RF-10 |
| **A = 0** en `shear_force`: S = 0, tracción 0 y σn = 0, sin dividir; A < 0 o no finita → `AREA_INVALID`. | σn = NaN con A = 0: la marcaría como inválida y la 006 la contaría como error. | RF-13 |
| **Vectorización por máscaras de modelo**: cada fórmula se evalúa solo en los casos de su modelo, sobre arrays planos. | `np.select` sobre los tres modelos en todos los casos: triplica el trabajo y evalúa log y potencias con parámetros ajenos (avisos de NumPy). | RF-17, RF-19, rendimiento |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/strength/__init__.py` — reexporta lo público.
- `ogr_coreblock/strength/models.py` — `StrengthModel`, `ParameterInfo`, `ModelInfo`, `MODELS`,
  `WAVINESS`, `HOEK_MAX_ANGLE` y la validación de parámetros contra la tabla (privada).
- `ogr_coreblock/strength/_criteria.py` — τ y pendiente de cada modelo sobre arrays ya validados,
  con la regla de signos, la ondulación y los límites de Barton-Bandis.
- `ogr_coreblock/strength/joints.py` — `shear_strength`, `shear_force`, `instantaneous`,
  `strength_curve`.
- `ogr_coreblock/strength/results.py` — `StrengthResult`, `ForceResult`, `InstantaneousResult`,
  `StrengthCurveResult`.
- `ogr_coreblock/orientation/codes.py` — los quince códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 005, con un ejemplo de un caso que elige
  modelo y parámetros al azar dentro de rango.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.1.0`; S-003 e I-004 leen
  `MODELS` para sus diálogos (vía la 016), S-004, S-005 e I-005 la usan a través de la 006.

## Modelo de datos

No cambia ningún formato de fichero ni tabla. Unidades internas: kPa, kN, m², grados.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Mohr-Coulomb por cara | Caso de partida del programa de referencia de túneles (`04`, comprobación a mano): 773, 383, 485, 208, 247 kN y 0 en la J1 sin contacto de la cuña 6 | ±1 kN |
| Mohr-Coulomb, τ y S | §7 del manual de teoría de túneles: 0,8186 t/m² y 4,5118 t | 1e-4 |
| Barton-Bandis e instantáneos | Hoek (2007), cap. 4, figura 9: 8 filas de τ, dτ/dσn, φᵢ, cᵢ | ±0,0005 MPa, ±0,0005, ±0,005° |
| Los tres modelos con ondulación, por el FS de un bloque plano | Miller (1988), tabla de 96 FS de los manuales de verificación de rotura plana y de taludes; el bloque plano (W, L) se calcula en el test con sus datos, sin la 006 | ±0,001 |
| Barton-Bandis, valor intermedio | Captura del mismo caso (H = 30 m, ψ = 35°, JRC 3): σn = 17,895, τ = 15,1448 t/m² | 1e-4 |
| Casos cerrados | σn = JCS y JRC = 0 → σn · tan φr; Mohr-Coulomb: cᵢ = c, φᵢ = φ; ondulación 5° → σn · tan 5° | 1e-12 relativo |
| Instantáneos en general | Derivada numérica centrada lejos de los quiebros | 1e-6 |

Ninguna referencia de `../Referencias/` publica la curva potencial: la validan solo los casos de
Miller del manual de verificación (dicho en la spec).

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_strength_models.py` (tabla `MODELS`, valores por defecto, rangos y
  códigos), `tests/test_strength_criteria.py` (fórmulas, signos, límites, instantáneos, curva y
  fuerzas), `tests/test_strength_validation.py` (los casos externos, con su fuente en el docstring
  y sin nombrar el programa de referencia, regla 9) y `tests/test_strength_batches.py` (cuántos
  cálculos hay, lote vacío, un caso inválido no cambia los demás, lote mezclado = casos sueltos,
  rendimiento).
- Regla 7: `max_angle` (mueve τ por encima de 70°), `in_contact` (S = 0 con cohesión), `points`
  (forma de la curva) y la ondulación tienen un test que mueve el número.
- `tests/test_orientation_batches.py`: los quince códigos nuevos en `CODE_VALUES`.
- `tests/test_package.py` comprueba los cuatro cálculos en lotes por sus entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Barton-Bandis entre unos 81° y 90°** sin `max_angle`: la curva deja de crecer con σn y φᵢ sale
  negativo; a 90° salta a 70°. Es lo que decidió la propietaria (reproduce al programa de
  referencia hasta donde se ha comprobado, 77,7°); queda marcado con `beyond_angle_limit` y la
  016 puede ofrecer el límite de 70°.
- **El comportamiento del programa de referencia por encima de 77,7°** no se ha comprobado: si se
  comprueba y difiere, es un cambio de spec.
- **Rendimiento** (10⁶ en 0,2 s): Barton-Bandis evalúa log₁₀, tan y cos² por caso; si no cabe se
  mide y se informa antes de optimizar.
- **La spec 009** puede pedir un divisor de la resistencia (spec, «Fuera de alcance»): sería un
  argumento con nombre más, compatible.

## Cambio 2026-12-17: una propiedad evaluada valor a valor (RF-20, RF-21)

Petición de OGR SupraBlock (su R01-22), decidida por la propietaria el 2026-12-17 (spec, «Cambio 2026-12-17»).
Comprobación previa (regla 10): C-001, la única dependencia, sigue hecha.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una clase `JointStrength(model, params, waviness=0.0, *, max_angle=None)`** en `strength/scalar.py`, reexportada por `strength`. Comprueba la propiedad al crearse con la misma comprobación que los lotes (`check_joints` y la del ángulo máximo) y guarda los números que usa cada fórmula como `float`. Métodos: `tau(normal_stress)`, `shear(normal_force, area)` (con contacto), `beyond_angle_limit(normal_stress)` y `beyond_jcs(normal_stress)`. | Una función que devuelva una función (`joint_strength(...)`): `public.py` la tomaría por un cálculo por lotes; una clase es un tipo, y la regla 3 de `AGENTS.md` dice la excepción. Métodos con lotes: es lo que ya hay. | RF-20 |
| **Una propiedad inválida es `ValueError`** con el `Code` del primer dato malo en su atributo `code` (y su nombre en el mensaje); también una `params` que no sea de un solo caso (4 valores). | Devolver un evaluador que dé NaN: el error aparecería lejos, en un FS NaN. Una excepción propia: un nombre público más para lo mismo. | RF-21 |
| **Cada evaluación comprueba solo lo que no cuesta**: una comparación encadenada (0 ≤ σn < ∞) en el camino normal; lo demás (σn < 0, NaN, ∞, A ≤ 0) va por la rama que no se toma casi nunca. NaN o ∞ en σn o N y A negativa o no finita dan `ValueError` con el código del lote (`NORMAL_STRESS_NOT_FINITE`, `NORMAL_FORCE_NOT_FINITE`, `AREA_INVALID`). | No comprobar nada: NaN pasaría por σn < 0 y daría τ = 0, un número falso. Comprobar todo con `math.isfinite`: cuesta en cada llamada. | RF-21, rendimiento |
| **Las fórmulas escalares en `_criteria.py`**, al lado de las de lotes, con las mismas operaciones en el mismo orden: Mohr-Coulomb c + σn · tan φ; Barton-Bandis con log₁₀, el límite de 90° y el ángulo máximo; la curva potencial c + a · (σn + d)^b (una potencia que desborda da ∞, como NumPy); ondulación sumada y τ ≥ 0. tan φ y tan i se calculan una vez con `_tan` de NumPy. Cada propiedad elige su fórmula al crearse (una función guardada), sin `if` de modelo en cada llamada. | Llamar a `_criteria.evaluate` con arrays de uno: sigue costando NumPy por llamada (varios µs). Una fórmula escalar en `scalar.py`: separaría las dos formas. | RF-20 |
| **Tests en `tests/test_strength_scalar.py`**: las dos formas punto a punto (casos límite de la spec y 2000 propiedades al azar con 40 tensiones cada una) a 4 ulp, multiplicadas en Barton-Bandis por lo que tan amplifica un redondeo de θ (θ · (1 + tan²θ) / tan θ); en Windows, los mismos bits; los códigos de RF-21; regla 7 para `max_angle` y la ondulación; tiempos (`TIMED`). Entrada en `public.py` como tipo. | Comparar con una instantánea: regla 1. La validación externa de las fórmulas ya está en `test_strength_validation.py`; aquí se comprueba que las dos formas dan lo mismo. | RF-20, RF-21 |

Capas: `scalar.py` importa `math`, NumPy (solo al crearse), `_criteria` y `joints._prepare`; sin Qt.
Riesgo: NumPy con rutinas propias (en Linux) da alguna ulp distinta en tan o log₁₀, que tan amplifica cerca de 90°
(visto en la integración continua: 227 ulp de τ a 89,7°); el test lo admite con ese factor y la spec lo dice.
