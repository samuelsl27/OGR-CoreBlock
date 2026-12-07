# Spec 013 — Escalado de bloques

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas). Las decisiones de la reevaluación están al final, con su
> evidencia, para su revisión; las que no tienen fuente están marcadas **[SIN FUENTE]**.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): I-010, S-015. Blanda: S-004 (RF-9, cuñas de encaje) (roadmap de
Block; coincide con esta tabla).

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra C-004, hecha —`block`, `cut`,
`trace_lengths`, `apex_height`, `extent`, `segment_crossing`, `BlockLayout` y `FaceKind`, los códigos
de `Code` hasta el 104 y sus decisiones sobre el bloque máximo (RF-14) y las cuñas de encaje (RF-22),
que retiró aquí—; la documentación de los programas de referencia en `../../SupraBlock/Referencias/`
y `../../InfraBlock/Referencias/`: las ayudas de «Scale Block» del programa de taludes, de «Scale
Wedge» del de cuñas en taludes, de «Scale Wedges», «Scaling Wedges Overview», «Joint Structure
Continuity», «Wedge Information» y «Advanced Location Dependent Scaling» del de túneles, su tutorial
2 («Scaling Wedges»), el tutorial de la versión 4 del de cuñas en taludes («Wedge Size Tutorial»),
los manuales de teoría de cuñas con junta basal (§5, cuñas de encaje) y de persistencia, el manual de
teoría de túneles (§7 y §9), las notas de sesión y las capturas 122 del de taludes y 084 del de
túneles; y los manuales de verificación de los cuatro programas de taludes, que no traen ningún caso
escalado). C-004 está hecha (`spec/completed/`, «Hecho» en el roadmap).

## Contexto y objetivo

La teoría de bloques da el bloque **máximo** que pueden formar unas juntas con una superficie libre:
el de juntas infinitamente persistentes colocadas en la posición más desfavorable. En la realidad
las juntas son finitas y los bloques observados son menores; por eso los programas de referencia
permiten **escalar** el bloque hasta que un parámetro no pase de un valor observado: la longitud de
traza de cada junta, su persistencia máxima, el volumen, el peso, el área de la cara expuesta, la
altura de vértice o la longitud fuera del plano. Con varios límites gobierna el que da el bloque más
pequeño, y el resultado dice por qué parámetro se escaló y con qué factor (de 0 a 1; 1 es el bloque
máximo). El de túneles añade la continuidad de cada junta como propiedad: infinita, por persistencia
o por longitud de traza, que actúa como un límite más.

Esta spec fija en el núcleo las medidas que se limitan y el escalado, comunes a talud y túnel. El
bloque máximo lo construye cada programa con las piezas de la spec 004 (S-004 RF-2, I-005 RF-2), y
dónde se coloca el bloque escalado (el centro del escalado) también: el núcleo escala respecto al
centro que se le da.

Fuentes: el tutorial de tamaño de cuña del programa de cuñas en taludes («todas las dimensiones
lineales se escalan por el mismo factor»; «el menor cociente entre la dimensión pedida y la
original»); las ayudas de escalado de los tres programas (gobierna el bloque más pequeño); la
geometría de la homotecia.

## Usuarios / actores

- OGR SupraBlock (cuña y plana: trazas en la cara del talud y la superior, persistencia, volumen,
  peso; cuñas de encaje) y OGR InfraBlock (cuñas de perímetro y de frente; los siete parámetros; la
  continuidad de cada junta; la posición del bloque escalado sobre la sección).
- El probabilístico (spec 010), que muestrea persistencia o longitud de traza y escala cada muestra.

## Historias de usuario

- H1: Como programa quiero las medidas de un bloque que el usuario puede limitar.
- H2: Como geotécnico quiero limitar el bloque a la longitud de traza que veo en campo y obtener el
  bloque escalado.
- H3: Como geotécnico quiero dar varios límites a la vez y saber cuál gobernó y con qué factor.
- H4: Como programa quiero escalar 10 000 bloques muestreados en una llamada.

## Requisitos funcionales (EARS)

Unidades internas (spec 012): longitudes en m, áreas en m², volumen en m³, peso en kN, peso
específico en kN/m³; el factor no tiene unidad. Bloques, semiespacios, tipos y partes como en la
spec 004.

Medidas:

- **RF-1** (ubicuo): EL SISTEMA medirá en un bloque (también compuesto): la longitud de traza de
  cada semiespacio sobre las caras libres (la mayor de ellas o su suma, según pida el programa), la
  persistencia de cada semiespacio, el volumen, el peso (volumen por peso específico), el área de la
  cara expuesta (la suma de sus caras libres), la altura de vértice sobre los planos de sus caras
  libres y la longitud en una dirección dada, con las definiciones de la spec 004.

Escalado:

- **RF-2** (ubicuo): EL SISTEMA escalará un bloque con un factor s ∈ (0, 1] respecto a un centro c
  dado llevando cada semiespacio que se mueve, n · x ≤ d, a n · x ≤ n · c + s (d − n · c), y dejando
  los demás como están. Por defecto se mueven las juntas. Cuando el plano de cada semiespacio que no
  se mueve pasa por c, el resultado es el homotético del bloque de razón s y centro c: todas sus
  dimensiones lineales se multiplican por s.
- **RF-3** (no deseado): SI el centro no es finito o no está en todos los semiespacios que se mueven
  (a la tolerancia de la spec 004), o el factor no está en (0, 1], ENTONCES EL SISTEMA dará al caso
  su código sin detener el lote.
- **RF-4** (ubicuo): EL SISTEMA hallará, para un parámetro de RF-1 y un valor límite, el mayor s ∈
  (0, 1] para el que el parámetro del bloque escalado no pasa del límite: s = 1 si el bloque máximo
  ya cumple; un parámetro que vale 0 en el bloque máximo no gobierna nunca.
- **RF-5** (ubicuo): EL SISTEMA aplicará, con varios límites, el menor de los s de RF-4 y dirá qué
  parámetro gobernó y, si es una traza o una persistencia, de qué semiespacio; en un empate, el
  primero en este orden: trazas por semiespacio, persistencias por semiespacio, volumen, peso, área
  expuesta, altura de vértice y longitud.
- **RF-6** (ubicuo): EL SISTEMA devolverá el factor s, el parámetro que gobernó (ninguno si s = 1), los
  semiespacios del bloque escalado y las medidas de RF-1 del bloque escalado.
- **RF-7** (ubicuo): EL SISTEMA aceptará límites de traza y de persistencia por semiespacio (la
  continuidad de cada junta, que el programa toma de su propiedad) y un límite de volumen, de peso,
  de área expuesta, de altura de vértice y de longitud por bloque; un límite ausente no actúa.
- **RF-8** (no deseado): SI un límite dado no es positivo, o se limita el peso sin un peso específico
  válido o la longitud sin una dirección válida, ENTONCES EL SISTEMA dará al caso su código.

Cuñas de encaje (desde la spec 004, que retiró su RF-22):

- **RF-9** (opcional): DONDE un programa pida reducir una cuña de encaje (la que no llega a la
  cresta: S-004, RF-7), EL SISTEMA dará el mayor s ∈ (0, 1] para el que el bloque escalado de RF-2
  con el centro dado toca una recta dada (la cresta), y dirá si no hay ninguno.

Lotes:

- **RF-10** (ubicuo): EL SISTEMA medirá y escalará N bloques con N juegos de centros y de límites (las
  muestras del probabilístico) y devolverá todo como arrays de N; un caso inválido tendrá su código y
  NaN sin cambiar los demás.

## Requisitos no funcionales

- **Validación numérica**:
  - Homotecia con las caras que no se mueven por el centro: volumen × s³, áreas × s², trazas,
    persistencias, alturas y longitudes × s, a 1e-12 relativo; límite de volumen V* → s = (V*/V)^(1/3),
    y el de cada parámetro lineal, el cociente límite/actual (tutorial de tamaño de cuña del programa
    de cuñas en taludes).
  - Monotonía, con el centro en la cara libre y una cara fija que no pasa por él (escalado no
    homotético), en 100 bloques aleatorios: el volumen, el peso, el área expuesta, la altura de
    vértice, la longitud y las medidas de las caras quietas crecen con s (los bloques están encajados).
    La traza y la persistencia de una junta que se mueve **no** siempre crecen (en unos 60 de 300
    bloques la traza decrece en algún tramo: la cara fija se queda parte de la cara libre); RF-4 da
    entonces el mayor s que cumple, comprobado contra una rejilla fina.
  - Bloque plano por defecto del programa de taludes (talud 65/185 de 15 m, cara superior horizontal,
    plano de rotura 30/185 que sale a 7,5 m de la cresta, 25 m de longitud): persistencia del plano
    de rotura 27,67 m, volumen 555,5 m³, peso 14 443,1 kN con 26 kN/m³ (notas de sesión y captura
    122), a media unidad de la última cifra.
  - Manual de teoría de túneles, §9: túnel cuadrado de 5 m, juntas 45/180, 45/060, 45/300, cuña de
    techo de tamaño máximo: volumen 5,208 m³, área de cada junta 5,103 m² (el §7, 3,375 m³, ya está en
    la spec 004), a media unidad de la última cifra.
  - Cuña de encaje: cubo unidad escalado respecto a un punto exterior frente a una recta, s a mano.
- **Rendimiento**: 10⁴ bloques escalados con dos límites (homotéticos) en menos de 2 s.

## UX

No toca la interfaz (el diálogo lo hace cada programa). Nombres fijados: «Scale block» / «Escalar
bloque», «Trace length» / «Longitud de traza», «Maximum persistence» / «Persistencia máxima»,
«Volume» / «Volumen», «Weight» / «Peso», «Face area» / «Área de la cara», «Apex height» / «Altura
de vértice», «Out-of-plane length» / «Longitud fuera del plano», «Scaled by» / «Escalado por»,
«Scaling parameter» / «Factor de escala», «Maximize» / «Bloque máximo» (deshace el escalado: s = 1).

## Casos límite

- Cara libre no plana (bóveda del túnel) o un plano fijo que no pasa por el centro (berma, grieta,
  truncamiento): el escalado no es una homotecia; RF-2 lo sigue definiendo y RF-4 lo resuelve con un
  barrido de factores y una bisección, porque la traza o la persistencia de una junta pueden no crecer
  con s.
- Límite mayor que el parámetro del bloque máximo: s = 1, sin escalar, sin parámetro que gobierne.
- Parámetro nulo en el bloque máximo (una junta sin traza): no gobierna.
- Prisma (dos juntas de igual rumbo) cuya longitud la fija otra cara: el escalado no la cambia si
  esa cara no se mueve.
- Varios límites que dan el mismo s: el primero del orden de RF-5.
- Un límite tan pequeño que s → 0: s es el que da, sin mínimo.
- Bloque máximo inválido (infinito, vacío): el código de la spec 004.
- Cuña de encaje con el centro dentro de ella o sobre la recta: no la toca nunca (RF-9 lo dice).
- Lote vacío: resultados vacíos.

## Fuera de alcance

- El **bloque máximo** de un código frente a una superficie libre (era RF-1 y RF-2): lo construye cada
  programa (S-004 RF-2, I-005 RF-2), como decidió la spec 004.
- La **posición** del bloque escalado (el centro): la elige cada programa; el de túneles la busca
  sobre la sección (la de mayor volumen, I-010), incluido el escalado dependiente de la posición.
- El análisis de persistencia por celdas y el diseño de bancos (OGR SupraBlock).
- El tamaño mínimo de cuña (peso y ángulo de vértice mínimos) como filtro de cada programa.
- La longitud del túnel (I-010).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Identidades de la homotecia y casos del programa de taludes y del manual de túneles dentro de
      tolerancia, con la fuente.
- [x] Cada parámetro de escala con un test que demuestra que gobierna cuando es el más restrictivo.

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Bloque máximo (eran RF-1 y RF-2): fuera de esta spec.** La regla escrita («cada junta en la
  posición extrema en que aún corta la superficie libre») ya la descartó la spec 004 porque no
  reproduce el §7 del manual de túneles; Goodman y Shi (1985, cap. 8) sigue sin estar en
  `../Referencias/`. Lo que sí reproduce los dos ejemplos del manual (§7, 3,375 m³; §9, 5,208 m³ y
  5,103 m²) es «la mayor cara expuesta que cabe en la cara libre», que depende de la sección del túnel
  o de la geometría del talud: es de cada programa (S-004 RF-2, I-005 RF-2). El §9 entra aquí como
  validación de las medidas (RF-1).
- **Qué es escalar (era duda abierta: el centro de la homotecia)**: el tutorial de tamaño de cuña del
  programa de cuñas en taludes dice que «todas las dimensiones lineales de la cuña se escalan por el
  mismo factor» y que, con varios valores, se usa «el menor cociente entre la dimensión escalada y la
  original»: es una homotecia. Su centro no lo dice ninguna referencia; las coordenadas de sus vértices
  tienen el origen en el vértice inferior de la cara del talud, pero escalar respecto a él bajaría la
  cara superior dentro de la roca. Para que el bloque escalado siga siendo un bloque del talud las
  caras libres no deben moverse, y eso pasa si el centro está en todas ellas (en la cresta, en una
  cuña de talud). El de túneles coloca la cuña escalada donde tiene más volumen, con un proceso
  iterativo («What Determines the Position of the Scaled Wedges?»). Por eso RF-2 escala respecto al
  centro que da el programa, moviendo los semiespacios que se mueven (por defecto, las juntas) y
  dejando quietos los demás: con las caras quietas por el centro es la homotecia del tutorial; con una
  bóveda, una berma o una grieta, sigue definido.
- **Qué se mueve**: un argumento por semiespacio, por defecto las juntas (`FaceKind.JOINT`). El
  programa decide, por ejemplo, si los planos laterales de una rotura plana se acortan con el bloque
  **[SIN FUENTE]**: ninguna referencia dice si la longitud del talud se escala en una rotura plana.
- **«Maximize» (era duda abierta)**: en el programa de túneles el botón **Maximize** borra todos los
  valores de escala y devuelve las cuñas a su tamaño máximo (ayuda «Scale Wedges»): deshace el
  escalado (s = 1), no calcula otro bloque.
- **Traza en el talud (era duda abierta)**: las ayudas de taludes toman la mayor de las trazas de la
  junta en la cara del talud y en la superior; la de túneles, la suma a lo largo de la excavación.
  RF-1 da las dos (como la spec 004) y el programa elige; con la homotecia el factor es el mismo.
- **Parámetro nulo (RF-9 anterior)**: un parámetro que vale 0 en el bloque máximo (una junta que no
  corta las caras libres) siempre cumple el límite: no gobierna, en vez de rechazarse.
- **Continuidad de las juntas (RF-8 anterior)**: es un límite de traza o de persistencia por junta que
  el programa saca de la propiedad de la junta (ayuda «Joint Structure Continuity»); el núcleo recibe
  los límites por semiespacio (RF-7), sin un tipo nuevo de propiedad.
- **Cuñas de encaje (RF-11 anterior, ahora RF-9)**: el manual de teoría de cuñas con junta basal, §5,
  dice que sin la opción la cuña «se escala hacia abajo hasta que corta la cresta». Con el centro
  dentro de la cuña los bloques escalados están encajados (cada uno dentro del anterior) y nunca tocan
  una recta que el máximo no toca; con el centro en la cresta tampoco (la recta es invariante). La
  reducción solo es posible con un centro fuera de la cuña, que ninguna referencia fija y que los
  archivos de ejemplo de cuñas con junta basal (no están en `../Referencias/`) dirían. El núcleo da la
  operación para un centro cualquiera y dice si no hay solución; el centro lo elige S-004 cuando tenga
  esos ejemplos **[SIN FUENTE]**.
- **Casos de validación nuevos**: el bloque plano por defecto del programa de taludes se reconstruye
  exactamente con los datos de sus notas (555,5 m³ = 22,22 m² × 25 m; 27,67 m es la diagonal del plano
  de rotura de 11,85 m × 25 m); el §9 del manual de túneles da un segundo bloque máximo. No hay ningún
  caso escalado con números en los manuales ni en las capturas: la validación del escalado es la
  homotecia (solución cerrada) y las reglas de las ayudas.
- **El factor del programa de túneles** («Scaling Parameter», de 0 a 1, «el tamaño de la cuña escalada
  relativo al máximo»): se toma como el factor lineal s de la homotecia, el mismo del tutorial de
  cuñas en taludes **[SIN FUENTE]** para el de túneles: su ayuda no dice si es lineal.

## Dudas abiertas

Ninguna. Las decisiones marcadas **[SIN FUENTE]** quedan para la revisión de la propietaria.
