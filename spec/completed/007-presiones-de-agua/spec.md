# Spec 007 — Presiones de agua sobre una junta

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas). Las decisiones de la reevaluación están al final, con su evidencia, para
> su revisión.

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
| C-012 Unidades | este repositorio | blanda | `012-unidades` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): I-007, S-007.

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra la spec 004 terminada y su código
—`ogr_coreblock.geometry`: `block`, `BlockResult.vertices`, `faces`, `face_normal`—, la 006 terminada
—`ogr_coreblock.mechanics`, que recibe el agua en `active`—, las specs de este repositorio que la
citan (006, 009, 012, 015), las de los programas que la necesitan (S-007, I-007), el roadmap de Block,
que coincide con la tabla de arriba, y la documentación de `../Referencias/`,
`../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: los manuales de teoría de cuñas de
los dos programas de referencia y el de rotura plana, sus ayudas sobre el agua, los manuales de
verificación de cuñas en taludes y de rotura plana, Hoek (2007) y Wyllie y Mah (2004)). C-004 está
hecha (`spec/completed/`, «Hecho» en el roadmap, PR #4). La 006, que no es dependencia, también lo
está (PR #6): la validación conjunta la usa. C-012 (blanda) no lo está: el plan dice cómo se conecta.

## Contexto y objetivo

El agua es la fuerza que más baja el FS de un bloque y la que más varía entre los dos programas de
referencia: el de taludes ofrece seco, por cota del nivel freático (con Hu), por superficie freática y
presión por junta, y agua embalsada sobre las caras libres; el de túneles, presión constante, por
cota, por la superficie del terreno o de truncamiento como línea piezométrica y por malla de
presiones interpolada (sus ayudas y el análisis de interfaz, `../../SupraBlock/Referencias/`
capturas 043–046 y `../../InfraBlock/Referencias/` `03`). En los dos, la fuerza de agua de cada cara
es la integral de la presión sobre el polígono, normal a él y hacia dentro del bloque, y entra en la
resultante activa (spec 006, `active`).

El núcleo hace **el cálculo sobre polígonos planos**: dados los polígonos de las caras de un bloque
(spec 004) y la presión en ellos, la fuerza de cada uno, su punto de aplicación, la parte mojada y la
suma para el equilibrio. La presión llega de dos maneras: como **presión nominal en los vértices**
(lineal en cada triángulo del polígono, que se integra de forma exacta) o como **función evaluable en
puntos** (superficie freática, malla interpolada), que se integra subdividiendo. Las presiones de los
modelos con nombre (constante, por cota con Hu, por superficie, lineal por puntos) las dan funciones
de este núcleo que sirven también para pintar contornos. Definir la superficie freática, la malla de
presiones y su interpolación es de cada programa.

Fuentes: Hoek y Bray (1981), cap. 7 y 8, a través de Hoek (2007), *Practical Rock Engineering*, cap.
«A slope stability problem in Hong Kong» (fuerzas U y V de la junta y de la grieta de tracción); Wyllie
y Mah (2004), cap. 6 y apéndice III; los manuales de teoría de cuñas de los dos programas de
referencia (§2, fuerza de agua: presión constante por cara y presión «gravitacional» integrada por
subtriángulos) y el de rotura plana (§2.1).

## Usuarios / actores

- OGR SupraBlock (juntas, grieta de tracción y agua embalsada sobre la cara del talud y la superior,
  con superficie freática) y OGR InfraBlock (juntas con presión constante, por cota, por la superficie
  del terreno o por malla).
- La spec 006, que recibe la suma de estas fuerzas en `active`; la 015, que pinta los contornos de
  presión sobre las caras; la 012, que dará el peso específico del agua de cada sistema de unidades.

## Historias de usuario

- H1: Como programa quiero la fuerza de agua sobre cada cara de un bloque con el modelo elegido, y su
  suma, para el equilibrio.
- H2: Como programa de taludes quiero el punto de aplicación de la fuerza de agua, para los momentos
  del vuelco.
- H3: Como geotécnico quiero que una cara por encima del nivel freático no reciba presión, y que nunca
  haya succión.
- H4: Como programa quiero la presión en los puntos de una cara para pintar sus contornos.
- H5: Como programa quiero los polígonos de las caras de un bloque de la spec 004 sin reconstruirlos.

## Requisitos funcionales (EARS)

Entradas (en lote): por caso, F polígonos planos y convexos de hasta K vértices (m), en orden alrededor
del polígono, con NaN de relleno al final; su normal exterior (por defecto, la del orden de los
vértices, antihorario visto desde fuera, como los da la spec 004); y la presión. Presión u en kPa,
cotas z en m, peso específico del agua γw en kN/m³, fuerzas en kN; ejes x Este, y Norte, z arriba.

Modelos de presión (presión nominal, antes de recortar a u ≥ 0):

- **RF-1** (ubicuo): EL SISTEMA aplicará una presión constante u₀ sobre todo el polígono (la presión
  por junta o «constante» de los programas) dándola igual en todos sus vértices.
- **RF-2** (ubicuo): EL SISTEMA dará la presión por la cota de un nivel horizontal z_w en cualquier
  punto: u = Hu · γw · (z_w − z), con Hu ∈ [0, 1] (por defecto 1, condición hidrostática) y γw por
  defecto 9,81 kN/m³.
- **RF-3** (ubicuo): EL SISTEMA dará la presión por una superficie de agua en cualquier punto, con la
  cota z_w de la superficie en ese punto que le da el programa: u = Hu · γw · (z_w − z).
- **RF-4** (ubicuo): EL SISTEMA integrará una presión dada como función que el programa evalúa en
  lotes de puntos (la superficie de RF-3, la malla interpolada de cada programa).
- **RF-5** (ubicuo): EL SISTEMA dará la presión lineal en el plano de una cara que pasa por los valores
  dados en tres o más de sus puntos (las distribuciones de Hoek y Bray 1981 con grieta de tracción:
  máxima en la base de la grieta y nula en la traza de la junta sobre la cara libre), y la rechazará
  con un código si los valores no son lineales o los puntos no definen un plano.
- **RF-6** (ubicuo): EL SISTEMA aplicará los mismos modelos a cualquier polígono plano (junta, grieta
  de tracción, cara libre con agua embalsada) con la fuerza en contra de su normal exterior, hacia
  dentro del bloque.

Resultados:

- **RF-7** (ubicuo): EL SISTEMA dará, por polígono, la fuerza U = ∫ u dA como vector en contra de la
  normal exterior y como módulo, su punto de aplicación (centro de presiones), el área, el área
  mojada (u > 0), la presión media (U entre el área del polígono) y la máxima.
- **RF-8** (ubicuo): EL SISTEMA integrará de forma exacta (salvo redondeo) la presión dada en los
  vértices, lineal en cada triángulo del abanico desde el primer vértice (RF-1, RF-2 y RF-5 sobre los
  vértices, o una distribución lineal a trozos que el programa forma con un polígono por trozo, o con
  un vértice más donde se dobla y el abanico empezando en esa línea), recortando cada triángulo por la
  línea de presión nula.
- **RF-9** (ubicuo): EL SISTEMA integrará la presión de RF-4 subdividiendo cada triángulo del polígono
  hasta que la estimación del error relativo baje de la precisión pedida (por defecto 10⁻⁴) y sus
  lados de un tamaño máximo si se da, con un límite de subdivisiones, y dirá la precisión alcanzada.
- **RF-10** (ubicuo): EL SISTEMA dará la presión de RF-2, RF-3 y RF-5 en una lista de puntos, recortada
  a u ≥ 0 y también la nominal, para contornos y para darla en los vértices (RF-8).
- **RF-11** (no deseado): SI la presión nominal es negativa en parte de un polígono, ENTONCES EL SISTEMA
  la tomará como nula (sin succión) y lo indicará en el resultado del polígono.
- **RF-12** (no deseado): SI Hu está fuera de [0, 1], γw no es positivo o la cota del agua no es finita,
  ENTONCES EL SISTEMA lo rechazará con un código que nombra el dato.
- **RF-13** (opcional): DONDE un polígono no lleve agua (la propiedad de su junta la desactiva), EL
  SISTEMA dará fuerza nula sin usar su presión ni evaluar en él la función.
- **RF-16** (ubicuo): EL SISTEMA dará los polígonos de las caras de un bloque de la spec 004 (sus
  vértices y caras por parte convexa), con la cara (semiespacio) y la parte de cada uno, en el orden
  de vértices de la spec 004 (antihorario visto desde fuera).
- **RF-17** (no deseado): SI un polígono tiene una coordenada no finita, no es plano o no es convexo,
  o un vértice tiene una presión no finita, ENTONCES EL SISTEMA lo rechazará con su código; un
  polígono con menos de tres vértices o de área nula no es un error: da fuerza nula.
- **RF-18** (ubicuo): EL SISTEMA dará la suma de las fuerzas de los polígonos de cada caso, el vector
  que la spec 006 recibe en `active`.

Agua en grieta:

- **RF-14** (ubicuo): EL SISTEMA dará la fuerza sobre una grieta de tracción llena hasta una altura
  dada con RF-2 sobre su polígono, con z_w la cota de la base de la grieta más esa altura.

Lotes:

- **RF-15** (ubicuo): EL SISTEMA aceptará lotes de N casos con F polígonos cada uno y sus presiones por
  caso, y devolverá fuerzas, puntos y áreas como arrays de N; un caso con datos malos tiene su código y
  no para el lote.

## Requisitos no funcionales

- **Validación numérica** (tolerancias por las cifras impresas de cada fuente):
  - Soluciones cerradas: rectángulo vertical de ancho b sumergido desde su borde superior hasta h:
    U = γw · b · h²/2 con el centro de presiones a 2h/3 de profundidad; el mismo inclinado; triángulo
    con presión lineal: U = área × media de las presiones de los vértices; nivel por encima de toda la
    cara: U = Hu · γw · (z_w − z_centroide) · A; nivel que corta la cara: la parte mojada exacta. A
    1e-10 relativo.
  - Hoek (2007), «A slope stability problem in Hong Kong» (ecuaciones de Hoek y Bray 1981), rotura
    plana de una rebanada de 1 m con H = 60 m, ψf = 50°, ψp = 35°, γr = 0,027 MN/m³, γw = 0,01 MN/m³,
    c = 0,1 MPa, φ = 35° y α = 0,08 (los datos de su tabla, los mismos del problema 1 del manual de
    verificación del programa de referencia de rotura plana): sin grieta, U = γw H²/(4 sen ψp)
    = 15,6910 MN con la presión máxima a media altura (distribución triangular formada con un vértice
    más) y FS 0,8184254; con grieta (z = 14,0092 m, zw = 0,9 z), U = γw zw A/2 y V = γw zw²/2 a
    1e-10 de sus fórmulas y FS 1,0654738; los FS a ±1e-7 con la geometría de la spec 004 y el
    equilibrio de la 006.
  - Wyllie y Mah (2004), apéndice III, ejemplo (1a): presión media u = 1084,3 lb/ft² constante en las
    juntas 1 y 2 y en la grieta: V = 2,0023·10⁶ lb, N1 = 1,5171·10⁷ lb, N2 = 5,7892·10⁶ lb,
    S = 1,5886·10⁷ lb, Q = 1,8075·10⁷ lb y FS 1,1378 (±0,0001 en el FS, ±0,05 % en las fuerzas), con la
    geometría de la spec 004 (A1, A2, A5 y W de su tabla) y el equilibrio de la 006.
  - Manual de verificación del programa de referencia de cuñas en taludes
    (`../../SupraBlock/Referencias/Ejemplos/`), §3 (agua embalsada; juntas 55/320 y 50/50, talud 60/0
    de 10 m, cara superior 20/0, γ = 0,026 MN/m³, φ = 35°): problema 1, presión máxima 0,0981 MPa,
    fuerza sobre la cara 1,9109 MN (área 58,438 m²), fuerza motora 1,916 → 1,359 MN, resistente 1,766
    → 3,309 MN y FS 0,9218 → 2,4348; problemas 2 y 3 (c = 0 y c = σt = 0,02 MPa), los 16 FS con agua
    embalsada a 0, 5, 10 y 15 m y juntas secas o llenas («permeable»: superficie de agua igual a la del
    terreno o a la del embalse, la más alta), a ±0,0001.
  - Mismo manual, §1, problemas 6 y 7 (Priest 1993): presión media por junta × área: 0,206, 0,306,
    0,860 y 0,849 MN (±0,001 MN).
  - Convergencia de RF-9: una superficie plana dada como función da lo mismo que RF-2 a 1e-10; con una
    curva, el error baja al refinar y la precisión que se dice acota el error real.
- **Rendimiento**: 10⁴ caras con presión por cota en menos de 0,1 s; una cara con una superficie suave
  como función, en menos de 5 ms con la precisión por defecto.
- Sin textos: los motivos como códigos.

## UX

No toca la interfaz. Nombres fijados para los dos programas: «Dry» / «Seco», «Constant pressure» /
«Presión constante», «Water table elevation» / «Cota del nivel freático», «Water surface» /
«Superficie freática», «Pressure grid» / «Malla de presiones», «Ponded water» / «Agua embalsada»,
«Water unit weight» / «Peso específico del agua», «Hu».

## Casos límite

- Nivel que pasa exactamente por un vértice o por una arista de la cara; cara horizontal (presión
  constante si está bajo el nivel).
- Cara entera por encima del nivel (U = 0, centro NaN) y área mojada infinitesimal.
- Superficie freática que corta la cara varias veces (zonas mojadas separadas).
- Grieta seca, llena hasta arriba o con nivel por debajo de su base.
- Presiones de una malla muy distintas entre puntos cercanos: el tamaño máximo de RF-9 obliga a
  muestrear más fino que la malla.
- Polígono vacío (todo relleno: la cara no existe en esa parte), de dos vértices o de área nula.
- Bloque sumergido entero (nivel por encima de todas sus caras): la suma de fuerzas es el empuje
  γw · V hacia arriba.

## Fuera de alcance

- Definir la superficie freática, la malla de presiones y su método de interpolación (cada programa;
  la malla interpolada es de OGR InfraBlock).
- Los modelos de llenado en porcentaje de los programas antiguos de cuñas y de rotura plana (presión
  máxima a media altura o en la base de la grieta): el programa los forma con RF-8, añadiendo vértices.
- La presión nula en la excavación del programa de túneles (I-007, duda abierta allí): el programa la
  forma con RF-8 (nula en los vértices de la excavación) o con RF-4.
- Flujo de agua, presiones transitorias y drenaje.
- Qué juntas pierden el contacto por el agua: lo decide la 006 con la resultante activa.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Las soluciones cerradas, Hoek (2007), Wyllie y Mah (2004) y el manual de verificación dentro de
  tolerancia, con la fuente.
- [x] Contornos de prueba de una cara, comprobados contra RF-10.

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Hu multiplica la presión, y es lo mismo que multiplicar la distancia** (era duda abierta): la ayuda
  del programa de taludes dice que Hu multiplica la presión nominal y que es el mismo Hu de sus
  programas de equilibrio límite 2D. Hu · (γw · h) = γw · (Hu · h) para cualquier superficie, plana o
  curva, y recortar a u ≥ 0 no cambia nada con Hu ≥ 0: no hay diferencia que confirmar.
- **«Ground/Truncation Surface» del programa de túneles es RF-3** (era duda abierta): su ayuda dice que
  toma la superficie del terreno como línea piezométrica, con la presión por la distancia vertical a
  ella, y su manual de teoría la llama «Gravitational» (profundidad media de los tres vértices de cada
  subtriángulo bajo la superficie). Esa media no es exacta en un subtriángulo cortado por el nivel;
  aquí cada triángulo se recorta por la línea de presión nula (RF-8), que es el límite de su suma al
  refinar.
- **El contacto lo decide la 006** (era duda abierta): la 006 ya lo decidió («Agua por cara»): la suma
  de las fuerzas entra en `active` y una junta de la que el agua separa el bloque queda sin contacto
  (A · n̂ᵢ > 0). La fuerza de agua sigue actuando sobre la cara abierta, como en los dos programas.
- **La presión, en los vértices o como función** (cambio de la interfaz del borrador): en lugar de un
  código de modelo por cara, el núcleo integra la presión nominal en los vértices (exacta, RF-8) o una
  función de puntos (RF-9), y da la presión de cada modelo con nombre en cualquier punto (RF-2, RF-3,
  RF-5, RF-10). Así la misma función pinta contornos y da los valores de los vértices, el programa
  combina modelos (embalse en las caras libres, cota en las juntas) en una sola llamada, y las
  distribuciones lineales a trozos (máximo a media altura) se forman añadiendo un vértice.
- **Polígonos de las caras de un bloque** (RF-16 nuevo, H5): la spec 004 da los vértices y los índices
  de cada cara por parte convexa; esta spec los convierte en polígonos con su cara y su parte para no
  repetir el código en los dos programas. Los polígonos son convexos (caras de partes convexas).
- **Validación de los polígonos y suma** (RF-17 y RF-18 nuevos): un polígono no plano o no convexo daría
  una integral sin sentido; uno vacío es una cara que no existe en esa parte y no es un error. La suma
  es la entrada de la 006.
- **La superficie freática «permeable» del programa de cuñas en taludes es RF-3**: el manual de teoría
  de rotura plana dice que la superficie de agua de la junta es la del talud y la paralela a la cara
  superior (con la junta llena, el propio terreno) y que donde el embalse está más alto manda el
  embalse; con z_w = máx(mín(talud, cara superior), embalse) se reproducen los 16 FS de los problemas 2
  y 3 de su manual de verificación (prototipo del 2026-12-07).
- **Validación cambiada**: la del ejemplo de Hoek y Bray es la de Hoek (2007), que publica sus
  ecuaciones y el caso completo; la del tutorial de presión de agua del programa de taludes (presión
  máxima 147,15 kPa) necesita su geometría y pasa a S-007; se añaden Wyllie y Mah (2004), apéndice III,
  y los problemas de agua embalsada con juntas llenas, todos reproducidos con un prototipo el
  2026-12-07.
- **Anomalía del manual de verificación de rotura plana** (regla 6), problema 1: imprime
  zw = 0,9 · 14,0092 = 16,6082 m (es 12,6082) y las fuerzas U = 4,4932 y V = 0,6280 MN, que son las de
  zw = 0,8 z; su FS 1,0654738 es el de zw = 0,9 z. Se comprueban el FS y las fórmulas, no esas dos
  fuerzas.
- **Anomalía de Wyllie y Mah (2004), apéndice III, ejemplo (1b), seco** (afecta a la 006, solo se
  informa): imprime N1 = 2,2565·10⁷ y N2 = 1,3853·10⁷ lb y FS 1,7360, pero sus propias ecuaciones con
  sus coeficientes impresos (N1 = ρ W kz, N2 = μ W lz, con ρ = μ = 1,03554, kz = 0,77047 y
  lz = 0,47302) dan 2,2557·10⁷ y 1,3849·10⁷ lb, que es lo que da la 006 (FS 1,7356). El caso con agua
  (1a), el que valida esta spec, coincide en todo.
- **Presión media**: U entre el área de todo el polígono, como la «presión media sobre la junta» que
  imprime el programa de cuñas en taludes (u · A = U con presión constante).
- **Peso específico del agua por defecto** 9,81 kN/m³, como los dos programas; la 012 (blanda) dará el
  de cada sistema de unidades y lo pasará como argumento.
