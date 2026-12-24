# Spec 011 — Importación de juntas

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas). Las decisiones de la reevaluación están al
> final, con su evidencia, para su revisión; las que no tienen fuente están marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-24 (RF-1 y RF-7 cambiados, RF-16 a RF-19 nuevos: los proyectos de la versión 7 y el archivo de
> resultados de la versión 9, petición de OGR SupraBlock): al final, «Cambio 2026-12-24». Otro del mismo día en RF-7: el
> ZIP dañado.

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
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-010 Distribuciones, muestreo y resultados probabilísticos | este repositorio | **dura** | `010-distribuciones-y-muestreo` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna. Como blanda: S-003, S-012, I-004 e I-012 (roadmap de
Block; coincide con esta tabla).

Última reevaluación: 2026-12-24, para el cambio del mismo día (contra `io/stereonet.py`, `io/model.py` y
`statistics/sets.py` en la `v0.1.27`, las muestras de los dos formatos y lo que usan de `JointImport` los dos
programas): C-002 y C-010 siguen hechas y no hace falta nada nuevo de ellas. La anterior: 2026-12-07 (`/sdd-clarify` contra las terminadas de las que depende —002 (el
convenio de planos y polos, `apply_declination`, `dip_direction_from_strike`, `plane_from_pole`, los
códigos `Code`) y 010 (`normalize_plane`, `fisher_orientations`, `fisher_deviation` con 81°/√K de
Butler, el último código, 94)—; la documentación del programa de redes estereográficas de referencia
en `../Referencias/Bibliografia/` (ayudas de las versiones 8 y 9: «Set Statistics», «Terzaghi
Weighting», «Orientation», «Declination», «Quantity Column», «Set Column», «Data Format / Traverse
Format», los tipos de tramo y «Orientation Columns»; la tesis de Diederichs 1990 que lo describe); su
manual de verificación; las ayudas de importación de los programas de referencia de taludes, de cuñas
en taludes y de túneles; los tres archivos de los tutoriales de importación de taludes y túneles
(`../../SupraBlock/Referencias/Ejemplos/`, `../../InfraBlock/Referencias/Ejemplos/`) y los 34
ejemplos que instala el programa de redes estereográficas, copiados el 2026-12-07 a
`../Referencias/Ejemplos/` (cada uno trae dentro su informe con las estadísticas de sus familias).
C-002 y C-010 están hechas (`spec/completed/`, «Hecho» en el roadmap).

## Contexto y objetivo

Las orientaciones de las juntas se miden en campo y se agrupan en familias con un programa de redes
estereográficas. Los programas de referencia de taludes y de túneles las importan de sus archivos:
familias con su orientación media (y su K de Fisher en el probabilístico), planos sueltos y planos de
usuario, con opciones de reemplazar o añadir, conservar las familias, importar los polos sin familia,
ponderación de Terzaghi y duplicados (ayudas de importación de los programas; análisis de interfaz,
captura 050 del de taludes y `03` del de túneles). El de túneles, además, reparte las juntas
importadas en combinaciones de tres.

El formato de proyecto de la versión 8 del programa de redes estereográficas es un archivo ZIP que
contiene un texto de datos con secciones etiquetadas (ajustes del proyecto, tramos de muestreo,
columnas, datos, filtros), un texto de vistas (familias, planos de usuario, herramientas, vistas), un
informe HTML y capturas; el texto de vistas también se guarda suelto, junto al de datos. Las
versiones anteriores a la 6 usaban otro formato de texto, y desde la 9 los resultados se exportan a
otro archivo; de ninguno de los dos hay muestras.

El núcleo lee esos archivos y CSV, calcula las estadísticas de cada familia y las devuelve; qué hace
cada programa con ellas (familias del talud, combinaciones del túnel) es suyo.

Fuentes: Fisher (1953) para la media vectorial, K y los conos; Diederichs (1990, tesis de máster,
Universidad de Toronto, ec. 3.6–3.7) para K con pesos normalizados; Butler (1992) para la desviación
angular (spec 010); Terzaghi (1965) y Priest (1993) para la ponderación por sesgo de muestreo;
Woodcock (1977) para la matriz de orientación; el manual de verificación del programa de redes
estereográficas de referencia para la media.

## Usuarios / actores

- OGR SupraBlock (familias de juntas con varias orientaciones) y OGR InfraBlock (juntas y
  combinaciones de tres).
- La spec 010, que muestrea con Fisher a partir de la media y K; la 014, que dibuja los polos y los
  conos.

## Historias de usuario

- H1: Como geotécnico quiero importar las familias que ya definí en el programa de redes
  estereográficas, con su orientación media y su K, sin teclearlas.
- H2: Como geotécnico quiero importar una tabla CSV de buzamiento y dirección de buzamiento con la
  familia de cada medida.
- H3: Como geotécnico quiero saber qué se importó, qué no y por qué, línea a línea.
- H4: Como programa quiero los polos de cada familia, para dibujarlos y para el probabilístico.

## Requisitos funcionales (EARS)

Unidades: grados; planos y polos con el convenio de la spec 002 (x Este, y Norte, z arriba;
buzamiento en [0°, 90°], dirección de buzamiento en [0°, 360°); polo hacia abajo). Pesos, cantidades
y probabilidades, adimensionales.

Lectura del formato de proyecto:

- **RF-1** (ubicuo): EL SISTEMA leerá el formato de proyecto del programa de redes estereográficas en
  su versión 8 (las muestras van de la 8.002 a la 8.029): el archivo ZIP con el texto de datos y, si
  lo trae, el de vistas; el texto de datos suelto; y el texto de vistas suelto que lo acompaña,
  dado aparte. Reconocerá cada texto por su contenido (su primera línea y su versión), nunca por el
  nombre ni la extensión del archivo. También en su versión 7 (cambio del 2026-12-24).
- **RF-2** (ubicuo): EL SISTEMA interpretará las dos columnas de orientación según el formato global
  del archivo (dip/dip direction, rumbo/buzamiento con la regla de la mano derecha o trend/plunge del
  polo) o, en las filas de un tramo de muestreo con su propio formato de datos, según el del tramo; y
  sumará la declinación del archivo a los acimutes de los datos y de los tramos (spec 002, RF-10). Un
  valor fuera de su rango (buzamiento negativo o mayor de 90°, acimut fuera de [0°, 360°)) se lleva
  al plano que su normal define (spec 010, RF-9) y se avisa.
- **RF-3** (ubicuo): EL SISTEMA leerá la columna de cantidad (las medidas idénticas que representa
  cada fila; 0 dibuja el polo sin contarlo), la de tramo y la de familia activa, y las familias del
  texto de vistas (su número y su nombre); cada polo queda en su familia o, si no tiene, sin familia.
- **RF-4** (ubicuo): EL SISTEMA leerá los planos de usuario del texto de vistas (polo, número y
  etiqueta), sin declinación (se guardan ya corregidos).
- **RF-5** (ubicuo): EL SISTEMA leerá CSV con columnas de buzamiento y dirección de buzamiento (o
  rumbo y buzamiento con su regla, o trend y plunge del polo), cabeceras en inglés o español o sin
  cabecera, separador coma, punto y coma o tabulador (con coma decimal en los dos últimos), con o sin
  BOM, y columnas opcionales de familia y de cantidad (peso); la declinación se da aparte.
- **RF-6** (no deseado): SI una fila no se puede leer (un valor de orientación que falta o no es un
  número finito, una cantidad que no es un número finito ≥ 0, un tramo que no existe o de un formato
  de datos que no se reconoce), ENTONCES EL SISTEMA la omitirá y la listará con su número de línea y
  un código del motivo, sin detener la importación. Las filas vacías se saltan sin aviso.
- **RF-7** (no deseado): SI el archivo es de un tipo, versión o formato de orientación que no se
  reconoce, o es un ZIP con rutas absolutas o con «..», o que descomprimido pasa de 256 MiB o de 100
  veces su tamaño, o que está dañado o cortado o no se puede descomprimir, ENTONCES EL SISTEMA no importará nada y dirá el motivo y lo que encontró. El
  archivo de resultados, con RF-19 (cambio del 2026-12-24).

Estadística (también para familias que no vienen de un archivo):

- **RF-8** (ubicuo): EL SISTEMA dará de cada familia la orientación media por la media vectorial de
  sus polos multiplicados por su cantidad y, si se pide, por su peso de Terzaghi (Fisher 1953), con
  los polos llevados antes al hemisferio del eje principal de la familia (el vector propio mayor de su
  matriz de orientación, Woodcock 1977).
- **RF-9** (ubicuo): EL SISTEMA dará de cada familia N (la suma de cantidades), la suma de pesos, la
  longitud media de la resultante R̄ (con los pesos), R = N·R̄, K de Fisher (N − 1)/(N − R) (Fisher
  1953; con pesos, normalizados a N, Diederichs 1990), la desviación angular 81°/√K (Butler 1992), y
  los semiángulos de los conos de variabilidad (la distribución de Fisher de K) y de confianza de la
  media (la de K·R) a los niveles pedidos, por defecto 68,26 %, 95,44 %, 99,74 % y 50 %. Con N = 1, K
  y los conos no están definidos (NaN); con todos los polos iguales, K es infinita y los conos 0.
- **RF-10** (opcional): DONDE se pida ponderación de Terzaghi, EL SISTEMA dará a cada polo el peso
  W = 1/máx(sen a, sen a_mín) (Terzaghi 1965), con a el ángulo entre el plano y la línea de muestreo
  (sen a = |n·l|) en un tramo lineal, o entre el plano y el de muestreo (sen a = |n × m|) en uno
  plano, y el ángulo mínimo de sesgo a_mín del archivo (15° por defecto); un polo sin tramo pesa 1.

Opciones de importación:

- **RF-11** (ubicuo): EL SISTEMA devolverá las familias (número y nombre), cada polo con su plano, su
  familia, su cantidad, su peso de Terzaghi, su tramo y su línea, los planos de usuario y los polos sin
  familia, para que el programa elija qué tomar; y las estadísticas de RF-8 y RF-9 de las familias,
  con o sin pesos.
- **RF-12** (opcional): DONDE se pida descartar duplicados, EL SISTEMA quitará los polos con la misma
  orientación que uno anterior (a la precisión de lectura) y dirá cuántos.
- **RF-13** (ubicuo): EL SISTEMA dirá, en un resumen, qué se importó (familias, polos, medidas, planos
  de usuario), qué filas se omitieron o se avisaron, la declinación aplicada y qué trae el archivo que
  no se importa nunca (RF-14).
- **RF-14** (ubicuo): EL SISTEMA no importará las filas de testigos orientados (alfa/beta), de sondeos
  curvos ni de clinorregla, las columnas distintas de orientación, cantidad, tramo y familia, las
  ventanas de las familias, los filtros, las vistas, las herramientas, el informe ni las imágenes, y lo
  dirá en el resumen si el archivo los trae.

Lotes:

- **RF-15** (ubicuo): EL SISTEMA dará las estadísticas de RF-8 y RF-9 y los pesos de RF-10 por lotes
  (M familias de n polos, N polos con su tramo), y un caso inválido tendrá su código y NaN sin cambiar
  los demás.

## Requisitos no funcionales

- **Validación numérica**:
  - Manual de verificación del programa de redes estereográficas de referencia: media de 10 planos
    (68/118 … 67/113) = 65,4771/111,4391, a 1e-4°.
  - Informes que traen los archivos de muestra (se leen de `../Referencias/` y de las de los
    programas, y se omiten con motivo si no están): de cada familia, la media sin pesos y con pesos
    a ±0,005° (el informe da dos decimales), N y la suma de pesos redondeada, K y los conos de
    variabilidad y de confianza a los cuatro niveles a media unidad de la última cifra impresa (seis
    cifras significativas). Casos: tutorial de familias múltiples de taludes (7 familias, 303 polos,
    tramo plano, una familia de un solo polo), de familias con ventanas (3 familias, cantidad, formatos
    mixtos, declinación −5,5°, tramos lineal y planos), de análisis de rasgos (4 familias, declinación
    7,5°, un plano de usuario), de espaciado (4 familias, declinación 53,9°, 6 tramos lineales) y de
    familias ortogonales (3 familias, 1683 polos, 47 sondeos con televisor). Los archivos sin familias
    (tutorial de importación de taludes: 114 polos; ejemplo en trend/plunge) se contrastan por su media
    global, la suma de los polos en el hemisferio inferior que da el informe.
  - K de Fisher: muestras de la spec 010 con N = 10⁴ y K = 20, a ±5 %.
  - Terzaghi: caso a mano con tres polos y una línea de muestreo, y uno con un tramo plano.
- **Seguridad**: los archivos se leen como datos; del ZIP solo se leen en memoria sus textos, con los
  límites de RF-7; nunca se extrae nada al disco.
- **Rendimiento**: leer 10⁴ polos y calcular sus estadísticas en menos de 1 s.
- Ningún nombre del programa de origen en el código ni en los textos (regla 9): se dice «formato de
  proyecto de redes estereográficas» y se reconoce por su contenido, no por su nombre.
- Sin textos: motivos y avisos como códigos y claves que traduce la interfaz.

## UX

No toca la interfaz; el diálogo de opciones lo hace cada programa con estos datos. Textos fijados:
«Import joints…» / «Importar juntas…», «Replace» / «Reemplazar», «Append» / «Añadir», «Keep joint
sets» / «Conservar las familias», «Import unassigned poles» / «Importar los polos sin familia»,
«Terzaghi weighting» / «Ponderación de Terzaghi», «Skip duplicates» / «Omitir duplicados».

## Casos límite

- Familia con un solo polo (K sin definir: NaN); familia sin polos (en las vistas pero sin ninguno en
  los datos: código de que no hay valores); todos los polos iguales (K infinita).
- Polos casi horizontales repartidos a los dos lados (media mal definida sin llevarlos al mismo
  hemisferio).
- Archivo sin familias (solo polos): todo «sin familia».
- Cantidad 0 (el polo se devuelve y no cuenta) y no entera.
- CSV con coma decimal y separador punto y coma; con BOM; con filas vacías; sin cabecera.
- Declinación no nula: se aplica y el resumen la dice; el programa puede darla aparte para datos ya
  corregidos.
- Archivo con varias vistas guardadas: se toman las familias y planos de la primera y se avisa.

## Fuera de alcance

- Escribir archivos en el formato del programa de redes estereográficas.
- El formato de texto anterior a la versión 6, los proyectos de la versión 6 y el acompañante de
  familias de la versión 5: no hay muestras (se rechazan por RF-7). El proyecto de la versión 9, un
  formato binario distinto: tampoco se lee; su programa exporta para esto el archivo de resultados,
  que sí se lee (cambio del 2026-12-24).
- Rumbo con la regla de la mano izquierda y los códigos de formato de datos de un tramo distintos de
  dip/dip direction (0) y rumbo derecho (1): no hay muestras (el archivo o las filas se rechazan
  diciendo el formato encontrado).
- Definir familias en nuestros programas dibujando ventanas sobre la red, y asignar polos a familias
  por ventanas (podría venir con la spec 014 en una versión posterior): la familia de cada polo es la
  que guarda el archivo.
- Agrupamiento automático de polos en familias.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] La media del manual de verificación a 1e-4°; las estadísticas de las familias de los cinco
      archivos de muestra con familias, como sus informes; los archivos de los tutoriales leídos sin
      error.
- [x] Los archivos de muestra no se versionan aquí (material de terceros): los tests los buscan en
      `../Referencias/` y en las de los programas, y se omiten con motivo si no están; un archivo
      sintético propio (ZIP y textos escritos por el test) y un CSV sintético cubren la suite.

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Muestras (era duda abierta)**: del formato de la versión 8 hay 37 archivos (3 de los tutoriales de
  los programas y 34 que instala el programa de redes estereográficas, todos de la 8.002 a la 8.029);
  del texto anterior a la 6 y de los resultados exportados de la 9, ninguno. RF-1 se ciñe a la
  versión 8 y lo demás pasa a «Fuera de alcance».
- **Dónde están las familias (era duda abierta)**: las dos cosas. La familia de cada polo está en la
  columna «Set» del texto de datos (ayuda «Set Column»: la columna activa se llama así, las copias
  guardadas como columna extra se llaman «SETID»); el número y el nombre de cada familia, y sus
  ventanas, en el texto de vistas, dentro del ZIP o suelto. Se toma la familia de la columna y no se
  recalcula con las ventanas: así se reproduce exactamente lo que el usuario vio (RF-3).
- **Ponderación de Terzaghi al importar (era duda abierta)**: las ayudas solo ofrecen «Weighted» o
  «Unweighted» (sí o no). RF-11 da las estadísticas con o sin pesos y el programa elige.
- **Conos (era duda abierta)**: los informes de las muestras dan cuatro niveles, 68,26 %, 95,44 %,
  99,74 % y 50 %, y se reproducen todos (a la sexta cifra) con: variabilidad, la distribución de
  Fisher de K (Fisher 1953), cos θ = 1 + ln(1 − P(1 − e^(−2K)))/K; confianza, la distribución de la
  dirección media dada R, Fisher de K·R (Fisher 1953), cos α = 1 + ln(1 − P(1 − e^(−2KR)))/(KR). La
  fórmula exacta del cono de confianza de Fisher, cos α = 1 − (N − R)/R·((1/p)^(1/(N−1)) − 1), da otros
  números (3,23° frente a 3,13° en la primera familia del tutorial de familias con ventanas) y no se
  usa.
- **K con pesos**: los informes dan K = (N − 1)/(N − R) con N el número de polos y R la resultante de
  los vectores con pesos normalizados a N, como en Diederichs (1990, ec. 3.6–3.7), no con N = suma de
  pesos (que da 77,05 frente a 74,72). Se reproducen todas las K con y sin pesos de las muestras.
- **Terzaghi en un tramo plano**: «a = minimum angle between plane and Traverse»; en uno plano es el
  ángulo entre los dos planos (sen a = |n × m|), y así se reproducen las medias y K con pesos del
  tutorial de análisis de rasgos y del de familias múltiples de taludes. Los sondeos con televisor
  actúan como tramo lineal (ayuda «Linear Borehole Televiewer»: «exactly equivalent to the Linear
  Traverse type»). La declinación se suma también a la orientación de los tramos.
- **Clinorregla [SIN FUENTE de cómo se interpreta]**: la ayuda dice que el acimut de la línea de
  referencia «is added to the Dip Direction or Strike», pero ninguna de las seis lecturas probadas
  reproduce la media del ejemplo con clinorregla (325,46/82,50 frente a 341,40/82,69). Sus filas no se
  importan y se dice (RF-14).
- **Media global**: la del informe es la suma de los polos en el hemisferio inferior sin alinearlos
  (se reproduce en los 23 ejemplos que la dan); no es una estadística de familia y no se ofrece, pero
  sirve para contrastar la lectura de los archivos sin familias.
- **Valores fuera de rango (cambiado)**: el borrador los omitía; la ayuda «Orientation Columns» dice
  que el programa los lleva al hemisferio inferior («-35 400» es «35 220»), que es la normalización de
  la spec 010 (RF-9). Se importan normalizados y se avisa fila a fila (RF-2, RF-6).
- **Planos medios guardados (cambiado en RF-4)**: el texto de vistas guarda las medias de las familias
  redondeadas a grados enteros; las medias se calculan de los polos (RF-8), que las reproducen con dos
  decimales. Se leen los planos de usuario.
- **Color de la familia (quitado de RF-11)**: en las muestras no hay un color por familia identificable
  (las ventanas tienen todas el mismo color de dibujo).
- **Duplicados**: en las ayudas, «Add Duplicate Planes» y la columna de cantidad («add duplicate
  planes … according to the quantity value»). Aquí la cantidad viene con cada polo y el programa decide
  si la expande; RF-12 quita las repeticiones de orientación.
- **Anomalía en el tutorial de importación de túneles (regla 6)**: su informe lo escribió una versión
  anterior (6.016) y da los acimutes de las medias 0,5° mayores que la declinación del archivo (−5,5°):
  corresponden a −5°. El mismo conjunto de datos en el tutorial de familias con ventanas de la versión
  8.022 da exactamente −5,5°. Se aplica la del archivo; el test de ese archivo compara los buzamientos
  de los polos, K y los conos, y los acimutes con 0,5° de diferencia explicada.
- **Estadísticas aparte de la lectura (RF-15)**: el programa puede calcular las estadísticas de una
  familia que el usuario edita; por eso son funciones por lotes de `ogr_coreblock.statistics`, no solo
  parte de la importación.

## Cambio 2026-12-24: los proyectos de la versión 7 y el archivo de resultados (RF-1, RF-7, RF-16 a RF-19)

[PEDIDO 2026-12-21 por OGR SupraBlock (su R02-18, prioridad alta), en
`../../Promps/2026_12_21_suprablock_pide_coreblock_juntas_de_otras_versiones.md`, activa desde el 2026-12-24, cuando
llegaron las muestras. Encargado por la propietaria ese día: spec, plan, tareas e implementación seguidos, con su visto
bueno antes de la etiqueta. OGR InfraBlock lo recibe a la vez.]

La versión 7 guarda el mismo ZIP y los mismos textos que la 8, con menos claves. Desde la versión 9 el proyecto es otro
formato, y lo que otros programas importan es un archivo de resultados que hay que exportar: un TAR sin comprimir con un
documento de datos y un índice en BSON (formato público, bsonspec.org) y una base de datos.

- **RF-1** (cambiado): la versión 7 se lee igual que la 8, en el texto de datos y en el de vistas.
- **RF-16** (ubicuo): EL SISTEMA leerá el archivo de resultados de la versión 9 del programa de redes estereográficas,
  reconocido por su contenido, y dará lo mismo que de un proyecto (RF-11): cada polo con su plano, su cantidad, su
  familia y su tramo (el nombre); las familias en el orden del archivo, numeradas desde 1, con su nombre; y como línea de
  un polo, su posición en la lista, desde 1. Los ángulos del archivo están en radianes.
- **RF-17** (ubicuo): EL SISTEMA dará como peso de Terzaghi de cada polo el que trae el archivo de resultados. SI no es
  un número finito mayor que 0, ENTONCES el polo se importa sin peso (NaN) y se avisa.
- **RF-18** (ubicuo): EL SISTEMA dirá, como en RF-14, lo que el archivo de resultados trae y no se importa: planos de
  usuario, tramos, estadísticas de familia, de espaciado y de persistencia, los campos de un polo distintos de los de
  RF-16 y RF-17 si alguno tiene valor, cualquier otro dato que no se conozca y los demás archivos que lleva dentro.
- **RF-19** (no deseado): SI el archivo de resultados es de otra versión, está dañado o cortado, no trae la lista de
  polos, contiene nombres inseguros, enlaces u otras entradas que no sean archivos o carpetas, o declara más de 256 MiB,
  ENTONCES EL SISTEMA no importará nada y dirá el motivo y lo que encontró. SI un polo no se puede leer, ENTONCES lo
  omitirá con su posición y su código (RF-6).

Decisiones del cambio:

- **Declinación 0**: `declination` es lo que se suma a los acimutes, y al leer este archivo no se suma nada. El archivo no
  dice cuál tenía el proyecto. Si el programa da una, se suma, como en un CSV.
- **Ángulo mínimo sin definir (NaN)**: el archivo no lo da y los pesos ya vienen calculados. No se pone el de por defecto,
  que haría creer que es el usado. Dar un ángulo mínimo o un texto de vistas con este archivo es un error, no un argumento
  que no hace nada (regla 7).
- **Formato de orientación, dip/dip direction**: es como el archivo guarda los planos, sea cual sea el del proyecto.
- **Familias por su nombre**: un polo cita su familia por el nombre. Si cita una que no está en la lista, se añade al
  final, como ya se hace con un número de la columna que no está en las vistas (RF-3). Si dos familias se llaman igual,
  no se puede saber cuál es: sus polos quedan sin familia, con un aviso propio, y las dos familias se dan.
- **Solo la versión 9**: es la que enseñan las muestras (9.1 y 9.2). Una posterior se rechaza diciendo su versión.
- **Planos de usuario, tramos y espaciado, sin leer**: vienen vacíos en todas las muestras. Con contenido se dicen; no se
  adivinan sus campos.
- **Estadísticas de familia, siempre calculadas aquí** (RF-8, RF-9): las del archivo se dicen como no importadas. En una
  familia del tutorial 8 no coinciden, porque su programa no lleva un polo (90/265) al hemisferio de la familia: K da 52,22
  aquí y 19,31 en el archivo. Sin girarlo sale 19,312024, lo del archivo; RF-8 (Woodcock 1977) no cambia.
- **Sin dependencia nueva**: BSON se lee con un lector propio, solo con los tipos de datos ordinarios; otro tipo es un
  archivo que no se sabe leer.

Hallazgo (regla 6): un ZIP dañado o cortado de un proyecto no daba un error de RF-7, sino la excepción de la biblioteca. Es
anterior a este cambio y se corrige aparte, en el siguiente.

Validación, con muestras de terceros que no se versionan (los tests se omiten con motivo si no están):

- Resultados, tutorial 2: 114 polos sin familias; planos, cantidades y pesos como el proyecto de la versión 8 del mismo
  tutorial, a 1e-12°.
- Resultados, tutorial 8: 303 polos en familias de 24, 16, 1, 46, 60, 16 y 89, y 51 sin familia; planos y pesos, los del
  proyecto de la versión 8, salvo un polo (el 189: 53° en vez de 54°).
- Estadísticas sin pesos del tutorial 8 contra las del archivo: K a 1e-12 relativo en las familias 1, 2, 4, 6 y 7 y planos
  medios a 0,004°; la 5, explicada arriba.
- Versión 7: 11 ejemplos contra los mismos de la versión 8. En los 8 con polos que se importan, planos, cantidades y pesos
  iguales; en los otros 3, las mismas filas omitidas (115, 356 y 650). Las familias también, salvo las filas 269 y 274 del
  ejemplo de espaciado, que la tienen (4 y 1) en el archivo de la 7 y no en el de la 8.

Rendimiento: el límite de 10⁴ polos en menos de 1 s vale también para el archivo de resultados.

## Cambio 2026-12-24: el ZIP dañado de un proyecto (RF-7)

[PEDIDO por la propietaria el 2026-12-24, tras el hallazgo del cambio anterior.]

- **RF-7** (cambiado): un ZIP dañado o cortado, o que no se puede descomprimir (cifrado o con un método que no se admite), da
  el motivo `archive_damaged`, el mismo que un archivo de resultados dañado (RF-19). Lo que encontró es el nombre del
  archivo de dentro que falla o, si no se puede abrir el ZIP, el detalle técnico.
- **Un archivo de dentro dañado basta para rechazarlo todo**, aunque sea un dibujo que no se importa: es señal de que la copia
  está mal, y ya era así (saltaba la excepción).

No cambia la lectura de ningún archivo sano.

## Dudas abiertas

Ninguna que bloquee. Para la propietaria: la marcada **[SIN FUENTE]** (clinorregla), y si quiere que
se pida una muestra con rumbo de mano izquierda para cerrar ese formato.
