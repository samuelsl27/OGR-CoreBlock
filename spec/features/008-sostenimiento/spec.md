# Spec 008 — Sostenimiento: bulones, gunita y presión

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

Fase 4 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-006 Equilibrio de bloque rígido | este repositorio | **dura** | `006-equilibrio-de-bloque-rigido` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | este repositorio | blanda | `009-normas-de-diseno` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): I-009, S-009.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia sostienen los bloques con el mismo catálogo: siete tipos de bulón
(fuerza simple, anclado mecánicamente, inyectado, cable, split set, swellex y definido por el
usuario), gunita y presión de sostenimiento (análisis de interfaz, `../../SupraBlock/Referencias/`
capturas 091–105, y `../../InfraBlock/Referencias/` `03`; ayudas de teoría de bulones y de la
fuerza de la gunita). La capacidad de un bulón depende de dónde corta el plano de la junta a lo
largo de él (su diagrama de fuerza: rotura de la barra, arrancamiento del tramo anclado y
«stripping», la cuña que se lleva la placa y el tramo adherido de su lado), de su orientación
respecto al movimiento (eficiencia) y de si se cuenta su resistencia al corte.

El núcleo calcula, para un bulón (segmento con su propiedad) y un bloque (spec 004) con su dirección
de deslizamiento (spec 006): las longitudes a cada lado del plano, la capacidad, el modo de
deformación y de fallo, la fuerza aplicada y su dirección; para la gunita, su capacidad a corte y su
peso; y para la presión, su fuerza. Cómo se colocan los bulones (patrones, puntuales, sobre qué
cara) es de cada programa.

Fuentes: Windsor (1996), modos de deformación de un bulón que cruza una junta; Hoek y Bray (1981) y
Wyllie y Mah (2004), sostenimiento en el equilibrio de bloques; Hoek, Kaiser y Bawden (1995),
*Support of Underground Excavations in Hard Rock*, para capacidades de bulones y gunita. La
estimación de la resistencia a corte de la gunita (0,2·√f'c MPa) es la simplificada de la norma
canadiense CSA A23.3 [por comprobar].

## Usuarios / actores

- OGR SupraBlock (bulones en la cara del talud y en la superior, gunita en la cara del talud) y OGR
  InfraBlock (bulones de perímetro y de frente, gunita y presión por tramos de la sección).
- La spec 006, que recibe las fuerzas activas o pasivas; la 009, que factoriza las capacidades; la
  016, que edita las propiedades; la 015, que dibuja bulones y diagramas.

## Historias de usuario

- H1: Como programa quiero la fuerza que aplica cada bulón a un bloque, su dirección y si es activa
  o pasiva, para el equilibrio.
- H2: Como geotécnico quiero saber por qué modo falla cada bulón (arrancamiento, rotura, stripping,
  corte, compresión) para mejorar el diseño.
- H3: Como geotécnico quiero el diagrama de capacidad a lo largo del bulón para elegir su longitud.
- H4: Como programa quiero la capacidad y el peso de la gunita sobre la cara expuesta del bloque.
- H5: Como programa quiero la fuerza de una presión de sostenimiento sobre las caras expuestas.

## Requisitos funcionales (EARS)

Geometría del bulón:

- **RF-1** (ubicuo): EL SISTEMA dará, para un bulón (punto de boquilla, dirección y longitud) y un
  bloque, si entra por una cara libre y sale por una cara de junta; la longitud dentro del bloque Lw
  (de la cara libre a la junta) y la anclada fuera La (de la junta al final del bulón).
- **RF-2** (no deseado): SI el bulón no atraviesa el bloque hasta una junta o La = 0, ENTONCES EL
  SISTEMA le dará capacidad nula y el motivo.

Capacidad a tracción por tipo (diagrama de fuerza a lo largo del bulón):

- **RF-3** (ubicuo): EL SISTEMA dará para «Simple bolt force» una fuerza fija F en la dirección del
  bulón, sin eficiencia ni corte, donde quiera que corte la junta.
- **RF-4** (ubicuo): EL SISTEMA dará para el anclado mecánicamente una capacidad constante igual a
  la menor de tracción de la barra T, placa P y anclaje A.
- **RF-5** (ubicuo): EL SISTEMA dará para el inyectado la menor de arrancamiento B · La, tracción T
  y stripping P + B · Lw, con B la adherencia por metro y la longitud adherida (en porcentaje o en
  metros, medida desde el final del bulón) recortando La y Lw.
- **RF-6** (ubicuo): EL SISTEMA tratará el cable, el split set y el swellex como el inyectado con la
  adherencia en toda la longitud (100 %), con placa que puede ser cero.
- **RF-7** (ubicuo): EL SISTEMA dará para el definido por el usuario la capacidad que diga su
  función distancia–capacidad (tabla de puntos interpolada linealmente) en el punto en que la junta
  corta el bulón, y el modo de fallo «definido por el usuario».
- **RF-8** (ubicuo): EL SISTEMA dará el diagrama de fuerza de cada propiedad muestreado a lo largo
  de una longitud dada, con el modo que gobierna en cada tramo.
- **RF-9** (ubicuo): EL SISTEMA dará los valores por defecto del programa de referencia de taludes
  (kN): anclado T = P = A = 100; inyectado T = 240; cable T = 200, P = 100, B = 340 kN/m; split set
  y swellex T = 100 [NECESITA ACLARACIÓN: los que faltan].

Fuerza aplicada:

- **RF-10** (ubicuo): EL SISTEMA clasificará el modo de deformación del bulón al cruzar la junta en
  uno de los seis de Windsor (1996), según la junta sea de deslizamiento o de apertura y el ángulo
  entre el bulón y la dirección de movimiento.
- **RF-11** (ubicuo): EL SISTEMA aplicará la tabla de fuerza de los programas de referencia: en los
  modos A–C, tracción (multiplicada por la eficiencia si se usa); en D, corte si se usa la
  resistencia al corte y si no tracción (por la eficiencia si se usa); en E y F, corte si se usa,
  tracción si no se usan ni corte ni eficiencia, y cero si solo se usa la eficiencia.
- **RF-12** (ubicuo): EL SISTEMA dará la eficiencia por orientación con «Cosine Tension/Shear»
  e = b̂ · ŝ y con «Linear Tension/Shear» f = b̂ · ŝ, g = |(b̂ × ẑ) · ŝ|, e = f / (f + g), con b̂ la
  dirección del bulón, ŝ la de deslizamiento y ẑ = (0, 0, 1); e = 0 en los modos E y F; e = 1 si
  no se usa.
- **RF-13** (ubicuo): EL SISTEMA aplicará la tracción en la dirección del bulón y el corte en la
  dirección opuesta a la de deslizamiento, nunca los dos a la vez, y la eficiencia solo a la
  tracción.
- **RF-14** (ubicuo): EL SISTEMA marcará cada bulón como activo o pasivo según su propiedad y dará
  la suma de las fuerzas de cada clase para la spec 006 (todas por el centro de gravedad).
- **RF-15** (ubicuo): EL SISTEMA dará por bulón: Lw, La, capacidad, eficiencia, modo de deformación,
  modo de fallo (arrancamiento, tracción, stripping, corte, compresión o definido por el usuario) y
  fuerza aplicada.

Gunita y presión:

- **RF-16** (ubicuo): EL SISTEMA dará la capacidad de la gunita sobre la cara expuesta de un bloque
  como el perímetro de corte (aristas de la cara expuesta compartidas con caras de junta) por el
  espesor y por la resistencia a corte, en la dirección normal a la cara y hacia la roca; con varias
  caras expuestas, la suma vectorial por cara; siempre pasiva.
- **RF-17** (ubicuo): EL SISTEMA dará el peso de la gunita, γ_g · espesor · área expuesta, para la
  resultante activa (por defecto: espesor 0,1 m, resistencia 1000 kPa, γ_g 26 kN/m³).
- **RF-18** (ubicuo): EL SISTEMA dará la fuerza de una presión de sostenimiento p sobre las caras
  expuestas, Σ p · Aₖ · (−nₖ,ext), activa o pasiva según se declare.

Coeficientes y lotes:

- **RF-19** (opcional): DONDE haya una norma de diseño (spec 009), EL SISTEMA dividirá cada
  capacidad por su coeficiente de anclaje (tracción y placa, corte, compresión, adherencia) antes de
  RF-4 a RF-7 y RF-11.
- **RF-20** (ubicuo): EL SISTEMA aceptará lotes de N bloques con M bulones y devolverá las fuerzas
  como arrays N × M y las sumas como N × 3.

## Requisitos no funcionales

- **Validación numérica**:
  - Ejemplo del manual de teoría de túneles (§7): bulón vertical de 10 t, «Cosine», e = 0,7071,
    fuerza 7,071 t; FS 0,933 con la spec 006.
  - Manual de verificación del programa de referencia de cuñas en taludes, «Bolt Model
    Verification» (`../../SupraBlock/Referencias/Ejemplos/`): anclado mecánicamente FS 1,014 /
    1,006 (con eficiencia) / 0,990 (con corte); inyectado 100 % 1,050 / 1,030; inyectado de 8 m
    1,014 / 1,006; cable 1,023; ±0,001, con su geometría y su bulón puntual.
  - Diagramas de fuerza: soluciones cerradas de las ecuaciones de RF-5 en los tres tramos (con
    P < T y P > T, que suprime el stripping).
  - Gunita: ejemplo de la ayuda del programa de taludes: trazas 10 + 12 m, 0,1 m, 100 t/m² →
    220 t.
  - Presión: una cara plana de área A con p → |F| = p · A normal a ella.
- **Rendimiento**: 10⁴ muestras × 20 bulones en menos de 0,5 s.

## UX

No toca la interfaz (el diálogo es de la spec 016). Nombres fijados para los dos programas:
«Simple bolt force» / «Fuerza simple», «Mechanically anchored» / «Anclado mecánicamente», «Grouted
dowel» / «Bulón inyectado», «Cable bolt» / «Cable», «Split set», «Swellex», «User-defined» /
«Definido por el usuario», «Tensile capacity» / «Capacidad a tracción», «Plate capacity» /
«Capacidad de la placa», «Bond strength» / «Adherencia», «Pullout» / «Arrancamiento», «Stripping»,
«Bolt orientation efficiency» / «Eficiencia por orientación», «Shotcrete» / «Gunita».

## Casos límite

- Bulón que corta dos juntas del bloque, o que sale por la cara libre sin cruzar junta.
- Bulón paralelo a la junta (corte puro) o a la dirección de deslizamiento (tracción pura).
- Bloque que cae (no hay junta de deslizamiento: todas son de apertura).
- Adherida de 0 % (inyectado sin adherencia) y placa nula.
- Función de usuario con distancias no crecientes o fuera de la longitud del bulón.

## Fuera de alcance

- Patrones de bulones, bulones puntuales, optimización del patrón y colocación sobre caras: cada
  programa.
- Modos de fallo de la gunita distintos del corte directo (flexión, pérdida de adherencia).
- El bulón como par de fuerzas en el vuelco (OGR SupraBlock).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] La tabla del manual de verificación de bulones y el ejemplo de túneles dentro de tolerancia.
- [ ] Toda opción (eficiencia, corte, activo/pasivo, adherida) con el test que demuestra que mueve
      el número (regla 7).

## Dudas abiertas

- [NECESITA ACLARACIÓN: los límites angulares entre los seis modos de Windsor (1996) no están en el
  texto de las ayudas (solo en una figura); hace falta la fuente.]
- [NECESITA ACLARACIÓN: el programa de túneles menciona tres métodos de eficiencia y el de taludes
  dos; ¿cuál es el tercero y entra?]
- [NECESITA ACLARACIÓN: valores por defecto de adherencia del inyectado, split set y swellex, y de
  la placa (capturas 094, 098, 099 del análisis de taludes).]
- [NECESITA ACLARACIÓN: ¿en la función de usuario la distancia se mide desde la boquilla o desde el
  final del bulón?]
- [NECESITA ACLARACIÓN: perímetro de corte de la gunita en el talud: la ayuda suma las trazas de las
  dos juntas en la cara del talud; ¿coincide con «aristas de la cara expuesta compartidas con caras
  de junta» cuando hay grieta de tracción (su traza en la cara del talud)?]
