# Spec 009 — Normas de diseño y coeficientes parciales

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e
> implementada el mismo día a petición de la propietaria (adaptarla al estado del código, de la
> bibliografía y de la documentación, planificarla y hacer todas sus tareas). Las decisiones de la
> reevaluación están al final, con su evidencia, para su revisión; las que no tienen fuente están
> marcadas **[SIN FUENTE]**.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-006 Equilibrio de bloque rígido | este repositorio | **dura** | `006-equilibrio-de-bloque-rigido` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-016c (el editor de normas). Como blanda: S-001, S-004, S-008,
S-009, I-001, I-003, I-009 (roadmap de Block).

Última reevaluación: 2026-12-17, para el cambio del 2026-12-17 (contra `ogr_coreblock.design` y `ui/editors/standards.py` tal como están en la `v0.1.16`, el uso de las normas predefinidas en OGR SupraBlock y OGR InfraBlock y BS 8006-1:2010); C-006 sigue hecha. La anterior, 2026-12-07 (`/sdd-clarify` contra la 006 terminada y su código
—`ogr_coreblock.mechanics.block_equilibrium` con `weight`, `active`, `passive`, `seismic`—, las
terminadas de las que toma los datos que factoriza —005 (`StrengthModel`, `params` (N, 4),
`waviness`, `shear_force` con la tracción σt · A o d · A), 007 (la fuerza del agua) y 008
(`BOLT_PARAMETERS` T, P, A, B, Lb, S, la tabla del bulón de usuario, la resistencia de la gunita y
su RF-19, que espera los parámetros ya divididos)—, la 016 en borrador (RF-20 y RF-21, el editor de
normas), el roadmap de Block (coincide con la tabla de arriba) y la documentación de
`../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: la ayuda «Design Standard» de los
programas de referencia de taludes, de cuñas en taludes, de rotura plana, de vuelco y de túneles; los
tutoriales de diseño con el Eurocódigo 7 de los programas de cuñas en taludes (con sus resultados), de
rotura plana y de vuelco, con las capturas de sus diálogos de coeficientes; la ayuda de cargas del
programa de taludes («Load Action and Load Effect») y su análisis de interfaz (capturas 027–031, 084 y
097; túneles: 035). C-006 está hecha (`spec/completed/`, «Hecho» en el roadmap, PR #6).

## Contexto y objetivo

Los programas de referencia permiten calcular con coeficientes parciales en lugar de un FS global:
se elige una norma (ninguna o el Eurocódigo 7 en sus enfoques DA1-C1, DA1-C2, DA2 y DA3) o una de
usuario creada a partir de otra, se ven sus coeficientes, y se importan y exportan las de usuario
(análisis de interfaz del programa de taludes, `../../SupraBlock/Referencias/`, capturas 027–031; del
de túneles, `../../InfraBlock/Referencias/`, `03` y captura 035). El diálogo «Partial Factors» agrupa
los coeficientes en acciones permanentes y variables (desfavorables y favorables, que multiplican),
parámetros del material (que dividen), resistencia, anclajes, coeficiente sísmico y, en los programas
de cuñas en taludes, rotura plana y vuelco, presión de agua y resistencia de la gunita; cada fila dice
si multiplica o divide. Los coeficientes se aplican **antes** del cálculo y dan valores de cálculo; el
número que sale es un factor de sobredimensionamiento que ha de ser mayor que 1 (las ayudas).

El núcleo guarda las normas y sus coeficientes, los aplica a los datos que reciben las specs 005,
006 y 008 (parámetros de las juntas, peso, cargas, agua, sismo, bulones y gunita) y lee y escribe las
normas de usuario. El diálogo es de la spec 016 (RF-20, RF-21).

Fuentes: EN 1997-1:2004 (Eurocódigo 7), anejo A, valores recomendados (tablas A.3, A.4, A.12 y
A.14), comprobados contra Frank et al. (2004), *Designers' Guide to EN 1997-1*, pp. 31–33 y 192; el
principio de origen único (EN 1997-1, 2.4.2(9)P, nota) tal como lo aplican los tutoriales de los
programas de referencia; Bond y Harris (2008), *Decoding Eurocode 7*, que citan esos tutoriales (no
está en `Referencias/`).

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que eligen la norma en la configuración del proyecto, clasifican
  sus cargas (permanente o variable; desfavorable, favorable o neutra) y llaman al núcleo con los
  valores de cálculo.
- Las specs 005 (a través de la 006), 006 y 008, que reciben parámetros, acciones y capacidades ya
  factorizados.
- La spec 016c, que edita las normas con los nombres, símbolos y sentidos de esta.
- El geotécnico que proyecta con el Eurocódigo 7.

## Historias de usuario

- H1: Como geotécnico quiero elegir un enfoque del Eurocódigo 7 y obtener el factor de
  sobredimensionamiento del bloque, para justificar el proyecto.
- H2: Como geotécnico quiero ver los coeficientes de cada norma y crear la mía a partir de una.
- H3: Como geotécnico quiero exportar mis normas de usuario e importarlas en otro proyecto o en el
  otro programa.
- H4: Como programa quiero saber qué coeficiente se aplica a cada dato y en qué sentido, sin
  repetirlo en cada programa.

## Requisitos funcionales (EARS)

Los coeficientes son adimensionales. Los valores a los que se aplican, en las unidades internas
(kN, kPa, kN/m, grados); ejes x Este, y Norte, z arriba.

Coeficientes y normas:

- **RF-1** (ubicuo): EL SISTEMA describirá una norma con su nombre y estos quince coeficientes, cada
  uno con su clave, su símbolo, su grupo y su sentido (× multiplica, ÷ divide):
  acciones permanentes desfavorable γG (×) y favorable γG (×); acciones variables desfavorable γQ (×)
  y favorable γQ (×); parámetros del material: cohesión efectiva γc′ (÷), coeficiente de rozamiento
  γφ′ (÷, sobre tan φ′), peso específico γγ (÷) y resistencia al corte de los otros modelos (÷);
  resistencia: del terreno γRe (÷); anclajes γa: tracción y placa (÷), adherencia (÷) y corte (÷);
  coeficiente sísmico (×); presión de agua (×); resistencia a corte de la gunita (÷).
- **RF-2** (ubicuo): EL SISTEMA tendrá la norma «Ninguna» con todos los coeficientes iguales a 1,
  que deja el cálculo idéntico bit a bit al de sin norma.
- **RF-3** (ubicuo): EL SISTEMA tendrá predefinidas las normas del Eurocódigo 7 con los valores
  recomendados del anejo A de EN 1997-1:2004, para taludes (acciones del terreno como geotécnicas):

  | Coeficiente | DA1-C1 (A1+M1+R1) | DA1-C2 (A2+M2+R1) | DA2 (A1+M1+R2) | DA3 (A2+M2+R3) |
  |---|---|---|---|---|
  | γG desfavorable / favorable | 1,35 / 1,00 | 1,00 / 1,00 | 1,35 / 1,00 | 1,00 / 1,00 |
  | γQ desfavorable / favorable | 1,50 / 0 | 1,30 / 0 | 1,50 / 0 | 1,30 / 0 |
  | γc′ / γφ′ | 1,00 / 1,00 | 1,25 / 1,25 | 1,00 / 1,00 | 1,25 / 1,25 |
  | γγ | 1,00 | 1,00 | 1,00 | 1,00 |
  | Otros modelos | 1,00 | 1,25 | 1,00 | 1,25 |
  | γRe | 1,00 | 1,00 | 1,10 | 1,00 |
  | γa (tracción y placa, adherencia, corte) | 1,10 | 1,10 | 1,10 | 1,00 |
  | Sísmico / agua / gunita | 1,00 | 1,00 | 1,00 | 1,00 |

- **RF-4** (ubicuo): EL SISTEMA tendrá predefinida la norma BS 8006-1:2010, sección 7 (taludes
  reforzados), con los coeficientes del estado límite último de su tabla 21 llevados a las quince
  filas como dice el «Cambio 2026-12-17». (Retirada en la reevaluación del 2026-12-07 por falta de
  fuente; vuelve con el cambio del 2026-12-17.)
- **RF-5** (ubicuo): EL SISTEMA no permitirá cambiar las normas predefinidas: son de solo lectura y
  una norma de usuario es siempre una norma nueva.
- **RF-6** (evento): CUANDO se cree una norma de usuario, EL SISTEMA la iniciará con los
  coeficientes de la norma de partida elegida (y los cambios que se den) y con un nombre único entre
  los que ya existen.
- **RF-7** (no deseado): SI un coeficiente no es un número finito positivo (salvo los favorables
  variables, que pueden ser 0), ENTONCES EL SISTEMA lo rechazará con la clave del coeficiente.

Normas de usuario en archivo:

- **RF-8** (ubicuo): EL SISTEMA exportará e importará normas de usuario en un formato de texto
  propio (JSON), legible, con nombre de formato y número de versión, y cada coeficiente por su clave.
- **RF-9** — retirada en la reevaluación (2026-12-07): leer el formato de normas del programa de
  referencia pasa a «Fuera de alcance» (ver «Decisiones»).
- **RF-10** (no deseado): SI al importar un nombre ya existe (entre los que se den o en el mismo
  archivo), ENTONCES EL SISTEMA le dará un nombre nuevo sin sobrescribir la existente y dirá qué
  nombres cambió.
- **RF-17** (no deseado): SI el archivo no es JSON, no es de este formato, es de una versión más
  nueva, o una norma no tiene nombre o tiene un coeficiente desconocido, que falta o no válido,
  ENTONCES EL SISTEMA rechazará el archivo entero con el motivo como clave (y la del coeficiente).

Aplicación al cálculo (valores de cálculo, antes de llamar a las specs 006 y 008):

- **RF-11** (ubicuo): EL SISTEMA dará los parámetros de cálculo de una junta: con Mohr-Coulomb
  c/γc′, arctan(tan φ / γφ′) y σt/γc′; con Barton-Bandis y la curva potencial, los parámetros sin
  cambiar y la resistencia (corte y tracción) dividida por el coeficiente de los otros modelos; la
  ondulación sigue al rozamiento de su modelo (arctan(tan i / γφ′) con Mohr-Coulomb; dentro de la
  resistencia dividida con los otros dos); y en los tres, la resistencia de la cara (corte y
  tracción) dividida además por γRe. Lo dividido como resistencia sale como un **divisor de la
  resistencia** por junta.
- **RF-18** (ubicuo): EL SISTEMA aceptará en el equilibrio del bloque (spec 006) un divisor de la
  resistencia por cara, que divide la resistencia al corte Sᵢ y la de tracción de esa cara en los
  tres FS y en la presión necesaria; sin él, el cálculo es idéntico bit a bit al de la spec 006.
- **RF-12** (ubicuo): EL SISTEMA dará los valores de cálculo de las acciones: el peso del bloque
  W · γG,desfavorable / γγ (entero, por el principio de origen único); una carga externa por su
  coeficiente según su clase, que da el programa (permanente o variable; desfavorable, favorable o
  neutra: ×1); la fuerza del agua por el de presión de agua; y el coeficiente sísmico por el suyo.
- **RF-13** (ubicuo): EL SISTEMA dará los parámetros de cálculo de los bulones (spec 008, RF-19):
  la tracción T, la placa P, la fuerza F del bulón simple y las capacidades de la tabla del bulón de
  usuario divididas por γa de tracción y placa; el anclaje A y la adherencia B por γa de adherencia
  (los dos son arrancamiento); la capacidad a corte S por γa de corte; la longitud adherida sin
  cambiar. Y la resistencia a corte de la gunita dividida por su coeficiente. La presión de
  sostenimiento no se factoriza.
- **RF-14** (estado): MIENTRAS la norma elegida no sea «Ninguna», EL SISTEMA dirá que el resultado
  es un factor de sobredimensionamiento (resistencia de cálculo / efecto de cálculo de las
  acciones), para que no se confunda con un FS global.
- **RF-15** (ubicuo): EL SISTEMA dará de una norma su nombre, si es predefinida y cada coeficiente
  con su clave, símbolo, grupo, sentido y valor, para que el resultado cite la norma usada.
- **RF-16** (ubicuo): EL SISTEMA aplicará los coeficientes a lotes de N casos sin cambiar su forma,
  con la norma (sus coeficientes como un array) común o una por caso.
- **RF-19** (no deseado): SI un dato que se factoriza no es válido (el de su spec: parámetros de
  junta, peso, fuerza, coeficiente sísmico, parámetros de bulón, resistencia de la gunita), un
  coeficiente no es válido (RF-7), la clase de una carga no existe, o un divisor de la resistencia no
  es finito y positivo, ENTONCES EL SISTEMA rechazará el caso con un código que nombra el dato, sin
  parar el lote.

## Requisitos no funcionales

- **Validación numérica**:
  - «Ninguna»: resultado idéntico bit a bit al de sin norma en ORWA (FS 1,751) y en el caso de
    partida de túneles (spec 006), pasando todos los datos por las funciones de cálculo.
  - A mano: c = 10 kPa, φ = 35° con M2 → 8 kPa y 29,256°; los ángulos que escriben los tutoriales de
    los programas de referencia: arctan(tan 35°/1,25) = 29,256° (29,2561 en el panel del de rotura
    plana), arctan(tan 40°/1,25) = 33,87°, arctan(tan 33°/1,25) = 27,45°, arctan(tan 35°/1,1) =
    32,48°.
  - Tutorial de diseño con el Eurocódigo 7 del programa de referencia de cuñas en taludes (su modelo
    por defecto: juntas 45/125 y 70/225, φ = 35°, c = 0, peso 80,258 MN, FS 0,9886): con un bulón
    simple activo de 1 MN (trend 5°, plunge 25°), FS 1,0110 sin norma y 0,8072 con DA1-C2; con una
    carga externa variable desfavorable de 20 MN (115°/55°), FS 0,8562 sin norma y 0,7686 con DA2,
    pasando por 0,8838 (solo el peso) y 0,8034 (peso y γRe); a ±0,0001.
  - Coeficientes de cada norma predefinida: contra EN 1997-1 (Frank et al. 2004) y contra las
    capturas de los diálogos de los programas de referencia (DA1-C1, DA1-C2 y DA2).
  - Cada coeficiente mueve el número donde se aplica (regla 7).
- **Rendimiento**: 10⁶ juntas mezcladas y 10⁶ pesos con su norma en menos de 0,5 s.
- Formato de exportación legible, con número de versión, sin datos personales.
- Sin textos: grupos, coeficientes, normas predefinidas, clases de carga y motivos como claves o
  códigos que traduce la interfaz.

## UX

No toca la interfaz (diálogo en la spec 016). Nombres fijados: «Design standard» / «Norma de
diseño», «Partial factors» / «Coeficientes parciales», «Permanent actions» / «Acciones
permanentes», «Variable actions» / «Acciones variables», «Unfavourable» / «Desfavorable»,
«Favourable» / «Favorable», «Neutral» / «Neutra», «Material parameters» / «Parámetros del material»,
«Effective cohesion» / «Cohesión efectiva», «Coefficient of shearing resistance» / «Coeficiente de
rozamiento», «Weight density» / «Peso específico», «Shear strength (other models)» / «Resistencia
al corte (otros modelos)», «Resistance» / «Resistencia», «Earth resistance» / «Resistencia del
terreno», «Anchorage» / «Anclajes», «Tensile and plate strength» / «Tracción y placa», «Bond
strength» / «Adherencia», «Shear strength» / «Corte», «Seismic coefficient» / «Coeficiente
sísmico», «Water pressure» / «Presión de agua», «Shotcrete shear strength» / «Resistencia a corte de
la gunita», «Over-design factor» / «Factor de sobredimensionamiento», «None» / «Ninguna»,
«Eurocode 7, Design Approach 1, Combination 1» / «Eurocódigo 7, enfoque 1, combinación 1» (y las
otras tres igual).

## Casos límite

- Norma de usuario con todos los coeficientes a 1 (da los mismos números que «Ninguna», pero se
  marca como norma: RF-14).
- Una carga que es favorable en un bloque y desfavorable en otro del mismo lote: la clase va por
  caso.
- Coeficientes que hacen φ de cálculo casi nulo (arctan de un número pequeño: positivo, sin error).
- Importar un archivo con coeficientes que el núcleo no conoce o le faltan (RF-17), o con dos normas
  del mismo nombre (RF-10).
- Coeficiente favorable variable 0: la carga favorable variable desaparece (Eurocódigo 7).
- Un lote vacío; una norma por caso.

## Fuera de alcance

- Otras normas (AASHTO, normas nacionales, BS 8006-2 y las secciones de BS 8006-1 que no son la 7),
  coeficientes de modelo y el análisis por estados límite de servicio. Una norma así se crea como
  norma de usuario.
- De BS 8006-1:2010, sección 7: el coeficiente del material del refuerzo fm y el de las
  consecuencias de la rotura fn (dependen del producto, su vida útil y la categoría de la obra: norma
  de usuario), el deslizamiento suelo-suelo en la base (estabilidad externa del bloque reforzado) y
  la comprobación con FS ≥ 1,3 sin coeficientes cuando ru > 0,15 o hay nivel freático en el bloque
  reforzado (7.2.6): la decide el programa.
- Leer el formato de normas de los programas de referencia (no hay archivo de muestra).
- Decidir si una carga es favorable o desfavorable: lo dice el programa (RF-12).
- Los coeficientes de resistencia sin drenaje (γcu) y de compresión de anclajes: ningún modelo del
  núcleo los usa (regla 7).
- Factorizar la presión de sostenimiento y la necesaria (spec 006): la necesaria sale ya con los
  valores de cálculo de lo demás.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Valores de cada norma predefinida contrastados con la fuente y con la referencia (DA3 solo con
      la fuente: no hay captura).
- [x] Cada coeficiente con un test que demuestra que mueve el número donde se aplica (regla 7).

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Cómo aplica los coeficientes el programa de referencia (eran dudas abiertas)**: lo dicen los
  tutoriales de diseño con el Eurocódigo 7 de los programas de cuñas en taludes, de rotura plana y de
  vuelco, que reconstruyen cada resultado «sin norma» con un modelo equivalente: DA1-C2 = φ con
  arctan(tan φ/1,25), cohesión /1,25, cargas variables desfavorables ×1,3 y la capacidad de los
  bulones /1,1; DA2 = **el peso específico entero ×1,35** («aplicar un solo coeficiente a las acciones
  del mismo origen», principio de origen único), la **resistencia total de la junta /1,1**
  ((N tan φ + c)/1,1: γRe) y la carga externa variable desfavorable ×1,5. El núcleo reproduce sus
  resultados a ±0,0001 con esa lectura (prototipo del 2026-12-07). De ahí RF-11 (γRe divide la
  resistencia de la cara) y RF-12 (el peso entero por γG desfavorable).
- **Favorable o desfavorable (era duda abierta)**: el programa de taludes deja elegir en cada carga
  de presión y puntual su acción (permanente o variable) y su efecto (favorable, desfavorable o
  neutro) («Load Action and Load Effect», ayuda de cargas). El núcleo no lo decide: la clase llega con
  la carga, por caso. Neutra = sin coeficiente **[SIN FUENTE: la ayuda no dice qué hace la neutra]**.
- **Coeficientes que se añaden**: presión de agua (×) y resistencia a corte de la gunita (÷), filas de
  los diálogos de los programas de cuñas en taludes, rotura plana y vuelco, con valor 1 en DA1-C1,
  DA1-C2 y DA2 (capturas de sus tutoriales y de la ayuda de vuelco). Con ellos el agua ya no va por γG
  (la spec lo daba por supuesto): EN 1997-1, 2.4.6.1, permite fijar el agua de cálculo con un margen
  en su nivel en lugar de con un coeficiente, y los programas la dejan en 1. DA3: 1 **[SIN FUENTE:
  no hay captura de DA3]**.
- **Anclajes**: el programa de taludes tiene cuatro γa (tracción y placa, corte, compresión,
  adherencia) y los otros uno («Bolt tensile capacity»), 1,1 en DA1-C1, DA1-C2 y DA2. EN 1997-1,
  tabla A.12 (anclajes pretensados): γa = 1,1 en R1 y R2 y 1,0 en R3; de ahí DA3 = 1,0 **[sin captura
  de DA3]**. El anclaje A del anclado mecánicamente va con la adherencia (su fallo es arrancamiento,
  spec 008, RF-4; el plan de la 008 lo ponía con la tracción y placa: es de esta spec). El bulón simple
  y la tabla del de usuario, con la tracción (el tutorial divide la fuerza simple de 1 MN por 1,1). [DECIDIDO 2026-12-17, propietaria: se conservan los tres coeficientes de anclajes, el agua y el peso
  de la gunita mayorado; ver «Ondulación y tracción de la junta».]
- **Sin coeficiente que no actúe (regla 7)**: γcu y el γa de compresión, que la spec tenía, salen: el
  núcleo no tiene resistencia sin drenaje y un bulón comprimido no da fuerza (spec 008). γγ se queda:
  divide el peso (RF-12), aunque vale 1 en todas las predefinidas (EN 1997-1, tabla A.4; captura de
  DA1-C2).
- **Ondulación y tracción de la junta** **[SIN FUENTE]**: ninguna ayuda dice qué les hace la norma.
  La ondulación es rozamiento añadido (Miller 1988, spec 005): sigue al coeficiente de rozamiento de
  su modelo. La resistencia a tracción σt de Mohr-Coulomb es una ordenada en el origen como c: va con
  γc′. Las dos, como toda resistencia de la cara, entran en γRe.
  [DECIDIDO 2026-12-17, propietaria: se conserva el criterio del núcleo, el prudente, que sigue
  EN 1997-1 coeficiente a coeficiente. Contraste de OGR InfraBlock con el programa de referencia de túneles
  (su R01-24, petición `../../Promps/2026_12_17_infrablock_pide_coreblock_coeficientes_parciales_en_tuneles.md`):
  las cuatro combinaciones del Eurocódigo 7 coinciden; la referencia no reduce la ondulación (FS −2 a −7 %
  aquí) ni la tracción de la junta (−8 a −20 %), no mayora el peso de la gunita (−2 %) y tiene un solo
  coeficiente de anclajes. La diferencia se dice en la ayuda de cada programa; sin cambio de código.]
- **BS 8006:1995 (RF-4 retirada)**: no hay en `Referencias/` ni en las capturas ningún valor de sus
  coeficientes ni de cómo se reparten en las filas del diálogo; es una norma de taludes reforzados con
  geosintéticos, ajena a los bloques de roca. Se puede crear como norma de usuario. [Superada por el
  «Cambio 2026-12-17»: ya hay fuente, BS 8006-1:2010, que sustituye a la de 1995.]
- **Formato del programa de referencia (RF-9 retirada)**: no hay archivo de muestra (la captura 029
  solo enseña el diálogo de abrir) y la regla 9 prohíbe nombrar su extensión. El intercambio entre los
  dos programas de la suite va por el formato propio (RF-8).
- **Norma de usuario igual que «Ninguna»**: se marca como factor de sobredimensionamiento (es una
  norma elegida), aunque dé los mismos números.
- **El divisor de la resistencia en la 006 (RF-18)**: Barton-Bandis no se puede dividir cambiando
  sus parámetros, y γRe divide la resistencia total; la 006 gana un argumento opcional, por cara, que
  no cambia nada si no se da. Es un cambio compatible de la interfaz de la 006, motivado aquí.
- **Validación cambiada**: los ejemplos de Bond y Harris (2008) no están en `Referencias/`; los
  sustituye el tutorial del programa de cuñas en taludes, que da FS con y sin norma (seis números) y
  sus modelos equivalentes. El contraste con el caso por defecto del programa de taludes con cada norma
  necesita capturas que no hay: sin cohesión, cargas ni sostenimiento su FS solo cambia por tan φ
  (DA1-C2 y DA3: /1,25; DA2: /1,1; DA1-C1: igual), una cuenta que no añade nada al tutorial.

## Cambio 2026-12-17: BS 8006-1:2010, sección 7, como norma predefinida (RF-4)

[PEDIDO 2026-12-17 por OGR SupraBlock (su R01-20, parte B de
`../../Promps/2026_12_17_suprablock_pide_coreblock_normas_r01_20.md`), con la decisión de la propietaria
de pedirlo al núcleo. Aprobado por la propietaria el 2026-12-17 («Aprobados, al plan»), con las tres decisiones propuestas.]

Fuente: BS 8006-1:2010, *Code of practice for strengthened/reinforced soils and other fills*, sección 7
(taludes reforzados), que sustituye a BS 8006:1995 junto con BS 8006-2:2011
(`../../SupraBlock/Referencias/Bibliografia/`, privada: se lee, no se copia). Leído aquí el 2026-12-17:
tabla 21 (7.2.1, estado límite último), 7.2.2 a 7.2.6 y las ecuaciones del método de rebanadas
(7.4.4.3).

- Tabla 21: peso específico del terreno ffs = 1,5; cargas muertas exteriores ff = 1,2; cargas vivas
  exteriores fq = 1,3; fms = 1,0 sobre tan φ′p y 1,6 sobre c′; fm del refuerzo según el producto y su
  vida útil (5.3.3, anejo A); deslizamiento sobre el refuerzo fs = 1,3; arrancamiento fp = 1,3;
  deslizamiento suelo-suelo en la base fs = 1,2. fn (tabla 9) sobre la resistencia del refuerzo
  (7.2.5). La presión de poro no lleva coeficiente (7.2.6). No hay combinaciones de cargas para
  taludes (las de la tabla 12 son de muros, sección 6).
- 7.4.4.3: el peso de cada rebanada va por ffs y la sobrecarga por fq en el momento que desestabiliza
  **y** en el que resiste: un coeficiente por carga, favorable o no.

Cómo van las quince filas (RF-1):

| Fila | Valor | De dónde |
|---|---|---|
| γG desfavorable | 1,2 | ff, cargas muertas exteriores |
| γG favorable | 1,2 | ff; ver decisión 2 |
| γQ desfavorable | 1,3 | fq |
| γQ favorable | 1,3 | fq; ver decisión 2 |
| γc′ | 1,6 | fms sobre c′ |
| γφ′ | 1,0 | fms sobre tan φ′p |
| γγ | 0,8 | el peso del bloque × 1,2 / 0,8 = × 1,5 (ffs); ver decisión 1 |
| Resistencia al corte (otros modelos) | 1 | la sección 7 solo trata c′ y φ′p |
| γRe | 1 | no hay; fs = 1,2 es el deslizamiento de la base del bloque reforzado (estabilidad externa) |
| γa tracción y placa | 1 | fm y fn dependen del producto y de la obra: norma de usuario |
| γa adherencia | 1,3 | fp, arrancamiento |
| γa corte | 1 | fs = 1,3 es el terreno que desliza sobre el refuerzo, no el corte del bulón |
| Sísmico, agua, gunita | 1 | no los trata; la presión de poro va sin coeficiente (7.2.6) |

- **RF-4** vuelve, con la tabla de arriba.
- **RF-15** sin cambio: su nombre es una clave más, «bs_8006_1_2010_section_7», que traduce la interfaz.
- UX (nombres fijados): «BS 8006-1:2010, reinforced slopes» / «BS 8006-1:2010, taludes reforzados».
  [CAMBIADO 2026-12-18 por la propietaria («Taludes reforzados»): era «BS 8006-1:2010, Section 7 (reinforced
  slopes)» / «… sección 7 (taludes reforzados)», y en español ensanchaba la ventana de ajustes de OGR InfraBlock,
  que lleva el editor de normas, a 1385 px (su `test_the_dialog_fits_the_screen_in_both_languages`, 1366 px como
  mucho), al comprobar la versión contra su suite antes de etiquetarla. La sección 7 es la de taludes
  reforzados: el nombre corto dice lo mismo.]

Decisiones del cambio:

1. **El peso por γγ = 0,8** **[DECIDIDO 2026-12-17, propietaria]**. El peso del bloque va × 1,5 (ffs) y las cargas permanentes
   exteriores × 1,2 (ff). RF-12 ya da el peso como W · γG,desfavorable / γγ, así que γγ = 1,2/1,5 = 0,8
   da el × 1,5 sin cambiar el formato. Descartado: un coeficiente nuevo del peso al final de los quince:
   cambia el número de coeficientes, los arrays (N, 15) de los programas, el archivo de normas de
   usuario (versión nueva) y los proyectos de los dos programas, por una norma. El precio: la tabla
   enseña «Peso específico ÷ 0,8», que el texto «a qué se aplica» de la 016 (cambio del 2026-12-17)
   explica en el programa.
2. **Las cargas favorables con el mismo coeficiente que las desfavorables** **[DECIDIDO 2026-12-17, propietaria]**, como hace
   7.4.4.3 y porque la tabla 21 no distingue. Descartado: 1 y 0 como el Eurocódigo 7, más prudente con
   una carga que estabiliza, pero sin fuente en la sección 7 (la propia norma dice que mayorar una carga
   no siempre es desfavorable). Quien quiera ese criterio crea una norma de usuario a partir de esta.
3. **El programa de túneles también la ve** **[DECIDIDO 2026-12-17, propietaria]**: las normas predefinidas son una lista
   común y el editor de la 016 las enseña todas; OGR InfraBlock la verá en su lista. Descartado: una
   lista de normas por programa, que no ha pedido nadie. Si la propietaria la quiere, es un cambio de
   la 016 (el editor con las normas predefinidas que da el programa).

Compatible: una clave nueva en las normas predefinidas, sin cambiar ninguna otra ni el formato. Un
proyecto o un archivo con una norma de usuario que se llame como la clave nueva tendría que cambiar
de nombre (RF-10 ya lo hace al importar). Dependencias sin cambio.

Validación (regla 1), contra la cuenta a mano con la norma, no contra el programa de referencia:
rotura plana en seco de un metro, talud de 20 m a 50°, junta a 35°, c = 10 kPa, φ = 32°, γ = 26 kN/m³,
cara superior horizontal; W = γH²(cot ψp − cot ψf)/2 = 3063,05 kN, L = H/sen ψp = 34,869 m;
FS = (c/1,6 · L + 1,5 W cos ψp tan φ) / (1,5 W sen ψp) = 0,975101413222629 (sin norma,
1,0908751045693506). Los valores de cálculo de la norma nueva (peso × 1,5, c / 1,6, φ igual, una carga
permanente × 1,2 y una variable × 1,3 en los dos efectos, la adherencia del bulón / 1,3) pasados por
el equilibrio de la 006 dan ese FS a 1e-12. Y cada valor de la tabla de arriba, uno a uno, contra la
tabla 21.

Anomalías que se reportan (regla 6), sin consecuencia en los números:

- La petición cita «7.4.3» para el peso y la sobrecarga en los dos momentos; en BS 8006-1:2010 eso está
  en 7.4.4.3 (método de rebanadas); 7.4.3 es la estabilidad externa.
- `BS-8006-1-2010-A1-2016.pdf`, en la misma carpeta, es en realidad BS 8006-2:2011 (bulonado de
  suelos), no la parte 1 con su modificación A1:2016. Se usa la edición de 2010 sin la modificación
  **[NECESITA ACLARACIÓN: ¿la A1:2016 cambia la tabla 21? No hay copia aquí para comprobarlo.]**

## Dudas abiertas

Ninguna que bloquee. Del cambio del 2026-12-17: la modificación
A1:2016 de BS 8006-1. Para la propietaria: las marcadas **[SIN FUENTE]** arriba (carga neutra,
agua, gunita y anclajes de DA3). Ondulación y tracción, y el criterio de agua, gunita y anclajes frente
al programa de referencia de túneles: decididos el 2026-12-17 (se conserva el del núcleo).
