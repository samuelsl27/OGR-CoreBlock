# Spec 007 — Presiones de agua sobre una junta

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

La necesitan (dependencia dura): I-007, S-007.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

El agua es la fuerza que más baja el FS de un bloque y la que más varía entre los dos programas de
referencia: el de taludes ofrece seco, por cota del nivel freático (con Hu), por superficie freática
y presión por junta; el de túneles, presión constante, por cota, por superficie del terreno y por
malla de presiones interpolada (análisis de interfaz, `../../SupraBlock/Referencias/` capturas
043–046 y `../../InfraBlock/Referencias/` `03`). En los dos, la fuerza de agua de cada cara es la
integral de la presión sobre el polígono, normal a él y hacia dentro del bloque, y entra en la
resultante activa (spec 006).

El núcleo hace **el cálculo sobre un polígono plano**: dada una cara (spec 004) y un modelo de
presión, la fuerza resultante, su punto de aplicación y la parte mojada. Definir la superficie
freática, la malla de presiones y su interpolación es de cada programa; aquí se recibe como una
función de presión que se puede evaluar en puntos.

Fuentes: Hoek y Bray (1981), cap. 7 y 8 (distribuciones de presión en la junta y en la grieta de
tracción); Wyllie y Mah (2004); el manual de teoría de cuñas del programa de túneles (integración
por subtriángulos de la presión por cota).

## Usuarios / actores

- OGR SupraBlock (juntas, grieta de tracción, agua embalsada sobre la cara del talud) y OGR
  InfraBlock (juntas con nivel, superficie del terreno o malla).
- La spec 006, que suma estas fuerzas a la resultante activa, y la spec 015, que pinta los
  contornos de presión sobre las caras.

## Historias de usuario

- H1: Como programa quiero la fuerza de agua sobre cada cara de un bloque con el modelo elegido,
  para sumarla al equilibrio.
- H2: Como programa de taludes quiero el punto de aplicación de la fuerza de agua, para los momentos
  del vuelco.
- H3: Como geotécnico quiero que una cara por encima del nivel freático no reciba presión, y que
  nunca haya succión.
- H4: Como programa quiero la presión en los puntos de una cara para pintar sus contornos.

## Requisitos funcionales (EARS)

Modelos (presión u en kPa, cotas z en m, peso específico del agua γw en kN/m³):

- **RF-1** (ubicuo): EL SISTEMA aplicará presión constante u₀ sobre toda la cara.
- **RF-2** (ubicuo): EL SISTEMA aplicará presión por cota de un nivel horizontal z_w:
  u(x) = Hu · γw · max(0, z_w − z(x)), con Hu ∈ [0, 1] (por defecto 1, condición hidrostática) y γw
  por defecto 9,81 kN/m³.
- **RF-3** (ubicuo): EL SISTEMA aplicará presión por una superficie de agua z_w(x, y) que el
  programa da como función evaluable: u(x) = Hu · γw · max(0, z_w(x, y) − z).
- **RF-4** (ubicuo): EL SISTEMA aplicará una presión dada como función evaluable en puntos de la
  cara (la malla interpolada de cada programa), recortada a u ≥ 0.
- **RF-5** (ubicuo): EL SISTEMA aplicará una presión que varía linealmente sobre la cara, dada por
  sus valores en tres o más puntos de ella, para las distribuciones de Hoek y Bray (1981) con grieta
  de tracción (máxima en la base de la grieta y nula en la traza de la junta sobre la cara libre).
- **RF-6** (ubicuo): EL SISTEMA aplicará los mismos modelos a cualquier polígono plano (junta,
  grieta de tracción, cara libre con agua embalsada) con el sentido de la normal que se le indique.

Resultados:

- **RF-7** (ubicuo): EL SISTEMA dará, por cara, la fuerza resultante U = ∫ u dA en la dirección de
  la normal hacia dentro del bloque, su módulo, su punto de aplicación (centro de presiones), el
  área mojada, la presión media y la máxima.
- **RF-8** (ubicuo): EL SISTEMA integrará de forma exacta (salvo redondeo) las presiones lineales o
  lineales a trozos (RF-1, RF-2, RF-5), recortando el polígono por la línea de presión nula.
- **RF-9** (ubicuo): EL SISTEMA integrará las presiones de RF-3 y RF-4 subdividiendo la cara en
  triángulos hasta un tamaño que asegure la precisión pedida, y dirá la precisión alcanzada.
- **RF-10** (ubicuo): EL SISTEMA dará la presión en una lista de puntos de la cara, para contornos.
- **RF-11** (no deseado): SI el modelo da presiones negativas en parte de la cara, ENTONCES EL
  SISTEMA las tomará como nulas (sin succión) y lo indicará en el resultado.
- **RF-12** (no deseado): SI Hu está fuera de [0, 1] o γw ≤ 0, ENTONCES EL SISTEMA lo rechazará con
  un código que nombra el dato.
- **RF-13** (opcional): DONDE una cara no lleve agua (la propiedad de su junta la desactiva), EL
  SISTEMA dará fuerza nula sin evaluar el modelo.

Agua en grieta:

- **RF-14** (ubicuo): EL SISTEMA dará la fuerza sobre una grieta de tracción llena hasta una altura
  dada (presión hidrostática desde la superficie del agua en la grieta) con RF-2 sobre su polígono.

Lotes:

- **RF-15** (ubicuo): EL SISTEMA aceptará lotes de N caras (las de N muestras) con sus parámetros de
  modelo por muestra y devolverá fuerzas, puntos y áreas como arrays de N.

## Requisitos no funcionales

- **Validación numérica**:
  - Soluciones cerradas: rectángulo vertical de ancho b sumergido desde su borde superior hasta h:
    U = γw · b · h²/2 con el centro de presiones a 2h/3 de profundidad; plano inclinado; triángulo
    con presión lineal: U = área × media de las presiones de los vértices; a 1e-10 relativo.
  - Nivel por encima de toda la cara: U = γw · (z_w − z_centroide) · A.
  - Distribución de Hoek y Bray (1981) para una rotura plana con grieta: fuerzas U (sobre la junta)
    y V (en la grieta) de su ejemplo, a 1e-6 relativo.
  - Manual de verificación del programa de referencia de cuñas en taludes
    (`../../SupraBlock/Referencias/Ejemplos/`): problemas de agua embalsada 1–3 y el de Priest
    (1993) con presión en una familia de juntas (FS 1,4966 frente a ≈ 1,5 de Priest), con la
    geometría que da OGR SupraBlock.
  - Caso del programa de taludes con nivel freático (tutorial de presión de agua): presión máxima
    147,15 kPa = 15 m · 9,81 kN/m³ en los contornos de la junta.
  - Convergencia de RF-9: con una superficie plana dada como función, el resultado coincide con
    RF-2 a 1e-6 relativo; con una curva, el error baja al refinar.
- **Rendimiento**: 10⁴ caras con presión por cota en menos de 0,1 s; una cara con superficie o
  malla, en menos de 5 ms con la precisión por defecto.

## UX

No toca la interfaz. Nombres fijados para los dos programas: «Dry» / «Seco», «Constant pressure» /
«Presión constante», «Water table elevation» / «Cota del nivel freático», «Water surface» /
«Superficie freática», «Pressure grid» / «Malla de presiones», «Ponded water» / «Agua embalsada»,
«Water unit weight» / «Peso específico del agua», «Hu».

## Casos límite

- Nivel que pasa exactamente por un vértice o por una arista de la cara; cara horizontal (presión
  constante si está bajo el nivel).
- Cara entera por encima del nivel (U = 0) y área mojada infinitesimal.
- Superficie freática que corta la cara varias veces (zonas mojadas separadas).
- Grieta seca, llena hasta arriba o con nivel por debajo de su base.
- Presiones de una malla muy distintas entre puntos cercanos (la subdivisión no debe esconderlo).

## Fuera de alcance

- Definir la superficie freática, la malla de presiones y su método de interpolación (cada
  programa; la malla interpolada es de OGR InfraBlock).
- El modelo de llenado en porcentaje de la cuña de talud con presión máxima en el punto medio de la
  intersección (OGR SupraBlock, con RF-5).
- Flujo de agua, presiones transitorias y drenaje.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Las soluciones cerradas y el ejemplo de Hoek y Bray dentro de tolerancia, con la fuente.
- [ ] Contornos de prueba de una cara, comprobados contra RF-10.

## Dudas abiertas

- [NECESITA ACLARACIÓN: Hu en el programa de taludes multiplica la presión nominal (su ayuda); ¿es
  lo mismo que multiplicar la distancia vertical a la superficie freática (como en los programas de
  equilibrio límite 2D de la suite)? Con una superficie plana coinciden; confirmar con una curva.]
- [NECESITA ACLARACIÓN: el modelo «Ground/Truncation Surface» del programa de túneles (presión por
  la profundidad bajo la superficie del terreno), ¿es RF-3 con la superficie del terreno como
  superficie de agua? Su manual de teoría la llama «Gravitational».]
- [NECESITA ACLARACIÓN: con presión de agua mayor que la componente normal de las demás fuerzas, la
  junta se abre; ¿quién decide entonces el contacto, esta spec o la 006 (propuesta: la 006)?]
