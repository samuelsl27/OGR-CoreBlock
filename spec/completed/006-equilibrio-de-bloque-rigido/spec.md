# Spec 006 — Equilibrio de bloque rígido

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código y de la bibliografía y hacer
> todas sus tareas). Las decisiones de la reevaluación están al final, con su evidencia, para su
> revisión.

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
(El roadmap de Block no citaba C-008, C-009, S-009 ni S-015 en la columna «La necesitan» de C-006,
aunque las filas de esas cuatro sí dicen que dependen de C-006: corregido el 2026-12-07.)

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra las specs 004 y 005 terminadas y su código
—`ogr_coreblock.geometry`, `ogr_coreblock.strength`, `Code`, `public.py`—, las specs de este
repositorio que la usan (007, 008, 009, 010, 013), el roadmap de Block, que coincide con la tabla
de arriba en lo que necesita esta spec, y la documentación de `../Referencias/`,
`../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: los manuales de teoría de cuñas
de los dos programas de referencia, el manual de verificación de cuñas en taludes, el análisis de
interfaz de los dos y ORWA). C-004 y C-005 estaban hechas (`spec/completed/`, «Hecho» en el
roadmap, PR #4 y #5). C-007, C-008 y C-009 (blandas) no lo están: el plan dice cómo se conectan.

## Contexto y objetivo

El corazón común de los dos programas: dado un bloque (spec 004) que apoya en unas juntas, con unas
fuerzas, decidir cómo se mueve (cae, se levanta, desliza por una junta o por la intersección de dos)
y con qué factor de seguridad. Los manuales de teoría de cuñas de los dos programas de referencia
usan el mismo planteamiento vectorial de Hoek y Bray (1981) y Wyllie y Mah (2004), con la dirección
de movimiento de Goodman y Shi (1985, cap. 9), y lo describen paso a paso; ORWA lo reproduce para la
cuña de talud con FS 1,751.

Las fuerzas se separan en **activas** (peso, agua, sismo, cargas externas, peso de la gunita y
sostenimiento activo: deciden la dirección de movimiento y son motoras) y **pasivas**
(sostenimiento pasivo: solo resisten). De ahí salen las dos maneras de contar el sostenimiento que
ofrecen los programas de referencia: «Active (Method A)», que reduce la fuerza motora, y «Passive
(Method B)», que suma a la resistente. Los dos programas dan como FS del bloque el mayor de tres (de
caída o levantamiento, sin sostenimiento y con sostenimiento), porque el sostenimiento nunca lo
baja.

Esta spec fija ese cálculo para un bloque con cualquier número de caras en contacto potencial
(rotura plana de una junta, cuña tetraédrica de dos, pentaédrica con junta basal, cuña de túnel de
tres), por lotes, y la presión de sostenimiento necesaria para un FS de diseño. Momentos y vuelco
quedan fuera: todas las fuerzas pasan por el centro de gravedad.

## Usuarios / actores

- OGR SupraBlock (cuña y plana; el vuelco usa sus propias ecuaciones) y OGR InfraBlock (cuñas de
  perímetro y de frente).
- Las specs 007 (fuerza de agua de cada cara), 008 (fuerzas de sostenimiento; la eficiencia de un
  bulón necesita antes la dirección de deslizamiento), 009 (coeficientes parciales sobre las
  entradas), 010 (lotes del probabilístico) y 013 (bloque escalado).

## Historias de usuario

- H1: Como programa quiero el modo de rotura, la dirección de deslizamiento, las fuerzas normales,
  las fuerzas motora y resistente y el FS de un bloque con sus fuerzas.
- H2: Como programa quiero elegir si el sostenimiento y las cargas actúan como activos o pasivos y
  obtener el FS de cada definición.
- H3: Como geotécnico quiero la presión de sostenimiento necesaria para llegar al FS de diseño.
- H4: Como geotécnico quiero que un bloque que no se puede mover se diga «estable» (FS infinito) y
  no un número inventado como 100.
- H5: Como programa quiero calcular 10 000 muestras con la misma llamada que un bloque.
- H6: Como spec 008 quiero la dirección de deslizamiento de un bloque antes de calcular sus
  bulones, porque la eficiencia de cada uno depende de ella.

## Requisitos funcionales (EARS)

Entradas por bloque (en lote, con m ≥ 1 caras por bloque): las caras en contacto potencial, cada
una con su **normal exterior** (la que da la spec 004 en `face_normal`; los manuales escriben las
fórmulas con la normal hacia dentro, n̂ᵢ, que es su opuesta), su área y su propiedad de junta
(spec 005); el peso W del bloque (kN, γ · V); las demás fuerzas activas y las pasivas como vectores
(kN); y, si se piden, el coeficiente sísmico, la cara expuesta y el FS de diseño. Unidades: kN, kPa,
m², grados; ejes x Este, y Norte, z arriba (spec 002).

Fuerzas (manuales de teoría de cuñas de los dos programas de referencia, §2):

- **RF-1** (ubicuo): EL SISTEMA formará la resultante activa A como suma vectorial del peso
  W · (0, 0, −1), de la fuerza sísmica (RF-3) y de las demás fuerzas activas que reciba en un solo
  vector: agua (spec 007), cargas externas, peso de la gunita y sostenimiento activo (spec 008).
- **RF-2** (ubicuo): EL SISTEMA recibirá la resultante pasiva P como un vector: el sostenimiento
  pasivo (bulones, gunita y presión pasivos, spec 008).
- **RF-3** (ubicuo): EL SISTEMA dará la fuerza sísmica como k · W · d̂, con k el coeficiente
  sísmico y d̂ una dirección dada como vector (el programa convierte trend/plunge o componentes con
  la spec 002) o, si no se da, la dirección de movimiento del bloque sin sismo. Esa dirección no se
  itera: una fuerza paralela a la dirección de movimiento no cambia el modo ni la dirección (ver
  «Decisiones»).

Modo y dirección (Goodman y Shi 1985, cap. 9; solo con A, P no influye):

- **RF-4** (ubicuo): EL SISTEMA calculará las direcciones candidatas, con n̂ᵢ la normal unitaria
  hacia dentro de la cara i: caída o levantamiento ŝ₀ = A/|A|; deslizamiento sobre la cara i,
  ŝᵢ = (n̂ᵢ × A) × n̂ᵢ normalizada; deslizamiento sobre la intersección de las caras i y j,
  ŝᵢⱼ = (n̂ᵢ × n̂ⱼ)/|n̂ᵢ × n̂ⱼ| · signo((n̂ᵢ × n̂ⱼ) · A). Una candidata de longitud nula (A normal a
  la cara, A perpendicular a la intersección, caras paralelas) no cuenta.
- **RF-5** (ubicuo): EL SISTEMA elegirá la primera candidata que cumpla sus desigualdades, en este
  orden: cae si A · n̂ᵢ > 0 en todas las caras y A · ẑ ≤ 0 (A no apunta hacia arriba; los manuales
  escriben A · W ≥ 0); se levanta si A · n̂ᵢ > 0 en todas y A · ẑ > 0; desliza sobre i (por orden de
  cara) si A · n̂ᵢ ≤ 0 y ŝᵢ · n̂ₖ > 0 para toda otra cara k; desliza por la intersección i–j (por
  orden de par, i < j) si ŝᵢⱼ · n̂ₖ > 0 para toda otra cara k, ŝᵢ · n̂ⱼ ≤ 0 y ŝⱼ · n̂ᵢ ≤ 0. Con
  m caras hay 2 + m + m(m − 1)/2 candidatas.
- **RF-6** (no deseado): SI ninguna candidata cumple sus desigualdades, ENTONCES EL SISTEMA
  clasificará el bloque como «estable sin condiciones» con FS infinito, sin recortarlo a un valor.
- **RF-23** (ubicuo): EL SISTEMA dará el modo y la dirección de deslizamiento (RF-4, RF-5) también
  sin calcular el FS, para que la spec 008 calcule la eficiencia de los bulones antes de formar P.

Fuerzas normales (para una resultante F, que será A o A + P; manuales, §4; Hoek y Bray 1981):

- **RF-7** (ubicuo): EL SISTEMA dará las fuerzas normales: nulas en caída y levantamiento;
  Nᵢ = −F · n̂ᵢ deslizando sobre i; y deslizando sobre i–j,
  Nᵢ = −[(F × n̂ⱼ) · (n̂ᵢ × n̂ⱼ)] / |n̂ᵢ × n̂ⱼ|² y Nⱼ = −[(F × n̂ᵢ) · (n̂ⱼ × n̂ᵢ)] / |n̂ᵢ × n̂ⱼ|²;
  nulas en las caras de las que el bloque se separa.
- **RF-8** (ubicuo): EL SISTEMA dará la fuerza resistente al corte de cada cara con la spec 005 en
  contacto solo en las caras que deslizan (Sᵢ = τ(Nᵢ/Aᵢ) · Aᵢ), proyectada sobre la dirección de
  movimiento (Jᵢ = Sᵢ · cos θᵢ, con θᵢ el ángulo entre la dirección y la cara); y la de tracción
  Tᵢ = σt · Aᵢ · sen θᵢ (spec 005, RF-12) en las caras de las que el bloque se separa en esa
  dirección (sen θᵢ = ŝ · n̂ᵢ > 0; cero en las demás).

Factor de seguridad (manuales, §6):

- **RF-9** (ubicuo): EL SISTEMA dará la fuerza motora D = A · ŝ y la resistente R de cada
  definición, con FS = R / D, y, como fuerzas del bloque (D, R, normales y resistencias por cara),
  las de la definición que gobierna (RF-13).
- **RF-10** (ubicuo): EL SISTEMA dará el FS sin sostenimiento: normales con A y
  FS = Σ (Jᵢ + Tᵢ) / (A · ŝ).
- **RF-11** (ubicuo): EL SISTEMA dará el FS con sostenimiento: normales con A + P y
  FS = (−P · ŝ + Σ (Jᵢ + Tᵢ)) / (A · ŝ).
- **RF-12** (ubicuo): EL SISTEMA dará el FS de caída o levantamiento, sin las juntas:
  FS = (−P · ŝ₀ + Σ Tᵢ) / (A · ŝ₀), con las tracciones medidas sobre ŝ₀ (RF-8).
- **RF-13** (ubicuo): EL SISTEMA dará como FS del bloque el mayor de los tres e indicará cuál
  gobierna; en un empate, por este orden: sin sostenimiento, con sostenimiento, de caída.
- **RF-14** (opcional): DONDE el sostenimiento o una carga se declare activo (Method A), EL SISTEMA
  lo recibirá entre las fuerzas activas (RF-1), de modo que cambie la dirección, las normales y la
  fuerza motora; si se declara pasivo (Method B), en P.
- **RF-15** (ubicuo): EL SISTEMA dará el FS de caída como 0 cuando el bloque cae sin sostenimiento
  ni tracción, y el de levantamiento con la misma expresión sobre ŝ₀.
- **RF-16** (ubicuo): EL SISTEMA no elegirá nunca una dirección con fuerza motora nula o negativa:
  en caída D = |A|, deslizando sobre una cara D es la componente de A en su plano y por la
  intersección el signo de ŝᵢⱼ la hace positiva; una candidata con D nula no cuenta (RF-4), y si no
  queda ninguna el bloque es estable (RF-6).

Diseño y filtro:

- **RF-17** (ubicuo): EL SISTEMA dará, si se le da la cara expuesta como Σₖ aₖ · n̂ₖ (m², la suma
  de área por normal exterior de cada polígono de la cara expuesta), la presión de sostenimiento
  necesaria para el FS de diseño (por defecto 1): la menor presión uniforme p ≥ 0, normal a cada
  polígono y hacia la roca, que aplicada como sostenimiento **pasivo** (fuerza −p · Σₖ aₖ · n̂ₖ
  sumada a P) lleva el FS del bloque (RF-13) al de diseño; cero si el bloque ya lo cumple o es
  estable.
- **RF-18** (no deseado): SI ninguna presión alcanza el FS de diseño (la presión no tiene
  componente contra el movimiento, o no se ha dado la cara expuesta), ENTONCES EL SISTEMA lo dirá
  con un código en lugar de dar un número.
- **RF-19** (opcional): DONDE se dé un filtro de modos (caer, levantarse, estable sin condiciones,
  deslizar sobre una cara y por la intersección de dos, cada uno para todas las caras o para las
  que se digan), EL SISTEMA dirá qué bloques no lo pasan, como «excluidos» (no como datos
  inválidos: su cálculo sigue disponible) para que los programas los cuenten como bloques no
  válidos (S-015, I-010).

Salidas y lotes:

- **RF-20** (ubicuo): EL SISTEMA devolverá por bloque: modo (código), caras que deslizan, dirección
  de movimiento (vector y trend/plunge), fuerza normal, tensión normal y resistencias al corte y a
  tracción de cada cara, D, R, el FS de cada definición, el FS del bloque y cuál gobierna, y la
  presión necesaria con su código. (La fuerza de agua de cada cara es la que da la spec 007: entra
  en A y no se repite.)
- **RF-21** (ubicuo): EL SISTEMA aceptará lotes de N bloques con el mismo número de caras y
  devolverá cada salida como array de N; un caso con datos malos tiene su código y no para el lote.
- **RF-22** (ubicuo): EL SISTEMA representará el FS infinito como el infinito de coma flotante (no
  un número grande), que las estadísticas de la spec 010 pueden contar aparte.

## Requisitos no funcionales

- **Validación numérica** (tolerancias por las cifras impresas de cada fuente):
  - ORWA, caso por defecto: desliza por la intersección, FS 1,751 (±0,001), con la geometría de la
    spec 004 y c, φ, γ de su caso (en t y t/m²: el FS es homogéneo en la unidad de fuerza).
  - Caso de partida del programa de referencia de túneles (`../../InfraBlock/Referencias/`, `04`),
    con las áreas, pesos y orientaciones de su tabla como entrada: FS 1,059; 0,210; 0,000; 0,752;
    0,635 (±0,002 por el redondeo de las entradas), modos, direcciones (330/41, 150/60, 0/90, 30/60,
    210/41; ±0,5°), fuerzas normales (570/570, 1052, 594, 679/679 kN; ±2 kN), resistentes y motoras
    (692/654, 383/1822, 0/1057, 773/1028, 494/777 kN; ±2 kN) y la cuña del suelo «estable sin
    condiciones». Presiones necesarias de las cuñas sobre caras planas (±1 kPa): 0 en la 3, 26 en
    la 6 (hastial vertical de 70,39 m²) y 42 en la misma con FS de diseño 1,5, 5 en las de frente 9
    y 10 (frentes de 48,03 m²).
  - Ejemplo del manual de teoría de túneles (§7): bulón vertical de 10 t con eficiencia 0,7071 como
    fuerza pasiva: FS de caída 0,776, sin sostenimiento 0,700, con sostenimiento 0,933; FS del
    bloque 0,933 (±0,001), deslizando sobre la junta 1.
  - Manual de verificación del programa de referencia de cuñas en taludes
    (`../../SupraBlock/Referencias/Ejemplos/`), con las orientaciones, pesos y áreas que imprime:
    problema 1, cuñas simétricas T33, T35, T37 frente a la fórmula de Kovari y Fritz (1976) (FS
    a 1e-9 y buzamiento de la intersección 35,645°, 37,852°, 40,301° a ±0,001°); problema 2, FS
    estático 1,6325 y, con el coeficiente sísmico horizontal de cada cuña T27–T31, FS = 1 por la
    fórmula de Kumsar, Aydan y Ulusay (2000) (a 1e-9 de la fórmula y ±0,001 de 1); problema 3, FS
    0,7123 (Kumsar et al. publican 0,73); problema 4, FS estático 2,0203 y sísmico 0,9872 con
    k = 0,3303 horizontal en el rumbo de la dirección de deslizamiento; problema 5 (monte Mayuyama),
    FS 1,9577 estático y 1,0822, 0,9608, 0,9678 y 1,0659 en los casos 1–4 con sismo en la dirección
    de deslizamiento y agua en las juntas; problemas 6 y 7 (Priest 1993), con agua en las juntas,
    cohesión y una carga externa: FS 1,4966 y 0,8493, modos, fuerzas normales, motoras y
    resistentes (±0,0001 en los FS, ±1 kN en las fuerzas impresas en MN con tres decimales).
  - Mismo manual, §2, problema 1: bulón de fuerza simple de 0,1 MN pasivo, FS 1,014 (±0,001), con
    la geometría de la spec 004.
  - Caso del programa de taludes por defecto (cuña de juntas 45/125 y 70/225, peso 6385,71 kN):
    FS 0,989 (±0,001), fuerza motora 4212,42 kN y resistente 4164,35 kN (±0,02 kN). Su presión
    necesaria de 0,44 kPa necesita la geometría del talud de OGR SupraBlock: validación conjunta en
    S-004.
  - Identidades (soluciones cerradas): con P = 0, FS sin y con sostenimiento iguales; con un
    sostenimiento paralelo a la dirección de movimiento y en su contra (sin componente normal a las
    caras que deslizan), el FS pasivo (método B) y el activo (método A) son iguales cuando valen 1, el
    pasivo es menor cuando pasan de 1 y mayor cuando no llegan (ver «Decisiones»); una fuerza
    sísmica en la dirección de movimiento no cambia el modo ni la dirección.
- **Rendimiento**: 10⁴ bloques de tres caras en menos de 0,1 s sin presión necesaria y en menos de
  1 s con ella (vectorizado).
- Sin textos: modos, definiciones y motivos como códigos.

## UX

No toca la interfaz. Nombres fijados para los dos programas: «Falls» / «Cae», «Lifts» / «Se
levanta», «Sliding on joint n» / «Desliza sobre la junta n», «Sliding on joints n–m» / «Desliza por
la intersección n–m», «Stable» / «Estable», «Active (Method A)» / «Activo (método A)», «Passive
(Method B)» / «Pasivo (método B)», «Required support pressure» / «Presión de sostenimiento
necesaria». Regla B11 de la guía de interfaz: el resultado dice qué fuerzas favorables incluye.

## Casos límite

- Bloque con una sola cara en contacto (rotura plana) y con cuatro o más (pentaédrica con junta
  basal).
- Juntas paralelas (n̂ᵢ × n̂ⱼ = 0): sin candidata por intersección.
- A exactamente en el plano de una junta (A · n̂ᵢ = 0): desliza sobre ella si lo dejan las demás.
- A normal a una junta o perpendicular a una intersección: esa candidata no cuenta (RF-4).
- A nula (peso compensado por agua o carga): ninguna candidata, estable.
- Agua que separa el bloque de una junta: A · n̂ᵢ > 0 y la junta queda sin contacto (la 006 decide
  el contacto; duda abierta de la spec 007).
- Sostenimiento pasivo que hace negativa una normal con sostenimiento: τ = 0 en esa cara (spec 005,
  RF-7), sigue en contacto.
- Sostenimiento pasivo tan grande que el FS con sostenimiento crece sin límite: se da tal cual.
- Una cara de área nula entre las de contacto: cuenta en la cinemática y no resiste (spec 005,
  RF-13).
- Peso nulo: la fuerza sísmica es nula; cae o se levanta según el signo de A · ẑ.

## Fuera de alcance

- El equilibrio de momentos y el vuelco (OGR SupraBlock) y las tensiones in situ sobre las juntas
  (elementos de contorno, OGR InfraBlock).
- El modo de **hundimiento** («slumping») de la cuña pentaédrica del programa de taludes: la línea
  de empuje fuera de la base hace que la cuña deslice por la intersección de las juntas 1 y 2 sin
  la basal; es geometría del talud (S-004), que puede volver a llamar aquí sin la cara basal.
- Cómo se colocan bulones y gunita y su capacidad (spec 008), cómo se calculan las fuerzas de agua
  (spec 007) y los coeficientes parciales (spec 009).
- La geometría del bloque (spec 004) y la suma de área por normal de su cara expuesta cuando es
  curva (cada programa, con los polígonos de la spec 004).
- La presión necesaria de la cuña de techo del caso de partida de túneles (32 kPa, cara curva) y la
  del caso por defecto de taludes (0,44 kPa): validación conjunta en I-005 y S-004.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] ORWA, el caso de partida de túneles, el ejemplo del manual de teoría y los problemas del
  manual de verificación de cuñas en taludes dentro de tolerancia.
- [x] Ningún FS recortado; un lote con bloques estables da infinito y `numpy.isfinite` los separa
  (la cuenta aparte es de la spec 010).

## Cambios posteriores

- **2026-12-07, spec 009 (RF-18 de la 009)**: `block_equilibrium` acepta, por nombre,
  `strength_factor` (N, m), un divisor de la resistencia de cada cara (Sᵢ y su tracción) en los tres
  FS y en la presión necesaria, para los coeficientes parciales que no se pueden aplicar a los
  parámetros (γRe y el de los otros modelos). Opcional: sin él el cálculo es el de esta spec, bit a
  bit (lo protege su suite).
- **2026-12-08, aviso de OGR SupraBlock (S-004, decisión 2; aprobado por la propietaria)**: la
  presión de RF-17 es el criterio de túneles, y el programa de referencia de taludes **no** lo usa.
  En el proyecto por defecto de taludes (cuña de las juntas 1 y 2, D 4212,42 kN, R 4164,35 kN,
  cara del talud 108,40 m²) RF-17 da 0,375 kPa y la referencia 0,44 kPa; lo que la reproduce,
  comprobado por SupraBlock en siete cuñas y solo con FS de diseño 1, es
  p = max(0, (FS_d · D − R) / área de la cara del talud). No cambia ningún requisito ni ningún
  número del núcleo: la documentación de `block_equilibrium` dice que `exposed` es el criterio de
  túneles y que en taludes el programa calcula su presión con D y R
  (`../../Promps/2026_12_08_suprablock_avisa_coreblock_presion_necesaria_de_taludes.md`).

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **«El mayor de tres» en los dos programas** (era duda abierta): el manual de teoría de cuñas en
  taludes (tetraédricas y pentaédricas, §6) da también FS = máx(levantamiento, sin sostenimiento,
  con sostenimiento), con el sostenimiento activo dentro de A y el pasivo en P, igual que el de
  túneles. Diferencia: el de taludes no escribe la tracción Tᵢ en sus fórmulas; con σt = 0 (su valor
  por defecto) coinciden, y se sigue al de túneles, que sí la escribe.
- **Sismo en la dirección de deslizamiento** (era duda abierta): sin iterar. Una fuerza paralela a
  ŝ deja la candidata elegida igual (ŝᵢ es la proyección de A en el plano i y ŝ está en él; ŝᵢⱼ no
  depende de A; ŝ₀ es paralela a A) y conserva el signo de cada desigualdad, así que el modo y la
  dirección no cambian. Lo confirman los casos 1, 3 y 4 del monte Mayuyama (manual de
  verificación, problema 5: 1,0822, 0,9678, 1,0659) con el sismo sobre la dirección de deslizamiento
  estática, y el problema 4 (0,9872) con el sismo horizontal en su rumbo.
- **Levantamiento sin fuerzas que lo sujeten** (era duda abierta): no es infinito. Su FS es el de
  caída sobre ŝ₀ (RF-12), 0 sin sostenimiento ni tracción: es una rotura. «Estable sin
  condiciones» (FS infinito) es solo RF-6. Los filtros de los dos programas los separan («wedges to
  lift» e «infinitely stable»).
- **Identidades corregidas** (anomalía, regla 6): el borrador decía «activo y pasivo iguales si el
  sostenimiento es paralelo a ŝ y no tiene componente normal» y «FS pasivo ≤ FS activo». Con y = −P
  · ŝ > 0, FSA = R/(D − y) y FSB = (R + y)/D, y FSA − FSB tiene el signo de y (R + y − D): son
  iguales solo cuando valen 1 (por eso la presión necesaria con FS de diseño 1 no los distingue) y
  el pasivo es menor solo cuando pasa de 1. La ayuda del programa de túneles dice «Passive support
  will always give a lower Factor of Safety than Active support»: vale en los casos de diseño
  (FS ≥ 1). Y con P = 0 coinciden el FS sin y con sostenimiento, no el de caída.
- **Tracción en el FS de caída de un bloque que desliza**: sen θᵢ = ŝ₀ · n̂ᵢ solo en las caras de
  las que el bloque se separa moviéndose sobre ŝ₀; cero en las demás (en una cara contra la que
  empuja no se desarrolla tracción). En los modos que describen los manuales (caída: todas las
  caras se separan) coincide con su sen θᵢ. Ninguna referencia lo comprueba con σt > 0: se dice en
  el test.
- **Normales exteriores en la entrada**: las de la spec 004 (`face_normal`, `code_half_spaces`),
  para que un programa no tenga que darles la vuelta; el núcleo usa sus opuestas, las de los
  manuales. La cara expuesta, también con normales exteriores.
- **Peso como módulo**: W (kN) por bloque, siempre vertical hacia abajo; el sismo usa su módulo. La
  caída se distingue del levantamiento con A · ẑ (equivale a A · W ≥ 0 de los manuales y no depende
  de que W sea nulo).
- **Agua por cara**: la da la spec 007 y entra con las demás fuerzas activas; esta spec no la
  repite en su salida (RF-20). La spec 006 decide el contacto (duda abierta de la 007).
- **Filtro de modos como exclusión** (RF-19): un bloque excluido no es un dato inválido (el núcleo
  reserva «no válido» para datos malos, con NaN); se marca aparte y conserva su cálculo.
- **Validación que pasa a los programas**: la presión de la cuña de techo de túneles (cara curva)
  y la del caso por defecto de taludes necesitan su geometría (I-005, S-004). En su lugar, los
  problemas del manual de verificación de cuñas en taludes, el bulón simple del mismo manual y las
  presiones de las cuñas sobre caras planas del caso de partida de túneles, todos reproducidos con un
  prototipo el 2026-12-07.
- **RF-23 nuevo** (H6): el modo y la dirección por separado, para la spec 008.
