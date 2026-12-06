# Plan 002 — Orientaciones y planos

> Estado: aprobado (2026-12-06). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): la única dependencia, C-001, es dura y
está hecha (`spec/completed/001-esqueleto-runner-y-reglas/`, «Hecho» en el roadmap). No hay
blandas. Última reevaluación de la spec: 2026-12-06, sin cambios en C-001 desde entonces.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/orientation/`** con tres módulos públicos por tema: convenios y conversiones, operaciones sobre planos y líneas, ejes locales. El subpaquete reexporta sus nombres públicos. | Un solo módulo: pasaría de 1000 líneas y mezclaría tres temas. Un módulo por función: demasiados archivos para operaciones de pocas líneas. | todos |
| **Las operaciones geométricas trabajan con vectores** (normales y direcciones, de cualquier módulo no nulo, que se normalizan dentro); las orientaciones (buzamiento, dirección, trend, plunge) entran y salen por las conversiones. Salvo el buzamiento aparente, que por definición va sobre (δ, α, β). | Que cada operación acepte también orientaciones: duplica las firmas y las validaciones. Los consumidores (004, 006, 007) ya trabajan con normales y productos vectoriales. | RF-11–RF-17, RF-21 |
| **Todas las funciones devuelven una tupla con nombre** (`NamedTuple`) de arrays con primera dimensión N, con dos campos comunes: `valid` (booleano) y `code` (entero, 0 si es válido). Los valores de un caso inválido son NaN. | Lanzar una excepción: interrumpe el lote, contra RF-14 y RF-20. Devolver arrays enmascarados: los consumidores los tendrían que entender. Una clase propia: la tupla con nombre ya pasa la comprobación por lotes de `tests/test_package.py`, que la recorre como una tupla. | RF-7, RF-14, RF-15, RF-20, RF-21 |
| **Códigos enteros en un `IntEnum` público** (`Code`), uno por dato y motivo, para que el código nombre el dato (RF-7): buzamiento fuera de rango, plunge fuera de rango, no finito por cada dato (buzamiento, dirección, rumbo, trend, plunge, acimut, declinación, vector, punto, término d, tensor), vector nulo, planos paralelos, sin punto único, punto sobre el plano, buzamiento aparente indeterminado. El índice en el lote es la posición del código en el array. Los valores son estables: se añaden al final y no se renumeran. Si fallan varios datos, el código es el del primero en el orden de los argumentos. | Códigos de texto: `np.allclose` de la comprobación por lotes no compara cadenas, y los enteros son baratos en lotes de 10⁶. Un código de motivo y otro array con el dato: dos arrays que leer para un solo error. | RF-7 |
| **Los errores del lote son códigos; los del programador, excepciones.** Un buzamiento de 95° en el caso 7 es un código. Una forma de array incompatible, una tol negativa o una regla de rumbo desconocida lanzan `ValueError`. | Todo como código: una tol negativa no es de ningún caso. Todo como excepción: contra RF-20. | RF-7, RF-14, RF-20 |
| **Entradas como arrays con difusión de NumPy**: cada argumento angular se convierte a `float` con al menos una dimensión, y los argumentos se difunden a un N común (una declinación o una dirección β escalares valen para todo el lote). Un escalar es un lote de 1. N = 0 devuelve arrays vacíos. | Exigir siempre el mismo N en todos los argumentos: obliga al programa a repetir la declinación N veces. | RF-10, RF-12, RF-20 |
| **Trigonometría en grados exacta en los múltiplos de 90°**: funciones privadas que reducen el ángulo módulo 360° y devuelven 0 y ±1 exactos en 0°, 90°, 180° y 270°. | `np.sin(np.radians(x))`: `cos(90°)` da 6,1e-17 y no 0, así que un plano vertical tendría una normal con z ≠ 0, una línea de plunge 90° tendría componente horizontal y el buzamiento aparente de un plano vertical en su rumbo daría 45° en vez de «indeterminado». Exacta en esos ángulos, la geometría degenerada se detecta sin tolerancias arbitrarias. | RF-4, RF-8, RF-12, RF-18 |
| **Ángulos de vuelta con `atan2`**: la dirección y el trend con `atan2(x, y)`; el buzamiento, el plunge y los ángulos entre vectores con `atan2(|a × b|, a · b)` o `atan2(componente vertical, componente horizontal)`. | `arcsin` y `arccos`: pierden precisión cerca de 0° y de 90° (un plunge de 89,999999° no vuelve a 1e-12°) y se salen de dominio con el redondeo (`arccos(1,0000000000000002)` es NaN). | RF-5, RF-8, RF-13, RF-16, identidades de ida y vuelta |
| **Normalizar acimuts**: módulo 360° y, después, el resultado 360,0 que da el redondeo en ángulos negativos diminutos (−1e-14) pasa a 0,0. | `np.mod` solo: devuelve 360,0 para −1e-14, fuera de [0°, 360°). | RF-6 |
| **Cero numérico de 1e-12** (sobre vectores unitarios) para decidir que un vector es vertical (RF-8), que la intersección es horizontal en el límite exacto y que el buzamiento aparente está indeterminado (RF-12). Es una constante privada. | Usar la tol de RF-14: es una tolerancia de decisión geométrica que el programa puede subir a 1°, y entonces una línea de plunge 89,5° perdería su trend. | RF-8, RF-12 |
| **Tolerancia angular de RF-14 y RF-15**: argumento `tol` en grados, 1e-4° por defecto (constante pública `DEFAULT_TOL_DEG`). Paralelos si |n̂₁ × n̂₂| < sen(tol); sin punto único si |n̂₁ · (n̂₂ × n̂₃)| < sen(tol), con normales unitarias; intersección horizontal si |l̂_z| ≤ sen(tol), y entonces trend en [0°, 180°) (RF-13). | Tolerancia en radianes: C-012 fija los ángulos en grados. Un determinante sin normalizar: depende del módulo de las normales. | RF-13, RF-14, RF-15 |
| **Punto común a tres planos con la fórmula de los productos vectoriales**, x = [d₁ (n₂ × n₃) + d₂ (n₃ × n₁) + d₃ (n₁ × n₂)] / [n₁ · (n₂ × n₃)], sin bucles. | `np.linalg.solve` por lotes: una sola matriz singular hace fallar todo el lote, contra RF-15 y RF-20. | RF-15 |
| **Tolerancia de distancia de RF-21 como constante pública** `ON_PLANE_TOL_M = 1e-9` m, no como argumento: la spec la fija. | Un argumento: un parámetro más que probar (regla 7) para algo que la spec no pide cambiar. | RF-21 |
| **Ejes locales como matriz R (N × 3 × 3)** cuyas filas son X, Y y Z en ejes globales (RF-18), construida con el par (t, p) dado. Global a local: v' = R v; puntos: x' = R (x − O); tensores: σ' = R σ Rᵀ; local a global, con Rᵀ. Las orientaciones pasan por sus vectores: plano → normal → R → normal local, y al revés hasta (δ, α) con RF-5. | Cuaterniones o ángulos de Euler: más difíciles de leer y de contrastar con el §7 del manual de teoría de túneles. Construir R desde el vector del eje: con p = 90° se pierde el trend (RF-18 lo prohíbe). | RF-18 |
| **RF-19 se documenta en el docstring del módulo de ejes locales**, con el convenio de cada programa y la nota sobre la página de sismo de la ayuda de túneles. | Una página aparte en `docs/`: se separaría del código y quedaría desfasada. | RF-19 |
| **Regla de rumbo como argumento de texto** (`"right"` o `"left"`) en las dos conversiones de rumbo. | Dos funciones por sentido: cuatro nombres para una sola fórmula con un signo. | RF-9 |
| **El ángulo entre líneas con un argumento** que dice si tienen sentido (vectores, [0°, 180°]) o no (ejes, [0°, 90°]); por defecto, sin sentido. | Dos funciones: duplican la validación. | RF-16 |
| **Sin dependencias nuevas**: solo NumPy, que ya está. | SciPy `Rotation`: no hace falta para matrices 3 × 3 y añade una forma más de expresar rotaciones. | todos |

## Capas y archivos

Todo en el núcleo: nada importa Qt ni VTK ni sabe de idiomas o de unidades de usuario
(`tests/test_layers.py` lo comprueba). Los textos de error son códigos que traducirá `ui` (regla 2).

- `ogr_coreblock/_batch.py` (privado): conversión de entradas a lotes con difusión, acumulación de
  códigos (gana el primero) y salida con NaN en los casos inválidos. Lo usarán también las specs
  que vienen (004 en adelante), por eso va en la raíz del paquete. — RF-7, RF-20
- `ogr_coreblock/orientation/__init__.py`: reexporta los nombres públicos.
- `ogr_coreblock/orientation/_degrees.py` (privado): trigonometría exacta en grados, `atan2` en
  grados, normalización de acimuts y el cero numérico. — RF-4, RF-6, RF-8
- `ogr_coreblock/orientation/codes.py`: `Code` (`IntEnum`). — RF-7, RF-14, RF-15, RF-21, RF-12
- `ogr_coreblock/orientation/conventions.py`: convenio y conversiones. — RF-1 a RF-10, RF-22,
  RF-23
  - normalizar acimut; normal de un plano y plano de una normal (con la marca de horizontal); polo
    de un plano y plano de un polo; vector de una línea y línea de un vector (con la marca de
    vertical); línea al hemisferio inferior; rumbo desde la dirección de buzamiento y al revés
    (con la regla); declinación; diferencia de acimuts y acimut opuesto.
- `ogr_coreblock/orientation/planes.py`: operaciones sobre planos y líneas. — RF-11 a RF-17, RF-21
  - ecuación del plano por un punto; normal orientada hacia un punto; buzamiento aparente; línea de
    intersección (vector, trend, plunge); punto de tres planos; ángulos entre planos, entre líneas
    y entre línea y plano; componentes tangencial y normal de un vector.
- `ogr_coreblock/orientation/frames.py`: ejes locales. — RF-18, RF-19
  - matriz de ejes de una línea; vectores, puntos (con origen) y tensores a local y a global;
    planos y líneas a local y desde local.
- `ogr_coreblock/public.py`: una entrada por cada nombre público (cálculo con su ejemplo de un
  caso; tipos; constantes `DEFAULT_TOL_DEG` y `ON_PLANE_TOL_M`), **en la misma tarea que el
  nombre**, como pide el propio archivo. — RF-20

**Interfaz pública que cambia.** Son los primeros nombres públicos del núcleo: no rompen nada. Los
programas los recibirán con la etiqueta `v0.1.0` (hito de la spec 006); mientras, pueden probar
contra el árbol con `--dev-core`, sin que valga como evidencia. `__version__` no cambia en esta
spec. Ya publicados, los nombres, los campos de las tuplas y los valores de `Code` siguen la regla 5
de «Un núcleo y dos programas».

## Modelo de datos

No cambia ningún formato de fichero ni hay tablas en `ogr_coreblock/data/`. Lo que fija esta spec
para los programas:

- Ángulos en grados y distancias en metros en toda la interfaz (C-012).
- Lotes: los ángulos tienen forma (N,), los vectores y puntos (N, 3), las matrices de ejes y los
  tensores (N, 3, 3).
- Las tuplas de resultado llevan siempre `valid` y `code`. Las conversiones a plano y a línea
  llevan además `horizontal` o `vertical` (RF-8).

## Validación numérica

Los casos de la spec («Validación numérica»), cada uno en `tests/test_orientation_validation.py`
con su fuente en el docstring del test (sin nombrar el programa de referencia, regla 9). Los he
recalculado todos el 2026-12-06 con las fórmulas de la spec y todos cumplen su tolerancia:

| RF | Referencia | Tolerancia |
|---|---|---|
| RF-4 | Wyllie y Mah (2004), ap. III: normales de los 5 planos del ejemplo | ±5e-6 |
| RF-4 | Manual de verificación de la estereografía: normales de los 10 planos | media unidad de la última cifra impresa (≤ 5e-6) |
| RF-4, RF-9 | Tesis de la estereografía, tabla 2.1: 55/300, rumbo 210/55 (mano derecha) y 030/55 (izquierda), polo 120/35 | 1e-12° |
| RF-12 | Manuales de verificación de taludes, cuñas simétricas: 37,8524° y 30,0182°, y los casos cerrados | ±1e-4° |
| RF-13 | Tutorial 01 de túneles: 330/41 y 210/41 (calculado 330/40,893 y 210/40,893) | ±0,5° |
| RF-13 | Manual de teoría de túneles, §7.3: 030/40,89, 330/40,89, 000/26,57 | ±0,005° |
| RF-13 | Manuales de verificación de taludes: 175/43,2192; 320,75/47,8996; 090/23,4919 | ±1e-4° |
| RF-13 | Wyllie y Mah (2004), ap. III: intersecciones i, g, g5, j y j5 (p. ej. 157,73/31,20) | ±1e-4 en el vector unitario |
| RF-13, RF-16 | Wyllie y Mah (2004), cap. 2: 200,5/20,5 (calculado 201,34/20,87); 029/27 (028,73/27,18); 64° (63,78°); 86° (86,09°) | ±1° (gráfico) |
| RF-16 | Manual de verificación de taludes: 52,8463° entre normales | ±1e-4° |
| RF-16 | Tutorial 01 de túneles: ángulo del vértice 79,11° (calculado 79,1066°) | ±0,005° |
| RF-17 | Tutorial 01 de túneles (030/60) y §7.3 de túneles (s₁ = 000/45) | ±0,5° y ±0,005° |
| RF-18 | Manual de teoría de túneles, §7.2: n₁ = +R n(45/000), n₂ = −R n(45/060), n₃ = −R n(45/300) | ±1e-4 |

Además, en los tests de cada módulo:

- **Soluciones cerradas**:
  - RF-18: (Este, arriba, Sur) para 000/00; X Este, Y Norte, Z arriba para 000/90; R Rᵀ = I y
    det R = +1; traza y valores propios del tensor; permutación con el eje 000/00.
  - RF-10: 350° + 15° → 005°.
  - RF-22: 359,9999° frente a 0°.
  - RF-12: ψ(β = α) = δ, ψ(β = α ± 90°) = 0, ψ(β = α + 180°) = −δ.
  - RF-21: un punto a cada lado y uno sobre el plano.
- **Identidades sobre lotes aleatorios** (con `numpy.random.default_rng(semilla)` local, sin tocar
  el estado global, regla 5), en todo el rango y en los bordes:
  - polo de polo;
  - ida y vuelta de cada conversión y de cada rotación a 1e-12°;
  - n₁ × n₂ perpendicular a las dos normales;
  - el punto de tres planos cumple las tres ecuaciones a 1e-9 m.
- **Regla 7**: `tol` (RF-14: dos planos a 0,5° se cortan con el valor por defecto y no con 1°), la
  regla de rumbo (derecha e izquierda difieren en 180°) y el argumento de sentido del ángulo entre
  líneas (120° frente a 60°).

## Estrategia de tests

Núcleo sin Qt; no hay ventana, idioma ni tema que probar (la spec no toca la interfaz).

- `tests/test_orientation_conventions.py`: RF-1 a RF-10, RF-22, RF-23. Casos límite: plano
  horizontal y vertical, línea vertical, plunge 0°, plunge negativo, 359,9999°, buzamiento negativo
  rechazado y códigos de cada dato inválido.
- `tests/test_orientation_planes.py`: RF-11 a RF-17, RF-21. Casos límite: intersección horizontal,
  planos paralelos, dos paralelos de tres, tres por una recta, punto sobre el plano y plano vertical
  en su rumbo.
- `tests/test_orientation_frames.py`: RF-18 y RF-19, con los casos cerrados y las idas y vueltas.
- `tests/test_orientation_validation.py`: los casos externos de la tabla. Es un test de validación
  y no se toca para hacer pasar un cambio (`AGENTS.md`).
- `tests/test_orientation_batches.py` (RF-20):
  - N = 0 en todas las funciones;
  - lotes con casos inválidos mezclados: los válidos dan lo mismo que solos;
  - difusión de un escalar;
  - rendimiento: 10⁶ normales y 10⁶ intersecciones, cada una en menos de 0,5 s, con la mejor de
    tres medidas para no fallar por la carga del procesador.
- `tests/test_package.py` ya existe y comprueba sin cambios cada entrada nueva de `public.py`:
  N = 1 y N = 5, y que el lote da caso a caso lo mismo que solo.
- `Code`: un test fija los valores numéricos de los códigos, para que no se renumeren sin querer.

## Riesgos

- **Ruido de coma flotante en ángulos exactos** (90°, 180°, 360°). Se cubre con la trigonometría
  exacta y con tests en los bordes.
- **La decisión «horizontal», «paralelo» o «indeterminado» depende de umbrales.** Los fija la spec
  (tol, 1e-9 m) o este plan (1e-12), y cada uno tiene un test a cada lado del umbral.
- **Los códigos y los campos de las tuplas pasan a ser interfaz pública con la `v0.1.0`.** Cambiar
  uno después es un cambio incompatible. Por eso el test que fija los valores de `Code`.
- **Rendimiento con la trigonometría exacta** (un `np.where` más por función). Estimación: menos de
  0,2 s por 10⁶ casos. Si el test no llega, se mide antes de cambiar nada y se avisa (regla 6).
- **Las referencias gráficas** (Wyllie y Mah, cap. 2) solo valen a ±1°: complementan, no sustituyen,
  a las numéricas.
- **La ayuda de túneles se contradice sobre +Z local.** Se sigue el manual de teoría (decisión de
  la reevaluación) y queda escrito en el docstring de RF-19. Si InfraBlock encuentra en el programa
  de referencia un caso que diga lo contrario, se reabre la spec.
