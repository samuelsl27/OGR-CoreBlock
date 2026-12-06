# Spec 005 — Resistencia de juntas

> Estado: **completada** (2026-12-07). Aprobada el 2026-12-06, junto con su plan y sus tareas, tras
> reevaluarla con `/sdd-clarify`; las dudas, resueltas por la propietaria: ver «Decisiones de la
> reevaluación» al final.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 2 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto del paquete, runner de tests y reglas del repositorio | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-006, C-016, I-004, I-005, I-008, S-003, S-004, S-005, S-006, S-007.

Última reevaluación: 2026-12-06 (`/sdd-clarify` contra C-001 y el código de las specs 002–004 ya
terminadas —convenio de lotes, `Code`, `public.py`—, las specs de este repositorio que la usan
(006, 009, 010, 016), las de OGR SupraBlock (S-003, S-005, S-006, S-011, S-012) y OGR InfraBlock
(I-004, I-012), el roadmap de Block, que coincide con la tabla de arriba, y la documentación de
`../Referencias/`, `../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`). C-001 estaba
hecha.

## Contexto y objetivo

El FS de un bloque es, en el numerador, la resistencia al corte de las juntas sobre las que
desliza. Los dos programas de referencia ofrecen los mismos tres modelos (Mohr-Coulomb,
Barton-Bandis y curva potencial), el mismo ángulo de ondulación para los tres y la resistencia a
tracción en Mohr-Coulomb y la curva potencial (análisis de interfaz del programa de taludes,
`../../SupraBlock/Referencias/`, capturas 052–056; del de túneles, `../../InfraBlock/Referencias/`,
`03` y captura 043; ayudas web y manuales de teoría de los dos). Esta spec fija en el núcleo cada
modelo con su fórmula, sus límites de validez y lo que pasa con tensión normal nula o de tracción,
y cómo se pasa de la fuerza normal sobre una cara a su fuerza resistente.

Los manuales de teoría de cuñas de los dos programas evalúan cada modelo una vez por junta, en la
tensión normal media σn = N / A, y multiplican por el área. La comprobación a mano del caso de
partida de túneles (`04` de su análisis) lo confirma: con Mohr-Coulomb S = N · tan φ + c · A por
junta en contacto, y una junta de la que el bloque se separa no aporta cohesión.

Fuentes: Patton (1966); Barton (1973); Barton y Choubey (1977); Barton y Bandis (1990); Miller
(1988) para la curva potencial y el ángulo de ondulación; Hoek (2007), *Practical Rock
Engineering*, cap. 4 (límites de validez de Barton-Bandis, ec. 6 y 10–12, figura 9); Wyllie y Mah
(2004), cap. 4; Brady y Brown (2004), §4.7–4.8 y §9.1 (juntas sin resistencia a tracción).

## Usuarios / actores

- La spec 006 (equilibrio), que pide la fuerza resistente de cada cara y la de tracción.
- La spec 016 (diálogo de propiedades de junta), que dibuja τ–σn y muestra la fórmula.
- La spec 009, que aplica coeficientes parciales a los parámetros antes de llamar aquí.
- El probabilístico (spec 010), que pasa arrays de parámetros muestreados.
- OGR InfraBlock con tensiones in situ (I-008), que evalúa τ en la tensión de cada trozo de junta.

## Historias de usuario

- H1: Como programa quiero la resistencia al corte de una junta para una tensión normal dada, con
  el modelo y los parámetros de su propiedad.
- H2: Como programa quiero la fuerza resistente de una cara a partir de su fuerza normal y su área.
- H3: Como geotécnico quiero ver la curva τ–σn y la cohesión y fricción instantáneas en una tensión,
  para entender qué parámetros equivalentes estoy usando.
- H4: Como geotécnico quiero que una junta en tracción o sin contacto se trate de forma explícita y
  conservadora, sin números negativos de resistencia.
- H5: Como geotécnico quiero saber cuándo Barton-Bandis se usa fuera del rango en que tiene
  sentido (Hoek 2007).

## Requisitos funcionales (EARS)

Modelos (σn y τ en kPa, ángulos en grados; σn de compresión positiva):

- **RF-1** (ubicuo): EL SISTEMA dará con Mohr-Coulomb τ = c + σn · tan φ, con parámetros c ≥ 0,
  φ ∈ [0°, 90°) y resistencia a tracción σt ≥ 0.
- **RF-2** (ubicuo): EL SISTEMA dará con Barton-Bandis τ = σn · tan(JRC · log₁₀(JCS/σn) + φr)
  (Barton y Choubey 1977; Barton y Bandis 1990; Hoek 2007, ec. 6), con JRC ≥ 0, JCS > 0 y
  φr ∈ [0°, 90°); con JRC = 0, τ = σn · tan φr para todo σn ≥ 0.
- **RF-3** (ubicuo): EL SISTEMA dará con la curva potencial τ = c + a · (σn + d)^b (Miller 1988),
  con a ≥ 0, b > 0, c ≥ 0 y d ≥ 0 (d hace de resistencia a tracción).
- **RF-4** (ubicuo): EL SISTEMA sumará, en los tres modelos, el término de ondulación σn · tan i,
  con i ∈ [0°, 90°) el ángulo de ondulación (buzamiento medio menos buzamiento mínimo de la junta;
  Miller 1988), sumado a la τ del modelo y no al ángulo de fricción (no es la forma tan(φ + i) de
  Patton 1966), como hacen los dos programas de referencia.
- **RF-5** (ubicuo): EL SISTEMA dará los valores por defecto de los programas de referencia para
  cuando un programa los pida: Mohr-Coulomb c = 0, φ = 35°, σt = 0; Barton-Bandis JRC = 10,
  JCS = 30 000 kPa, φr = 30°; curva potencial a = 0,7, b = 1, c = 3 kPa, d = 0; ondulación 0°.

Límites y casos σn ≤ 0:

- **RF-6** (estado): MIENTRAS el bloque esté separado de una junta (sin contacto), EL SISTEMA dará
  resistencia al corte nula en esa junta, también sin cohesión.
- **RF-7** (no deseado): SI σn < 0 en una junta en contacto, ENTONCES EL SISTEMA dará τ = 0 con los
  tres modelos (una junta no resiste corte en tracción; Brady y Brown 2004, §9.1); σt y d solo
  cuentan como fuerza de tracción (RF-12).
- **RF-8** (ubicuo): EL SISTEMA nunca devolverá una resistencia al corte negativa.
- **RF-9** (no deseado): SI con Barton-Bandis el ángulo JRC · log₁₀(JCS/σn) + φr pasa de 70°
  (Hoek 2007, cap. 4: la expresión deja de tener sentido práctico por encima), ENTONCES EL SISTEMA
  marcará el caso y, por defecto, no lo limitará (como los programas de referencia); DONDE se dé un
  ángulo máximo, EL SISTEMA limitará a él el ángulo del modelo; y SI sin ángulo máximo el ángulo
  llega a 90° (σn → 0⁺), ENTONCES EL SISTEMA lo limitará a 70° y lo marcará igual.
- **RF-10** (no deseado): SI con Barton-Bandis σn ≥ JCS, ENTONCES EL SISTEMA anulará el término de
  rugosidad (JCS es el límite superior de σn, Hoek 2007, cap. 4), de modo que
  τ = σn · tan φr (más ondulación), y marcará el caso.

Fuerzas:

- **RF-11** (ubicuo): EL SISTEMA dará la fuerza resistente al corte de una cara en contacto como
  S = τ(σn) · A con σn = N / A, siendo N la fuerza normal (kN) y A el área (m²); con Mohr-Coulomb
  equivale a S = c · A + N · tan φ (+ N · tan i).
- **RF-12** (ubicuo): EL SISTEMA dará la fuerza resistente a tracción disponible de una cara como
  σt · A con Mohr-Coulomb y d · A con la curva potencial, y cero con Barton-Bandis, para que la
  spec 006 la proyecte sobre la dirección de movimiento.
- **RF-13** (no deseado): SI A = 0, ENTONCES EL SISTEMA dará S = 0 y tracción 0 sin dividir por
  cero.

Ayudas:

- **RF-14** (ubicuo): EL SISTEMA dará la cohesión y la fricción instantáneas en una tensión σn
  (tangente a la curva que usa el cálculo, ondulación incluida: φᵢ = arctan(dτ/dσn),
  cᵢ = τ − σn · tan φᵢ; Hoek 2007, ec. 10–12), con la derivada por la derecha donde la curva tenga
  un quiebro, φᵢ = 90° y cᵢ = τ donde la pendiente sea infinita, y φᵢ = 0, cᵢ = 0 con σn < 0.
- **RF-15** (ubicuo): EL SISTEMA dará la curva τ(σn) muestreada en un intervalo de tensiones dado,
  para dibujarla.
- **RF-16** (ubicuo): EL SISTEMA dará, para cada modelo, su fórmula en forma de texto con sus
  símbolos y, de cada parámetro, un identificador, su símbolo, su unidad, su rango y su valor por
  defecto (la interfaz traduce el identificador y dibuja la fórmula).

Lotes:

- **RF-17** (ubicuo): EL SISTEMA aceptará arrays de N tensiones (o N fuerzas y áreas) con arrays de
  N juegos de parámetros (los de cada muestra) y devolverá arrays de N resistencias.
- **RF-18** (no deseado): SI un parámetro está fuera de su rango, ENTONCES EL SISTEMA lo rechazará
  con un código que nombra el parámetro y el índice en el lote, sin parar el resto del lote.
- **RF-19** (ubicuo): EL SISTEMA aceptará en un mismo lote casos con modelos distintos (las caras
  de un bloque pueden tener propiedades de modelos distintos).

## Requisitos no funcionales

- **Validación numérica** (tolerancias fijadas antes de medir):
  - Caso de partida del programa de referencia de túneles (`../../InfraBlock/Referencias/`, `04`,
    «Primera comprobación a mano»): cuña 9, J1 φ = 35°, c = 10 kPa, N = 594 kN, A = 35,71 m² →
    S = 773 kN; cuña 6, J2 φ = 20°, N = 1052 kN → 383 kN (y J1, sin contacto, 0 aunque tiene
    cohesión); cuña 3, J1 (A = 8,52 m², N = 570 kN) → 485 kN y J3 → 208 kN; cuña 10, J2 y J3
    (N = 679 kN) → 247 kN; a ±1 kN (redondeo de la tabla).
  - Ejemplo del manual de teoría del programa de referencia de túneles (§7): σn = 6,4434 / 5,5114
    = 1,1691 t/m², φ = 35° → τ = 0,8186 t/m²; S = 4,5118 t con A = 5,5114 m²; a 1e-4. (El manual
    escribe «1,26 · tan 35°» y «0,8823 · 5,5114»: erratas; los resultados que da salen de 1,1691.)
  - Barton-Bandis y ayudas: figura 9 de Hoek (2007), cap. 4 (φr = 29°, JRC = 16,9, JCS = 96 MPa;
    ocho tensiones desde σn mín = 10^(log₁₀ JCS − (70 − φr)/JRC), cada una el doble de la
    anterior): τ, dτ/dσn, φᵢ y cᵢ a las cifras impresas (±0,0005 MPa, ±0,0005 y ±0,005°).
  - Miller (1988), en los manuales de verificación de los programas de referencia de rotura plana y
    de taludes (tabla de FS de 96 casos): talud de 64°, cara superior de 14°, sin grieta, γ = 2,7
    t/m³, alturas 30/15/6/3 m, planos de 35° y 50°; curva potencial τ = 0,017 + 1,340 σn^0,836 y
    lineales 0,938 + 0,783 σn y 2,978 + 0,624 σn con ondulación 3°/11°/20°, y Barton-Bandis con
    JCS = 10 000 t/m², φr = 32°, JRC 3/7/11 sin ondulación (con ángulos de hasta 77,7°, sin
    limitar). El test calcula el bloque plano (peso W y longitud L) a partir de esos datos,
    σn = W cos ψ / L y FS = τ · L / (W sen ψ), a ±0,001; y el valor intermedio de la captura del
    manual (H = 30 m, ψ = 35°, JRC 3): σn = 17,895 t/m², τ = 15,1448 t/m², a 1e-4.
  - Casos cerrados: σn = JCS → τ = σn · tan φr; JRC = 0 → τ = σn · tan φr; instantáneos frente a la
    derivada numérica a 1e-6 y, con Mohr-Coulomb sin ondulación, cᵢ = c y φᵢ = φ.
  - Ondulación: con i = 5° y Mohr-Coulomb, Δτ = σn · tan 5° (ejemplo de las ayudas de los
    programas de referencia: buzamiento medio 30°, mínimo 25°).
- **Rendimiento**: 10⁶ evaluaciones en menos de 0,2 s.
- Unidades internas kPa, kN, m², grados (`AGENTS.md`). Las fórmulas son homogéneas salvo la curva
  potencial, cuyos a y b dependen de la unidad de tensión: sus parámetros se dan en kPa.

## UX

No toca la interfaz; el diálogo está en la spec 016. Nombres fijados para los dos programas:
«Mohr-Coulomb», «Barton-Bandis», «Power curve» / «Curva potencial», «Waviness angle» / «Ángulo de
ondulación», «Tensile strength» / «Resistencia a tracción», «Cohesion» / «Cohesión», «Friction
angle» / «Ángulo de fricción», «Residual friction angle» / «Ángulo de fricción residual». El núcleo
da identificadores, no textos (regla 2 de `AGENTS.md`).

## Casos límite

- σn = 0 exacto en una junta en contacto: τ = c con Mohr-Coulomb, c + a · d^b con la curva
  potencial y 0 con Barton-Bandis.
- JCS/σn muy grande (σn → 0⁺) con Barton-Bandis: el ángulo crece sin límite (RF-9). Entre unos 81°
  y 90° (según JRC) la curva sin límite deja de crecer con σn y φᵢ sale negativo: es la zona
  marcada por RF-9.
- JRC = 0 con σn = 0 (0 · ∞): τ = 0 sin NaN.
- b < 1 en la curva potencial con σn + d = 0 (derivada infinita: φᵢ = 90°).
- φ + i ≥ 90° con Mohr-Coulomb y ondulación: no es un caso especial, porque la ondulación se suma
  (tan φ + tan i).
- Parámetros muestreados que salen negativos (cohesión) en el probabilístico: los recorta la spec
  010 a sus mínimos; aquí se rechazan.

## Fuera de alcance

- Hoek-Brown y otros criterios de macizo (no se usan en juntas en los programas de referencia de
  cuñas; solo el de rotura plana antiguo los ofrecía).
- La forma de Patton tan(φ + i) para la ondulación.
- Corrección de escala de JRC y JCS (Barton y Bandis 1982) y estimación de φr con el martillo de
  Schmidt (Hoek 2007, ec. 7–9): posibles ayudas de un editor posterior.
- La resistencia «aleatoria» alrededor de la curva media (modo «Strength» del probabilístico de los
  programas de referencia): es de la spec 010.
- Coeficientes parciales (spec 009) y la decisión de qué juntas están en contacto (spec 006). La
  spec 009 (RF-11) divide por un coeficiente la resistencia de Barton-Bandis y de la curva
  potencial; si hace falta que esta spec reciba ese divisor se decide en la reevaluación de la 009
  (sería un argumento opcional, cambio compatible).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los casos de «Validación numérica» con su fuente en el test.
- [x] Las dudas de RF-7 y RF-9 resueltas antes del plan.

## Decisiones de la reevaluación

[DECIDIDO 2026-12-06, propietaria, tras `/sdd-clarify`]

- **Ondulación** (RF-4, era duda abierta): se suma σn · tan i a la τ de cualquier modelo, como dicen
  las ayudas de los dos programas de referencia (el mismo incremento sea cual sea el criterio de
  resistencia). Lo confirman los 72 casos con ondulación de Miller (1988) del manual de
  verificación, que salen con la suma a la última cifra impresa (±0,001). La forma de Patton queda
  fuera de alcance.
- **σn < 0 en contacto** (RF-7, era duda abierta): τ = 0 en los tres modelos. Los manuales de
  teoría de los programas de referencia usan σt (y d) solo como fuerza de tracción σt · A · sen θ
  sobre las caras de las que el bloque se separa, y el equilibrio (spec 006) no produce σn < 0 en
  una cara que desliza; solo puede llegar de las tensiones in situ (I-008) o de una llamada
  directa.
- **Límite de 70°** (RF-9, era duda abierta): los programas de referencia no lo aplican: los 24
  casos Barton-Bandis de Miller (1988) salen a la última cifra sin límite (llegan a 77,7°) y tres
  saldrían mal con él. Por defecto no se limita, se marca; un ángulo máximo opcional (los 70° de Hoek) lo
  limita; y sin él, a partir de 90° se usan 70° para no evaluar tan() pasado su polo.
- **Ondulación con el ángulo limitado** (era duda abierta): como la ondulación es un término aparte,
  se suma siempre, también cuando el ángulo del modelo está limitado.
- **σn ≥ JCS** (RF-10): el término de rugosidad vale 0 (no baja de φr, el ángulo residual) y el
  caso se marca.
- **Modelos mezclados en un lote** (RF-19, añadido): lo necesita la spec 006, en la que cada cara
  de un bloque tiene su propiedad.
- **Valores por defecto** (RF-5): los del diálogo del programa de referencia de taludes. El de
  túneles propone c = 100 kPa en Mohr-Coulomb; si OGR InfraBlock lo quiere, lo fija él.
- **Fuentes**: ninguna de `../Referencias/` da la curva potencial (ni Hoek, ni Wyllie y Mah, ni
  Brady y Brown); se cita Miller (1988), que es la fuente de las ayudas, y se valida con sus casos
  del manual de verificación. Wyllie y Mah (2004, p. 84) proponen un límite más estricto (φ + i
  ≤ 50°, JCS/σ entre 3 y 100); no se aplica, queda anotado.
