# Spec 010 — Distribuciones, muestreo y resultados probabilísticos

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas). Las decisiones de la reevaluación están al
> final, con su evidencia, para su revisión; las que no tienen fuente están marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-12 (casos límite del histograma, RF-18, por el aviso de OGR SupraBlock: dos cuñas
> que empatan a 1e-15 hacían fallar el histograma con una excepción de NumPy): **aprobado**
> (2026-12-12; la propietaria pidió evaluar las dos opciones y hacer la mejor); **implementado** el
> mismo día (PR #37) y publicado en la `v0.1.5`. El criterio elegido, con la alternativa descartada,
> está en «Decisiones de la reevaluación», al final.
>
> Cambio del 2026-12-13 (el mejor ajuste, RF-19, por el aviso de OGR InfraBlock al adoptar la
> `v0.1.5`: con un rango que desborda, `best_fit` lanzaba una excepción de NumPy): **aprobado**
> (2026-12-13). Si ninguna candidata se puede definir, el ajuste es `FIT_UNDEFINED`; **implementado** el
> mismo día (PR #40) y publicado en la `v0.1.6`.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto del paquete, runner de tests y reglas del repositorio | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-011, C-016c, S-012, S-014, I-012 (roadmap de Block; el borrador
no tenía C-016c, y la tabla de la spec 016 la pone como blanda: se avisa a la propietaria). Como
blanda: I-004.

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra las terminadas de las que depende —001 (el
runner, `TIMED`, la tabla `ogr_coreblock.public` con sus tres clases de entrada) y 002
(`plane_normal`, `plane_from_normal`, `normalize_azimuth`, el convenio de rangos y los códigos
`Code`)—, las que dan los números que esta resume —006 (`EquilibriumResult.fs` con `numpy.inf` en un
bloque estable, `valid`, `required_pressure`) y 009 (el último código, 81)—, las que la usan en
borrador —011 (media y K de Fisher; sus tests de K con muestras de esta) y 016c (RF-18 y RF-19, el
editor de distribución)—, el roadmap de Block (coincide con la tabla de arriba) y la documentación de
`../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: la ayuda «Statistical
Distributions», «Random Variables», «Joint Orientation Statistics», «Correlation Coefficient»,
«Statistics» (muestreo y semilla), «Probability of Failure», «Reliability Index», «Best Fit
Distribution», «Histogram Plot» y «Cumulative Plot» de los programas de referencia de taludes, de
rotura plana y de túneles; sus análisis de interfaz (taludes: notas de la sesión y capturas 025–026,
153–176; túneles: capturas 090–099); y Hoek (2007), *Practical Rock Engineering*, cap. 8, «Factor
of safety and probability of failure» (en la teoría del programa de cuñas en taludes, en
`../../SupraBlock/Referencias/`).
C-001 y C-002 están hechas (`spec/completed/`, «Hecho» en el roadmap).

## Contexto y objetivo

Los programas de referencia tienen análisis probabilístico con las mismas piezas: cualquier dato
puede llevar una distribución (normal, uniforme, triangular, beta, exponencial, lognormal, gamma;
Fisher para orientaciones) dada por media, desviación y mínimo y máximo relativos a la media;
muestreo Monte Carlo o Latin Hypercube con semilla fija (10116 por defecto) o variable; 1000
muestras por defecto en el de taludes y 10 000 en el de túneles; correlación cohesión–fricción
(−0,5 por defecto); y como resultados la probabilidad de rotura, la de deslizamiento, el índice de
fiabilidad (normal y lognormal), media, desviación, mínimo y máximo, histogramas, la curva acumulada
y el ajuste de la mejor distribución por Kolmogorov-Smirnov (ayudas y análisis de interfaz citados
arriba).

Lo que no hay que copiar: el programa de taludes recorta el FS de los bloques infinitamente
estables a 100 y lo mete en la media (media 1,3523 y desviación 4,3512 en su tutorial
probabilístico); aquí se cuentan aparte (guía de interfaz, B11).

El núcleo trabaja **por lotes**: muestrea N valores de cada variable en arrays, los programas
calculan los N bloques con las specs 004–009 de una vez, y esta spec resume los N resultados.

Fuentes: McKay, Beckman y Conover (1979) para Latin Hypercube; Iman y Conover (1982) para la
correlación por rangos; Fisher (1953); Butler (1992) para la desviación angular de Fisher; Law y
Kelton (1991) para la beta y la prueba de Kolmogorov-Smirnov; Massey (1951) para el estadístico y
sus valores críticos; Hoek (2007), cap. 8, para la normal truncada, la probabilidad de rotura, el
ajuste con la misma media, desviación, mínimo y máximo, y el caso de Sau Mau Ping; Hyndman y Fan
(1996) para los percentiles.

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que declaran variables aleatorias, piden N muestras y resumen los
  N resultados.
- El editor de distribución (spec 016c), que dibuja la densidad truncada, calcula los límites
  absolutos, aplica «3σ» y valida los parámetros.
- La importación de juntas (spec 011), que da la media y la K de Fisher de cada familia y prueba su
  estimación de K con muestras de esta.

## Historias de usuario

- H1: Como geotécnico quiero dar a la fricción una distribución normal truncada entre un mínimo y un
  máximo y obtener la probabilidad de rotura del bloque.
- H2: Como geotécnico quiero muestrear las orientaciones de una familia con Fisher a partir de su K
  o de su desviación angular.
- H3: Como geotécnico quiero repetir un cálculo y obtener exactamente el mismo resultado (semilla
  fija), o explorar con semilla variable.
- H4: Como geotécnico quiero ver media, desviación, mínimo, máximo, probabilidad de rotura, índice de
  fiabilidad y la distribución que mejor se ajusta al FS.
- H5: Como programa quiero muestrear 10 000 casos de 20 variables en una llamada.

## Requisitos funcionales (EARS)

Unidades: las del dato que lleva la distribución (las internas del núcleo: kN, kPa, m, kN/m³,
grados); probabilidades y estadísticos de Kolmogorov-Smirnov adimensionales; orientaciones con el
convenio de la spec 002.

Distribuciones:

- **RF-1** (ubicuo): EL SISTEMA tendrá las distribuciones Ninguna (valor fijo), Normal, Uniforme,
  Triangular, Beta, Exponencial, Lognormal y Gamma, cada una dada por cuatro parámetros: media,
  desviación, mínimo relativo y máximo relativo; y dirá de cada una su clave, si usa la desviación y
  si es solo positiva. Los parámetros que un tipo no usa se ignoran: Ninguna usa solo la media;
  Uniforme, Triangular y Exponencial no usan la desviación.
- **RF-2** (ubicuo): EL SISTEMA tomará mínimo = media − mínimo relativo y máximo = media + máximo
  relativo, y muestreará la distribución truncada a [mínimo, máximo]. Uniforme, triangular y beta
  viven en [mínimo, máximo] sin truncar; exponencial, lognormal y gamma empiezan en 0 (un mínimo
  negativo equivale a 0). Con los dos relativos iguales a 0, cualquier tipo es el valor fijo de la
  media.
- **RF-3** (ubicuo): EL SISTEMA dará la triangular con la media dada como media de la distribución y
  la moda c = 3·media − mínimo − máximo; la beta en [mínimo, máximo] con sus parámetros de forma
  deducidos de su media y su desviación (Law y Kelton 1991): con m = (μ − a)/(b − a) y
  v = s²/(b − a)², α₁ = m·(m(1 − m)/v − 1) y α₂ = (1 − m)·(m(1 − m)/v − 1); la gamma con
  α = (μ/s)² y β = s²/μ (escala); y la exponencial con origen en 0 y media μ (su desviación es μ).
- **RF-4** (ubicuo): EL SISTEMA dará la lognormal a partir de la media y la desviación de la propia
  variable (no de su logaritmo): σ_ln² = ln(1 + (s/μ)²), μ_ln = ln μ − σ_ln²/2.
- **RF-5** (opcional): DONDE se pida «3σ», EL SISTEMA pondrá mínimo y máximo relativos iguales a tres
  desviaciones (en la exponencial, tres medias); los tipos sin desviación no cambian.
- **RF-6** (no deseado): SI los parámetros no definen una distribución (tipo desconocido, un
  parámetro que usa no es finito, un relativo negativo, desviación ≤ 0 donde se usa, media ≤ 0 en
  lognormal, gamma o exponencial, triangular con la moda fuera de [mínimo, máximo], beta con la media
  en un límite o s² ≥ (μ − a)(b − μ), o ninguna probabilidad dentro de [mínimo, máximo]), ENTONCES
  EL SISTEMA lo rechazará con un código que dice el motivo, sin parar el lote.
- **RF-7** (ubicuo): EL SISTEMA dará el mínimo y el máximo absolutos, la probabilidad de la
  distribución sin truncar dentro de ellos, y la densidad y la función de distribución de la
  truncada en una lista de puntos, para el editor; un valor fijo tiene la función escalón y no tiene
  densidad.

Orientaciones:

- **RF-8** (ubicuo): EL SISTEMA muestreará orientaciones con la distribución de Fisher (1953)
  alrededor de una orientación media, dada por K o por la desviación angular θ = 81°/√K (Butler
  1992), simétrica alrededor de la media, sin mínimo ni máximo; y convertirá K en θ y θ en K.
- **RF-9** (opcional): DONDE se elija «Dip/Dip direction», EL SISTEMA muestreará buzamiento y
  dirección como variables independientes con sus propias distribuciones, y normalizará los
  resultados a los rangos de la spec 002: el plano de normal (sen δ sen α, sen δ cos α, cos δ)
  para cualquier δ (un buzamiento negativo o mayor de 90° da el plano que esa normal define).

Muestreo:

- **RF-10** (ubicuo): EL SISTEMA muestreará N valores por variable por Monte Carlo o por Latin
  Hypercube (McKay et al. 1979), Latin Hypercube por defecto, con un estrato por muestra en cada
  variable (en Fisher, en cada uno de sus dos números aleatorios).
- **RF-11** (ubicuo): EL SISTEMA usará por defecto la semilla 10116 y dará exactamente las mismas
  muestras de una variable con la misma semilla, N, método, nombre y definición, en la misma versión,
  sean cuales sean las demás variables y su orden.
- **RF-12** (opcional): DONDE se pida semilla variable, EL SISTEMA la tomará del reloj y la
  devolverá con el resultado para poder repetirlo.
- **RF-13** (opcional): DONDE se pida correlacionar dos variables escalares (en los programas,
  cohesión y fricción de una propiedad Mohr-Coulomb), EL SISTEMA impondrá el coeficiente de
  correlación de rangos dado (por defecto −0,5) reordenando la segunda (Iman y Conover 1982), sin
  cambiar ningún valor muestreado (las marginales y los estratos de Latin Hypercube se conservan).
- **RF-14** (ubicuo): EL SISTEMA devolverá las muestras como un array N × (número de columnas),
  identificado por nombre de columna (una variable de orientación da dos: «nombre.dip» y
  «nombre.dip_direction»), con la semilla y el método usados.

Resultados (sobre los resultados de los bloques que calcula el programa):

- **RF-15** (ubicuo): EL SISTEMA dará la probabilidad de rotura = bloques válidos con FS < FS de
  diseño / bloques generados, y la probabilidad de deslizamiento = bloques válidos con FS < FS de
  diseño / bloques válidos.
- **RF-16** (ubicuo): EL SISTEMA dará media, desviación (con n − 1), mínimo y máximo del FS de los
  bloques válidos con FS finito, y aparte el número y la proporción de bloques infinitamente
  estables y de inválidos. Un valor NaN cuenta como inválido.
- **RF-17** (ubicuo): EL SISTEMA dará el índice de fiabilidad con la hipótesis normal,
  β = (μ − 1)/σ, y con la lognormal, β_LN = ln(μ/√(1 + V²))/√(ln(1 + V²)) con V = σ/μ, de la media y
  la desviación de RF-16 o de las que se den.
- **RF-18** (ubicuo): EL SISTEMA dará el histograma (número de intervalos dado, 30 por defecto; entre
  el mínimo y el máximo o en un rango dado) en frecuencia absoluta y relativa, la curva acumulada en
  el extremo superior de cada intervalo y cualquier percentil (interpolación lineal, Hyndman y Fan
  1996, definición 7), sobre los valores válidos finitos.
- **RF-19** (ubicuo): EL SISTEMA ajustará a una muestra cada distribución de RF-1 con la media, la
  desviación, el mínimo y el máximo de la muestra (Hoek 2007), y dará la de menor estadístico de
  Kolmogorov-Smirnov con sus parámetros y el estadístico de cada candidata (sin valor la que no se
  puede definir, y las solo positivas si hay valores negativos); una muestra de valores iguales se
  ajusta como Ninguna.
- **RF-20** (ubicuo): EL SISTEMA aplicará RF-16 a RF-19 a cualquier array de resultados (presión
  necesaria, peso, profundidad de la cuña), no solo al FS, y a M conjuntos de resultados a la vez
  (por ejemplo, uno por tramo de túnel).
- **RF-21** (ubicuo): EL SISTEMA dará el estadístico de Kolmogorov-Smirnov de unos valores frente a
  una distribución de RF-1 dada (Massey 1951), para comparar las muestras con su distribución.

Lotes y errores:

- **RF-22** (ubicuo): EL SISTEMA hará las operaciones de las distribuciones, de Fisher y de los
  resúmenes por lotes (una distribución, orientación o conjunto de resultados por caso), y un caso
  inválido tendrá su código y NaN sin cambiar los demás.
- **RF-23** (no deseado): SI el plan de muestreo no tiene sentido (dos variables con el mismo nombre,
  una correlación con una variable que no existe o que no es escalar, una variable en dos
  correlaciones, un coeficiente fuera de [−1, 1], N o semilla negativos, un método desconocido),
  ENTONCES EL SISTEMA lo rechazará con el motivo y el nombre; una variable con parámetros que no
  definen una distribución (RF-6) tendrá su código y su columna en NaN sin parar las demás.

## Requisitos no funcionales

- **Validación numérica** (tolerancias estadísticas fijadas antes de medir, salvo donde se dice;
  todas con semilla fija):
  - Con N = 10⁵ Monte Carlo: media de la muestra a menos de 3σ/√N de la media teórica de la
    truncada (normal truncada: Johnson, Kotz y Balakrishnan 1994, como `scipy.stats.truncnorm`);
    desviación a ±2 %; ninguna muestra fuera de [mínimo, máximo]. Sin truncar (relativos de 10σ),
    la media y la desviación de la muestra recuperan las dadas en la normal, la beta, la lognormal
    (RF-4) y la gamma (±2 %), y la media en la uniforme, la triangular (RF-3) y la exponencial.
  - Latin Hypercube: exactamente una muestra por estrato y variable; la prueba de
    Kolmogorov-Smirnov frente a la distribución truncada no rechaza al 1 %.
  - Fisher: con N = 10⁴ y K = 20, la K estimada (N − 1)/(N − R) (Fisher 1953) a ±5 %; la media a
    menos de 0,5°; el ángulo con la media no se rechaza al 1 % frente a su función de distribución
    F(θ) = (e^K − e^(K cos θ))/(e^K − e^(−K)); θ = 81°/√K en los dos sentidos.
  - Correlación: con N = 1000 y ρ = −0,5, la correlación de rangos obtenida a ±0,05; los valores de
    cada columna, los mismos que sin correlación.
  - Ajuste (cambiado en la reevaluación): con 100 muestras de N = 1000 de cada tipo, su propio tipo
    ajustado no se rechaza al 1 % (D < 1,63/√N, Massey 1951) en ≥ 95 %, y el mejor ajuste es su tipo
    o uno que lo contiene como caso particular o límite (la beta contiene la uniforme y la triangular
    con la moda en un extremo y tiende a la normal y a la gamma; la gamma contiene la exponencial; la
    gamma y la lognormal tienden a la normal) en ≥ 95 %. La triangular, con la moda en su mínimo para
    lo segundo y con la moda dentro (0,3 en [0, 1]) para lo primero: con la moda en un extremo, la
    moda que da la media de la muestra (3·media − mínimo − máximo) cae fuera de los límites la mitad de
    las veces y esa triangular no se puede definir (RF-6).
  - Sau Mau Ping probabilístico (Hoek 2007, cap. 8): Latin Hypercube con 5000 muestras y la semilla
    por defecto, FS medio 1,34 ± 0,01, desviación 0,23 ± 0,01 y probabilidad de rotura 6,4 % ± 1,0 %;
    la beta (el mejor ajuste que da Hoek) no se rechaza al 1 %.
  - Índice de fiabilidad lognormal del tutorial probabilístico del programa de taludes: media 1,3523
    y desviación 4,3512 dan −0,5857 (±5·10⁻⁵).
  - Contraste con el tutorial probabilístico del programa de túneles (presión necesaria en el tramo
    de clave: media 11,29 kPa, desviación 3,56 kPa, ajuste lognormal): pasa a la validación de
    I-012, que tiene el modelo de cuñas del túnel.
- **Rendimiento**: 10⁴ muestras × 20 variables en Latin Hypercube con una correlación en menos de
  0,2 s; el resumen de 10⁵ resultados (estadísticos, probabilidades, histograma y tres percentiles) en
  menos de 0,1 s; el mejor ajuste de 10⁵ resultados en menos de 0,5 s.
- Reproducibilidad: la semilla fija no depende del número de procesos ni de las demás variables
  declaradas ni de su orden (RF-11); el generador es propio del núcleo y no reproduce los números de
  los programas de referencia.
- Sin textos: tipos, métodos y motivos como claves o códigos que traduce la interfaz.

## UX

No toca la interfaz (editor en la spec 016c). Nombres fijados: «Normal», «Uniform» / «Uniforme»,
«Triangular», «Beta», «Exponential» / «Exponencial», «Lognormal», «Gamma», «Fisher», «None» /
«Ninguna», «Mean» / «Media», «Std. Dev.» / «Desviación», «Rel. min» / «Mín. relativo», «Rel. max» /
«Máx. relativo», «Fisher K» / «K de Fisher», «Latin Hypercube», «Monte Carlo», «Seed» / «Semilla»,
«Correlation coefficient» / «Coeficiente de correlación», «Probability of failure» / «Probabilidad de
rotura», «Probability of sliding» / «Probabilidad de deslizamiento», «Reliability index» / «Índice
de fiabilidad», «Best fit» / «Mejor ajuste», «Infinitely stable» / «Infinitamente estables».

## Casos límite

- N = 0 y N = 1; una sola variable; ninguna variable aleatoria (un array N × 0, o columnas fijas).
- Todos los bloques inválidos o todos estables sin condiciones: probabilidades, medias e índices sin
  definir son NaN y los conteos dicen por qué; nunca se divide por cero.
- Truncación que deja muy poca probabilidad dentro de [mínimo, máximo] (como la media está dentro,
  solo con un intervalo muy estrecho frente a la desviación): las muestras quedan dentro, por encima
  de la mediana se usa la función de supervivencia, y se rechaza solo si no queda ninguna (RF-6).
- Fisher con K muy grande (casi sin dispersión: el ángulo se calcula sin perder precisión) y muy
  pequeño (casi uniforme en la esfera).
- Dirección de buzamiento muestreada que cruza 0°/360°, y buzamiento muestreado negativo o mayor de
  90° (RF-9).
- Correlación con menos de tres muestras o con una variable fija: no cambia nada.
- Un histograma de valores todos iguales; un rango dado que deja fuera valores (no se cuentan, la
  frecuencia relativa sigue sobre todos los finitos).
- Un histograma cuyo rango no se puede partir en los intervalos pedidos (cambio del 2026-12-12):
  valores iguales salvo en la última cifra, o tan grandes que su rango desborda. Si el rango sale de
  los valores, se abre media unidad por cada lado, como con valores iguales; si aun así no se puede
  partir, o si algún límite es dado, es `HISTOGRAM_RANGE_INVALID`. Nunca una excepción.
- Un ajuste (RF-19) en que ninguna candidata se puede definir (cambio del 2026-12-13): valores
  cuyo rango desborda, de modo que la desviación es infinita. Es `FIT_UNDEFINED`, con los estadísticos
  de cada candidata en NaN. Nunca una excepción.

## Fuera de alcance

- Qué datos de cada programa pueden ser aleatorios y cómo se agrupan los bloques por tramo o por
  combinación de juntas.
- La resistencia al corte como variable aleatoria (lognormal o gamma con un coeficiente de variación
  alrededor de la envolvente media): el programa la muestrea con las funciones de esta spec, con una
  distribución por bloque.
- Las gráficas (histograma, dispersión, acumulada): las dibuja cada programa con estos datos.
- Análisis de sensibilidad (barridos deterministas de un dato): cada programa.
- Reproducir los números aleatorios de los programas de referencia (otros generadores).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Las pruebas estadísticas con su semilla fija (no aleatorias en la suite).
- [x] Una prueba que demuestra que los infinitamente estables no entran en la media
      (`test_the_infinitely_stable_blocks_do_not_enter_the_mean`).

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Triangular (era duda abierta)**: la «media» es la media de la distribución. Las ayudas de los
  programas de referencia: «A Triangular distribution is specified by its minimum, maximum and mean
  values… skewed… by entering a mean value less than or greater than the average of the minimum and
  maximum», con media = (a + b + c)/3. De ahí la moda c = 3μ − a − b y el rechazo si c sale de
  [a, b] (RF-3, RF-6).
- **Exponencial (era duda abierta)**: origen en 0 («the basic Exponential distribution varies from
  zero to infinity») y truncada a [mínimo, máximo] como la normal; su desviación es su media («cannot
  be altered by the user»), por eso no se usa la desviación (RF-1, RF-3). Hoek (2007) la usa así en
  Sau Mau Ping (agua y sismo, mínimo 0).
- **Fisher sin mínimo ni máximo (era duda abierta)**: los diálogos de los dos programas solo piden
  «Std. Dev.» o «Fisher K» (análisis de interfaz de taludes, notas de la sesión; de túneles, diálogo
  «Joint Orientation Statistics»). No se trunca el ángulo (RF-8).
- **Correlación (era duda abierta)**: las ayudas no dicen el método. Iman y Conover (1982) reordena
  las muestras sin cambiarlas: conserva cada marginal exacta y los estratos de Latin Hypercube, cosa
  que la normal correlacionada por Cholesky no hace. Se impone sobre los rangos (la de Pearson de una
  pareja normal queda a ±0,05 de la pedida). La ayuda de rotura plana limita la correlación a ciertas
  distribuciones; aquí vale para cualquiera y el programa decide qué parejas ofrece (RF-13). Cada
  variable en una sola correlación: los programas solo tienen la pareja c–φ por propiedad.
- **Generador y validación estadística (era duda abierta)**: los programas de referencia usan «Rand»
  (32 768 números distintos) o «Park and Miller» según el programa; el núcleo usa su propio generador
  (PCG64 de NumPy con una secuencia de semilla por variable) y la validación contra ellos es solo
  estadística. Confirmado por las ayudas: cada generador da otra secuencia.
- **Índice de fiabilidad lognormal (era duda abierta en RF-17)**: la ayuda «Reliability Index» da las
  dos fórmulas y dice que se informan las dos; el tutorial de taludes imprime «RI=−0.5857» con media
  1,3523 y desviación 4,3512, que es exactamente la lognormal. El valor crítico es FS = 1 («the
  critical Factor of Safety (= 1)»), no el FS de diseño.
- **Reproducibilidad (era duda en el no funcional)**: cada variable tiene su propia secuencia,
  derivada de la semilla y de su nombre; añadir, quitar o reordenar otras variables no cambia sus
  muestras (salvo que la correlación la reordene). Así una variable nueva en un proyecto no cambia los
  resultados de las demás.
- **Ambos relativos a 0 = valor fijo**: «If BOTH the Relative Minimum and Relative Maximum are equal
  to zero, no statistical samples will be generated for that variable, and the value of the variable
  will always be equal to the Mean» (ayuda de taludes). Por eso un relativo 0 solo no es un error
  (trunca en la media) y la «media fuera de [mínimo, máximo]» del borrador no puede ocurrir: se
  rechaza el relativo negativo (RF-6).
- **Mínimo negativo en una solo positiva** **[SIN FUENTE]**: las ayudas dicen que exponencial y
  lognormal solo sirven para variables positivas, no qué pasa con un mínimo negativo. Aquí equivale a
  0 (la densidad es 0 debajo), para que «3σ» no deje inválida una lognormal de cohesión. En el ajuste
  (RF-19) sí se descartan si hay valores negativos.
- **Ajuste por Kolmogorov-Smirnov**: Hoek (2007), cap. 8: «The best fit distribution is a beta
  distribution with the same mean, standard deviation, minimum and maximum». Cada candidata se define
  con los cuatro estadísticos de la muestra (RF-19). Las candidatas son las siete de RF-1 (la ayuda de
  rotura plana lista seis, sin gamma, porque no la tiene; la de taludes sí la tiene).
- **NFR del ajuste cambiado**: «recuperan su tipo en ≥ 95 %» es imposible porque las familias se
  contienen: un prototipo del 2026-12-07 con N = 1000 dio la beta como mejor ajuste del 97 % de las
  muestras uniformes y del 95 % de las triangulares (Beta(1, 1) es la uniforme y Beta(1, 2) la
  triangular con la moda en el mínimo), la gamma en el 51 % de las exponenciales (gamma con α = 1) y
  la normal solo en el 77 % de las normales (gamma, beta y lognormal tienden a la normal). El
  criterio nuevo comprueba lo que sí tiene sentido: que el ajuste de cada tipo es aceptable y que el
  elegido es el mismo modelo o uno que lo contiene.
- **Sau Mau Ping probabilístico (validación nueva)**: Hoek (2007), cap. 8, da el caso completo (φ
  normal 35 ± 5 en [15, 70]; c normal 10 ± 2 t/m² en [0, 25]; distancia de la grieta b normal
  15,3 ± 4 m en [0, 35,34]; agua en la grieta exponencial de media z/2 en [0, z]; sismo exponencial de
  media 0,08 en [0, 0,16]; Latin Hypercube con 5000 muestras) y su resultado: FS medio 1,34,
  desviación 0,23, mínimo 0,61, máximo 2,33, probabilidad de rotura 6,4 %, mejor ajuste beta. Con las
  ecuaciones del FS de Hoek (las de la spec 007) y el agua como fracción zw/z exponencial de media 0,5
  en [0, 1] (lectura de «mean water depth one half the tension crack depth») un prototipo da 1,340–1,341,
  0,230–0,235 y 6,0–6,8 % con cinco semillas, y como mejor ajuste beta o gamma con estadísticos muy
  próximos: por eso se exige que la beta no se rechace, no que gane. El mínimo y el máximo de una
  muestra no se contrastan (dependen de la semilla). Con la semilla por defecto el núcleo da 1,3406,
  0,2337, mínimo 0,642, máximo 2,320 y 6,6 %, y como mejor ajuste la gamma (D = 0,011; la beta,
  0,020, por debajo del crítico 0,023).
- **Contraste con el tutorial de túneles (movido a I-012)**: necesita las cuñas del túnel por tramo,
  que son del programa; el núcleo da el resumen y el ajuste con que se contrasta.
- **Resúmenes por conjuntos (RF-20, RF-22)**: el programa de túneles calcula la probabilidad de rotura
  por tramo («for each segment»); las funciones de resumen aceptan M conjuntos de N resultados, que es
  el lote de la regla 3 para un resumen.
- **Interfaz de muestreo**: el muestreo no es una función por casos (sus N muestras son la salida):
  es un tipo, `Sampling`, con su método de muestreo, como `StandardsFile` en la 009 (la tabla pública
  de la 001 admite cálculos por lotes, tipos y constantes).
- **Rango que no se puede partir (cambio del 2026-12-12)**: el criterio es el de NumPy, que es quien
  parte el rango: si no puede dar los intervalos pedidos con bordes que crecen, no se puede partir.
  La alternativa descartada era una tolerancia relativa (rango ≤ 10⁻¹² · max(|mín|, |máx|, 1), la
  salvaguarda local de OGR SupraBlock). Las dos cuestan lo mismo: medido el 2026-12-12 en el PC de
  desarrollo, lo que añaden queda dentro del ruido de la medida (10⁵ valores, 1000 conjuntos de 100 y
  10⁴ de 10). Pero la tolerancia no evita la excepción: con muchos intervalos (rango 2·10⁻¹² en
  torno a 1 y 50 000 intervalos), con un rango dado o con un rango que desborda, NumPy sigue sin
  poder partirlo. Además, mete una constante sin fuente que depende de la unidad, por el 1 del
  máximo. Con el criterio de NumPy, un mismo conjunto casi igual puede dar un intervalo estrecho
  con pocos intervalos y media unidad por lado con muchos: es lo que sus datos permiten. El ajuste
  (RF-19) no cambia: valores casi iguales no dan excepción, y tratarlos como «Ninguna» pediría
  justamente esa tolerancia.

## Dudas abiertas

Ninguna que bloquee. Para la propietaria: la marcada **[SIN FUENTE]** arriba (mínimo negativo en una
distribución solo positiva).
