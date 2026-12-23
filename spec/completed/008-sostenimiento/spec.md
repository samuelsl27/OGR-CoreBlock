# Spec 008 — Sostenimiento: bulones, gunita y presión

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e
> implementada el mismo día a petición de la propietaria (adaptarla al estado del código, de la
> bibliografía y de la documentación, planificarla y hacer todas sus tareas). Las decisiones de la
> reevaluación están al final, con su evidencia, para su revisión; las que no tienen fuente están
> marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-17 (RF-11, RF-12 y RF-15 cambiados, RF-23 nuevo: el eje de la eficiencia «Linear»
> y la fuerza nula de un bulón que se acorta, a petición de OGR InfraBlock): **hecho** (2026-12-17),
> validado con la suite (`tasks.md`, «Validación del cambio (2026-12-17, T12)»). Publicado en la `v0.1.15`.
>
> Cambio del 2026-12-20 (RF-11 y RF-15 cambiados: sin eficiencia ni corte, un bulón en el modo F no aplica
> fuerza, a petición de OGR SupraBlock): **hecho** (2026-12-20), decidido por la propietaria y validado con la
> suite (`tasks.md`, «Validación del cambio (2026-12-20, T15)»). Publicado en la `v0.1.24`.
>
> Cambio del 2026-12-23 (RF-24 a RF-26 nuevos: el diagrama de fuerza y la marca de la intersección como puntos en el
> espacio y los colores de los modos de fallo, a petición de OGR InfraBlock): **implementado** el mismo día (T16), sin
> publicar.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-006 Equilibrio de bloque rígido | este repositorio | **dura** | `006-equilibrio-de-bloque-rigido` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | este repositorio | blanda | `009-normas-de-diseno` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): I-009, S-009. Como blanda: S-006 (el bulón en el vuelco).

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra la spec 004 terminada y su código
—`ogr_coreblock.geometry`: `segment_crossing` (RF-21 de la 004, hecho para esta spec), `BlockLayout`,
`FaceKind`, `BlockResult.edge_length`, `face_normal`, `face_area`—, la 006 terminada
—`ogr_coreblock.mechanics`: `sliding_direction` (RF-23, hecho para esta spec), `block_equilibrium`
con `active` y `passive`—, las specs de este repositorio que la citan (006, 009, 010, 016), el roadmap
de Block (coincide con la tabla de arriba; cita además S-006 como blanda) y la documentación de
`../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: las ayudas de bulones, gunita y
presión de los programas de referencia de taludes, de cuñas en taludes, de rotura plana y de túneles
(la actual y la antigua, que conserva las figuras y ecuaciones), los manuales de teoría de cuñas, el
manual de verificación de cuñas en taludes (§2, «Bolt Model Verification») y los análisis de interfaz
(capturas 091–105 de taludes; `03` de túneles)). C-004 y C-006 están hechas (`spec/completed/`,
«Hecho» en el roadmap, PR #4 y #6). C-009 (blanda) no lo está: el plan dice cómo se conecta.

## Contexto y objetivo

Los programas de referencia sostienen los bloques con el mismo catálogo: siete tipos de bulón
(fuerza simple, anclado mecánicamente, inyectado, cable, split set, swellex y definido por el
usuario), gunita y presión de sostenimiento (análisis de interfaz, `../../SupraBlock/Referencias/`
capturas 091–105, y `../../InfraBlock/Referencias/` `03`; ayudas de teoría de bulones y de la
fuerza de la gunita). La capacidad a tracción de un bulón depende de dónde corta la junta a lo largo
de él (su **diagrama de fuerza**: rotura de la barra, arrancamiento del tramo anclado y «stripping»,
la placa más el tramo adherido dentro del bloque), de cómo se deforma al cruzar la junta (seis modos
de Windsor 1996), de su orientación respecto al movimiento (eficiencia) y de si se cuenta su
resistencia al corte.

El núcleo calcula, para N bloques (spec 004) con M bulones cada uno y la dirección de movimiento de
cada bloque (spec 006): por dónde entra y sale cada bulón y sus longitudes a cada lado de la junta,
su capacidad, su modo de deformación y de fallo, su eficiencia, la fuerza que aplica y su dirección,
y la suma de las fuerzas activas y de las pasivas; para la gunita, su capacidad a corte y su peso;
para la presión, su fuerza. Cómo se colocan los bulones (patrones, puntuales, sobre qué cara) es de
cada programa.

Fuentes: Windsor (1996), *Rock reinforcement systems*, Int. J. Rock Mech. Min. Sci. 34(6), modos de
deformación de un refuerzo que cruza una junta (a través de las figuras que reproducen las ayudas);
Hoek y Bray (1981) y Wyllie y Mah (2004), el sostenimiento en el equilibrio de bloques; Hoek, Kaiser y
Bawden (1995), *Support of Underground Excavations in Hard Rock*, capacidades de bulones y gunita; las
ayudas de teoría de bulones de los programas de referencia (diagramas de fuerza, ecuaciones 1–4 del
bulón inyectado, tabla de la fuerza aplicada, eficiencia) y el manual de teoría de cuñas de túneles
(§2.2 y §7). La resistencia a corte de la gunita, 0,2·√f'c MPa, es la simplificada de la norma
canadiense CSA A23.3, que citan las ayudas como ayuda para elegir el dato: no entra en el cálculo.

## Usuarios / actores

- OGR SupraBlock (bulones en la cara del talud y en la superior, gunita en la cara del talud, presión
  en las dos caras con dirección) y OGR InfraBlock (bulones de perímetro y de frente, gunita y presión
  por tramos de la sección, siempre normales).
- La spec 006, que recibe las fuerzas activas en `active` y las pasivas en `passive`; la 009, que
  factoriza las capacidades; la 016, que edita las propiedades (con los valores por defecto y el
  diagrama de esta spec); la 015, que dibuja bulones y diagramas.

## Historias de usuario

- H1: Como programa quiero la fuerza que aplica cada bulón a un bloque, su dirección y si es activa
  o pasiva, para el equilibrio.
- H2: Como geotécnico quiero saber por qué modo falla cada bulón (arrancamiento, rotura, stripping,
  corte, compresión) para mejorar el diseño.
- H3: Como geotécnico quiero el diagrama de capacidad a lo largo del bulón para elegir su longitud.
- H4: Como programa quiero la capacidad y el peso de la gunita sobre las caras expuestas del bloque.
- H5: Como programa quiero la fuerza de una presión de sostenimiento sobre las caras expuestas.

## Requisitos funcionales (EARS)

Entradas (en lote): N bloques como semiespacios de la spec 004 (normales exteriores y d) con el tipo
de cada semiespacio (`FaceKind`: junta, cara libre, recorte, partición); M bulones por bloque, cada
uno con su boquilla (punto, m), su dirección (de la boquilla hacia el final, hacia la roca) y su
longitud L (m), y su propiedad; la dirección de movimiento ŝ de cada bloque (spec 006). Fuerzas en
kN, adherencia en kN/m, longitudes en m, presiones y resistencias en kPa, pesos específicos en
kN/m³; ejes x Este, y Norte, z arriba.

Geometría del bulón:

- **RF-1** (ubicuo): EL SISTEMA dará, para cada bulón y su bloque, si entra por una cara libre y sale
  por una cara de junta, la cara de salida y su normal, los puntos de entrada y salida, la longitud
  dentro del bloque Lw (de la cara libre a la junta) y la anclada fuera La (de la junta al final del
  bulón).
- **RF-2** (no deseado): SI el bulón no toca el bloque, empieza dentro de él o entra por una junta,
  termina dentro, o sale por una cara que no es junta, ENTONCES EL SISTEMA le dará La = 0, capacidad
  y fuerza nulas y el motivo como código.

Capacidad a tracción por tipo (diagrama de fuerza; x = L − La es la distancia de la boquilla a la
junta):

- **RF-3** (ubicuo): EL SISTEMA dará para «Simple bolt force» una fuerza fija F en la dirección del
  bulón, sin eficiencia ni corte, en cualquier modo de deformación y donde quiera que corte la junta,
  con el modo de fallo «fuerza simple».
- **RF-4** (ubicuo): EL SISTEMA dará para el anclado mecánicamente una capacidad constante, la menor
  de tracción de la barra T, placa P y anclaje A, con el modo de fallo rotura (T), stripping (P) o
  arrancamiento (A).
- **RF-5** (ubicuo): EL SISTEMA dará para el inyectado la menor de arrancamiento F1 = B · La′,
  tracción F2 = T y stripping F3 = P + B · Lw′, con B la adherencia por metro y La′ y Lw′ las partes
  de La y Lw que caen dentro de la longitud adherida, que se mide desde el final del bulón (en
  metros; una mayor que L es todo el bulón).
- **RF-6** (ubicuo): EL SISTEMA tratará el cable, el split set y el swellex como el inyectado con la
  adherencia en toda la longitud, con la placa que se dé (puede ser cero).
- **RF-7** (ubicuo): EL SISTEMA dará para el definido por el usuario la capacidad de su tabla
  distancia–capacidad (distancia desde la boquilla, interpolada linealmente) en x, nula fuera de la
  tabla, con el modo de fallo «definido por el usuario».
- **RF-8** (ubicuo): EL SISTEMA dará el diagrama de fuerza de cada propiedad en las distancias desde
  la boquilla que se le pidan, para un bulón de longitud dada con la boquilla en la cara libre
  (Lw = x, La = L − x), con el modo de fallo que gobierna en cada una.
- **RF-9** (ubicuo): EL SISTEMA dará los valores por defecto de cada tipo: fuerza simple F = 100;
  anclado T = P = A = 100 y corte 10; inyectado T = 240, P = 100, B = 340 kN/m, adherido 100 % y
  corte 20; cable T = 200, P = 100, B = 340 kN/m y corte 20; split set T = 100, P = 50, B = 30 kN/m y
  corte 10; swellex T = 100, P = 50, B = 120 kN/m y corte 10; definido por el usuario sin tabla y
  corte 0 (kN salvo B); y por defecto la eficiencia «Cosine», sin corte.
- **RF-21** (no deseado): SI un parámetro que usa el tipo no es finito o es negativo (la longitud
  adherida puede ser infinita), el tipo no existe, la tabla del usuario tiene menos de dos puntos,
  distancias que no crecen o capacidades no finitas o negativas, o L no es positiva o Lw + La > L,
  ENTONCES EL SISTEMA rechazará el caso con un código que nombra el dato.

Fuerza aplicada:

- **RF-10** (ubicuo): EL SISTEMA clasificará el modo de deformación del bulón al cruzar la junta de
  salida en uno de los seis de Windsor (1996): si el bloque desliza sobre esa junta (ŝ en su plano),
  D (tracción y corte) si el bulón se alarga (−b̂ · ŝ > 0), E (corte puro) si −b̂ · ŝ = 0 y F (corte y
  compresión) si se acorta; si el bloque se separa de ella (o cae o se levanta), B (tracción pura) si
  el bulón es paralelo al movimiento, y A o C (tracción y corte) si no, A cuando forma con la junta
  un ángulo menor que el movimiento y C cuando mayor; un bloque estable no tiene modo.
- **RF-11** (ubicuo): EL SISTEMA aplicará la tabla de fuerza de los programas de referencia: en los
  modos A–C, tracción (multiplicada por la eficiencia si se usa); en D, corte si se usa la
  resistencia al corte y si no tracción (por la eficiencia si se usa); en E, corte si se usa,
  tracción si no se usan ni corte ni eficiencia, y cero si solo se usa la eficiencia; en F, corte si
  se usa y si no cero, se use o no la eficiencia (el bulón se acorta: no tira; cambio del 2026-12-20);
  en A y C, cero si se usa la eficiencia y el bulón se acorta (−b̂ · ŝ < 0, RF-23). Un bloque estable
  recibe la tracción entera.
- **RF-12** (ubicuo): EL SISTEMA dará la eficiencia, con b̂ la dirección del bulón hacia la roca y ŝ
  la de movimiento: «Cosine Tension/Shear» e = −b̂ · ŝ; «Linear Tension/Shear» f = −b̂ · ŝ,
  g = |(b̂ × ẑ) · ŝ|, e = f / (f + g), con ẑ el eje que da el programa (el de la excavación; por
  defecto la vertical (0, 0, 1)); la del programa antiguo de túneles, e = 1 en A–D; en las tres, e = 0
  en E y F y en todo bulón que se acorta (RF-23), recortada a [0, 1]; e = 1 si no se usa.
- **RF-13** (ubicuo): EL SISTEMA aplicará la tracción en la dirección del bulón y el corte en la
  dirección opuesta a la de movimiento, nunca los dos a la vez, y la eficiencia solo a la tracción.
- **RF-14** (ubicuo): EL SISTEMA marcará cada bulón como activo o pasivo según su propiedad y dará la
  suma de las fuerzas de cada clase para la spec 006 (todas por el centro de gravedad).
- **RF-15** (ubicuo): EL SISTEMA dará por bulón: Lw y La (RF-1), capacidad a tracción, eficiencia,
  modo de deformación, modo de fallo (arrancamiento, rotura, stripping, corte, compresión, definido
  por el usuario o fuerza simple; compresión en F sin corte, con o sin la eficiencia (cambio del
  2026-12-20), y con la eficiencia en A y C cuando el bulón se acorta (RF-23); corte cuando se aplica
  el corte) y fuerza aplicada (vector y módulo).

Gunita y presión:

- **RF-16** (ubicuo): EL SISTEMA dará la capacidad de la gunita de cada cara con gunita como su
  perímetro de corte (la longitud de sus aristas con caras de junta) por el espesor y por la
  resistencia a corte, normal a la cara y hacia la roca, y la suma vectorial de las caras; siempre
  pasiva.
- **RF-17** (ubicuo): EL SISTEMA dará el peso de la gunita, γg · espesor · área de las caras con
  gunita, vertical hacia abajo, para la resultante activa (por defecto: espesor 0,1 m, resistencia
  1000 kPa, γg 26 kN/m³).
- **RF-18** (ubicuo): EL SISTEMA dará la fuerza de una presión de sostenimiento p sobre cada cara,
  p · Aₖ en la dirección que se dé (por defecto normal a la cara y hacia la roca, −n̂ₖ), y la suma de
  las activas y la de las pasivas según se declare cada una.
- **RF-22** (no deseado): SI un espesor, una resistencia, un peso específico o una presión no es
  finito o es negativo, o una dirección de presión es nula, ENTONCES EL SISTEMA rechazará el caso con
  un código que nombra el dato.

Coeficientes y lotes:

- **RF-19** (ubicuo): EL SISTEMA aceptará los parámetros de un bulón ya divididos por sus coeficientes
  de anclaje (spec 009: tracción y placa, adherencia, corte); cada capacidad es lineal en ellos, de
  modo que dividirlos divide cada modo de fallo por su coeficiente.
- **RF-20** (ubicuo): EL SISTEMA aceptará lotes de N bloques con M bulones (y la propiedad de cada
  bulón por bulón o por bloque y bulón) y devolverá los valores por bulón como arrays N × M, las
  fuerzas como N × M × 3 y las sumas como N × 3; un caso con datos malos tiene su código y no para el
  lote.

## Requisitos no funcionales

- **Validación numérica**:
  - Manual de verificación del programa de referencia de cuñas en taludes, §2, problema 1 («Bolt
    Model Verification», `../../SupraBlock/Referencias/Ejemplos/`): talud vertical 90/180 de 10 m,
    cara superior 0/180, juntas 45/125 y 70/225 (φ = 35°, c = 0), γ = 0,027 MN/m³, bulón puntual
    horizontal hacia el norte de 17 m con la boquilla en (−5, 0, 6,5), pasivo, eficiencia «Cosine»:
    los 18 FS de su tabla 2.1.5 (anclado 1,0140 / 1,0057 / 0,9905; inyectado 100 % 1,0497 / 1,0297 /
    0,9924; inyectado de 8 m 1,0140 / 1,0057; cable 1,0395 / 1,0229 / 0,9924; split set y swellex
    1,0140 / 1,0057 / 0,9905; fuerza simple 1,0140) a ±0,0001, con la geometría de la spec 004 y el
    equilibrio de la 006.
  - Manual de teoría de cuñas de túneles, §7: bulón vertical de 10 t, «Cosine», e = 0,7071, fuerza
    7,071 t; FS 0,933 con la spec 006.
  - Diagramas de fuerza: soluciones cerradas de RF-4 a RF-7 en cada tramo (P < T con los tres modos,
    P > T sin stripping, adherido parcial, split set sin rotura), y las figuras de las ayudas.
  - Gunita: ejemplo de las ayudas de taludes: trazas 10 + 12 m, 0,1 m, 100 t/m² → 220 t; y un bloque
    con cara expuesta plana: τ · t · perímetro normal a ella; el peso γg · t · A.
  - Presión: una cara plana de área A con p → |F| = p · A normal a ella; con dirección, p · A en ella;
    el caso de partida de túneles (tabla de la 006) da con esta fuerza el mismo FS que la presión
    necesaria de la 006.
- **Rendimiento**: 10⁴ bloques × 20 bulones (geometría y fuerzas) en menos de 0,5 s.
- Sin textos: los motivos y los modos como códigos.

## UX

No toca la interfaz (el diálogo es de la spec 016). Nombres fijados para los dos programas:
«Simple bolt force» / «Fuerza simple», «Mechanically anchored» / «Anclado mecánicamente», «Grouted
dowel» / «Bulón inyectado», «Cable bolt» / «Cable», «Split set», «Swellex», «User-defined» /
«Definido por el usuario», «Tensile capacity» / «Capacidad a tracción», «Plate capacity» /
«Capacidad de la placa», «Anchor capacity» / «Capacidad del anclaje», «Bond strength» /
«Adherencia», «Bonded length» / «Longitud adherida», «Shear capacity» / «Capacidad a corte»,
«Pullout» / «Arrancamiento», «Tensile» / «Rotura a tracción», «Stripping», «Shear» / «Corte»,
«Compression» / «Compresión», «Bolt orientation efficiency» / «Eficiencia por orientación», «Cosine
Tension/Shear», «Linear Tension/Shear», «Active (Method A)» / «Activo (método A)», «Passive (Method
B)» / «Pasivo (método B)», «Shotcrete» / «Gunita», «Support pressure» / «Presión de sostenimiento».

## Casos límite

- Bulón que sale por la arista de dos juntas (se toma la de menor índice), o que sale por la cara
  libre sin cruzar junta.
- Bulón paralelo a la junta de deslizamiento (corte puro, E) o a la dirección de movimiento
  (tracción pura, B).
- Bloque que cae o se levanta (no hay junta de deslizamiento: todas son de apertura) y bloque estable.
- Boquilla un poco fuera de la cara libre (el bulón entra después) o justo en ella.
- Adherida de 0 m (inyectado sin adherencia: arrancamiento nulo, capacidad nula) y placa
  nula.
- Función de usuario que no empieza en 0 o que acaba antes que el bulón.
- Gunita sobre varias caras expuestas (tramos de la sección): las aristas entre caras con gunita no
  cuentan.

## Fuera de alcance

- Patrones de bulones, bulones puntuales, optimización del patrón y colocación sobre caras: cada
  programa.
- Modos de fallo de la gunita distintos del corte directo (flexión, pérdida de adherencia).
- El bulón como par de fuerzas en el vuelco (OGR SupraBlock, S-006).
- Aplicar los coeficientes de una norma: la 009 (RF-19 dice cómo los recibe esta).
- La resistencia de la gunita a partir de f'c (CSA): una ayuda del diálogo (016), no del cálculo.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] La tabla del manual de verificación de bulones y el ejemplo de túneles dentro de tolerancia.
- [x] Toda opción (eficiencia y su método, corte, activo/pasivo, adherida, dirección de la presión) con
      el test que demuestra que mueve el número (regla 7).

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Dirección del bulón y signo de la eficiencia**: b̂ va de la boquilla al final (hacia la roca), que
  es la dirección de la fuerza de tracción sobre el bloque. Las ayudas escriben e = b̂ · ŝ con b̂ en su
  figura 2 hacia fuera de la roca; el §7 del manual de teoría de túneles lo hace con b̂ = (0, 1, 0)
  hacia arriba (hacia la roca) y e = −b̂ · ŝ = 0,7071. Es la misma eficiencia: aquí se escribe −b̂ · ŝ.
- **Modos de deformación (era duda abierta)** **[SIN FUENTE para A y C]**: el texto de Windsor (1996)
  no está en `Referencias/`; sus seis modos solo están en la figura que copian las ayudas (a, b, c en
  una junta que se abre; d, e, f en una que desliza) y en las reglas de las ayudas («el corte solo se
  aplica si el bulón corta un plano de deslizamiento, modos D, E o F»; «tracción pura solo si el bulón
  está alineado con el movimiento, caso B»). De ahí: deslizamiento o apertura según ŝ esté en el plano
  de la junta de salida (|ŝ · n̂| ≤ 10⁻⁹; la 006 da ŝ exactamente en el plano de las caras sobre las
  que desliza); en una que desliza, el signo del alargamiento del bulón −b̂ · ŝ separa D, E y F (en la
  figura, e es perpendicular al movimiento); en una que se abre, B si es paralelo (|−b̂ · ŝ − 1| ≤
  10⁻⁹). A frente a C (a cada lado de B en la figura) no cambia ninguna fuerza; se separan por el
  ángulo con la junta: A si |b̂ · n̂| < |ŝ · n̂| (el bulón más tendido sobre la junta que el
  movimiento), C si no. Es una lectura de la figura, no de un texto.
- **Bulón que se acorta en una junta que se abre** **[SIN FUENTE]**: la figura no lo contempla. Se
  clasifica como A o C y la eficiencia, que sería negativa, se recorta a 0 (las ayudas: «el factor va
  de cero a uno»). [Cambiado el 2026-12-17, ver «Cambio 2026-12-17»: eficiencia y
  fuerza nulas y compresión con los tres métodos; sin eficiencia, como antes. El 2026-12-20 no cambia
  este caso: ver «Cambio 2026-12-20», que trata solo el modo F.]
- **Fórmula lineal (anomalía, regla 6, no se corrige)**: las dos ayudas que la dan (taludes y túneles)
  definen g como «la componente de ŝ perpendicular a b̂» pero escriben g = |(b̂ × ẑ) · ŝ|, que solo lo
  es para un bulón horizontal: un bulón vertical da g = 0 y e = 1 con cualquier ŝ. Se implementa tal
  como está escrita (es lo que hacen los programas, según sus ayudas); ningún caso de verificación la
  usa. Si la propietaria prefiere |b̂ × ŝ|, es un cambio de spec. [Resuelto el 2026-12-17, ver «Cambio 2026-12-17»: la
  fórmula está bien; ẑ es el eje de la excavación, no la vertical.]
- **Tercer método de eficiencia (era duda abierta)**: la ayuda de túneles nombra tres: «Cosine»,
  «Linear» y el del programa antiguo de túneles (versión DOS): e = 1 en A–D y 0 en E–F. Entra: es una
  línea y la ayuda actual de túneles lo sigue describiendo.
- **Valores por defecto (era duda abierta)**: los de la tabla 2.1.5 del manual de verificación, que
  dice «use the default capacity values for each Bolt Type» y da por tipo T, P, A, B y la resistencia
  al corte; coinciden con las capturas 093–096 del programa de taludes (T 100/240/200/100/100, P 100,
  B 340 del cable). Las notas de la sesión de interfaz dicen P = 100 y B = 340 también para split set
  y swellex, pero solo se capturó la pestaña del cable (096), y las ayudas dicen que la adherencia por
  defecto del swellex es mayor que la del split set: se toman las del manual (P = 50; B = 30 y 120).
  La fuerza simple por defecto es 0 en la captura 091 y 100 kN en el manual: se toma 100 (un valor
  nulo no sostiene nada). La resistencia al corte por defecto de la captura 103 es 0 al marcarla: se
  toman las del manual. El programa de taludes trae por defecto «Active (Method A)» con eficiencia
  «Cosine» (capturas 094, 098); el de túneles, todo pasivo: el núcleo no fija activo o pasivo por
  defecto (lo da el programa) y fija la eficiencia «Cosine» sin corte.
- **Longitud adherida en metros** (en porcentaje en los programas): el programa la convierte
  (L · %/100); una adherida mayor que L, o infinita, es todo el bulón. Con La′ = mín(La, Lb) y Lw′ la
  parte de [x − Lw, x] dentro de [L − Lb, L], el inyectado de 8 m del manual (junta a 4,19 m de la
  boquilla) da stripping 100 kN y FS 1,0140, como la tabla.
- **Distancia de la función de usuario (era duda abierta)**: desde la boquilla. Las figuras de los
  diagramas de las ayudas ponen la placa en el origen («si no hay placa, el diagrama empieza en
  fuerza cero») y el de usuario se dibuja en los mismos ejes; la ayuda pide «la primera distancia 0 y
  la última la longitud del bulón». Fuera de la tabla, capacidad nula **[SIN FUENTE]**.
- **Modo de fallo en un empate** **[SIN FUENTE]**: rotura, luego arrancamiento, luego stripping (con
  los valores por defecto del anclado, T = P = A = 100, se dice rotura). En E con eficiencia y sin
  corte la fuerza es nula y se dice el modo del diagrama (las ayudas solo dicen cuándo es
  «compresión»: F, con eficiencia y sin corte).
- **Bloque estable**: no tiene ŝ ni modo de deformación; recibe la tracción entera en la dirección
  del bulón (eficiencia 1). Su FS es infinito con cualquier fuerza pasiva (006).
- **Bulón activo y dirección de movimiento** **[SIN FUENTE]**: la eficiencia y el modo necesitan ŝ, y
  un bulón activo cambia ŝ. Sin iterar: ŝ es el de `sliding_direction` (006, RF-23) con las fuerzas
  activas sin los bulones; luego la 006 calcula con los bulones activos dentro. Las ayudas no dicen
  qué hacen los programas; el manual de verificación solo prueba bulones pasivos.
- **Clasificación por la normal, no por índices**: la junta de salida es de deslizamiento si ŝ está
  en su plano; así no hay que casar la numeración de las caras de la 004 (con caras libres) con la
  que recibe la 006 (solo juntas).
- **Entrada por una cara libre y salida por una junta** (ayuda de taludes, «Bolt Implementation»: el
  bulón tiene que empezar en la cara libre y acabar más allá de una junta): las caras las dice el tipo
  de cada semiespacio de la 004 (`FaceKind.FREE` y `FaceKind.JOINT`; las caras expuestas de un frente
  de túnel las marca el programa como libres). Una boquilla dentro del bloque a menos de 10⁻⁶ · L de
  la cara cuenta como en la cara.
- **Gunita (era duda abierta)**: el perímetro de corte de cada cara con gunita es la suma de sus
  aristas con caras de junta (`edge_length` de la 004): en el talud son las trazas de las juntas 1 y 2
  en la cara (la ayuda) y la de una grieta de tracción si llegara a la cara; las aristas con otra cara
  libre (la cresta) o entre tramos con gunita no se cortan. Con varias caras, la ayuda de túneles suma
  «las capacidades de cada tramo»: aquí cada tramo con sus aristas de junta **[SIN FUENTE para qué
  aristas cuenta cada tramo]**. El espesor, la resistencia y el peso específico van por cara (varias
  capas en la sección).
- **Presión con dirección**: las ayudas de cuñas en taludes y de taludes dan a la presión de cada cara
  una dirección (trend y plunge; por defecto normal) y la de túneles siempre normal; la fuerza es
  p · A en esa dirección.
- **Coeficientes (RF-19)**: la 009 (blanda) divide los parámetros antes de llamar; cada modo es
  lineal en sus parámetros (F1 en B, F2 en T, F3 en P y B, el corte en su capacidad), así que equivale
  a dividir cada capacidad. El coeficiente de compresión de los programas no tiene capacidad sobre la
  que actuar en este modelo (la compresión da fuerza nula): es de la 009.
- **Validación cambiada**: la del manual de verificación tenía 11 FS en el borrador; tiene 18 (todos
  los de su tabla 2.1.5) y su geometría completa, reproducidos con un prototipo el 2026-12-07 a
  ±0,0001. El manual no dice dónde está el origen de la boquilla (−5, 0, 6,5); tomado en el pie de la
  cuña se reproducen las 18 filas, también el inyectado de 8 m, que depende de dónde corta la junta. La de túneles (§7) se mantiene. La gunita se valida con la cuenta de la ayuda y una cara
  cerrada; la presión con una cara cerrada y el caso de partida de túneles.
- **Requisitos nuevos**: RF-21 y RF-22 (datos malos con código, como las demás specs), y RF-20 dice la
  forma de los lotes (la propiedad por bulón o por bloque y bulón, para el probabilístico).

## Cambio 2026-12-17: el eje de «Linear» y el bulón que se acorta (RF-11, RF-12, RF-15, RF-23)

[DECIDIDO 2026-12-17, propietaria: el eje como argumento, con la vertical por defecto; eficiencia y fuerza
nulas para el bulón que se acorta con los tres métodos de eficiencia, y sin eficiencia como antes, porque
ese caso no se ha comprobado en el programa de referencia. **Corregido el 2026-12-20 para el modo F**, ya
comprobado: ver «Cambio 2026-12-20».] Petición de OGR InfraBlock del 2026-12-17
(`../../Promps/2026_12_17_infrablock_pide_coreblock_eficiencia_lineal_y_bulon_que_se_acorta.md`), su R01-18,
que responde también a la anomalía de la fórmula lineal del aviso de sostenimiento a OGR SupraBlock.

- **El eje de «Linear».** La fórmula de la ayuda, e = f / (f + g) con g = |(b̂ × ẑ) · ŝ|, está escrita en
  los ejes de la excavación del programa de túneles: su ẑ es el **eje del túnel**. El núcleo tomaba la
  vertical global, que solo coincide en un pozo. Con la malla del tutorial 03 del programa de túneles
  (variante `W08` de la revisión de OGR InfraBlock), las cuñas [3], [6] y [8] dan FS 2,484, 0,790 y 0,736
  con la vertical y 2,012, 0,473 y 0,620 con el eje del túnel, los tres de la referencia: con la vertical,
  del lado inseguro. La anomalía que se apuntó en «Decisiones» (g solo es la componente de ŝ normal a b̂
  para un bulón normal a ẑ) queda explicada: en un túnel los bulones radiales son normales a su eje.
- **El bulón que se acorta.** Con −b̂ · ŝ < 0 la cuña empuja el bulón hacia dentro. En una junta que se
  abre (A o C), «Cosine» y «Linear» ya daban eficiencia 0 (se recorta), pero la binaria daba 1 y el
  bulón contaba con toda su capacidad. En la variante `W11` (binaria, un bulón que se acorta y sale por una
  cara que se abre), FS 0,253 con el núcleo y 0,210 en la referencia, que le da fuerza nula.
- **RF-23** (ubicuo): EL SISTEMA dará eficiencia 0, fuerza 0 y modo de fallo compresión a todo bulón que
  no sea de fuerza simple, que se acorta (−b̂ · ŝ < −10⁻⁹) y cuya eficiencia se usa, con cualquiera de
  los tres métodos y cualquiera que sea la junta por la que sale; sin eficiencia, su fuerza sigue la
  tabla de RF-11.
- **El argumento.** `bolt_forces` gana `axis`, por nombre: el eje ẑ de «Linear» en ejes globales, (3,)
  para todos los bloques o (N, 3), no hace falta unitario; `None` (por defecto) es la vertical, el
  comportamiento de antes. Un eje nulo o no finito da su código (`VECTOR_ZERO`, `VECTOR_NOT_FINITE`).
  OGR InfraBlock le pasa el eje del túnel (en un pozo, la vertical). En taludes la ayuda no dice otro eje
  que la vertical: OGR SupraBlock no cambia.
- **Compatibilidad.** Sin `axis` todo da lo mismo salvo el bulón que se acorta con la eficiencia binaria en
  una junta que se abre, que pasa de la capacidad entera a cero (y su modo de fallo a compresión); con
  «Cosine» y «Linear» solo cambia su modo de fallo, a compresión. Es la corrección de un número del lado
  inseguro, sin cambio de interfaz: la versión sube Z.
- **Validación.** Aquí, la fórmula de la ayuda con el eje dado (una cuenta cerrada) y la regla 7 para
  `axis`; los FS de `W08` (a 1e-4) y de `W11` los comprueba OGR InfraBlock al fijar la versión, con su
  geometría y sus capturas.
- **Alternativas descartadas:**
  - Cambiar la vertical por |b̂ × ŝ| (lo que se dejó abierto en «Decisiones»): no reproduce la referencia;
    con el eje del túnel, la fórmula tal como está escrita da sus tres FS.
  - Que el núcleo deduzca el eje: no sabe qué es un túnel; el eje es un dato de la excavación.
  - Fuerza nula también sin eficiencia (lo que pedía OGR InfraBlock): no hay ningún caso de la referencia
    que lo diga, y cambiaría FS de modelos sin eficiencia. [Revocado el 2026-12-20 para el modo F: ya hay
    caso, ver «Cambio 2026-12-20». En A y C sigue descartado.]

## Cambio 2026-12-20: sin eficiencia, un bulón en el modo F no aplica fuerza (RF-11, RF-15)

[DECIDIDO 2026-12-20, propietaria: aprobado tal como se pide.] Petición de OGR SupraBlock del 2026-12-20
(`../../Promps/2026_12_20_suprablock_pide_coreblock_bulon_que_se_acorta_sin_eficiencia.md`), su R02-02,
prioridad crítica (FS del lado inseguro). OGR InfraBlock pedía lo mismo el 2026-12-17 (punto 2).

- **Lo que había.** RF-11 copiaba la tabla 1 de la ayuda de los programas de referencia: con la eficiencia
  y el corte apagados, la tracción entera a lo largo de b̂ en los modos E y F, aunque el bulón esté en un
  modo de corte. En F el bulón se acorta (−b̂ · ŝ < 0) y
  esa tracción tiene componente **a favor** del deslizamiento: el bulón empuja el bloque.
- **La evidencia.** El programa de referencia de rotura plana, medido a mano por OGR SupraBlock (notas del
  2026-12-20, revisión 02 de su carpeta de referencias): su verificación 2.2 (plano de 55°, W = 3311,32 kN,
  φ = 35°, c = 0) con un bulón de anclaje mecánico de 3000 kN, sin eficiencia ni corte. A 25° (modo D),
  FS 1,445 pasivo y 1,551 activo, los del núcleo. A 60° (modo F, 65° con ŝ), FS **0,49** pasivo y
  activo (motriz 2712,48 kN, resistente 1329,9 kN), los del bloque sin bulón; el núcleo daba 0,7247 y
  0,8124. El programa no hace lo que dice su ayuda; hace lo físico: un bulón de tracción que se acorta no
  tira. Con eficiencia el núcleo ya daba 0,4903.
- **La regla.** En F, sin corte, a un bulón que no es de fuerza simple de un bloque que se mueve: fuerza
  0 y modo de fallo compresión, se use o no la eficiencia (RF-11, RF-15). Con eficiencia ya era así
  (RF-12: e = 0 en F); solo cambia el caso sin eficiencia.
- **Lo que no cambia:** el modo E sin eficiencia (tracción entera, como la ayuda; no hay caso medido); el
  bulón que se acorta por una junta que se abre (A o C) sin eficiencia (tracción, RF-23; no hay caso); el
  corte; la eficiencia; el bulón de fuerza simple y el bloque que no se mueve. Si las pruebas a mano que
  quedan en la referencia (el modo E con el bulón normal al plano, la cuña con el bulón inclinado) dicen
  otra cosa, se cambia esta spec antes que el código.
- **Compatibilidad.** Sin cambio de interfaz: cambia la fuerza (a 0) y el modo de fallo (de la del
  diagrama a compresión) de los bulones en F sin eficiencia ni corte. Es la corrección de un FS del lado
  inseguro: la versión sube Z.
- **Validación.** La verificación 2.2 con su bulón a 25° y 60°, pasivo y activo, sin eficiencia ni corte:
  los cuatro FS y sus fuerzas motriz y resistente de las notas, con la geometría de una junta, `bolt_forces`
  y `block_equilibrium` (`tests/test_support_validation.py`). La captura del programa está pendiente en
  la revisión de OGR SupraBlock; si da otra cosa, se cambia esta spec.
- **Alternativas descartadas:**
  - Seguir la tabla 1 de la ayuda: el programa medido no la sigue, y deja un FS del lado inseguro.
  - Anular también el modo E sin eficiencia: no hay caso medido, y en E la tracción no empuja el bloque
    (es normal a ŝ). Se pedirá aparte si la referencia lo anula.
  - Anular también el bulón que se acorta en A o C sin eficiencia: no hay caso medido.

## Cambio 2026-12-23: el diagrama de un bulón y su intersección en el espacio (RF-24 a RF-26)

[PEDIDO 2026-12-20 por OGR InfraBlock (su R01-08, spec 011, decisión 60), en
`../../Promps/_completados/coreblock/2026_12_20_infrablock_pide_coreblock_diagrama_de_bulon.md`; blanda; puede tocar a OGR SupraBlock. Encargado por la propietaria el 2026-12-23: «Revisa los avisos […] que van referidos a CoreBlock, y realiza los
cambios necesarios para integrarlos».]

El cálculo ya era del núcleo (RF-8). Lo que se añade es su geometría, igual en un talud y en un túnel, sin Qt.

- **RF-24** (ubicuo): EL SISTEMA dará de N bulones con cabeza, final y propiedad de cálculo (`bolt_diagram`) los puntos
  del bulón donde se evalúa su diagrama (41 por defecto), la capacidad en cada uno, el modo de fallo de cada tramo y la
  dirección en que se levanta: perpendicular al bulón, en el plano que forma con el primero de tres ejes dados que no
  vaya a lo largo de él. Sus trazos (`strokes`), a la escala que dé el programa (m por kN): el diagrama y las dos
  líneas que lo cierran. CUANDO el bulón actúe a corte, el diagrama será constante, su fuerza; CUANDO actúe a
  compresión, el suyo, todo en ese modo **[SIN FUENTE]**.
- **RF-25** (ubicuo): EL SISTEMA dará de N bulones (`intersection_mark`) el punto a una longitud dada de la cabeza y la
  cruz de tres trazos que lo marca, a lo largo de tres ejes dados, de un 4 % del bulón por defecto **[SIN FUENTE]**.
- **RF-26** (ubicuo): EL SISTEMA dará el color de cada modo de fallo (`ogr_coreblock.colours.BOLT_FAILURE_COLOURS`), los
  que ya usaban los dos programas.

Decisiones del cambio:

- **La escala, del programa**: depende de qué bulones se dibujan juntos. Un quinto del bulón más largo para la mayor
  capacidad es lo que hace OGR InfraBlock, y así se dice en la ayuda de `strokes`.
- **El último punto, un millonésimo antes del final**: en el final el anclaje es nulo y la capacidad 0, y el diagrama de
  un bulón de anclaje mecánico es una línea horizontal.
- **Los ejes, por orden de preferencia** y no «el del túnel»: en un talud no hay tal eje.
- La leyenda de estos colores en la vista es de la spec 015 (RF-44).

Validación: el anclaje mecánico, horizontal a min(T, P, A); el Swellex, min(P + B·x, T, B·(L − x)) y sus dos cambios de
modo en x = (T − P)/B y x = L − T/B; la dirección y la cruz, por geometría plana.
