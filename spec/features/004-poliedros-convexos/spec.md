# Spec 004 — Poliedros convexos y teoría de bloques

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
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-006, C-007, C-008, C-013, C-015, I-005, I-006, S-004.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Una cuña de talud y una cuña de túnel son el mismo objeto: el trozo de roca que limitan unas juntas
y una o varias caras libres (la cara del talud y la superior; el contorno de la excavación). Los dos
programas de referencia lo calculan con la teoría de bloques de Goodman y Shi (1985), como dice el
manual de teoría de cada uno, y ORWA lo hace con casos especiales del tetraedro que conviene no
copiar (su análisis: «la berma y la grieta se resuelven con casos especiales en vez de un recorte
general de poliedros»).

Esta spec da al núcleo un **poliedro convexo definido como intersección de semiespacios**, su
recorte por planos y todas las medidas que piden los resultados de los dos programas (volumen,
área de cada cara, longitudes de traza, persistencia, altura de vértice, centro de gravedad), con
tolerancias explícitas y bloques degenerados tratados como tales; y los **códigos de semiespacios**
de la teoría de bloques con las pruebas de finitud y removibilidad. Lo que es propio de un programa
(la sección del túnel extruida, la geometría del talud con grieta y berma) construye sus
semiespacios y llama aquí.

Fuentes: Goodman y Shi (1985), *Block Theory and Its Application to Rock Engineering*, cap. 5–9;
Warburton (1981) para el bloque como poliedro; Hoek y Bray (1981) para la cuña tetraédrica.

## Usuarios / actores

- OGR SupraBlock (cuña tetraédrica y pentaédrica, junta basal, grieta de tracción, berma) y OGR
  InfraBlock (cuñas de perímetro y de frente, truncadas por la longitud del túnel o por superficies).
- Las specs 006 (equilibrio), 007 (agua sobre cada cara), 008 (longitud de bulón dentro del bloque),
  013 (escalado) y 015 (vista 3D).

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

## Requisitos funcionales (EARS)

Construcción:

- **RF-1** (ubicuo): EL SISTEMA representará un bloque como la intersección de semiespacios
  {x : nᵢ · x ≤ dᵢ}, cada uno con una etiqueta de origen (junta k, cara libre, recorte) que
  conservan sus caras.
- **RF-2** (ubicuo): EL SISTEMA dará de un bloque acotado sus vértices, sus aristas y sus caras
  como polígonos planos convexos con los vértices en sentido antihorario vistos desde fuera, cada
  cara con su etiqueta de origen y su normal exterior.
- **RF-3** (ubicuo): EL SISTEMA recortará un bloque por un plano conservando el lado que se indique,
  y el resultado será otro bloque con la cara nueva etiquetada.
- **RF-4** (ubicuo): EL SISTEMA descartará los semiespacios redundantes (que no aportan cara) y los
  indicará, sin perder su etiqueta.

Medidas:

- **RF-5** (ubicuo): EL SISTEMA dará el volumen, el centro de gravedad (de volumen) y, por cara, el
  área, el centroide y la normal exterior.
- **RF-6** (ubicuo): EL SISTEMA dará la longitud de traza de una cara sobre otra: la longitud de su
  arista común (cero si no comparten arista), y la suma sobre un conjunto de caras (p. ej. todas las
  caras libres).
- **RF-7** (ubicuo): EL SISTEMA dará la persistencia máxima de una cara: la mayor distancia entre
  dos de sus puntos (entre dos de sus vértices).
- **RF-8** (ubicuo): EL SISTEMA dará la altura de vértice respecto a un conjunto de caras: la mayor
  distancia de un vértice del bloque a los planos de esas caras, con el vértice que la da.
- **RF-9** (ubicuo): EL SISTEMA dará la longitud del bloque en una dirección dada (extensión de su
  proyección sobre esa dirección), para la «longitud fuera del plano» de una cuña de túnel.
- **RF-10** (ubicuo): EL SISTEMA dará el ángulo de vértice de un bloque tetraédrico en el vértice
  que se indique [NECESITA ACLARACIÓN: definición].

Teoría de bloques:

- **RF-11** (ubicuo): EL SISTEMA codificará la posición de un bloque respecto a n juntas con un
  dígito por junta, 0 para el semiespacio superior (U) y 1 para el inferior (L), como el código
  ULL = 011 del ejemplo del manual de teoría del programa de referencia de túneles, y enumerará los
  2ⁿ códigos.
- **RF-12** (ubicuo): EL SISTEMA dará, para un código, la pirámide de juntas (JP) y dirá si es vacía.
- **RF-13** (ubicuo): EL SISTEMA dirá, para un código y una pirámide de excavación (EP) dada como
  conjunto de semiespacios por el origen, si el bloque es finito y si es removible, con los teoremas
  de finitud y removibilidad de Goodman y Shi (1985), y con un motivo por código cuando no lo es.
- **RF-14** (ubicuo): EL SISTEMA dará el bloque máximo de un código frente a una superficie libre
  dada por un conjunto finito de puntos: cada plano de junta en la posición extrema que aún toca esa
  superficie (Goodman y Shi 1985, cap. 8), recortado por las caras libres que se den.

Robustez y lotes:

- **RF-15** (ubicuo): EL SISTEMA usará una tolerancia relativa al tamaño del bloque para decidir si
  un punto está sobre un plano, si dos vértices coinciden y si una cara o un volumen son nulos, y la
  documentará.
- **RF-16** (no deseado): SI el bloque es vacío, de volumen nulo o plano, ENTONCES EL SISTEMA lo
  marcará como «degenerado» con su motivo y dará volumen y áreas cero, sin excepción.
- **RF-17** (no deseado): SI el conjunto de semiespacios no está acotado, ENTONCES EL SISTEMA lo
  marcará como «infinito» y dará la dirección en que no lo está.
- **RF-18** (ubicuo): EL SISTEMA aceptará lotes de N bloques con los mismos planos de origen y
  distintos valores (las muestras del probabilístico) y devolverá por bloque las medidas escalares
  como arrays de N, y la geometría completa solo de los que se pidan.

## Requisitos no funcionales

- **Validación numérica**:
  - ORWA, caso por defecto (J1 45/105, J2 70/235, cara superior 12/195, talud 65/185, H = 33 m):
    volumen 8262,8 m³ y áreas de J1 y J2 1018,1 y 1026,0 m², a ±0,05 en la última cifra mostrada
    (`../../SupraBlock/Referencias/Bibliografia/Otros_programas/ORWA/`).
  - Ejemplo del manual de teoría del programa de referencia de túneles (§7): túnel cuadrado de
    3 m, juntas 45/0, 45/60 y 45/300: cuña de techo de código 011, volumen 3,375 m³ y área de cada
    junta 5,5114 m², a 1e-4.
  - Caso de partida del programa de referencia de túneles: con las caras libres de su sección (que
    da OGR InfraBlock como semiespacios o polígonos), volúmenes, áreas por junta, longitudes,
    alturas de vértice y códigos de la tabla del análisis (`../../InfraBlock/Referencias/`, `04`),
    a la precisión mostrada. Es validación conjunta con InfraBlock.
  - Manual de verificación de geometría de cuñas del programa de referencia de taludes
    (`../../SupraBlock/Referencias/Ejemplos/`), problemas 1–7 en lo que toca a geometría; las
    fórmulas de Kovari y Fritz (1976) que cita.
  - Soluciones cerradas: cubo y tetraedro regular (volumen, áreas, centroide, persistencia);
    tetraedro trirrectángulo; recorte de un cubo por un plano diagonal; invariantes de traslación y
    rotación a 1e-12 relativo.
- **Rendimiento**: 10⁴ tetraedros recortados por dos planos (grieta y berma) con sus medidas en
  menos de 1 s en el PC de desarrollo [NECESITA ACLARACIÓN: objetivo aceptado].
- Sin dependencias nuevas fuera de NumPy y SciPy.

## UX

No toca la interfaz. Los códigos de motivo («degenerate», «unbounded», «not removable», «empty joint
pyramid») los traduce la interfaz de cada programa.

## Casos límite

- Dos juntas de igual rumbo: cuña prismática, finita solo si otra cara la cierra (longitud del
  túnel, cara lateral).
- Un plano que pasa exactamente por un vértice o contiene una arista; recorte que no corta nada o
  que lo deja vacío.
- Bloques muy alargados (aristas de 1e-3 m y 1e3 m en el mismo bloque).
- Juntas paralelas a una cara libre; caras libres no convexas (el túnel en herradura): el programa
  las da como varios polígonos y el bloque es la unión de partes convexas o se recorta por cada una
  [ver dudas].
- Lotes con bloques válidos, degenerados e infinitos mezclados.

## Fuera de alcance

- Construir la sección del túnel, la geometría del talud, la grieta de tracción y la berma: cada
  programa construye sus semiespacios.
- Bloques no convexos y redes de fracturas discretas.
- El equilibrio (spec 006) y el escalado (spec 013), que usan estas medidas.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] ORWA y el ejemplo del manual de teoría de túneles dentro de tolerancia, con la fuente citada.
- [ ] Tolerancias documentadas y probadas con bloques degenerados e infinitos.

## Dudas abiertas

- [NECESITA ACLARACIÓN: el convenio U = 0, L = 1 sale del ejemplo «ULL (011)» del manual de teoría
  de túneles; ¿coincide con el de Goodman y Shi (1985) y con la numeración de las cuñas 1–8 del
  programa de referencia (suelo 000, techo 111)?]
- [NECESITA ACLARACIÓN: el «ángulo de vértice» del programa de túneles (79,11° en todas las cuñas
  del caso de partida) no está definido en la ayuda: ¿ángulo sólido, menor ángulo entre aristas del
  vértice, u otro?]
- [NECESITA ACLARACIÓN: la cara libre de una cuña de túnel curvo es poligonal y no convexa en
  conjunto; ¿el núcleo da un bloque como unión de partes convexas o el programa recorta con cada
  tramo y suma?]
- [NECESITA ACLARACIÓN: persistencia máxima como distancia máxima entre vértices de la cara (así la
  define la ayuda del programa de taludes: «la mayor dimensión entre dos puntos medida sobre la
  superficie de rotura»); confirmar que es la misma en el de túneles.]
