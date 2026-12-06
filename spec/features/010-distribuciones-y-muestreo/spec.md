# Spec 010 — Distribuciones, muestreo y resultados probabilísticos

> Estado: borrador (2026-12-06)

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

La necesitan (dependencia dura): C-011, I-012, S-012, S-014.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia tienen análisis probabilístico con las mismas piezas: cualquier
dato puede llevar una distribución (normal, uniforme, triangular, beta, exponencial, lognormal,
gamma; Fisher para orientaciones) dada por media, desviación y mínimo y máximo relativos a la
media; muestreo Monte Carlo o Latin Hypercube con semilla fija (10116 por defecto) o variable; 1000
muestras por defecto en el de taludes y 10 000 en el de túneles; correlación cohesión–fricción
(−0,5 por defecto); y como resultados la probabilidad de rotura, la de deslizamiento, el índice de
fiabilidad, media y desviación, histogramas y el ajuste de la mejor distribución por
Kolmogorov-Smirnov (análisis de interfaz de los dos programas, capturas 025–026, 153–176 del de
taludes y 090–099 del de túneles).

Lo que no hay que copiar: el programa de taludes recorta el FS de los bloques infinitamente
estables a 100 y lo mete en la media (media 1,35 y desviación 4,35 en su tutorial probabilístico);
aquí se cuentan aparte (guía de interfaz, B11).

El núcleo trabaja **por lotes**: muestrea N valores de cada variable en arrays, los programas
calculan los N bloques con las specs 004–008 de una vez, y esta spec resume los N resultados.

Fuentes: McKay, Beckman y Conover (1979) para Latin Hypercube; Iman y Conover (1982) para
correlación por rangos; Fisher (1953); Butler (1992) para la desviación angular de Fisher; Law y
Kelton (1991) para la beta; Hoek (2007), cap. 8, para FS, probabilidad de rotura e índice de
fiabilidad; Massey (1951) para la prueba de Kolmogorov-Smirnov.

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que declaran variables aleatorias y piden N muestras.
- El editor de distribución (spec 016), que dibuja la densidad y valida los parámetros.
- La importación de juntas (spec 011), que da la media y la K de Fisher de cada familia.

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

Distribuciones:

- **RF-1** (ubicuo): EL SISTEMA tendrá las distribuciones Ninguna (valor fijo), Normal, Uniforme,
  Triangular, Beta, Exponencial, Lognormal y Gamma, cada una dada por media, desviación (salvo
  uniforme, triangular y exponencial), mínimo relativo y máximo relativo.
- **RF-2** (ubicuo): EL SISTEMA tomará mínimo = media − mínimo relativo y máximo = media + máximo
  relativo, y muestreará la distribución truncada a [mínimo, máximo].
- **RF-3** (ubicuo): EL SISTEMA dará la beta en [mínimo, máximo] con sus parámetros de forma
  deducidos de la media y la desviación (Law y Kelton 1991), y la gamma con α = (μ/s)² y β = s²/μ.
- **RF-4** (ubicuo): EL SISTEMA dará la lognormal a partir de la media y la desviación de la propia
  variable (no de su logaritmo).
- **RF-5** (opcional): DONDE se pida «3σ», EL SISTEMA pondrá mínimo y máximo relativos iguales a tres
  desviaciones.
- **RF-6** (no deseado): SI los parámetros no definen una distribución (desviación ≤ 0, media fuera
  de [mínimo, máximo], media ≤ 0 en lognormal, gamma o exponencial, beta imposible con esos
  momentos), ENTONCES EL SISTEMA lo rechazará con el motivo.
- **RF-7** (ubicuo): EL SISTEMA dará la densidad y la función de distribución de cada una (truncada)
  en una lista de puntos, para el editor.

Orientaciones:

- **RF-8** (ubicuo): EL SISTEMA muestreará orientaciones con la distribución de Fisher (1953)
  alrededor de una orientación media, dada por K o por la desviación angular (relación de Butler
  1992), simétrica alrededor de la media.
- **RF-9** (opcional): DONDE se elija «Dip/Dip direction», EL SISTEMA muestreará buzamiento y
  dirección como variables independientes con sus propias distribuciones, y normalizará los
  resultados a los rangos de la spec 002.

Muestreo:

- **RF-10** (ubicuo): EL SISTEMA muestreará N valores por variable por Monte Carlo o por Latin
  Hypercube (McKay et al. 1979), Latin Hypercube por defecto, con un estrato por muestra en cada
  variable.
- **RF-11** (ubicuo): EL SISTEMA usará por defecto la semilla 10116 y dará exactamente las mismas
  muestras con la misma semilla, N, variables y orden en la misma versión.
- **RF-12** (opcional): DONDE se pida semilla variable, EL SISTEMA la tomará del reloj y la
  devolverá con el resultado para poder repetirlo.
- **RF-13** (opcional): DONDE cohesión y fricción de una propiedad Mohr-Coulomb sean aleatorias y se
  pida correlacionarlas, EL SISTEMA impondrá el coeficiente de correlación dado (por defecto −0,5)
  conservando las distribuciones marginales (Iman y Conover 1982).
- **RF-14** (ubicuo): EL SISTEMA devolverá las muestras como un array N × (número de variables),
  identificado por nombre de variable.

Resultados (sobre los N bloques que calcula el programa):

- **RF-15** (ubicuo): EL SISTEMA dará la probabilidad de rotura = bloques con FS < FS de diseño /
  bloques generados, y la probabilidad de deslizamiento = bloques con FS < FS de diseño / bloques
  válidos.
- **RF-16** (ubicuo): EL SISTEMA dará media, desviación, mínimo y máximo del FS de los bloques
  válidos con FS finito, y aparte el número y la proporción de bloques infinitamente estables y de
  inválidos.
- **RF-17** (ubicuo): EL SISTEMA dará el índice de fiabilidad con la hipótesis normal,
  (μ − 1)/σ, y con la lognormal [NECESITA ACLARACIÓN: cuál usa el programa de referencia].
- **RF-18** (ubicuo): EL SISTEMA dará el histograma (número de intervalos dado, 30 por defecto) en
  frecuencia absoluta y relativa, la curva acumulada y cualquier percentil.
- **RF-19** (ubicuo): EL SISTEMA ajustará a una muestra las distribuciones de RF-1 y dará la de menor
  estadístico de Kolmogorov-Smirnov con sus parámetros y el estadístico de cada candidata.
- **RF-20** (ubicuo): EL SISTEMA aplicará RF-16 a RF-19 a cualquier array de resultados (presión
  necesaria, peso, profundidad de la cuña), no solo al FS.

## Requisitos no funcionales

- **Validación numérica** (tolerancias estadísticas fijadas antes de medir):
  - Con N = 10⁵ Monte Carlo: media de la muestra a menos de 3σ/√N de la media teórica truncada;
    desviación a ±2 %; ninguna muestra fuera de [mínimo, máximo].
  - Latin Hypercube: exactamente una muestra por estrato y variable; la prueba de
    Kolmogorov-Smirnov frente a la distribución truncada no rechaza al 1 %.
  - Fisher: con N = 10⁴ y K = 20, la K estimada (N − 1)/(N − R) (Fisher 1953) a ±5 %; la media a
    menos de 0,5°.
  - Correlación: con N = 1000 y ρ = −0,5, la correlación de rangos obtenida a ±0,05.
  - Ajuste: muestras generadas de cada distribución recuperan su tipo como mejor ajuste en ≥ 95 %
    de 100 repeticiones con N = 1000.
  - Contraste con el tutorial probabilístico del programa de túneles (presión necesaria en el tramo
    de clave: media 11,29 kPa, desviación 3,56 kPa, ajuste lognormal), validación conjunta con OGR
    InfraBlock y tolerancia estadística.
- **Rendimiento**: 10⁴ muestras × 20 variables en Latin Hypercube con una correlación en menos de
  0,2 s; el resumen de 10⁵ resultados en menos de 0,1 s.
- Reproducibilidad: la semilla fija no depende del número de procesos ni del orden de las demás
  variables declaradas [NECESITA ACLARACIÓN: aceptado].

## UX

No toca la interfaz (editor en la spec 016). Nombres fijados: «Normal», «Uniform» / «Uniforme»,
«Triangular», «Beta», «Exponential» / «Exponencial», «Lognormal», «Gamma», «Fisher», «Rel. min» /
«Mín. relativo», «Rel. max» / «Máx. relativo», «Latin Hypercube», «Monte Carlo», «Probability of
failure» / «Probabilidad de rotura», «Reliability index» / «Índice de fiabilidad», «Best fit» /
«Mejor ajuste».

## Casos límite

- N = 1; una sola variable; ninguna variable aleatoria (resultado determinista repetido).
- Todos los bloques inválidos o todos estables sin condiciones (probabilidades y medias sin
  definir: se dice, no se divide por cero).
- Truncación que deja muy poca probabilidad dentro de [mínimo, máximo].
- Fisher con K muy grande (casi sin dispersión) y muy pequeño (casi uniforme en la esfera).
- Dirección de buzamiento muestreada que cruza 0°/360°.

## Fuera de alcance

- Qué datos de cada programa pueden ser aleatorios y cómo se agrupan los bloques por tramo o por
  combinación de juntas.
- Las gráficas (histograma, dispersión, acumulada): las dibuja cada programa con estos datos.
- Análisis de sensibilidad (barridos deterministas de un dato): cada programa.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Las pruebas estadísticas con su semilla fija (no aleatorias en la suite).
- [ ] Una prueba que demuestra que los infinitamente estables no entran en la media.

## Dudas abiertas

- [NECESITA ACLARACIÓN: en la triangular, ¿la «media» es la moda o la media de la distribución? Con
  mínimo y máximo asimétricos no coinciden.]
- [NECESITA ACLARACIÓN: la exponencial con mínimo y máximo, ¿desplazada para empezar en el mínimo o
  con origen en 0?]
- [NECESITA ACLARACIÓN: con Fisher, ¿mínimo y máximo relativos limitan el ángulo con la media?]
- [NECESITA ACLARACIÓN: la correlación de Iman y Conover o la de normales correlacionadas por
  Cholesky; el programa de referencia no dice cuál.]
- [NECESITA ACLARACIÓN: no se reproducen los números aleatorios del programa de referencia (usa
  otro generador); la validación contra sus probabilísticos es solo estadística. Confirmar.]
