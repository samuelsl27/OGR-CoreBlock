# Spec 002 — Orientaciones y planos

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

Fase 1 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto del paquete, runner de tests y reglas del repositorio | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-003, C-004, C-011, I-003, I-004, S-002, S-003.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Todo lo que calculan los dos programas de bloques empieza por orientaciones: buzamiento y dirección
de buzamiento de las juntas y de las caras libres (talud, cara superior, excavación), trend y plunge
de líneas (eje del túnel, bulones, dirección de deslizamiento, intersecciones). Si el convenio, las
normales o la intersección de dos planos fallan en un grado, fallan la cuña, la estereográfica y el
FS. Esta spec fija un solo convenio para la suite de bloques, las conversiones con los que usan los
datos de campo, y las operaciones geométricas elementales sobre planos y líneas, todas por lotes.

Fuentes: Hoek y Bray (1981), *Rock Slope Engineering*, cap. 3 y apéndice de vectores; Priest
(1985), *Hemispherical Projection Methods in Rock Mechanics*; Priest (1993), *Discontinuity Analysis
for Rock Engineering*; Goodman (1989), *Introduction to Rock Mechanics*. Casos de contraste: ORWA
(`../../SupraBlock/Referencias/Bibliografia/Otros_programas/ORWA/`, normales con x Este, y Norte, z
arriba) y la tabla del caso de partida del programa de referencia de túneles
(`../../InfraBlock/Referencias/`, análisis de interfaz, `04`), con las direcciones de deslizamiento
de cada cuña.

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que pasan orientaciones de juntas, caras, ejes y bulones.
- Las specs 003 (estereográfica), 004 (poliedros), 006 (equilibrio), 008 (bulones) y 011
  (importación), que usan estas operaciones.
- El geotécnico, indirectamente: lee en pantalla los números que salen de aquí.

## Historias de usuario

- H1: Como programa quiero convertir dip/dip direction en la normal de un plano y al revés, para
  construir bloques y leer resultados en el convenio del usuario.
- H2: Como programa quiero la línea de intersección de dos juntas en trend/plunge, para dibujarla
  en la estereográfica y como dirección de deslizamiento por dos planos.
- H3: Como programa quiero el punto común a tres planos, para los vértices de una cuña.
- H4: Como geotécnico quiero introducir rumbo y buzamiento (regla de la mano derecha o izquierda) o
  el polo, y que el programa lo entienda.
- H5: Como programa de túneles quiero pasar de los ejes globales a los ejes locales de mi
  excavación (definidos por el eje del túnel) y volver, sin reinventar la rotación.

## Requisitos funcionales (EARS)

Convenio:

- **RF-1** (ubicuo): EL SISTEMA usará ejes globales cartesianos dextrógiros x Este, y Norte, z
  arriba, en metros.
- **RF-2** (ubicuo): EL SISTEMA describirá un plano por su buzamiento δ ∈ [0°, 90°] y su dirección
  de buzamiento α ∈ [0°, 360°), medida desde el Norte en sentido horario.
- **RF-3** (ubicuo): EL SISTEMA describirá una línea por su trend ∈ [0°, 360°), desde el Norte en
  sentido horario, y su plunge ∈ [−90°, 90°], positivo hacia abajo.
- **RF-4** (ubicuo): EL SISTEMA dará como normal de un plano el vector unitario hacia arriba
  n = (sen δ · sen α, sen δ · cos α, cos δ) (Hoek y Bray 1981), y como polo la línea de la normal
  hacia abajo: trend α + 180° (módulo 360°) y plunge 90° − δ.
- **RF-5** (ubicuo): EL SISTEMA convertirá entre línea (trend, plunge) y vector unitario en los dos
  sentidos, y entre plano y polo en los dos sentidos.
- **RF-6** (evento): CUANDO reciba una orientación fuera de rango pero con sentido geométrico
  (dirección negativa o ≥ 360°, plunge negativo), EL SISTEMA la normalizará a los rangos de RF-2 y
  RF-3 describiendo la misma línea o el mismo plano.
- **RF-7** (no deseado): SI recibe un buzamiento fuera de [0°, 90°], un valor no finito o un vector
  nulo, ENTONCES EL SISTEMA lo rechazará con un código de error que nombra el dato y su índice en
  el lote.
- **RF-8** (ubicuo): EL SISTEMA tratará un plano horizontal (δ = 0) con dirección de buzamiento
  indeterminada devolviendo α = 0° y lo marcará como horizontal; y una línea vertical con trend 0°.

Conversiones de convenio:

- **RF-9** (ubicuo): EL SISTEMA convertirá entre dip/dip direction y rumbo/buzamiento con la regla
  de la mano derecha (rumbo = α − 90°) y con la de la izquierda (rumbo = α + 90°), en los dos
  sentidos.
- **RF-10** (opcional): DONDE se dé una declinación, EL SISTEMA la sumará a todo acimut (dirección
  de buzamiento, rumbo, trend) de las orientaciones que se le indiquen: positiva al Este, negativa al
  Oeste.

Operaciones:

- **RF-11** (ubicuo): EL SISTEMA dará la ecuación de un plano que pasa por un punto dado,
  n · x = d, con n la normal de RF-4.
- **RF-12** (ubicuo): EL SISTEMA dará el buzamiento aparente de un plano en una dirección β,
  tan ψ = tan δ · cos(α − β) (Hoek y Bray 1981), con signo negativo cuando el plano sube en esa
  dirección.
- **RF-13** (ubicuo): EL SISTEMA dará la línea de intersección de dos planos como vector unitario
  n₁ × n₂ orientado hacia abajo y en trend/plunge.
- **RF-14** (no deseado): SI los dos planos son paralelos dentro de la tolerancia angular,
  ENTONCES EL SISTEMA devolverá «sin intersección» para ese caso del lote, sin interrumpir el resto.
- **RF-15** (ubicuo): EL SISTEMA dará el punto común a tres planos dados por normal y d, y
  «sin punto único» cuando el sistema sea singular dentro de la tolerancia.
- **RF-16** (ubicuo): EL SISTEMA dará el ángulo entre dos planos (entre sus normales, en [0°, 90°]
  y, aparte, el diedro orientado en [0°, 180°] cuando se den los sentidos), el ángulo entre dos
  líneas y el ángulo entre una línea y un plano.
- **RF-17** (ubicuo): EL SISTEMA dará la proyección de un vector sobre un plano (componente
  tangencial) y su componente normal.

Ejes locales:

- **RF-18** (ubicuo): EL SISTEMA dará la rotación entre los ejes globales y unos ejes locales
  definidos por una línea (trend, plunge) que hace de eje longitudinal y por un convenio de qué eje
  local es «arriba», y aplicará esa rotación a puntos, vectores y orientaciones en los dos sentidos.
- **RF-19** (ubicuo): EL SISTEMA documentará cómo se relacionan sus ejes globales con los de cada
  programa: el de taludes usa ejes con z arriba y origen en un punto del talud; el de túneles, ejes
  locales ligados al eje del túnel. Cada programa declara los suyos y usa RF-18.

Lotes:

- **RF-20** (ubicuo): EL SISTEMA aceptará en toda operación de esta spec arrays de N orientaciones
  (o N pares, N tríos) y devolverá arrays de N resultados con un indicador de validez por caso.

## Requisitos no funcionales

- **Validación numérica** (regla 1 de `AGENTS.md`):
  - Normales de ORWA para J1 45/105, J2 70/235, cara superior 12/195, talud 65/185: iguales a las
    de su script a 1e-12.
  - Caso de partida del programa de referencia de túneles (J1 60/030, J2 60/150, J3 60/270):
    intersección J1–J3 = 330/41 y J2–J3 = 210/41 (la tabla redondea al grado: tolerancia ±0,5°);
    dirección de buzamiento de J1 = trend de deslizamiento 30/60.
  - Ejemplo del manual de teoría del programa de referencia de túneles (§7): normales de 45/0,
    45/60 y 45/300 hacia dentro de la cuña con ejes x Este, y arriba, z Sur; con RF-18 y la
    permutación de ejes, iguales a 1e-4.
  - Identidades: polo de polo = plano; ida y vuelta en todas las conversiones a 1e-12°; n₁ × n₂
    perpendicular a las dos normales; punto de tres planos que cumple las tres ecuaciones a 1e-9 m.
  - Buzamiento aparente frente a la tabla y los ejemplos de Hoek y Bray (1981), cap. 3.
- **Rendimiento**: 10⁶ conversiones o intersecciones en menos de 0,5 s en el PC de desarrollo.
- Sin textos de interfaz: los errores son códigos que traduce la interfaz (regla 2).

## UX

No toca la interfaz. Los nombres que verá el usuario se fijan aquí para que los dos programas
digan lo mismo: «Dip» / «Buzamiento», «Dip direction» / «Dirección de buzamiento», «Strike» /
«Rumbo», «Trend» / «Dirección», «Plunge» / «Inmersión», «Pole» / «Polo».

## Casos límite

- Planos horizontales y verticales; dos planos de igual rumbo (intersección horizontal); un plano
  y su opuesto (δ igual, α + 180°) con δ = 90° (el mismo plano).
- Trend de una línea vertical; plunge exactamente 0° (la línea y su opuesta: se elige la de trend
  en [0°, 180°) o se conserva el sentido dado, según la operación lo pida).
- Ángulos cerca de 0° y de 360° (359,9999° frente a 0°).
- Tres planos con dos paralelos; tres planos que se cortan en una recta (prismas).
- Lotes vacíos (N = 0) y lotes con casos inválidos mezclados.

## Fuera de alcance

- La proyección estereográfica (spec 003) y la estadística de orientaciones (specs 010 y 011).
- Los ejes concretos de cada programa y su origen: los declara cada programa.
- Orientaciones en sondeos (alfa/beta de testigo orientado) y en formatos de cuadrante (N30E).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Los casos de «Validación numérica» con su fuente citada en el test.
- [ ] Docstrings con la referencia de cada fórmula y el convenio de ejes.

## Dudas abiertas

- [NECESITA ACLARACIÓN: los ejes locales del programa de túneles (x, y, z respecto al eje del túnel
  y a la vertical) no están en el análisis de interfaz; el ejemplo de su manual de teoría usa x
  Este, y arriba, z Sur para un túnel con eje Norte. ¿Se fija aquí un convenio local para OGR
  InfraBlock o lo decide su spec?]
- [NECESITA ACLARACIÓN: el programa de taludes ofrece «Use apparent dip» en lugar de «Use true
  dip» para definir orientaciones; ¿qué significa exactamente (buzamiento aparente en qué
  dirección) y entra en el núcleo o en OGR SupraBlock?]
- [NECESITA ACLARACIÓN: tolerancia angular para «paralelos» (propuesta: 1e-6 rad) y si se expone
  como parámetro.]
