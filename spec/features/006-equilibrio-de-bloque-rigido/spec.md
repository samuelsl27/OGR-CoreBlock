# Spec 006 — Equilibrio de bloque rígido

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

Fase 2 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-005 Resistencia de juntas | este repositorio | **dura** | `005-resistencia-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-007 Presiones de agua sobre una junta | este repositorio | blanda | `007-presiones-de-agua` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-008 Sostenimiento: bulones, gunita y presión | este repositorio | blanda | `008-sostenimiento` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | este repositorio | blanda | `009-normas-de-diseno` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-008, C-009, I-005, I-007, I-008, S-004, S-005, S-007, S-008, S-009, S-015.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

El corazón común de los dos programas: dado un bloque (spec 004) que apoya en unas juntas, con unas
fuerzas, decidir cómo se mueve (cae, se levanta, desliza por una junta o por la intersección de dos)
y con qué factor de seguridad. Los dos programas de referencia usan el mismo planteamiento vectorial
de Hoek y Bray (1981) y Wyllie y Mah (2004), con la dirección de movimiento de Goodman y Shi (1985,
cap. 9); sus manuales de teoría lo describen paso a paso y ORWA lo reproduce para la cuña de talud
con FS 1,751.

Las fuerzas se separan en **activas** (peso, agua, sismo, cargas externas y sostenimiento activo:
deciden la dirección de movimiento y son motoras) y **pasivas** (sostenimiento pasivo: solo
resisten). De ahí salen las dos definiciones de FS con sostenimiento que ofrecen los programas de
referencia: «Active (Method A)», que reduce la fuerza motora, y «Passive (Method B)», que suma a la
resistente; con la pasiva el FS es siempre menor o igual (más conservador). El programa de túneles
da como FS el mayor de tres (de caída, sin sostenimiento y con sostenimiento) porque el
sostenimiento nunca lo baja.

Esta spec fija ese cálculo para un bloque con cualquier número de caras en contacto (cuña
tetraédrica de dos juntas, pentaédrica, con junta basal, cuña de túnel de tres juntas), por lotes,
y la presión de sostenimiento necesaria para un FS de diseño. Momentos y vuelco quedan fuera: todas
las fuerzas pasan por el centro de gravedad.

## Usuarios / actores

- OGR SupraBlock (cuña y plana; el vuelco usa sus propias ecuaciones) y OGR InfraBlock (cuñas de
  perímetro y de frente).
- Las specs 007 (fuerza de agua), 008 (fuerzas de sostenimiento), 009 (coeficientes parciales),
  010 (lotes del probabilístico) y 013 (bloque escalado).

## Historias de usuario

- H1: Como programa quiero el modo de rotura, la dirección de deslizamiento, las fuerzas normales,
  las fuerzas motora y resistente y el FS de un bloque con sus fuerzas.
- H2: Como programa quiero elegir si el sostenimiento y las cargas actúan como activos o pasivos y
  obtener el FS de cada definición.
- H3: Como geotécnico quiero la presión de sostenimiento necesaria para llegar al FS de diseño.
- H4: Como geotécnico quiero que un bloque que no se puede mover se diga «estable» (FS infinito) y
  no un número inventado como 100.
- H5: Como programa quiero calcular 10 000 muestras con la misma llamada que un bloque.

## Requisitos funcionales (EARS)

Entradas por bloque (en lote): las caras en contacto potencial, cada una con su normal hacia dentro
del bloque, su área y su modelo de resistencia (spec 005); el volumen y el peso específico; y las
fuerzas.

Fuerzas:

- **RF-1** (ubicuo): EL SISTEMA formará la resultante activa A como suma vectorial del peso
  W = γ · V · (0, 0, −1), del peso de la gunita si lo hay (spec 008), de las fuerzas de agua
  (spec 007), de la fuerza sísmica, de las cargas externas y del sostenimiento activo.
- **RF-2** (ubicuo): EL SISTEMA formará la resultante pasiva P como suma vectorial del sostenimiento
  pasivo (bulones, gunita y presión pasivos, spec 008).
- **RF-3** (ubicuo): EL SISTEMA dará la fuerza sísmica como k · W en una dirección dada por un
  vector, por trend/plunge o como «la dirección de deslizamiento del bloque sin sismo», con k el
  coeficiente sísmico.

Modo y dirección (Goodman y Shi 1985, cap. 9; solo con A, P no influye):

- **RF-4** (ubicuo): EL SISTEMA calculará las direcciones candidatas: caída o levantamiento
  s₀ = A/|A|; deslizamiento sobre la cara i, sᵢ = la proyección de A sobre el plano i normalizada;
  deslizamiento sobre la intersección de las caras i y j, sᵢⱼ = ±(nᵢ × nⱼ)/|nᵢ × nⱼ| con el signo de
  A.
- **RF-5** (ubicuo): EL SISTEMA elegirá el modo válido con las desigualdades de Goodman y Shi:
  caída si A · nᵢ > 0 en todas las caras y A apunta hacia abajo; levantamiento si A · nᵢ > 0 en todas
  y A apunta hacia arriba; deslizamiento sobre i si A · nᵢ ≤ 0 y sᵢ · nₖ > 0 para toda otra cara k;
  deslizamiento sobre i–j si ni i ni j sirven solas y sᵢⱼ · nₖ > 0 para toda otra cara k.
- **RF-6** (no deseado): SI ninguna dirección candidata cumple sus desigualdades, ENTONCES EL SISTEMA
  clasificará el bloque como «estable sin condiciones» con FS infinito, sin recortarlo a un valor.

Fuerzas normales (para una resultante F, que será A o A + P):

- **RF-7** (ubicuo): EL SISTEMA dará las fuerzas normales: nulas en caída y levantamiento;
  Nᵢ = −F · nᵢ deslizando sobre i; y deslizando sobre i–j,
  Nᵢ = −[(F × nⱼ) · (nᵢ × nⱼ)] / |nᵢ × nⱼ|² y Nⱼ = −[(F × nᵢ) · (nⱼ × nᵢ)] / |nᵢ × nⱼ|²
  (Hoek y Bray 1981); nulas en las caras de las que el bloque se separa.
- **RF-8** (ubicuo): EL SISTEMA dará la fuerza resistente de cada cara en contacto con la spec 005
  (S = τ(N/A) · A), proyectada sobre la dirección de deslizamiento (Sᵢ · cos θᵢ, con θᵢ el ángulo
  entre la dirección de deslizamiento y la cara), y la de tracción proyectada (σt · A · sen θᵢ).

Factor de seguridad:

- **RF-9** (ubicuo): EL SISTEMA dará la fuerza motora D = A · s y la resistente R (suma de RF-8
  más lo que aporte P), y FS = R / D con la definición que corresponda.
- **RF-10** (ubicuo): EL SISTEMA dará el FS sin sostenimiento (normales y resistencia solo con A).
- **RF-11** (ubicuo): EL SISTEMA dará el FS con sostenimiento pasivo (Method B): normales con A + P y
  FS = (−P · s + Σ resistencias) / (A · s).
- **RF-12** (ubicuo): EL SISTEMA dará el FS de caída: FS = (−P · s₀ + Σ tracción) / (A · s₀).
- **RF-13** (ubicuo): EL SISTEMA dará como FS del bloque el mayor del de caída, el sin sostenimiento
  y el con sostenimiento, e indicará cuál gobierna, como el manual de teoría de túneles.
- **RF-14** (opcional): DONDE el sostenimiento o una carga se declare activo (Method A), EL SISTEMA
  lo sumará a A antes de RF-4, de modo que cambie la dirección, las normales y la fuerza motora.
- **RF-15** (ubicuo): EL SISTEMA dará el FS de caída como 0 cuando el bloque cae sin sostenimiento
  ni tracción, y el de levantamiento con la misma expresión sobre s₀.
- **RF-16** (no deseado): SI la fuerza motora es nula o negativa (A no empuja en la dirección
  elegida), ENTONCES EL SISTEMA dará FS infinito con el motivo.

Diseño y filtro:

- **RF-17** (ubicuo): EL SISTEMA dará la presión de sostenimiento necesaria para el FS de diseño
  (por defecto 1): la presión uniforme p sobre las caras libres expuestas, con fuerza
  Σ p · Aₖ · (−nₖ,ext), que lleva el FS al de diseño; cero si el bloque ya lo cumple.
- **RF-18** (no deseado): SI ninguna presión alcanza el FS de diseño (la presión no tiene componente
  contra el movimiento), ENTONCES EL SISTEMA lo dirá en lugar de dar un número.
- **RF-19** (opcional): DONDE se dé un filtro de modos (deslizar por ambas, solo por una, caer,
  levantarse, estables sin condiciones), EL SISTEMA marcará como inválidos los bloques cuyo modo no
  pase el filtro, con ese motivo.

Salidas y lotes:

- **RF-20** (ubicuo): EL SISTEMA devolverá por bloque: modo (código), caras que deslizan, dirección
  de deslizamiento (vector y trend/plunge), normal y resistencia de cada cara, fuerza de agua por
  cara si la hay, D, R, FS de cada definición, FS del bloque y cuál gobierna, y la presión necesaria.
- **RF-21** (ubicuo): EL SISTEMA aceptará lotes de N bloques con el mismo número de caras y
  devolverá cada salida como array de N.
- **RF-22** (ubicuo): EL SISTEMA representará el FS infinito como un valor propio (no un número
  grande) que las estadísticas de la spec 010 cuentan aparte.

## Requisitos no funcionales

- **Validación numérica** (tolerancias fijadas antes de medir):
  - ORWA, caso por defecto: desliza por la intersección, FS 1,751 (±0,001), con la geometría de la
    spec 004 y c, φ, γ de su caso (unidades de masa convertidas con g).
  - Caso de partida del programa de referencia de túneles, con las áreas, pesos y orientaciones de
    su tabla como entrada: FS 1,059; 0,210; 0,000; 0,752; 0,635 (±0,002 por el redondeo de las
    entradas), modos, direcciones de deslizamiento (330/41, 150/60, 0/90, 30/60, 210/41; ±0,5°),
    fuerzas normales (570/570, 1052, 594, 679/679 kN; ±2 kN), resistentes y motoras (692/654,
    383/1822, 0/1057, 773/1028, 494/777 kN; ±2 kN) y presiones necesarias (0, 26, 32, 5, 5 kPa;
    ±1 kPa) (`../../InfraBlock/Referencias/`, `04`). La cuña de suelo, «estable sin condiciones».
  - Ejemplo del manual de teoría de túneles (§7): bulón vertical de 10 t con eficiencia 0,7071: FS
    de caída 0,776, sin sostenimiento 0,700, con sostenimiento 0,933; FS del bloque 0,933 (±0,001).
  - Manual de verificación del programa de referencia de cuñas en taludes
    (`../../SupraBlock/Referencias/Ejemplos/`): fórmula de Kovari y Fritz (1976) para cuñas
    simétricas; casos de Kumsar, Aydan y Ulusay (2000): FS estático 2,02 y sísmico 0,99, y el de
    FS 0,71 frente a 0,73 publicado; caso de Priest (1993) con FS ≈ 1,50.
  - Caso del programa de taludes por defecto (cuña de juntas 45/125 y 70/225): FS 0,989, fuerza
    motora 4212,42 kN, resistente 4164,35 kN, presión necesaria 0,44 kPa (con la geometría que da
    OGR SupraBlock: validación conjunta).
  - Identidades: con P = 0 las tres definiciones coinciden; activo y pasivo iguales si el
    sostenimiento es paralelo a s y no tiene componente normal; FS pasivo ≤ FS activo.
- **Rendimiento**: 10⁴ bloques de tres caras en menos de 0,1 s (vectorizado).
- Sin textos: modos y motivos como códigos.

## UX

No toca la interfaz. Nombres fijados para los dos programas: «Falls» / «Cae», «Lifts» / «Se
levanta», «Sliding on joint n» / «Desliza sobre la junta n», «Sliding on joints n–m» / «Desliza por
la intersección n–m», «Stable» / «Estable», «Active (Method A)» / «Activo (método A)», «Passive
(Method B)» / «Pasivo (método B)», «Required support pressure» / «Presión de sostenimiento
necesaria». Regla B11 de la guía de interfaz: el resultado dice qué fuerzas favorables incluye.

## Casos límite

- Bloque con una sola cara en contacto (rotura plana) y con cuatro o más (pentaédrica con junta
  basal).
- Juntas paralelas (nᵢ × nⱼ = 0): sin modo por intersección.
- A exactamente en el plano de una junta (A · nᵢ = 0); empate entre dos modos válidos.
- A nula (peso compensado por agua o carga).
- Agua que hace negativa una fuerza normal en la cara que desliza (spec 005, RF-7).
- Sostenimiento pasivo tan grande que el FS con sostenimiento crece sin límite.

## Fuera de alcance

- El equilibrio de momentos y el vuelco (OGR SupraBlock) y las tensiones in situ sobre las juntas
  (elementos de contorno, OGR InfraBlock).
- Cómo se colocan bulones y gunita y su capacidad (spec 008), cómo se calculan las fuerzas de agua
  (spec 007) y los coeficientes parciales (spec 009).
- La geometría del bloque (spec 004).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] ORWA, el caso de partida de túneles y el ejemplo del manual de teoría dentro de tolerancia.
- [ ] Ningún FS recortado; los infinitos contados aparte en una prueba con la spec 010.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: la presión necesaria es la presión uniforme normal a cada polígono de la cara expuesta (resultante Σ pᵢ aᵢ n̂ᵢ hacia la roca) que, aplicada como sostenimiento **pasivo** (método B: sus componentes suman a la resistencia y sus normales a la de las juntas, sin cambiar la dirección de deslizamiento), da exactamente el FS de diseño. Comprobado el 2026-12-06 en el programa de referencia de túneles: Tutorial 01 con FS de diseño 1,5, cuña inferior izquierda [6] → 0,042 MPa (pasivo calculado a mano 0,0424; activo daría 0,0324); techo [8] → 0,048 MPa = 1,5 × 0,032. Con FS de diseño 1 activo y pasivo coinciden ((R+P)/D = 1 ⇔ R/(D−P) = 1), por eso los 0,44 kPa del proyecto por defecto de taludes no los distinguen. Evidencia en el análisis privado (`../Referencias/`, capturas 120–121).]
- [NECESITA ACLARACIÓN: el FS «el mayor de tres» del programa de túneles, ¿se aplica también en el
  de taludes (su manual habla de FS de levantamiento, sin y con sostenimiento) y con sostenimiento
  activo?]
- [NECESITA ACLARACIÓN: la dirección sísmica «Sliding» del programa de túneles, ¿es la dirección
  de deslizamiento estática o se itera? La del de taludes, «Slope direction», la resuelve OGR
  SupraBlock como vector.]
- [NECESITA ACLARACIÓN: con FS infinito por levantamiento sin fuerzas que lo sujeten, ¿«estable» o
  «inválido»? El filtro de modos de los dos programas tiene «wedges to lift» y «infinitely stable»
  por separado.]
