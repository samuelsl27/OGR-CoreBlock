# Plan 010 — Distribuciones, muestreo y resultados probabilísticos

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): las dependencias duras, C-001 y C-002,
están hechas (`spec/completed/`, «Hecho» en el roadmap). Última reevaluación de la spec: 2026-12-07,
sin cambios en ellas desde entonces. No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/statistics/`**, como dice la tabla de estructura de `AGENTS.md`: distribuciones, Fisher, muestreo, resúmenes y resultados en un módulo cada uno. Reexporta lo público. | Repartir Fisher en `orientation/`: el muestreo lo necesita junto a las demás variables, y `orientation` no depende de nada de estadística. | todos |
| **Una distribución, en los cálculos, es `kind` y `params` (4,)** = media, desviación, mínimo relativo, máximo relativo (`DISTRIBUTION_SLOTS`), por caso: (N,) y (N, 4), como el modelo y los parámetros de una junta (005). `Distribution` es un `IntEnum` 1–8 (`NONE`, `NORMAL`, `UNIFORM`, `TRIANGULAR`, `BETA`, `EXPONENTIAL`, `LOGNORMAL`, `GAMMA`) y `DISTRIBUTIONS` la tabla de `DistributionInfo` (clave, usa desviación, solo positiva), sin valor 0 como `StrengthModel`. | Una clase por distribución: no se puede comprobar por lotes con la tabla pública (spec 001, RF-7) ni dar una distribución distinta por bloque (resistencia aleatoria de los programas). | RF-1, RF-22 |
| **Toda distribución se reduce a una madre y un intervalo**: la madre de SciPy (`norm`, `uniform`, `triang`, `beta`, `expon`, `lognorm`, `gamma`) con los parámetros de RF-3 y RF-4, y [mínimo, máximo]. La truncada es F_t(x) = (F(x) − F(a))/(F(b) − F(a)) y su inversa F⁻¹(F(a) + u·masa); si F(a) > 0,5 se usa la función de supervivencia (la cola) para no perder la masa por cancelación. El resultado se recorta a [a, b]. Uniforme, triangular y beta tienen masa 1. Con los dos relativos a 0, o `NONE`, es el valor fijo. | Escribir cada función de distribución a mano: SciPy (BSD) ya es dependencia y sus funciones especiales son las de referencia; muestrear por rechazo: no da un número por cada u, y Latin Hypercube necesita la inversa. | RF-2–RF-4, RF-7 |
| **Validación por caso con códigos** en el orden de RF-6: tipo, parámetros no finitos (solo los que usa el tipo), relativo negativo, desviación, media, triangular, beta, masa nula. | Una excepción: un caso malo pararía el lote (regla 3). | RF-6, RF-22 |
| **Cinco cálculos de distribución por lotes**: `check_distribution(kind, params)` (mínimo, máximo, masa), `three_sigma(kind, params)` (RF-5), `distribution_density(kind, params, x)` (densidad y función de distribución en K puntos), `distribution_quantile(kind, params, u)` (K probabilidades → K valores) y `ks_statistic(kind, params, values)` (RF-21). Los puntos, probabilidades y valores son (K,) por caso; una lista (K,) sola vale para todos. | Una función que lo dé todo: el editor necesita los límites sin puntos y el muestreo solo la inversa. | RF-2, RF-5–RF-7, RF-21 |
| **Fisher** con la inversa exacta de la distribución del ángulo (Fisher 1953): 1 − cos θ = −ln(1 − u·(1 − e^(−2K)))/K, con `log1p` y `expm1`, y θ = 2·arcsen(√((1 − cos θ)/2)), que no pierde precisión con K grande; acimut 2π·u₂ alrededor de la normal media en la base (dirección de rumbo, normal × rumbo). `fisher_orientations(dip, dip_direction, k, u)` con u (K, 2) da los K planos (spec 002) y su ángulo con la media; `fisher_k(deviation)` y `fisher_deviation(k)` con θ = 81°/√K (Butler 1992). | Muestrear por rechazo (el algoritmo general de Wood 1994, para cualquier dimensión): no da un número fijo de u por muestra, y con dos u por muestra se puede estratificar con Latin Hypercube; en 3D la inversa cerrada es exacta. | RF-8, RF-10 |
| **`normalize_plane(dip, dip_direction)`** → `PlaneResult` de la 002: la normal (sen δ sen α, sen δ cos α, cos δ) con cualquier δ y `plane_angles` de la 002. Solo códigos de valores no finitos. | Usar `plane_normal`: rechaza δ fuera de [0°, 90°] (spec 002, RF-7), que es justo lo que hay que normalizar. | RF-9 |
| **El muestreo es un tipo**: `Sampling(variables, method=LATIN_HYPERCUBE, seed=DEFAULT_SEED, correlations=())`, inmutable, que comprueba el plan al crearse (`SamplingError` con `reason` y `name`, RF-23) y da `draw(n)` → `SampleResult(names, values (n, C), seed, method, valid (C,), code (C,))` con `column(nombre)`. Variables: `RandomVariable(name, kind, params)`, `FisherVariable(name, dip, dip_direction, k)` y `PlaneVariable(name, dip_kind, dip_params, dip_direction_kind, dip_direction_params)`; `Correlation(first, second, coefficient=DEFAULT_CORRELATION)`; `SamplingMethod` (`MONTE_CARLO` 1, `LATIN_HYPERCUBE` 2); `DEFAULT_SEED` = 10116; `seed=None` toma la semilla del reloj. | Una función `sample(...)`: la tabla pública (spec 001) solo admite cálculos por lotes (casos que se apilan), tipos y constantes; el muestreo no tiene casos. | RF-10–RF-14, RF-23 |
| **Una secuencia por variable**: `SeedSequence(semilla, spawn_key = SHA-256 del nombre en 8 palabras de 32 bits)` y PCG64; los u salen de los bits crudos, ((r ≫ 11) + 0,5)·2⁻⁵³ ∈ (0, 1), y la permutación de Latin Hypercube del `argsort` estable de otros N bits, así no dependen de cómo NumPy convierta sus números en versiones futuras. Latin Hypercube: u = (permutación + v)/N (McKay et al. 1979). | Un solo generador para todas las variables: una variable nueva o reordenada cambiaría las demás (RF-11); `Generator.permutation` y `random`: NumPy no garantiza su secuencia entre versiones (NEP 19), sí la de los bits del generador. | RF-10, RF-11 |
| **Correlación de Iman y Conover (1982) para una pareja**: puntuaciones de van der Waerden Φ⁻¹(rango/(N + 1)) de las dos columnas; las de la segunda se ortogonalizan contra las de la primera (es la descomposición de Cholesky de Iman y Conover en 2 × 2) y se forma t = ρ·s₁ + √(1 − ρ²)·s₂⊥ con la misma norma; la segunda columna se reordena con los rangos de t. La primera no se toca. Con N < 3, ρ = 0 o una columna fija, nada cambia. | Normales correlacionadas por Cholesky antes de la inversa: rompe los estratos de Latin Hypercube de la segunda variable y no vale para Fisher ni para valores fijos. | RF-13 |
| **Resúmenes por conjuntos**: `value_statistics(values, valid)`, `fs_statistics(fs, valid, design_fs=1)`, `histogram(values, valid, bins=DEFAULT_BINS, lower=NaN, upper=NaN)` (`DEFAULT_BINS` = 30), `percentiles(values, valid, q)`, `best_fit(values, valid)` y `reliability_index(mean, std)`, cada uno con valores (n,) por caso y (M, n) para M conjuntos. Lo excluido: inválido o NaN; aparte, los infinitos. Desviación con n − 1 (Hoek 2007, cap. 8). Lo que no se puede calcular (0 valores, desviación 0) es NaN con el caso válido: los conteos dicen por qué. | Funciones de un solo conjunto: el programa de túneles resume por tramo (RF-20) y la regla 3 pide lotes. | RF-15–RF-20, RF-22 |
| **Kolmogorov-Smirnov**: D = máx(F(xᵢ) − (i − 1)/n, i/n − F(xᵢ)) con los valores ordenados (Massey 1951; Law y Kelton 1991). En el mejor ajuste, cada candidata de RF-1 (NORMAL–GAMMA) con media, desviación, mínimo y máximo de la muestra, NaN si no se puede definir o si es solo positiva y hay negativos; gana el menor D (el primero en el orden de `Distribution` si empatan). | Ajustar por máxima verosimilitud: Hoek (2007) dice que el ajuste tiene la misma media, desviación, mínimo y máximo que la muestra, y así el resultado es una distribución de RF-1 que el editor dibuja. | RF-19, RF-21 |
| **Códigos al final de `Code`** (82–94): `DISTRIBUTION_UNKNOWN`, `DISTRIBUTION_PARAMETER_NOT_FINITE`, `RELATIVE_LIMIT_NEGATIVE`, `STANDARD_DEVIATION_INVALID`, `MEAN_NOT_POSITIVE`, `TRIANGULAR_MODE_OUTSIDE`, `BETA_MOMENTS_INVALID`, `TRUNCATION_EMPTY`, `PROBABILITY_INVALID`, `FISHER_DISPERSION_INVALID`, `PERCENTILE_INVALID`, `HISTOGRAM_RANGE_INVALID`, `NOT_ENOUGH_VALUES`. | Un código «distribución inválida»: no dice al editor qué campo señalar (016c, RF-19). | RF-6, RF-22 |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/statistics/__init__.py` — reexporta lo público.
- `ogr_coreblock/statistics/distributions.py` — `Distribution`, `DistributionInfo`, `DISTRIBUTIONS`,
  `DISTRIBUTION_SLOTS`, la madre e intervalo de cada caso (privado) y los cinco cálculos.
- `ogr_coreblock/statistics/fisher.py` — `fisher_k`, `fisher_deviation`, `fisher_orientations`,
  `normalize_plane`.
- `ogr_coreblock/statistics/sampling.py` — `SamplingMethod`, `DEFAULT_SEED`, `DEFAULT_CORRELATION`,
  las tres variables, `Correlation`, `SamplingError`, `Sampling`.
- `ogr_coreblock/statistics/summary.py` — los seis resúmenes y `DEFAULT_BINS`.
- `ogr_coreblock/statistics/results.py` — los resultados (`DistributionCheckResult`,
  `ParametersResult`, `DensityResult`, `QuantileResult`, `KsResult`, `DispersionResult`,
  `FisherSampleResult`, `SampleResult`, `ValueStatisticsResult`, `FsStatisticsResult`,
  `ReliabilityResult`, `HistogramResult`, `PercentileResult`, `BestFitResult`).
- `ogr_coreblock/orientation/codes.py` — los trece códigos nuevos (el FS de diseño malo usa `DESIGN_FS_INVALID`, 51, de la 006).
- `ogr_coreblock/public.py` — las entradas de la spec 010, con ejemplos de un caso.
- `tests/test_layers.py` ya comprueba que `statistics` no importa Qt.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.3.0`; S-012, S-014 e I-012
  muestrean y resumen con ella; la 011 usa `fisher_orientations` en sus tests de K; la 016c dibuja con
  `check_distribution`, `distribution_density` y `three_sigma`.

## Modelo de datos

Ningún formato nuevo: las variables y el plan de muestreo los guarda cada programa en su proyecto
(tipo, cuatro parámetros, método, semilla, N, correlaciones).

Resultados (N, o M conjuntos, primero; NaN en los reales de un caso inválido):

- `DistributionCheckResult`: `minimum`, `maximum`, `mass` (N,).
- `ParametersResult`: `params` (N, 4). `DensityResult`: `pdf`, `cdf` (N, K). `QuantileResult`:
  `value` (N, K). `KsResult`: `statistic`, `count` (N,). `DispersionResult`: `value` (N,).
- `FisherSampleResult`: `dip`, `dip_direction`, `angle` (N, K).
- `SampleResult`: `names` (C), `values` (n, C), `seed`, `method`, `valid` (C,), `code` (C,).
- `ValueStatisticsResult`: `count`, `valid_count`, `finite_count`, `infinite_count`,
  `invalid_count`, `mean`, `std`, `minimum`, `maximum` (M,). `FsStatisticsResult`: los mismos más
  `failed_count`, `probability_of_failure`, `probability_of_sliding`, `infinite_fraction`,
  `invalid_fraction`, `reliability_normal`, `reliability_lognormal`. `ReliabilityResult`: `normal`,
  `lognormal`. `HistogramResult`: `edges` (M, B + 1), `counts`, `relative`, `cumulative` (M, B).
  `PercentileResult`: `value` (M, K). `BestFitResult`: `kind` (M,), `params` (M, 4), `statistic`
  (M, 7) en el orden NORMAL–GAMMA.

Todos con `valid` y `code` por caso (por columna en `SampleResult`).

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Media y desviación de la normal truncada (N = 10⁵ Monte Carlo) | Johnson, Kotz y Balakrishnan (1994), como `scipy.stats.truncnorm`; Hoek (2007): φ 35 ± 5 en [15, 70] | 3σ/√N; ±2 % |
| Parámetros de RF-3 y RF-4 | La media y la desviación de 10⁵ muestras sin truncar frente a las dadas (Law y Kelton 1991 para la beta) | ±2 % (3σ/√N la media) |
| Triangular, exponencial | Funciones de distribución cerradas | 1e-12 |
| Latin Hypercube | Una muestra por estrato (McKay et al. 1979); K-S frente a la truncada | exacto; no rechaza al 1 % |
| Fisher | K = (N − 1)/(N − R) y la media (Fisher 1953); F(θ) cerrada; θ = 81°/√K (Butler 1992) | ±5 %; 0,5°; no rechaza al 1 %; 1e-12 |
| Correlación | Correlación de rangos de Spearman (Iman y Conover 1982) | ±0,05 |
| Ajuste | Massey (1951): D crítico 1,63/√N al 1 % | ≥ 95 % de 100 repeticiones |
| Sau Mau Ping probabilístico | Hoek (2007), cap. 8: 1,34; 0,23; 6,4 %; beta | ±0,01; ±0,01; ±1 %; no rechaza al 1 % |
| Índice de fiabilidad | Tutorial probabilístico del programa de taludes: −0,5857 con 1,3523 y 4,3512 | ±5·10⁻⁵ |
| Probabilidades | Conteo a mano en casos pequeños (definición de las ayudas) | exacto |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_statistics_distributions.py` (tabla, códigos de RF-6, límites y masa,
  densidad y función de distribución, inversa, 3σ, K-S), `tests/test_statistics_fisher.py` (Fisher,
  K y θ, normalización de planos), `tests/test_statistics_sampling.py` (plan, errores, Monte Carlo y
  Latin Hypercube, semillas, independencia de las demás variables, correlación, columnas),
  `tests/test_statistics_summary.py` (estadísticos, probabilidades, índices, histograma, percentiles,
  mejor ajuste, infinitos fuera de la media), `tests/test_statistics_validation.py` (los casos
  externos y estadísticos, con su fuente en el docstring y sin nombrar el programa de referencia,
  regla 9) y `tests/test_statistics_batches.py` (cuántos cálculos hay, lote vacío, un caso inválido
  no cambia los demás, rendimiento en `TIMED`).
- `tests/test_orientation_batches.py`: los trece códigos nuevos (el FS de diseño malo usa `DESIGN_FS_INVALID`, 51, de la 006) en `CODE_VALUES`.
- `tests/test_package.py` comprueba los cálculos en lotes por sus entradas de `public.py`.
- Todas las pruebas estadísticas con semilla fija. No hay ventana: ni idioma ni tema.

## Riesgos

- **Familias anidadas en el ajuste**: el mejor ajuste puede ser beta para datos uniformes o gamma
  para exponenciales (spec, «Decisiones»); el resultado sigue siendo correcto como modelo y la
  interfaz enseña el estadístico de cada candidata.
- **Lectura del modelo de Sau Mau Ping**: el agua como fracción de la grieta y la grieta por su
  distancia b son lecturas de Hoek (2007); el prototipo reproduce sus tres números con cinco semillas.
- **Generador propio**: los resultados no coinciden número a número con los programas de referencia;
  la validación de los programas contra ellos es estadística (spec, «Reproducibilidad»).
- **Velocidad de SciPy**: la función de supervivencia y las inversas de la beta son lentas (0,4 s
  para 10⁵ puntos en la primera versión del ajuste). Cada caso calcula solo la función de la madre que
  necesita (la de supervivencia solo por encima de la mediana) y sin congelar la distribución; quedan
  0,07 s el muestreo de 10⁴ × 20 y 0,07 s el ajuste de 10⁵ (los tests de tiempos lo vigilan).
