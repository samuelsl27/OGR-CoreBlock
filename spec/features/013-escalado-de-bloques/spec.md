# Spec 013 — Escalado de bloques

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

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): I-010, S-015. Blanda: S-004 (RF-11, cuñas de encaje).

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

La teoría de bloques da el bloque **máximo** que pueden formar unas juntas con una superficie libre:
el de juntas infinitamente persistentes colocadas en la posición más desfavorable. En la realidad
las juntas son finitas y los bloques observados son menores; por eso los dos programas de
referencia permiten **escalar** el bloque hasta que un parámetro no pase de un valor observado: la
longitud de traza de cada junta, su persistencia máxima, el volumen, el peso, el área de la cara
expuesta, la altura de vértice o la longitud fuera del plano (análisis de interfaz del programa de
taludes, `../../SupraBlock/Referencias/`, captura 122; del de túneles,
`../../InfraBlock/Referencias/`, captura 084). Si se dan varios, gobierna el que da el bloque más
pequeño; el resultado dice por qué parámetro se escaló y con qué factor. El de túneles añade la
continuidad de cada junta como propiedad: infinita, por persistencia o por longitud de traza.

Esta spec fija en el núcleo el bloque máximo y el escalado, comunes a talud y túnel; qué superficie
libre tiene cada uno lo da su programa.

Fuentes: Goodman y Shi (1985), cap. 8 (bloque máximo frente a una superficie libre); Hoek y Bray
(1981) para la cuña tetraédrica y su escala.

## Usuarios / actores

- OGR SupraBlock (cuña y plana: trazas en la cara del talud y la superior, persistencia, volumen,
  peso) y OGR InfraBlock (cuñas de perímetro y de frente; los siete parámetros).
- El probabilístico (spec 010), que muestrea persistencia o longitud de traza y escala cada muestra.

## Historias de usuario

- H1: Como programa quiero el bloque máximo que forman unas juntas con mi superficie libre.
- H2: Como geotécnico quiero limitar el bloque a la longitud de traza que veo en campo y obtener el
  bloque escalado con su FS.
- H3: Como geotécnico quiero dar varios límites a la vez y saber cuál gobernó y con qué factor.
- H4: Como programa quiero escalar 10 000 bloques muestreados en una llamada.

## Requisitos funcionales (EARS)

Bloque máximo:

- **RF-1** (ubicuo): EL SISTEMA dará, para un código de semiespacios (spec 004) y una superficie libre
  dada por los semiespacios que la limitan y por el conjunto finito de puntos que la describen, el
  bloque máximo: cada plano de junta desplazado paralelamente hasta la posición extrema en que aún
  corta la superficie libre en el lado de su código (Goodman y Shi 1985, cap. 8).
- **RF-2** (no deseado): SI el código no da bloque finito y removible, ENTONCES EL SISTEMA no dará
  bloque máximo y dirá el motivo de la spec 004.

Parámetros de escala (definiciones de la spec 004):

- **RF-3** (ubicuo): EL SISTEMA medirá en un bloque: longitud de traza de cada junta (la mayor sobre
  cada cara libre, o la total, según pida el programa), persistencia máxima de cada junta, volumen,
  peso (volumen por peso específico), área de la cara expuesta, altura de vértice y longitud en una
  dirección dada.

Escalado:

- **RF-4** (ubicuo): EL SISTEMA escalará un bloque con un factor lineal s ∈ (0, 1] desplazando los
  planos de junta paralelamente hacia el interior y conservando las caras libres, de forma que con
  una cara libre plana el resultado es el homotético del bloque máximo de razón s.
- **RF-5** (ubicuo): EL SISTEMA hallará, para un parámetro y un valor límite, el mayor s para el que
  el parámetro del bloque escalado no pasa del límite (s = 1 si el bloque máximo ya cumple).
- **RF-6** (ubicuo): EL SISTEMA aplicará, con varios límites, el menor de los s de RF-5 y dirá qué
  parámetro gobernó y su valor.
- **RF-7** (ubicuo): EL SISTEMA devolverá el bloque escalado como un bloque de la spec 004, con su
  factor s, el parámetro que gobernó y los valores actual y límite de cada parámetro dado.
- **RF-8** (opcional): DONDE la propiedad de una junta tenga continuidad por persistencia o por
  longitud de traza, EL SISTEMA usará ese valor como límite de esa junta en RF-6.
- **RF-9** (no deseado): SI un límite no es positivo o el parámetro es nulo en el bloque máximo,
  ENTONCES EL SISTEMA lo rechazará con el nombre del parámetro.

Cuñas de encaje (añadido el 2026-12-06, desde la spec 004, que retiró su RF-22):

- **RF-11** (opcional): DONDE un programa pida reducir una cuña de encaje (la que no llega a la
  cresta: S-004, RF-7), EL SISTEMA escalará el bloque con RF-4 y dará el mayor s ≤ 1 para el que el
  bloque escalado toca una recta dada (la cresta), y dirá si no hay tal s. Fuente: manual de teoría
  de cuñas con junta basal del programa de referencia de taludes, §5 («se escala hacia abajo hasta
  que corta la cresta»). Depende del centro de la homotecia (duda abierta).

Lotes:

- **RF-10** (ubicuo): EL SISTEMA escalará N bloques con N juegos de límites (las muestras del
  probabilístico) y devolverá s, el parámetro que gobernó y las medidas escaladas como arrays de N.

## Requisitos no funcionales

- **Validación numérica**:
  - Identidades de la homotecia con una cara libre plana: volumen × s³, áreas × s², trazas,
    persistencias, alturas y longitudes × s, a 1e-12 relativo; límite de volumen V* → s =
    (V*/V)^(1/3).
  - Monotonía: cada parámetro crece con s (comprobado en 100 bloques aleatorios), de modo que RF-5
    tiene solución única.
  - Caso del programa de taludes por defecto, rotura plana: persistencia máxima del plano de rotura
    27,67 m, volumen 555,5 m³, peso 14 443,1 kN (captura 122): validación conjunta con OGR
    SupraBlock, que da la geometría.
  - Caso de partida del programa de túneles: alturas de vértice y longitudes de la tabla del
    análisis tras escalar con los valores que se elijan, validación conjunta con OGR InfraBlock
    [NECESITA ACLARACIÓN: no hay caso escalado capturado].
  - Bloque máximo: túnel cuadrado del manual de teoría del programa de túneles (§7), cuña de techo
    de volumen 3,375 m³ como bloque máximo de su código.
- **Rendimiento**: 10⁴ bloques escalados con dos límites en menos de 2 s.

## UX

No toca la interfaz (el diálogo lo hace cada programa). Nombres fijados: «Scale block» / «Escalar
bloque», «Trace length» / «Longitud de traza», «Maximum persistence» / «Persistencia máxima»,
«Volume» / «Volumen», «Weight» / «Peso», «Face area» / «Área de la cara», «Apex height» / «Altura
de vértice», «Out-of-plane length» / «Longitud fuera del plano», «Scaled by» / «Escalado por»,
«Maximize» / «Bloque máximo».

## Casos límite

- Cara libre no plana (bóveda del túnel): el escalado no es una homotecia; RF-4 sigue definiéndolo
  por desplazamiento de las juntas.
- Límite mayor que el parámetro del bloque máximo (s = 1, sin escalar).
- Prisma (dos juntas de igual rumbo) cuya longitud la fija otra cara: el escalado no la cambia si
  esa cara no es de junta.
- Varios límites que dan el mismo s (empate: se dice el primero en un orden fijo).
- Bloque que se vuelve degenerado al escalar (s → 0).

## Fuera de alcance

- El análisis de persistencia por celdas y el diseño de bancos (OGR SupraBlock).
- El escalado dependiente de la posición en el túnel (OGR InfraBlock), que llama aquí con sus
  límites.
- El tamaño mínimo de cuña (peso y ángulo de vértice mínimos) como filtro de cada programa.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Identidades y caso del bloque máximo dentro de tolerancia, con la fuente.
- [ ] Cada parámetro de escala con un test que demuestra que gobierna cuando es el más restrictivo.

## Dudas abiertas

- [NECESITA ACLARACIÓN: RF-11. «Escalar hacia abajo hasta que toca la cresta» solo tiene solución
  si, al reducirse, el bloque se acerca a la cresta, y eso depende del centro de la homotecia (duda
  siguiente): con un centro mal elegido la cuña reducida se aleja de la cresta y no la toca nunca.
  Hay que comprobarlo con los ficheros de ejemplo de cuñas con junta basal del programa de
  referencia (no están en `../Referencias/`) antes del plan.]
- [NECESITA ACLARACIÓN: ¿cuál es el centro de la homotecia en los programas de referencia (el
  vértice interior, un punto de la cara libre, el de la cara expuesta)? Con cara libre plana, RF-4
  propone mantener la cara en su plano; si el programa de referencia escala respecto al vértice
  interior, la cuña escalada se aleja de la cara y cambia el resultado.]
- [NECESITA ACLARACIÓN: en el programa de taludes, la traza de una junta es la mayor entre la cara
  del talud y la superior y se escala la de la cara del talud; ¿se mantiene ese convenio en el
  núcleo o lo resuelve OGR SupraBlock?]
- [NECESITA ACLARACIÓN: ¿el «Maximize» del programa de túneles es el bloque máximo de RF-1 o deshace
  un escalado anterior?]
