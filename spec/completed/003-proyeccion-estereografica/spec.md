# Spec 003 — Proyección estereográfica (geometría)

> Estado: **completada** (2026-12-06). Aprobada el mismo día, junto con su plan y sus tareas.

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

La necesitan (dependencia dura): C-014, S-010.

Última reevaluación: 2026-12-06 (`/sdd-clarify` contra la spec 002 terminada y su código, las specs
de este repositorio, las de OGR SupraBlock y OGR InfraBlock y la documentación de referencia; las
dudas, resueltas por la propietaria el mismo día: ver «Decisiones de la reevaluación»). C-002
estaba hecha ese día (PR #2).

## Contexto y objetivo

Los dos programas de bloques enseñan sus juntas en una red estereográfica: planos como círculos
máximos etiquetados, polos, intersecciones de pares de juntas, el eje del túnel, las caras del
talud, los polos muestreados en el probabilístico y los que dan rotura resaltados. Los programas de
referencia ofrecen proyección de igual ángulo (por defecto) o de igual área, hemisferio inferior
(por defecto) o superior, y rejillas polar, ecuatorial o de eje personalizado (análisis de interfaz
del programa de taludes, `../../SupraBlock/Referencias/`, capturas 062–064; ayuda del programa de
referencia de estereografía, `../Referencias/`).

Esta spec es **solo la geometría**: de una orientación a un punto del disco unidad y del disco a la
orientación, con las curvas (círculos máximos, menores, conos, rejillas, trazos radiales) como
polilíneas listas para dibujar. El dibujo, los textos, la leyenda y la edición con el ratón son de
la spec 014. Sin Qt.

Sigue el contrato de la spec 002: entradas por lotes, orientaciones como vectores unitarios (los que
dan `plane_normal`, `pole_from_plane`, `line_vector` e `intersection_line`), resultados con `valid` y
`code` por caso, NaN en los casos inválidos, banderas aparte de los errores, `ValueError` para los
errores del programador (un paso no positivo, un método desconocido).

Fuentes de las fórmulas: Priest (1985), *Hemispherical Projection Methods in Rock Mechanics*, a
través de las notas de Amadei, *Hemispherical Projection Methods* (CVEN 5768, Universidad de
Colorado), que reproducen sus ecuaciones (`../Referencias/Bibliografia/hemisphericalmethods.pdf`);
Brady y Brown (2004), *Rock Mechanics for Underground Mining*, 3.ª ed., §9.2.2 (proyección completa,
dentro y fuera del círculo); Wyllie y Mah (2004), cap. 2 y apéndice I (redes polar y ecuatorial,
cono de fricción); la tesis del programa de referencia de estereografía (Diederichs, Universidad de
Toronto), fig. 3.4 «after Priest 1985», ec. 3.2 y su código (`../Referencias/Bibliografia/`).

## Usuarios / actores

- La spec 014 (widget de estereográfica) y, a través de ella, los dos programas (S-010, I-004,
  I-011).
- Los informes de los programas, que guardan imágenes de las vistas abiertas (S-016, I-014).

## Historias de usuario

- H1: Como widget quiero las coordenadas en el disco de cada polo, intersección y círculo máximo,
  en igual ángulo o igual área y en el hemisferio elegido, para dibujarlos.
- H2: Como widget quiero saber qué orientación hay bajo el cursor, también más allá del borde, para
  mostrarla y para mover un polo arrastrándolo.
- H3: Como geotécnico quiero ver los conos de fricción y los conos de una familia, para juzgar de un
  vistazo la cinemática.
- H4: Como widget quiero las rejillas polar, ecuatorial y de eje personalizado como polilíneas,
  para superponerlas.
- H5: Como programa quiero trazos radiales a un acimut (el eje del túnel, los límites laterales) y
  los puntos del borde para las marcas.

## Requisitos funcionales (EARS)

La numeración es estable: los requisitos añadidos en la reevaluación llevan los números 16 a 18.

Proyección de un punto:

- **RF-1** (ubicuo): EL SISTEMA proyectará una línea del hemisferio inferior, dada por su vector
  unitario (spec 002, RF-3 y RF-5), en un punto del disco de radio unidad con el Norte arriba y el
  Este a la derecha: el punto está a la distancia r del centro en la dirección del trend,
  x = r · sen(trend), y = r · cos(trend).
- **RF-2** (ubicuo): EL SISTEMA usará en igual ángulo r = tan((90° − plunge)/2) y en igual área
  r = √2 · sen((90° − plunge)/2) (Priest 1985), de modo que la vertical cae en el centro y la
  horizontal en el borde (r = 1) en las dos.
- **RF-3** (opcional): DONDE se elija el hemisferio superior, EL SISTEMA dibujará la red vista desde
  arriba, con el Norte arriba y el Este a la derecha: una línea (t, p) se dibuja donde caería en el
  hemisferio inferior la línea (t + 180°, |p|), de forma que la red superior es la inferior girada
  180°.
- **RF-4** (ubicuo): EL SISTEMA proyectará el polo de un plano (spec 002, RF-4) y la línea de
  intersección de dos planos (spec 002, RF-13) con RF-1 a RF-3; un caso inválido de la spec 002
  (p. ej. `PARALLEL`) llega como vector NaN y sale con su propio código.
- **RF-5** (evento): CUANDO una línea apunte al otro hemisferio, EL SISTEMA proyectará su opuesta
  (una línea sin sentido, spec 002, RF-23); y, si se pide conservar el sentido, la dibujará en el
  mismo punto y la marcará como «del otro hemisferio».

Proyección inversa:

- **RF-6** (ubicuo): EL SISTEMA dará, para un punto del plano de la red, la línea que se proyecta
  en él con la proyección y el hemisferio elegidos, como vector unitario y como trend y plunge; el
  plano del que es polo se obtiene con la spec 002 (RF-5). En el centro, trend 0° y la marca
  «vertical» (spec 002, RF-8).
- **RF-7** (evento): CUANDO el punto quede fuera del disco unidad, EL SISTEMA dará la línea del otro
  hemisferio que se proyecta allí con la proyección completa (Brady y Brown 2004, §9.2.2) y la
  marcará como «fuera de la red»; en igual área, un punto a más de √2 del centro no corresponde a
  ninguna línea (código `BEYOND_PROJECTION`).

Curvas:

- **RF-8** (ubicuo): EL SISTEMA dará el círculo máximo de un plano como polilínea de las
  proyecciones de las líneas contenidas en él, de borde a borde, con un paso angular máximo dado
  (por defecto 1°); el de un plano horizontal es el borde entero.
- **RF-9** (ubicuo): EL SISTEMA dará, en igual ángulo, el centro y el radio exactos de cada círculo
  máximo y de cada cono (Priest 1985: en esa proyección son circunferencias), y la marca «recta»
  cuando la proyección es una recta (un plano vertical; un cono que pasa por el cenit en el
  hemisferio inferior o por el nadir en el superior). El círculo de un cono es el de la proyección
  completa de las líneas de su eje tal como se da: su parte dentro del disco son las líneas del
  cono en el hemisferio dibujado; las del otro hemisferio, que la polilínea de RF-10 dibuja por sus
  opuestas, están en el círculo del cono de eje opuesto.
- **RF-10** (ubicuo): EL SISTEMA dará el cono de eje dado y semiángulo θ ∈ [0°, 180°] como una
  polilínea; cuando el cono cruza el plano horizontal, la partirá por el borde y la continuará por
  el lado opuesto (las líneas del otro hemisferio por sus opuestas). θ = 0° es un punto, θ = 90° es
  el círculo máximo del plano normal al eje y θ > 90° es el cono de 180° − θ alrededor del eje
  opuesto. Un semiángulo fuera de [0°, 180°] es `SEMI_ANGLE_OUT_OF_RANGE`.
- **RF-11** (ubicuo): EL SISTEMA dará los dos conos de fricción, ambos de eje vertical (Wyllie y Mah
  2004, §2.6): el de polos, de semiángulo φ medido desde el centro (dentro quedan los polos de los
  planos con buzamiento menor que φ), y el de planos e intersecciones, de semiángulo 90° − φ medido
  desde el borde. Un ángulo de fricción fuera de [0°, 90°] es `FRICTION_ANGLE_OUT_OF_RANGE`.
- **RF-12** (ubicuo): EL SISTEMA dará la red de eje dado con el intervalo que se pida (por defecto
  10°): sus meridianos (los círculos máximos que contienen el eje) y sus paralelos (los conos de eje
  el eje de la red y semiángulo múltiplo del intervalo). La red polar es la de eje vertical (000/90)
  y la ecuatorial la de eje horizontal Norte–Sur (000/00).
- **RF-13** (opcional): DONDE se dé una orientación (trend, plunge), EL SISTEMA dará la red de RF-12
  con su eje en esa orientación (rejilla personalizada).
- **RF-14** (ubicuo): EL SISTEMA dará el punto del borde de un acimut, para las marcas del borde
  (cada 10°, y cada 90° con las letras, que pone la spec 014 porque son texto).
- **RF-16** (ubicuo): EL SISTEMA dará el trazo radial de un acimut, del centro al borde o como
  diámetro, en el hemisferio elegido: el eje del túnel (I-004, I-011) y los límites laterales de la
  rotura plana y del vuelco (S-003, S-010).

Lotes y contrato:

- **RF-15** (ubicuo): EL SISTEMA proyectará N orientaciones en una llamada y devolverá un array
  N × 2, con `valid` y `code` por caso y las banderas «del otro hemisferio», «fuera de la red» y
  «vertical» aparte; toda operación de esta spec (también la inversa, las curvas y las redes)
  trabajará por lotes.
- **RF-17** (ubicuo): EL SISTEMA dará las curvas como arrays de tamaño fijo por llamada
  (N × M × 2), con NaN para separar los tramos y para rellenar el final, de forma que una curva
  partida por el borde (RF-10) cabe en la misma forma que una entera.
- **RF-18** (no deseado): SI el paso, el intervalo, la proyección o el hemisferio no son válidos (un
  paso o un intervalo no positivos o no finitos, un intervalo mayor que 90°, un nombre desconocido),
  ENTONCES EL SISTEMA lanzará `ValueError`: son errores del programador, no de un caso del lote.

## Requisitos no funcionales

- **Validación numérica** (regla 1 de `AGENTS.md`), cada caso con su fuente en el test:

  | RF | Caso de contraste | Tolerancia |
  |---|---|---|
  | RF-1, RF-2 | Notas de Amadei (según Priest 1985), ec. 1–2 y 8, y la tesis del programa de referencia de estereografía, ec. 3.2 y su código: plunge 90° → (0, 0); 0° → r = 1; 45° → r = tan 22,5° = 0,414214 (igual ángulo) y √2 · sen 22,5° = 0,541196 (igual área) | 1e-12 (las cifras impresas, a la sexta) |
  | RF-3 | Notas de Amadei, ec. 4 y fig. 2d, y ayuda del programa de referencia de estereografía: el hemisferio superior es el inferior girado 180°, visto desde arriba | 1e-12 |
  | RF-4 | Polo de un plano δ/α en igual ángulo a R · tan(δ/2) hacia α + 180° (notas de Amadei, ec. 12) | 1e-12 |
  | RF-7 | Notas de Amadei, ec. 1 y 3: la línea opuesta cae fuera del círculo, en la dirección opuesta, con Oa · Oa' = R²; Brady y Brown (2004), ec. 9.1 y 9.2 | 1e-12 |
  | RF-9 | Notas de Amadei, ec. 9–11 (círculo máximo: radio R / cos δ, centro a R · tan δ hacia α + 180° en el inferior y hacia α en el superior), ec. 5–6 (cono) y §3–4 (paralelos de la red ecuatorial: radio R · tan φ, centro a R / cos φ; de la polar: radio R · tan(φ/2)); la tesis, fig. 3.4 | 1e-12 |
  | RF-9 | Cada punto de la polilínea de RF-8 y RF-10 equidista del centro de RF-9 | 1e-9 |
  | RF-10 | Igual área conserva el área: el área encerrada por un cono de semiángulo θ en el hemisferio inferior es π (1 − cos θ) sea cual sea su eje (notas de Amadei, §2.3) | 1e-6 relativo |
  | RF-2 | Igual área: la proporción de 10⁵ direcciones uniformes sobre la semiesfera que cae en una corona de la red es su área relativa | 3σ |
  | RF-12, RF-13 | Ayuda del programa de referencia de estereografía (superposición de red): la polar tiene meridianos radiales; la ecuatorial, meridianos que se juntan en N y S; la de eje 000/45, meridianos que se juntan en un punto al Norte, a tan 22,5° = 0,414 del centro en igual ángulo (lectura de su figura) | 1e-12 los cálculos; ±0,05 la lectura |

  - Identidades: inversa ∘ directa = identidad a 1e-10° en todo el disco (salvo el trend en el
    centro), también fuera del disco (RF-7); el polo y el círculo máximo de un mismo plano: el polo
    dista 90° de cada línea del círculo (con la inversa y la spec 002, RF-16).
  - Regla 7: la proyección, el hemisferio, «conservar el sentido», el paso, el intervalo y «diámetro»
    mueven el resultado.
- **Rendimiento** (en el PC de desarrollo, la mejor de tres medidas): 10⁵ polos en menos de 50 ms;
  1000 círculos máximos con paso de 1° en menos de 0,1 s (la estereográfica redibuja todas sus
  juntas en una llamada); la red completa con intervalo de 10° y paso de 1° en menos de 20 ms.
- Sin dependencia de Qt (capa núcleo).

## UX

No dibuja: la spec 014 aplica la guía de interfaz. Los nombres de las opciones se fijan aquí para
los dos programas: «Equal angle» / «Igual ángulo», «Equal area» / «Igual área», «Lower hemisphere» /
«Hemisferio inferior», «Upper hemisphere» / «Hemisferio superior», «Polar grid» / «Rejilla polar»,
«Equatorial grid» / «Rejilla ecuatorial», «Custom grid» / «Rejilla personalizada».

La etiqueta de un plano y su marca de dirección de buzamiento se anclan en la proyección de su línea
de máxima pendiente (α, δ): es la proyección de una línea (RF-1), sin función aparte.

## Casos límite

- Planos y líneas horizontales: los dos extremos del círculo máximo están en el borde, opuestos; el
  círculo máximo de un plano horizontal es el borde entero.
- Conos con semiángulo 0° (un punto), 90° (un círculo máximo) y mayor que 90° (el cono opuesto);
  conos cuyo eje está en el plano horizontal (dos tramos, uno a cada lado).
- Polo de un plano horizontal (centro) y de uno vertical (en el borde, en α + 180° como da la spec
  002, RF-4; el widget puede dibujar también el punto opuesto).
- El eje del túnel con plunge 0° cae en el borde, del lado de su trend.
- Paso o intervalo que no dividen el intervalo de la curva (el paso real es el mayor que no supera
  el pedido); paso o intervalo no positivos (`ValueError`, RF-18).
- Puntos del borde en la inversa: plunge 0°, con el trend de la dirección del punto; puntos fuera
  del disco (RF-7); en igual área, más allá de √2 (`BEYOND_PROJECTION`).
- Lotes vacíos y con casos inválidos mezclados.

## Fuera de alcance

- El dibujo, los textos (también N, E, S, O), la leyenda, las etiquetas, el menú contextual, la
  selección con el cursor y su tolerancia en píxeles, y la regla para arrastrar un círculo máximo
  (spec 014).
- Los contornos de densidad de polos y el agrupamiento de nubes grandes de polos (solo los muestra
  el programa de referencia de estereografía): si hacen falta, su propia spec.
- Las zonas cinemáticas y la envolvente de «daylight» (ningún programa de referencia de taludes ni
  de túneles las dibuja; S-010 RF-21 lo tiene abierto).
- Otras proyecciones (ortográfica, polar de igual distancia).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Las soluciones cerradas y las identidades de «Validación numérica» con su fuente en el test.
- [x] Ninguna importación de Qt (test de capas de la spec 001).

## Decisiones de la reevaluación

[DECIDIDO 2026-12-06, propietaria, tras `/sdd-clarify`]

- **Hemisferio superior** (era duda abierta): visto desde arriba, Norte arriba y Este a la derecha;
  la red superior es la inferior girada 180° (los tres programas de referencia y las notas de
  Amadei).
- **Rejilla personalizada** (era duda abierta): la misma red con el eje en el trend y plunge dados
  (ayuda del programa de referencia de estereografía: «Polar, Equatorial or Custom axis»); una sola
  función de red con eje (RF-12, RF-13).
- **Contornos de densidad** (era duda abierta): fuera; solo el programa de referencia de
  estereografía los tiene.
- **Contrato de la spec 002**: resultados con `valid` y `code`, banderas aparte, entradas como
  vectores, `ValueError` para los errores del programador (RF-15, RF-18).
- **Borde y más allá**: la inversa vale fuera del disco (RF-7) en vez de dar el punto del borde más
  cercano; así el widget pasa un polo al lado opuesto al arrastrarlo (spec 014, casos límite).
- **Curvas de tamaño fijo con NaN** (RF-17), para que cumplan la regla 3 sin tocar la spec 001.
- **Añadidos para los programas**: el trazo radial (RF-16) y el cono de fricción de planos (RF-11).
- **Las letras del borde** son texto y van a la spec 014 (regla 2); el núcleo da los puntos
  (RF-14).
- **Validación**: las figuras de Priest (1985) y el cap. 3 de Hoek y Bray (1981) no están en
  `../Referencias/`; se usan las notas de Amadei (que reproducen las ecuaciones de Priest), Brady y
  Brown (2004), la tesis y la ayuda del programa de referencia de estereografía.
- **Rendimiento**: el círculo máximo se mide por lotes (1000 en 0,1 s) en vez de uno en 0,1 ms; una
  llamada suelta lleva el coste fijo de los lotes y el widget redibuja todos a la vez.

## Dudas abiertas

Ninguna.
