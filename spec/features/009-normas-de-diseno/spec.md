# Spec 009 — Normas de diseño y coeficientes parciales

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

Fase 6 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-006 Equilibrio de bloque rígido | este repositorio | **dura** | `006-equilibrio-de-bloque-rigido` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia permiten calcular con coeficientes parciales en lugar de un FS
global: se elige una norma (ninguna, Eurocódigo 7 en sus enfoques DA1-C1, DA1-C2, DA2 y DA3, o BS
8006:1995 sección 7 para taludes reforzados) o una de usuario creada a partir de otra, se ven sus
coeficientes, y se importan y exportan en su formato de normas (análisis de interfaz del programa de
taludes, `../../SupraBlock/Referencias/`, capturas 027–031; del de túneles,
`../../InfraBlock/Referencias/`, `03`). El diálogo «Partial Factors» agrupa los coeficientes en
acciones permanentes y variables (desfavorables y favorables, que multiplican), parámetros del
material (que dividen), resistencia, anclajes y coeficiente sísmico, y dice de cada uno si
multiplica o divide. Con una norma, el número que sale es un factor de sobredimensionamiento que ha
de ser mayor que 1.

El núcleo guarda las normas, sus coeficientes y cómo se aplican al cálculo del FS (specs 005, 006,
008). El diálogo es de la spec 016.

Fuentes: EN 1997-1:2004 (Eurocódigo 7), anejo A y sus valores recomendados; Bond y Harris (2008),
*Decoding Eurocode 7*; BS 8006:1995, sección 7; Frank et al. (2004), *Designers' Guide to EN
1997-1*.

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que eligen la norma en la configuración del proyecto.
- Las specs 005, 006 y 008, que reciben parámetros, acciones y capacidades ya factorizados.
- El geotécnico que proyecta con Eurocódigo 7.

## Historias de usuario

- H1: Como geotécnico quiero elegir un enfoque del Eurocódigo 7 y obtener el factor de
  sobredimensionamiento del bloque, para justificar el proyecto.
- H2: Como geotécnico quiero ver los coeficientes de cada norma y crear la mía a partir de una.
- H3: Como geotécnico quiero importar las normas de usuario que ya tengo en el formato del programa
  de referencia y exportar las mías.
- H4: Como programa quiero saber qué coeficiente se aplica a cada dato y en qué sentido, sin
  repetirlo en cada programa.

## Requisitos funcionales (EARS)

Coeficientes:

- **RF-1** (ubicuo): EL SISTEMA describirá una norma con nombre y estos coeficientes, cada uno con su
  símbolo y su sentido: acciones permanentes desfavorable y favorable γG (×); acciones variables
  desfavorable y favorable γQ (×); cohesión efectiva γc′ (÷); coeficiente de rozamiento γφ′ (÷,
  sobre tan φ′); resistencia sin drenaje γcu (÷); peso específico γγ (÷); resistencia al corte de
  otros modelos (÷); resistencia del terreno γRe (÷); anclajes: tracción y placa, corte, compresión
  y adherencia γa (÷); coeficiente sísmico (×).
- **RF-2** (ubicuo): EL SISTEMA tendrá la norma «Ninguna» con todos los coeficientes iguales a 1,
  que deja el cálculo idéntico al de sin norma.
- **RF-3** (ubicuo): EL SISTEMA tendrá predefinidas las normas Eurocódigo 7 DA1-C1 (A1+M1+R1),
  DA1-C2 (A2+M2+R1), DA2 (A1+M1+R2) y DA3 (A2+M2+R3, con las acciones del terreno como
  geotécnicas), con los valores recomendados del anejo A de EN 1997-1:2004: A1 γG 1,35/1,00 y γQ
  1,50/0; A2 γG 1,00/1,00 y γQ 1,30/0; M1 todos 1,00; M2 γc′ 1,25, γφ′ 1,25, γcu 1,40, γγ 1,00; R
  de taludes γRe 1,0 (R1), 1,1 (R2), 1,0 (R3) [COMPROBADO 2026-12-06 contra Frank et al. (2004), *Designers' Guide to EN 1997-1*, pp. 31–33 y 192: A1 γG 1,35/1,00 y γQ 1,50/0; A2 γG 1,00/1,00 y γQ 1,30/0; M2 γφ′ = γc′ = 1,25 y γcu = 1,40; γRe 1,00 en DA1 y DA3 y 1,10 en DA2. Quedan por comprobar γγ de M2, los γa de anclajes y BS 8006.].
- **RF-4** (ubicuo): EL SISTEMA tendrá predefinida BS 8006:1995 sección 7 (taludes reforzados)
  [NECESITA ACLARACIÓN: coeficientes].
- **RF-5** (ubicuo): EL SISTEMA no permitirá cambiar las normas predefinidas: se ven en solo
  lectura.

Normas de usuario:

- **RF-6** (evento): CUANDO se cree una norma de usuario, EL SISTEMA la iniciará con los
  coeficientes de la norma de partida elegida y un nombre único.
- **RF-7** (no deseado): SI un coeficiente no es un número finito positivo (salvo los favorables
  variables, que pueden ser 0), ENTONCES EL SISTEMA lo rechazará con el nombre del coeficiente.
- **RF-8** (ubicuo): EL SISTEMA exportará e importará normas de usuario en un formato de texto
  propio, legible y versionado.
- **RF-9** (ubicuo): EL SISTEMA importará las normas de usuario del formato de normas del programa
  de referencia [NECESITA ACLARACIÓN: hace falta un archivo de muestra].
- **RF-10** (no deseado): SI al importar un nombre ya existe, ENTONCES EL SISTEMA propondrá un nombre
  nuevo sin sobrescribir la existente.

Aplicación al cálculo:

- **RF-11** (ubicuo): EL SISTEMA dará los parámetros de cálculo de una junta: c/γc′, arctan(tan φ /
  γφ′) y, con Barton-Bandis y la curva potencial, la resistencia al corte dividida por el coeficiente
  de otros modelos.
- **RF-12** (ubicuo): EL SISTEMA dará el peso de cálculo del bloque con γG (desfavorable) y γγ, las
  fuerzas de agua con γG, las cargas externas variables con γQ y la fuerza sísmica con el coeficiente
  sísmico, con la clasificación favorable o desfavorable que se fije [NECESITA ACLARACIÓN].
- **RF-13** (ubicuo): EL SISTEMA dividirá las capacidades de bulones por su coeficiente de anclaje
  (spec 008, RF-19) y la resistencia de la gunita y la presión pasiva por γRe
  [NECESITA ACLARACIÓN].
- **RF-14** (estado): MIENTRAS haya una norma distinta de «Ninguna», EL SISTEMA dará el resultado
  como factor de sobredimensionamiento (resistencia de cálculo / efecto de cálculo de las acciones)
  y lo marcará así, para que no se confunda con un FS global.
- **RF-15** (ubicuo): EL SISTEMA dará, con el resultado, la norma usada y los coeficientes que han
  intervenido.
- **RF-16** (ubicuo): EL SISTEMA aplicará los coeficientes a lotes de N muestras sin cambiar su
  forma.

## Requisitos no funcionales

- **Validación numérica**:
  - «Ninguna»: resultado idéntico bit a bit al de sin norma en ORWA y en el caso de partida de
    túneles.
  - A mano: c = 10 kPa, φ = 35° con M2 → 8 kPa y 29,26°; FS de una rotura plana sencilla con DA1-C2
    frente a su cálculo a mano a 1e-9.
  - Contraste con el programa de referencia de taludes: su caso por defecto con cada norma
    predefinida [NECESITA ACLARACIÓN: capturar los resultados].
  - Ejemplos de taludes de Bond y Harris (2008) donde apliquen a un bloque.
- Formato de exportación legible, con número de versión, sin datos personales.

## UX

No toca la interfaz (diálogo en la spec 016). Nombres fijados: «Design standard» / «Norma de
diseño», «Partial factors» / «Coeficientes parciales», «Permanent actions» / «Acciones
permanentes», «Variable actions» / «Acciones variables», «Unfavourable» / «Desfavorable»,
«Favourable» / «Favorable», «Material parameters» / «Parámetros del material», «Resistance» /
«Resistencia», «Anchorage» / «Anclajes», «Over-design factor» / «Factor de sobredimensionamiento».

## Casos límite

- Norma de usuario con todos los coeficientes a 1 (equivale a «Ninguna»).
- Una acción que es favorable en un bloque y desfavorable en otro del mismo lote (el agua que
  empuja o que sujeta, el sostenimiento activo).
- Coeficientes que hacen φ de cálculo casi nulo.
- Importar un archivo con coeficientes que el núcleo no conoce o le faltan.

## Fuera de alcance

- Otras normas (AASHTO, normas nacionales), coeficientes de modelo y el análisis por estados límite
  de servicio.
- La resistencia sin drenaje (no la usa ningún modelo de junta; se guarda para el intercambio del
  formato).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Valores de cada norma predefinida contrastados con la fuente y con la referencia.
- [ ] Cada coeficiente con un test que demuestra que mueve el número donde se aplica (regla 7).

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿cómo decide el programa de referencia si una acción es favorable o
  desfavorable en un bloque (peso, agua, sostenimiento activo, cargas, sismo)? El peso es a la vez
  motor y resistente (principio de origen único del Eurocódigo 7).]
- [NECESITA ACLARACIÓN: γRe, ¿divide la resistencia total de las juntas, la del sostenimiento o
  ninguna en un bloque?]
- [NECESITA ACLARACIÓN: los coeficientes de BS 8006:1995 sección 7 y su correspondencia con las
  filas del diálogo.]
- [NECESITA ACLARACIÓN: las variables favorables: el Eurocódigo 7 recomienda 0; ¿qué pone el
  programa de referencia?]
- [NECESITA ACLARACIÓN: ¿se necesita leer el formato de normas del programa de referencia o basta
  el formato propio?]
