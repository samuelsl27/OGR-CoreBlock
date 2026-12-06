# Spec 016 — Editores comunes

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

Fase 3, 4 y 6 (tres entregas) del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-005 Resistencia de juntas | este repositorio | **dura** | `005-resistencia-de-juntas` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-008 Sostenimiento: bulones, gunita y presión | este repositorio | blanda | `008-sostenimiento` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-009 Normas de diseño y coeficientes parciales | este repositorio | blanda | `009-normas-de-diseno` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-010 Distribuciones, muestreo y resultados probabilísticos | este repositorio | blanda | `010-distribuciones-y-muestreo` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock.

Se entrega en tres partes, cada una en su fase: **a** (orientaciones y propiedades de junta) necesita C-002 y C-005; **b** (bulones y gunita) necesita C-008; **c** (distribuciones y normas) necesita C-009 y C-010. Una parte se puede empezar cuando están hechas sus dependencias, aunque falten las de las otras partes.

La necesitan (dependencia dura): I-004, I-009, I-012, S-003, S-009, S-012.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia piden los mismos datos con los mismos diálogos: la tabla de
orientaciones de juntas, las propiedades de junta (modelo con su fórmula y su gráfica), las
propiedades de bulón y de gunita, el editor de distribución estadística de cualquier dato y la
norma con sus coeficientes parciales (análisis de interfaz, `../../SupraBlock/Referencias/`
capturas 031, 050–056, 091–105, 153–154, 170–176; `../../InfraBlock/Referencias/` `03`). También
tienen los mismos defectos que no hay que copiar: Escape en una rejilla cancela el diálogo entero,
el desplegable de una rejilla pide doble clic, los campos no seleccionan su contenido al entrar.

Esta spec hace esos editores una vez, en `ogr_coreblock.ui`, sobre las piezas de OGR-GUI y los
modelos de las specs 005, 008, 009, 010 y 012. Son editores de **datos**: reciben y devuelven
valores, no saben de taludes ni de túneles; lo propio de cada programa (familias de vuelco,
continuidad de junta del túnel, tipos de agua de cada uno) se añade por los puntos de extensión que
cada editor ofrece.

## Usuarios / actores

- El geotécnico, que introduce y revisa datos.
- OGR SupraBlock y OGR InfraBlock, que abren estos editores desde sus menús y guardan lo editado
  en su modelo con su pila de deshacer.

## Historias de usuario

- H1: Como geotécnico quiero pegar desde una hoja de cálculo una lista de buzamientos y direcciones
  y asignar una propiedad a varias filas a la vez.
- H2: Como geotécnico quiero elegir el modelo de resistencia de una junta, ver su fórmula y su curva
  τ–σn mientras cambio los parámetros.
- H3: Como geotécnico quiero definir un bulón de cada tipo, con su diagrama de capacidad a la vista.
- H4: Como geotécnico quiero dar una distribución a un dato y ver su densidad con los límites.
- H5: Como geotécnico quiero elegir una norma, ver sus coeficientes y crear la mía.

## Requisitos funcionales (EARS)

Comunes a todos los editores:

- **RF-1** (ubicuo): EL SISTEMA construirá cada editor con las piezas de OGR-GUI (tema, `tr()`,
  caja numérica, motivos de deshabilitado, tamaño de diálogo, gráfica XY) y mostrará la unidad del
  sistema elegido (spec 012) junto a cada campo numérico.
- **RF-2** (ubicuo): EL SISTEMA validará cada campo en línea con su rango y su motivo, y no dejará
  aceptar con un campo inválido (el botón dice por qué).
- **RF-3** (ubicuo): EL SISTEMA tendrá en cada diálogo «Apply» / «Aplicar» (emite los valores sin
  cerrar), «OK» / «Aceptar» y «Cancel» / «Cancelar»; Intro acepta; Escape cierra solo el editor
  activo (una celda, un desplegable) y, sin editor activo, cierra el diálogo sin aplicar.
- **RF-4** (ubicuo): EL SISTEMA no modificará el modelo del programa: emitirá los valores editados
  para que el programa los aplique y los pueda deshacer.

Tabla de orientaciones de junta:

- **RF-5** (ubicuo): EL SISTEMA mostrará las columnas «Dip» / «Buzamiento» (°), «Dip direction» /
  «Dirección de buzamiento» (°) y «Joint property» / «Propiedad de junta», y las que añada el
  programa.
- **RF-6** (ubicuo): EL SISTEMA ofrecerá copiar, pegar (texto tabulado o separado por punto y coma
  de una hoja de cálculo), añadir una fila, añadir N filas, borrar las seleccionadas y asignar una
  propiedad a las seleccionadas.
- **RF-7** (evento): CUANDO se pegue texto con filas inválidas, EL SISTEMA pegará las válidas y dirá
  cuáles no y por qué.
- **RF-8** (ubicuo): EL SISTEMA abrirá el desplegable de propiedad con un solo clic.
- **RF-9** (opcional): DONDE el análisis sea probabilístico, EL SISTEMA mostrará por fila las
  columnas del método elegido: distribución de buzamiento y de dirección, o Fisher con media y
  desviación o K.

Propiedades de junta (spec 005):

- **RF-10** (ubicuo): EL SISTEMA mostrará la lista de propiedades con color (añadir, borrar, copiar
  valores a otra, subir, bajar, mostrar solo las usadas) y, de la elegida, nombre, color, modelo
  (Mohr-Coulomb, Barton-Bandis, curva potencial), sus parámetros con sus valores por defecto y el
  ángulo de ondulación.
- **RF-11** (ubicuo): EL SISTEMA mostrará la fórmula del modelo elegido y la gráfica τ–σn que se
  redibuja al cambiar un parámetro, con un rango de tensión ajustable y la cohesión y fricción
  instantáneas en la tensión que señale el cursor.
- **RF-12** (opcional): DONDE el programa lo pida, EL SISTEMA añadirá pestañas de agua o de
  continuidad que el programa defina, y en probabilístico el botón de distribución de cada
  parámetro y la correlación cohesión–fricción.

Bulones y gunita (spec 008):

- **RF-13** (ubicuo): EL SISTEMA mostrará el tipo de bulón con su dibujo, los parámetros de ese tipo
  con sus valores por defecto, la aplicación activa (método A) o pasiva (método B), la eficiencia
  (sí/no y método) y la resistencia al corte (sí/no y valor).
- **RF-14** (ubicuo): EL SISTEMA mostrará el diagrama de capacidad a tracción a lo largo de un bulón
  de longitud dada, con el modo que gobierna en cada tramo, y lo redibujará al cambiar un dato.
- **RF-15** (ubicuo): EL SISTEMA permitirá definir el bulón de usuario con una tabla distancia–
  capacidad y su gráfica, importarla y exportarla en CSV.
- **RF-16** (ubicuo): EL SISTEMA mostrará en una pestaña, en solo lectura, los coeficientes de la
  norma activa que afectan a la propiedad.
- **RF-17** (ubicuo): EL SISTEMA tendrá un diálogo de gunita con espesor, resistencia a corte y peso
  específico.

Distribución estadística (spec 010):

- **RF-18** (ubicuo): EL SISTEMA mostrará el tipo de distribución, media, desviación (deshabilitada
  con su motivo en uniforme, triangular y exponencial), mínimo y máximo relativos con los absolutos
  calculados al lado, el botón «3σ» y la gráfica de la densidad truncada con los límites marcados.
- **RF-19** (no deseado): SI los parámetros no definen una distribución, ENTONCES EL SISTEMA lo dirá
  junto al campo culpable y dejará la gráfica vacía con el motivo.

Norma de diseño (spec 009):

- **RF-20** (ubicuo): EL SISTEMA mostrará la lista de normas (ninguna, predefinidas, de usuario) y
  la tabla de coeficientes de la elegida con símbolo y «×» o «÷» por fila, en solo lectura para las
  predefinidas.
- **RF-21** (ubicuo): EL SISTEMA ofrecerá añadir (eligiendo la norma de partida), editar, borrar,
  importar y exportar normas de usuario.

## Requisitos no funcionales

- **Rendimiento**: redibujar una gráfica (τ–σn, diagrama de bulón, densidad) en menos de 100 ms
  al cambiar un parámetro; pegar 1000 filas en menos de 1 s.
- **Idiomas**: inglés y español, con los nombres que fijan las specs 005, 008, 009, 010 y 012.
- **Accesibilidad**: todo se maneja con teclado; orden de foco que sigue la lectura; contraste WCAG
  2.1 AA en los dos temas.
- Tests sin pantalla y sin `exec()` (spec 001).

## UX

Reglas de la guía de interfaz: B1 (valores por defecto válidos al crear una propiedad), B2 (cada
cambio se ve en la gráfica al momento), B4 (el color de cada propiedad y familia, el mismo en todas
las vistas), B6 (lo deshabilitado dice por qué), B8 (entradas que seleccionan al entrar, coma o
punto según el idioma, Escape solo en el editor activo), B9 (deshacer en el programa en lugar de
confirmar), B11 (marcar lo que no está del lado de la seguridad: cohesión, sostenimiento pasivo),
B12 (unidades junto a cada número).

Lista por pieza (al validar, para cada editor):

- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).
- [ ] La lista de OGR-GUI.

## Casos límite

- Pegar con coma decimal en un sistema con punto, columnas de más o de menos, filas vacías.
- Borrar una propiedad en uso por alguna junta (se pide a cuál pasarlas o se impide con su motivo).
- Cambiar de modelo de resistencia y volver (los parámetros del primero se conservan).
- Bulón de usuario con una sola fila o con distancias repetidas.
- Distribución con media fuera de [mínimo, máximo] tras pulsar «3σ» y cambiar la media.
- Diálogo abierto mientras cambia el idioma o el tema.

## Fuera de alcance

- Los diálogos propios de cada programa (geometría del talud, sección del túnel, patrones de bulones,
  configuración del proyecto) y dónde se abren estos editores.
- Guardar los datos en el proyecto y la pila de deshacer (cada programa).
- La importación de juntas desde archivos (spec 011 y el diálogo de cada programa).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] La lista por pieza marcada para los cinco editores, con capturas en los dos temas y los dos
      idiomas.
- [ ] Demostración manual de pegar desde una hoja de cálculo y de editar un bulón de usuario.

## Dudas abiertas

- [DECIDIDO 2026-12-06, propietaria: las gráficas se hacen con matplotlib embebido, como en OGR Data.]
- [NECESITA ACLARACIÓN: ¿el diálogo de gunita incluye la ayuda para estimar la resistencia a corte
  a partir de la resistencia a compresión (spec 008, CSA), o solo el valor?]
- [NECESITA ACLARACIÓN: ¿el editor de distribución es un diálogo emergente junto al campo (como en
  el programa de taludes) o una columna de la tabla (como en el de túneles)? Se propone el
  emergente, que sirve a los dos.]
