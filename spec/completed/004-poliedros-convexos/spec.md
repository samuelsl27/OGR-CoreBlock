# Spec 004 — Poliedros convexos y teoría de bloques

> Estado: **completada** (2026-12-06). Aprobada el mismo día, junto con su plan y sus tareas; RF-22
> retirado a la spec 013 el mismo día. Las decisiones de la reevaluación están al final.
>
> Cambio del 2026-12-08 (RF-23 y RF-24 nuevos: bloques compuestos de muchas partes, a petición de
> OGR InfraBlock): **hecho** (2026-12-08), validado con la suite (`tasks.md`, «Validación del
> cambio (2026-12-08, T24)»). Publicado en la `v0.1.2` (2026-12-08), con las suites de los dos programas en verde.
>
> Cambio del 2026-12-20 (RF-15 y RF-16 cambiados, RF-17 ampliado: partes finas, a petición de OGR InfraBlock, su
> R01-03): **implementado** el mismo día (T25 y T26) y publicado en la `v0.1.23` (PR #84 y #85).
>
> Cambio del 2026-12-23 (RF-25 nuevo y RF-23 precisado: el coste de una llamada con pocas filas, a petición de OGR
> InfraBlock): **implementado** el mismo día (T27), sin publicar.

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
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-006, C-007, C-008, C-013, C-015, I-005, I-006, S-004 y, desde el
2026-12-06 (roadmap de Block), S-005.

Última reevaluación: 2026-12-06 (`/sdd-clarify` contra las specs 002 y 003 terminadas y su código,
las specs de este repositorio que la usan (006, 007, 008, 013, 015), las de OGR SupraBlock (S-004,
S-015) y OGR InfraBlock (I-005, I-006, I-010), el roadmap de Block y la documentación de
`../Referencias/`, `../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`; las dudas,
resueltas por la propietaria el mismo día: ver «Decisiones de la reevaluación»). C-002 estaba hecha
ese día (PR #2).

Última reevaluación: 2026-12-20, para el cambio del mismo día (contra `_hull.convex_part`, `blocktheory._cone`,
`block`, `block_measures` y `scale_block` en la `v0.1.21`; los casos de OGR InfraBlock de su R01-03 y cómo los rodea,
`core/wedges/solid.py`, decisión 17 de su spec 005). C-002 sigue hecha; dependencias sin cambio.

## Contexto y objetivo

Una cuña de talud y una cuña de túnel son el mismo objeto: el trozo de roca que limitan unas juntas
y una o varias caras libres (la cara del talud y la superior; el contorno de la excavación). Los dos
programas de referencia lo calculan con la teoría de bloques de Goodman y Shi (1985), como dice el
manual de teoría de cada uno, y ORWA lo hace con casos especiales del tetraedro que conviene no
copiar (su análisis: «la berma y la grieta se resuelven con casos especiales en vez de un recorte
general de poliedros»).

Esta spec da al núcleo un **poliedro convexo definido como intersección de semiespacios**, su
recorte por planos, la **unión de partes convexas** que necesitan las cuñas de túnel y las bermas,
y todas las medidas que piden los resultados de los dos programas (volumen, área de cada cara,
longitudes de traza, persistencia, altura de vértice, centro de gravedad, ángulos entre trazas,
cruce de un segmento), con tolerancias explícitas y bloques degenerados tratados como tales; y los
**códigos de semiespacios** de la teoría de bloques con las pruebas de finitud y removibilidad. Lo
que es propio de un programa (la sección del túnel extruida y su partición en partes convexas, la
geometría del talud con grieta y berma, el bloque máximo de cada código) construye sus semiespacios
y llama aquí.

Fuentes: Goodman y Shi (1985), *Block Theory and Its Application to Rock Engineering*, cap. 5–9 (no
está en `../Referencias/`: sus teoremas se contrastan con Brady y Brown 2004, §9.2, que los
resume); Warburton (1981) para el bloque como poliedro (solo citado); Hoek y Bray (1981) para la
cuña tetraédrica, a través de Wyllie y Mah (2004).

## Usuarios / actores

- OGR SupraBlock (cuña tetraédrica y pentaédrica, junta basal, grieta de tracción, berma) y OGR
  InfraBlock (cuñas de perímetro y de frente, truncadas por la longitud del túnel o por superficies).
- Las specs 006 (equilibrio), 007 (agua sobre cada cara), 008 (longitud de bulón dentro del bloque),
  013 (escalado y bloque máximo) y 015 (vista 3D).

## Historias de usuario

- H1: Como programa quiero construir un bloque a partir de planos con su lado, y recibir sus
  vértices, aristas y caras, para calcularlo y dibujarlo.
- H2: Como programa quiero recortar un bloque por un plano (grieta, berma, plano de truncamiento,
  longitud del túnel) sin casos especiales.
- H3: Como programa quiero el volumen, el área de cada cara, las trazas de cada junta sobre las
  caras libres, la persistencia máxima, la altura de vértice y el centro de gravedad.
- H4: Como programa de túneles quiero, para cada código de semiespacios (000–111 con tres juntas),
  saber si el bloque es finito y removible antes de construirlo.
- H5: Como programa quiero que un bloque nulo, plano o infinito se diga, no que rompa el cálculo.
- H6: Como programa de túneles quiero dar una cuña que toca varios tramos de la sección como unión
  de partes convexas y recibir sus medidas como las de un solo bloque.
- H7: Como programa quiero saber por dónde entra y sale un bulón de un bloque, y el ángulo entre
  las trazas de dos juntas sobre una cara.

## Requisitos funcionales (EARS)

Construcción:

- **RF-1** (ubicuo): EL SISTEMA representará un bloque como la intersección de semiespacios
  {x : nᵢ · x ≤ dᵢ}, con nᵢ la normal exterior (de cualquier módulo no nulo) y dᵢ en metros, cada
  uno con una etiqueta de origen que conservan sus caras: su **tipo** (junta, cara libre, recorte o
  partición) y un **índice** que elige el programa (número de junta, tramo de la sección,
  superficie que recorta).
- **RF-2** (ubicuo): EL SISTEMA dará de un bloque acotado sus vértices, sus aristas (con las dos
  caras que las forman) y sus caras como polígonos planos convexos con los vértices en sentido
  antihorario vistos desde fuera, cada cara con su etiqueta de origen y su normal exterior unitaria.
  Con m semiespacios, en arrays de tamaño fijo: como mucho 2m − 4 vértices, 3m − 6 aristas y m − 1
  vértices por cara, con relleno (NaN en las coordenadas, −1 en los índices).
- **RF-3** (ubicuo): EL SISTEMA recortará un bloque por un plano conservando el lado que se indique,
  y el resultado será otro bloque con la cara nueva etiquetada (tipo «recorte» si no se dice otro).
- **RF-4** (ubicuo): EL SISTEMA marcará los semiespacios redundantes (los que no aportan cara de
  área no nula, también los que solo tocan el bloque en una arista o un vértice), sin perder su
  etiqueta.

Medidas:

- **RF-5** (ubicuo): EL SISTEMA dará el volumen, el centro de gravedad (de volumen) y, por cara, el
  área, el centroide y la normal exterior.
- **RF-6** (ubicuo): EL SISTEMA dará la longitud de traza de cada cara sobre cada otra: la longitud
  de su arista común (cero si no comparten arista); y, para un conjunto de caras dado, la **suma**
  de las trazas de cada cara sobre ese conjunto (la traza a lo largo de la excavación del programa
  de túneles) y la **mayor** de ellas (la mayor entre la cara del talud y la superior del programa
  de taludes).
- **RF-7** (ubicuo): EL SISTEMA dará la persistencia máxima de una cara: la mayor distancia entre
  dos de sus puntos (entre dos de sus vértices), definición común a los dos programas de
  referencia.
- **RF-8** (ubicuo): EL SISTEMA dará la altura de vértice respecto a un conjunto de planos (los de
  las caras libres que elija el programa): H = máx sobre los vértices v del bloque de
  (mín sobre los planos j de |nⱼ · v − dⱼ|), con el vértice que la da. Con una cara libre plana es
  la altura de la pirámide sobre ella. La altura de vértice del programa de túneles (la menor
  distancia, en el plano de la sección, del vértice al contorno de la excavación) es de I-005.
- **RF-9** (ubicuo): EL SISTEMA dará la extensión de un conjunto de puntos (los vértices del bloque
  o los de las caras que se elijan) en una dirección dada: máx − mín de su proyección sobre ella,
  para la «longitud z» y la «longitud fuera del plano» de una cuña de túnel.
- **RF-10** (retirado el 2026-12-06): el ángulo de vértice ya lo da la spec 002 (RF-16, ángulo entre
  la intersección de dos juntas y la tercera, validado con el Tutorial 01 de túneles: 79,11°).

Teoría de bloques:

- **RF-11** (ubicuo): EL SISTEMA codificará la posición de un bloque respecto a n juntas con un
  dígito por junta, la junta 1 la primera (el dígito más significativo), 0 para el semiespacio
  superior (U: el lado hacia el que apunta la normal de la spec 002, RF-4, que en una junta
  vertical es el de su dirección de buzamiento) y 1 para el inferior (L), como Brady y Brown (2004,
  §9.2) y el ejemplo ULL = 011 del manual de teoría del programa de referencia de túneles;
  enumerará los 2ⁿ códigos y dará los semiespacios de un código a partir de los planos de las
  juntas.
- **RF-12** (ubicuo): EL SISTEMA dará, para un código, la pirámide de juntas (JP) y dirá si es vacía
  (solo el vértice), con una dirección contenida en ella si no lo es.
- **RF-13** (ubicuo): EL SISTEMA dirá, para un código y una pirámide de excavación (EP) dada como
  conjunto de semiespacios por el origen, si el bloque es finito (JP ∩ EP es solo el origen) y si
  es removible (finito y con JP no vacía), con los teoremas de Goodman y Shi (1985) tal como los
  da Brady y Brown (2004, §9.2), y con un motivo cuando no lo es: «pirámide de juntas vacía»
  (bloque cónico, finito pero no removible) o «infinito».
- **RF-14** (retirado el 2026-12-06): el bloque máximo de un código frente a la superficie libre lo
  construye cada programa con las piezas de esta spec (I-005, RF-2; S-004, RF-2) y lo generaliza la
  spec 013 (RF-1) cuando haya fuente: Goodman y Shi (1985, cap. 8) no está en `../Referencias/`, y
  la regla «cada junta en la posición extrema que aún toca un conjunto finito de puntos» no sirve
  para una excavación extruida.

Robustez y lotes:

- **RF-15** (ubicuo): EL SISTEMA usará una tolerancia relativa al tamaño del bloque (10⁻⁹ por
  defecto, como argumento) para decidir si un punto está sobre un plano, si dos vértices coinciden
  y si una cara o un volumen son nulos, calculará en coordenadas relativas a un punto de referencia
  del propio bloque, y lo documentará.
- **RF-16** (no deseado): SI el bloque es vacío, de volumen nulo o plano, ENTONCES EL SISTEMA lo
  marcará como «degenerado» con su motivo (vacío o plano) y dará volumen y áreas cero, sin
  excepción.
- **RF-17** (no deseado): SI el conjunto de semiespacios no está acotado, ENTONCES EL SISTEMA lo
  marcará como «infinito» y dará una dirección en que no lo está.
- **RF-18** (ubicuo): EL SISTEMA aceptará lotes de N bloques con la misma etiqueta de origen por
  semiespacio y distintos valores (las muestras del probabilístico: normales y d de cada bloque) y
  devolverá las medidas escalares como arrays de N y la geometría completa en arrays de tamaño
  fijo (RF-2), con el mismo resultado en el lote que bloque a bloque.

Añadidos de la reevaluación (2026-12-06):

- **RF-19** (ubicuo): EL SISTEMA admitirá un **bloque compuesto**: la unión de partes convexas
  disjuntas que comparten la lista de semiespacios, cada parte con los que usa y su lado; las caras
  de tipo «partición» no son caras del bloque. Sus medidas serán las del conjunto: volúmenes
  sumados, centro de gravedad ponderado, áreas y trazas sumadas por semiespacio, persistencia,
  altura y extensión sobre todos los vértices; una parte vacía no aporta nada, y el bloque es
  degenerado solo si lo son todas.
- **RF-20** (ubicuo): EL SISTEMA dará el ángulo interior de una cara entre sus trazas con otras dos
  caras (en el vértice común), para los «ángulos entre trazas» de una cuña de talud (J1/J2,
  J1/cresta, J2/cresta).
- **RF-21** (ubicuo): EL SISTEMA dará, para un segmento y un bloque (también compuesto), si lo
  cruza, los parámetros y los puntos de entrada y de salida, la longitud dentro del bloque y las
  caras (semiespacios) por las que entra y sale, sin contar las de partición, para la longitud de
  un bulón dentro y fuera del bloque (spec 008).
- **RF-22** (retirado el 2026-12-06): la reducción de las cuñas de encaje (S-004, RF-7) es un
  escalado y pasa a la spec 013 (RF-11). Esta spec ya da lo que hace falta para **reconocer** una
  cuña de encaje: no tiene arista entre la cara del talud y la superior (RF-6) y la cresta no la
  cruza (RF-21).

## Requisitos no funcionales

- **Validación numérica** (cada caso en `tests/test_geometry_validation.py` con su fuente):

  | RF | Referencia | Tolerancia |
  |---|---|---|
  | RF-2, RF-5, RF-7 | Soluciones cerradas: cubo y tetraedro regular (volumen, áreas, centroide, persistencia); tetraedro trirrectángulo de aristas a, b, c (V = abc/6, centroide (a, b, c)/4, cara oblicua ½√(a²b² + b²c² + c²a²)) | 1e-12 relativo |
  | RF-3 | Cubo unidad centrado recortado por x + y + z ≤ 0: V = 1/2, cara nueva hexágono regular de área 3√3/4 | 1e-12 relativo |
  | RF-5, RF-8 | Manual de teoría del programa de referencia de túneles, §7: túnel cuadrado de 3 m, eje 000/00, juntas 45/000, 45/060, 45/300, cuña de techo de código 011 de tamaño máximo (el manual no imprime sus vértices: el test la coloca con su cara expuesta tan ancha como el techo, 3 m); volumen 3,375 m³, área de cada junta 5,5114 m², cara expuesta 3,90 m², altura de vértice 2,60 m | media unidad de la última cifra impresa |
  | RF-5, RF-8 | Pirámide sobre una cara libre plana (I-005, «Analítica»): V = A·h/3 con A el área de la base y h la altura de RF-8; tres juntas de igual buzamiento β separadas 120°: base equilátera y h = r · tan β | 1e-12 relativo |
  | RF-5 | ORWA, caso por defecto (J1 45/105, J2 70/235, cara superior 12/195, talud 65/185, H = 33 m: J1, J2 y el talud por el pie y la cara superior por el punto de J1 en la cresta a z = 33 m): volumen 8262,8 m³ y áreas de J1 y J2 1018,1 y 1026,0 m² (`../../SupraBlock/Referencias/Bibliografia/Otros_programas/ORWA/`, con las fórmulas de su informe) | ±0,05 |
  | RF-5, RF-6, RF-7, RF-20 | Manual de verificación de cuñas del programa de referencia de taludes (`../../SupraBlock/Referencias/Ejemplos/`), problemas 5, 6 y 7: volumen, áreas de las cuatro caras, longitud de la línea de intersección (traza de J1 sobre J2), longitudes de traza (la mayor sobre talud y cara superior), persistencias y ángulos entre trazas | una unidad de la última cifra impresa |
  | RF-11, RF-13 | Brady y Brown (2004), §9.2: dígitos 0 superior y 1 inferior por orden de junta; ejemplo de techo con juntas 30/90, 60/45, 20/330: solo la JP 101 es removible | exacto |
  | RF-11 | Manual de teoría de túneles, §7.2: la normal hacia dentro de la cuña ULL es +n de la junta 1 y −n de las juntas 2 y 3 (ya contrastado en la spec 002) | 1e-4 |
  | RF-15 | Invariancia a giros y a traslaciones de hasta 10 veces el tamaño del bloque | 1e-12 relativo |
  | RF-15 | Invariancia a una traslación de 10⁶ m (coordenadas UTM): volumen, áreas y longitudes a 1e-8 relativo al tamaño L del bloque (L³, L², L), unas 10 veces el error que ya trae escribir cada d ≈ 10⁶ m a 16 cifras (cambio de la spec del 2026-12-06, tras la CI en macOS) | 1e-8 relativo a L |

- **Rendimiento**: 10⁴ tetraedros recortados por dos planos (grieta y berma) con todas sus medidas
  en menos de 1 s en el PC de desarrollo (aceptado el 2026-12-06; un prototipo da 0,24 s); 10⁴ × 20
  cruces de segmento en menos de 0,5 s (el objetivo de la spec 008). Bloques compuestos de muchas
  partes: RF-24 (cambio del 2026-12-08).
- Sin dependencias nuevas fuera de NumPy y SciPy.

## UX

No toca la interfaz. Los motivos son códigos (`Code`, como en las specs 002 y 003) que traduce la
interfaz de cada programa: bloque vacío, bloque plano, bloque infinito, pirámide de juntas vacía,
código fuera de rango. Los tipos de cara (junta, cara libre, recorte, partición) también son
códigos.

## Casos límite

- Dos juntas de igual rumbo: cuña prismática, infinita (RF-17, con la dirección del prisma) salvo
  que otra cara la cierre (longitud del túnel, cara lateral).
- Un plano que pasa exactamente por un vértice o contiene una arista (vértices de más de tres
  caras, que se funden; cara de área nula, redundante); recorte que no corta nada o que lo deja
  vacío.
- Menos de cuatro semiespacios (siempre infinito); semiespacios repetidos; dos opuestos y paralelos
  que dejan una lámina (plano) o nada (vacío).
- Bloques muy alargados (aristas de 1e-3 m y 1e3 m en el mismo bloque) y bloques lejos del origen
  (coordenadas UTM).
- Juntas paralelas a una cara libre; caras libres no convexas (túnel en herradura, suelo
  escalonado del Tutorial 01, berma): el programa da el bloque como unión de partes convexas
  (RF-19).
- Un conjunto vacío cuyo cono de recesión no es solo el origen: se marca infinito (RF-17).
- Un segmento que solo toca el bloque en un punto o corre sobre una cara; un segmento nulo.
- Códigos fuera de [0, 2ⁿ); juntas paralelas en el cálculo de pirámides.
- Lotes vacíos y lotes con bloques válidos, degenerados e infinitos mezclados.

## Fuera de alcance

- Construir la sección del túnel y partirla en partes convexas, la geometría del talud, la grieta de
  tracción y la berma: cada programa construye sus semiespacios.
- El bloque máximo de un código (RF-14 retirado): los programas y la spec 013.
- La altura de vértice en el plano de la sección del programa de túneles: I-005, RF-12.
- La tabla del Tutorial 01 del programa de túneles: es validación de I-005 (necesita su sección y su
  bloque máximo).
- Bloques no convexos dados de otra forma que como unión de partes convexas, y redes de fracturas
  discretas.
- El equilibrio (spec 006) y el escalado (spec 013), que usan estas medidas.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] El §7 del manual de teoría de túneles, ORWA, los problemas 5–7 del manual de verificación de
  cuñas y el ejemplo de Brady y Brown dentro de tolerancia, con la fuente citada.
- [x] Tolerancias documentadas y probadas con bloques degenerados e infinitos.

## Decisiones de la reevaluación

[DECIDIDO 2026-12-06, propietaria, tras `/sdd-clarify`]

- **Bloques no convexos** (era duda abierta): el núcleo admite la unión de partes convexas
  disjuntas que da el programa (RF-19); la partición la hace cada programa (I-005, I-006, S-004).
  Una cuña de túnel deja de ser convexa en cuanto su cara expuesta toca dos tramos de la sección,
  también en secciones convexas.
- **Bloque máximo** (RF-14): sale de esta spec. Goodman y Shi (1985) no está en `../Referencias/`
  (ni su cap. 8 en otra fuente) y la regla escrita no reproduce el §7 del manual de túneles; sí lo
  reproduce exactamente «la mayor cara expuesta que cabe en la cara libre» (3,375 m³, 5,5114 m²,
  3,90 m², 2,60 m), que queda anotado para I-005 y la spec 013.
- **Altura de vértice** (RF-8): la general (vértices respecto a planos) en el núcleo; la de túneles,
  en I-005. Con techo plano coinciden (§7: 2,60 m).
- **Ángulo de vértice** (RF-10, era duda abierta): ya está en la spec 002 (RF-16); se retira.
- **Convenio U/L** (era duda abierta): 0 superior y 1 inferior, junta 1 primero. Lo confirman Brady
  y Brown (2004, §9.2), la ayuda del programa de túneles («lower half-space = 1», techo 111, suelo
  000, cuña n.º = código + 1) y el §7 de su manual. El manual dice «ULL (111)» en el §9.2: es una
  errata (las tres normales van hacia abajo: LLL = 111).
- **Persistencia** (era duda abierta): la misma en los dos programas («la mayor distancia entre dos
  puntos de la cara»).
- **Traza** (RF-6): el programa de túneles la suma a lo largo de la excavación y el de taludes toma
  la mayor entre la cara del talud y la superior: el núcleo da la matriz de trazas por pares, la
  suma y la mayor.
- **Etiquetas** (RF-1): tipo e índice del programa, para I-005 (RF-18, tramo de la sección) e
  I-006 (RF-12, RF-21, superficie que recorta).
- **Añadidos**: ángulos entre trazas (RF-20, S-004 RF-10) y cruce de un segmento (RF-21, para la
  spec 008). La reducción de cuñas de encaje (RF-22) se añadió y se retiró el mismo día (abajo).
- **Normales exteriores**: el núcleo da la normal exterior (n · x ≤ d); la spec 006 habla de normal
  hacia dentro y lo resolverá en su reevaluación (es −n).
- **Geometría de tamaño fijo con relleno** (RF-2, RF-18), como las curvas de la spec 003: así todo
  el resultado es un lote y pasa la comprobación de `tests/test_package.py`; con m semiespacios
  caben 2m − 4 vértices.
- **Validación**: el Tutorial 01 de túneles pasa a I-005; entran los problemas 5–7 del manual de
  verificación de cuñas (primarios) y el ejemplo de Brady y Brown. Los valores de ORWA son los de su
  informe (que no se muestran en pantalla), calculados con sus fórmulas por la propietaria.
- **Rendimiento**: 1 s para 10⁴ tetraedros con dos recortes, aceptado.
- **Tolerancia a 10⁶ m** (cambio del 2026-12-06, propietaria, tras fallar la CI en macOS): 1e-9
  estaba por debajo de la precisión de los datos: solo redondear cada d ≈ 10⁶ m a 16 cifras ya mueve
  las áreas hasta 1,09 veces esa tolerancia, sin el algoritmo. Pasa a 1e-8 relativo al tamaño L del
  bloque (volumen / L³, áreas / L², longitudes / L).

- **Cuñas de encaje** (RF-22, era duda abierta; la propietaria pidió una decisión razonada,
  2026-12-06): se retira de esta spec y pasa a la spec 013 (RF-11). Motivos:
  1. El manual de teoría de cuñas con junta basal del programa de referencia de taludes (§5) dice
     que la cuña de encaje se forma «con el mayor tamaño posible dentro de las dimensiones del
     talud» y que, sin la opción, «se escala hacia abajo» (*scaled down*) hasta que corta la cresta:
     es un **escalado**, la operación de la spec 013, con un criterio de parada más.
  2. El resultado depende del **centro de la homotecia**, que es justo la duda abierta de la spec
     013 y que ninguna referencia de `../Referencias/` fija; decidirlo aquí lo decidiría dos veces y
     sin fuente (regla 1).
  3. Es el mismo caso que el bloque máximo (RF-14): el tamaño de un bloque (máximo, escalado o
     reducido) no es geometría del poliedro sino una regla de dimensionado, y queda junto.
  4. Lo geométrico ya está aquí: una cuña de encaje se reconoce por la arista nula entre la cara del
     talud y la superior (RF-6) o porque la cresta no cruza el bloque (RF-21); lo prueba
     `test_a_wedge_that_does_not_reach_the_crest_is_told_by_its_edges_and_by_the_crest`.
  Hasta que exista la spec 013 (v0.2.0), S-004 puede reconocer las cuñas de encaje y, sin la
  opción, descartarlas con su motivo en vez de reducirlas; se le avisa por escrito.

## Cambio 2026-12-08: bloques compuestos de muchas partes (RF-23, RF-24)

[DECIDIDO 2026-12-08, propietaria: RF-23 y RF-24 aprobados tal como están, con los cruces de
segmento y la reducción de cuñas de encaje fuera.] Petición de
OGR InfraBlock del 2026-12-08 (`../../Promps/2026_12_08_infrablock_pide_coreblock_partes_en_lote.md`),
spec I-005: una cuña de perímetro de túnel no es convexa y llega como unión de partes convexas, una
por triángulo de su región en la sección (tres juntas, el lado libre y dos particiones: 6
semiespacios por parte). Una sección circular de 200 vértices da unas 60 partes por cuña y unas 200
por terna de ocho cuñas, y el requisito de I-005 (redibujar al editar la sección en 100 ms) no se
cumple: I-005 lo ha bajado a 600 ms mientras tanto, como dependencia blanda de este cambio.

Medido el 2026-12-08 en el PC de desarrollo con la `v0.1.1`, sobre un abanico de P triángulos
alrededor de un eje (tres juntas, P lados libres y P particiones, N = 1):

| Bloque | Todas las medidas | De ello, la persistencia |
|---|---|---|
| 60 partes, 123 semiespacios | 197 ms | 175 ms |
| 100 partes, 203 semiespacios | 815 ms | 751 ms |

El tiempo crece con el cuadrado del número de partes, y casi todo es la persistencia (RF-7): se
miden las distancias entre todos los huecos de relleno de todas las partes, no solo entre los
puntos reales de cada cara. El resto es lineal en las partes (unos 0,35 ms por parte, casi todo el
coste fijo de calcular cada parte por separado: las mismas 60 partes como un solo lote tardan 3,5 ms
y dan los mismos números bit a bit).

- **RF-23** (ubicuo): EL SISTEMA dará las medidas de un bloque compuesto (RF-19) con los mismos
  números, a 1e-12 relativo y la persistencia a 1e-15, que reuniendo como dice RF-19 las de cada una
  de sus partes calculada como bloque convexo propio. [Corrección al implementar, 2026-12-08: decía
  «la persistencia exacta»; la mayor distancia entre los mismos puntos, calculada fuera del núcleo
  con otra suma, difiere en la última cifra (2,2e-16 relativo medido en el abanico de 60 partes).
  Que el cambio no mueve la persistencia del núcleo se comprueba aparte, bit a bit, en T21.]
- **RF-24** (ubicuo): EL SISTEMA dará todas las medidas de RF-2 a RF-7 de un bloque compuesto de 60
  partes de 6 semiespacios (123 semiespacios) en menos de 20 ms, y de uno de 100 partes (203
  semiespacios) en menos de 35 ms, en el PC de desarrollo (con N = 1; un test de tiempos de los de
  la regla de la spec 001).

Con RF-24, una terna de unas 200 partes en total cabe en unos 70 ms de núcleo, dentro de los 100 ms
de I-005. Lo que mide el escalado de la spec 013 (`block_measures`, `scale_block`) pasa por las
mismas medidas y mejora con ellas, sin cambiar su spec.

Sin cambio de interfaz, de resultados ni de dependencias: C-002 sigue siendo la única dura, y la
necesitan las mismas specs; I-005 la tiene ahora además como **blanda** para su límite de 100 ms.
Cambio compatible: va en la `v0.1.2`, que ya lleva el cambio del 2026-12-08 de la spec 001.

Fuera de alcance de este cambio, medido el mismo día con el mismo abanico de 60 partes:

- **Los cruces de segmento (RF-21, I-009)**: 200 segmentos en 6,5 ms, lineales en las partes; con
  todas las partes en un solo lote, 3,8 ms frente a 3,3 ms en el bucle: no gana nada, porque cada
  parte ya se calcula para todo el lote de segmentos a la vez.
- **La reducción de una cuña de encaje (spec 013, RF-9)**: 200 casos en 71 ms, lineales en las
  partes; es de los taludes (S-004), con cuñas de una o pocas partes.

Criterios de finalización del cambio:

- [x] RF-23 y RF-24 con su test en verde y la suite entera en verde, con los tests de validación de
  esta spec sin tocar.
- [x] El rendimiento de esta spec (10⁴ tetraedros con dos recortes en menos de 1 s) se sigue cumpliendo.
- [x] Respuesta a OGR InfraBlock en su prompt, con la etiqueta que lo trae (`v0.1.2`; su suite y la
  terna de I-005 medidas contra la candidata `152a2a1`: aviso común del 2026-12-08).

## Cambio 2026-12-20: partes finas (RF-15, RF-16, RF-17)

[PEDIDO 2026-12-20 por OGR InfraBlock (su R01-03, decisión 17 de su spec 005), en
`../../Promps/2026_12_20_infrablock_pide_coreblock_partes_finas.md`; puede tocar a OGR SupraBlock. Blanda: InfraBlock
lo rodea con `rel_tol` 1e-13 y dejando fuera la parte. Encargado por la propietaria el 2026-12-20: «integra la
petición»; el punto 2, decidido por ella el mismo día: «parámetro, sin cambiar».]

Una cuña de túnel es la unión de partes convexas, una por triángulo de su región en la sección; todas tienen volumen,
y aun así el núcleo daba por no válidas algunas:

1. **Plana por L³.** Una parte era plana con volumen ≤ `rel_tol`·L³ y una cara nula con área ≤ `rel_tol`·L², L el
   tamaño de la parte. Eso solo mide un espesor para una parte o una cara tan largas como anchas. La cola de una cuña
   a lo largo de una arista de la pirámide casi paralela al eje (718 m de largo, 3,2e-4 m³) salía plana y se perdía
   entera; la cuña medía 42,6 m de longitud z donde la referencia da 358,02. Le pasaba al 2 % de las cuñas de
   perímetro de una sección pequeña y al 11–13 % en una de 85 vértices. Una aguja de 1 mm × 1 mm × 300 m salía plana.
2. **No acotada por la tolerancia angular.** La púa de una región, una astilla de 3 m de largo y unas micras de ancho
   entre dos lados que forman 1,6e-6 rad, por debajo de los 1e-4° (seno 1,75e-6) con que la spec 002 llama paralelos
   a dos planos, salía no acotada. Para el núcleo, sin escala absoluta, esa astilla es igual que un prisma de 1 m de
   ancho con el mismo ángulo, que es «infinito» a propósito.

Requisitos:

- **RF-15** (ubicuo), cambiado: la tolerancia relativa sigue siendo una longitud, `rel_tol`·L, y toda decisión se
  toma comparando una longitud con ella: un punto está sobre un plano a esa distancia, dos vértices coinciden a esa
  distancia, **una cara es nula si no es más ancha que ella** (2A/P ≤ `rel_tol`·L, A su área y P su perímetro) y
  **una parte acotada es plana si no es más gruesa que ella** (3V/S ≤ `rel_tol`·L, S la suma de las áreas de sus
  caras). 2A/P y 3V/S son el radio inscrito de un polígono o un poliedro que lo tenga.
- **RF-16** (no deseado): sin cambio en su texto; «plano» es ahora lo de RF-15.
- **RF-17** (no deseado), ampliado: la prueba de no acotado usa la tolerancia angular de la spec 002 (1e-4°) por
  defecto, y EL SISTEMA aceptará otra, `angle_tol` en grados en [0°, 90°), en `block`, `block_measures` y
  `scale_block`, para el programa que sabe que sus partes son astillas de su propia geometría.

Decisiones del cambio:

- **Espesor por 3V/S, y anchura de cara por 2A/P** (la petición daba 3V/S o V/A_max). Los dos son longitudes y miden
  lo mismo que la tolerancia de un punto sobre un plano: una parte más fina que eso tendría sus vértices fundidos de
  dos en dos. El de la cara hace falta además: con el área contra L², los extremos de la aguja (1 mm², por debajo de
  1e-9·300²) no eran caras y su volumen salía mal aunque la parte no fuera plana. Ninguno divide: 3V ≤ `rel_tol`·L·S.
- **La prueba de no acotado no cambia por defecto; la tolerancia es un argumento** (decisión de la propietaria del
  2026-12-20). Descartado: una tolerancia relativa al tamaño (del orden de `rel_tol` en radianes): la púa saldría sola,
  pero todo conjunto con dos planos casi paralelos (entre 1e-9 rad y 1e-4°) pasaría de «infinito» a un bloque enorme y
  acotado, en los dos programas. Descartado: confirmarlo con los vértices: una parte acotada siempre los tiene, así que
  equivale a la prueba sin tolerancia. Sin el argumento, OGR InfraBlock mide la púa cerrándola con un plano redundante,
  como ya hace; con el punto 1, ya no sale plana.
- **Las astillas de una micra también se miden** (decidido por OGR-CoreBlock el 2026-12-20 con el criterio que pidió
  la propietaria: «la mejor opción en cuanto a criterio geotécnico»). Al probar el cambio contra OGR InfraBlock salieron partes de su región de 1e-13 a
  1e-19 m³ y unas décimas de micra de grueso, a lo largo de 0,1 a 10 m: son colas como las de la petición, más finas.
  El criterio de L³ las tiraba por casualidad (su L, el de los candidatos, es de metros). Con el nuevo se miden: no
  pesan nada, pero cambian en el orden de 1e-4 la persistencia de una cara y con ella el factor de una cuña escalada,
  y en la cuña de techo de su `test_rf12…` el segmento 7, que la región escalada solo rozaba, deja de contar (factor
  0,65279 → 0,65297). Descartado: un umbral de tamaño para tirarlas (por ejemplo, un espesor de 1e-7·L): separaría
  estas de las colas de la referencia por un orden de magnitud, sin fuente que lo justifique, y una geometría que el
  núcleo puede medir con su tolerancia no la tira el núcleo. Descartado también: mantener las caras nulas por el área
  contra L²: no cambia nada en esos casos y deja sin sus extremos a una aguja, y su volumen sale mal (el teorema de la divergencia necesita todas sus caras). Que una
  cara de una micra cuente como contacto lo decide cada programa (OGR SupraBlock ya compara el área de cada junta con
  la mayor).
- El coste no cambia (20 000 bloques de 8 semiespacios, 2,3 s antes y después).
- Compatible en la interfaz: un argumento nuevo con su valor de siempre. **Cambia resultados** donde una parte o una
  cara era más larga que ancha y se perdía: ahora se mide. Una parte de verdad plana (más fina que la tolerancia de un
  punto sobre un plano) lo sigue siendo.

Validación:

- RF-15, RF-16 (soluciones cerradas): la aguja de 1 mm × 1 mm × 300 m, con su volumen y sus seis caras; el tetraedro
  astilla (0, 0, 0), (L, 0, 0), (0, w, 0), (0, 0, w) con L = 718 m y w = 1 cm, de volumen L·w²/6 y sus cuatro áreas.
  Antes, los dos salían planos. Una losa de 1 m × 1 m sigue siendo plana con 1e-10 m de espesor y no con 1e-8 m, y
  con `rel_tol` 1e-6 también con 1e-8 m (regla 7).
- RF-17: la astilla 0 ≤ y ≤ x·tan α, x ≤ 3, 0 ≤ z ≤ 1 µm con α = 1,5e-6 rad: no acotada por defecto, hacia −x; con
  `angle_tol` 1e-6°, el prisma de volumen ½·3·(3·tan α)·1e-6. Igual por `block_measures` y `scale_block`; una
  tolerancia fuera de [0°, 90°) es un `ValueError`.
- Referencia externa (regla 1): las ocho cuñas con cola de OGR InfraBlock (`TAIL_WEDGES`, los valores del cálculo por
  lotes del programa de referencia), medidas con la tolerancia por defecto, sin el paso fino de InfraBlock: volumen a
  1e-6 y longitud z a 1e-3 de la referencia en las ocho (358,02 m en la cuña [3] de la terna 1-2-4). La púa de la
  muestra 936, con `angle_tol` 1e-6°: 3,65e-13 m³, lo mismo con `rel_tol` 1e-9 que con 1e-13.

## Cambio 2026-12-23: una llamada con pocas filas cuesta menos (RF-23, RF-25)

[PEDIDO 2026-12-20 por OGR InfraBlock (su R01-13, spec 012, decisión 48), en
`../../Promps/_completados/coreblock/2026_12_20_infrablock_pide_coreblock_block_mas_barato.md`; blanda. Encargado por la propietaria el 2026-12-23: «Revisa los avisos […] que van referidos a CoreBlock, y realiza los
cambios necesarios para integrarlos».]

- **RF-25** (ubicuo): EL SISTEMA dará todas las medidas de un bloque de 2 partes de 6 semiespacios (N = 1) en menos de
  1 ms en el PC de desarrollo, sin cambiar ningún número respecto a la versión anterior.
- **RF-23**, precisado: los mismos números son los de la tolerancia que ya decía (1e-12 relativo). Un bloque solo y el
  mismo dentro de un lote pueden diferir en la última cifra: las sumas de NumPy cambian de orden con el tamaño del
  lote. Los comentarios del código que prometían los mismos números, sin más, lo dicen ahora.

Decisiones del cambio:

- **El producto vectorial escrito por componentes y los índices de pares y ternas guardados por m**
  (`geometry/_small.py`), en vez de `np.cross` y `np.triu_indices` en cada llamada. Dan los mismos bits.
- **El punto de referencia sigue con `pinv`.** La petición proponía saltarlo con la matriz de Gram regular; ahorra unos
  15 µs y cambiaría la última cifra de los resultados. Descartado.

Medido el 2026-12-23 con una cuña de techo de 6 semiespacios y 2 partes, con el equipo ocupado por otros trabajos (dos
corridas de cada versión):

| Filas | Mejor, antes | Mejor, ahora | Mediana, antes | Mediana, ahora |
|---|---|---|---|---|
| 1 | 1,0–1,3 ms | 0,8 ms | 2,5–2,6 ms | 2,1 ms |
| 4 | 1,3–1,4 ms | 0,9 ms | 2,9 ms | 2,4–2,6 ms |
| 16 | 1,7–2,2 ms | 1,3–1,6 ms | 3,7–4,3 ms | 3,3–3,4 ms |
| 64 | 6,5 ms | 4,2–4,4 ms | 8,4–8,8 ms | 7,5–7,9 ms |
| 256 | 16–19 ms | 15–16 ms | 27–28 ms | 25–26 ms |

La meta de 1 ms se cumple en el mejor caso, que es lo que mide el test; con el equipo cargado una llamada sigue costando
unos 2 ms. Lo que queda está repartido entre muchas operaciones, sin ninguna que destaque.

Validación: 55 lotes (esa cuña de techo, abanicos de 1 a 60 partes, bloques al azar, desplazados 10⁶ m, no acotados, planos, vacíos y
pirámides), la versión anterior contra esta: ningún campo distinto, bit a bit.

## Dudas abiertas

Ninguna.
