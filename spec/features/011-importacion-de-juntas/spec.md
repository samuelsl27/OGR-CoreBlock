# Spec 011 — Importación de juntas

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
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |
| C-010 Distribuciones, muestreo y resultados probabilísticos | este repositorio | **dura** | `010-distribuciones-y-muestreo` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): ninguna todavía.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Las orientaciones de las juntas se miden en campo y se agrupan en familias con un programa de redes
estereográficas. Los dos programas de referencia las importan de los archivos del programa de redes
estereográficas de referencia: familias con su orientación media (y su K de Fisher en el
probabilístico), planos sueltos y planos de usuario, con opciones de reemplazar o añadir, conservar
las familias, importar los polos no asignados, ponderación de Terzaghi y duplicados (ayudas de
importación de los dos programas; análisis de interfaz, captura 050 del de taludes y `03` del de
túneles). El programa de túneles, además, reparte las juntas importadas en combinaciones de tres.

Su formato de proyecto actual es un archivo comprimido que contiene un texto con secciones
etiquetadas (ajustes del proyecto, columnas, datos); hay un formato anterior de texto y, desde su
versión 9, un archivo de resultados exportados. Los tutoriales de los dos programas de referencia
traen archivos de muestra (`../../SupraBlock/Referencias/Ejemplos/` y
`../../InfraBlock/Referencias/Ejemplos/`).

El núcleo lee esos archivos y CSV, calcula las estadísticas de cada familia y las devuelve; qué
hace cada programa con ellas (familias del talud, combinaciones del túnel) es suyo.

Fuentes: Fisher (1953) para la media vectorial y K; Terzaghi (1965) para la ponderación por sesgo
de muestreo; Priest (1993) para la estadística de orientaciones; el manual de verificación del
programa de redes estereográficas de referencia (`../Referencias/Ejemplos/`) para la media.

## Usuarios / actores

- OGR SupraBlock (familias de juntas con varias orientaciones) y OGR InfraBlock (juntas y
  combinaciones de tres).
- La spec 010, que usa la media y K para muestrear con Fisher; la 014, que dibuja los polos.

## Historias de usuario

- H1: Como geotécnico quiero importar las familias que ya definí en el programa de redes
  estereográficas, con su orientación media y su K, sin teclearlas.
- H2: Como geotécnico quiero importar una tabla CSV de buzamiento y dirección de buzamiento con la
  familia de cada medida.
- H3: Como geotécnico quiero saber qué se importó, qué no y por qué, línea a línea.
- H4: Como programa quiero los polos de cada familia, para dibujarlos y para el probabilístico.

## Requisitos funcionales (EARS)

Lectura:

- **RF-1** (ubicuo): EL SISTEMA leerá el formato de proyecto actual del programa de redes
  estereográficas de referencia (archivo comprimido con el texto de secciones) en las versiones de
  las muestras disponibles, y su formato de texto anterior [NECESITA ACLARACIÓN: muestras].
- **RF-2** (ubicuo): EL SISTEMA interpretará las dos primeras columnas de datos según el formato de
  orientación declarado en el archivo (dip/dip direction, rumbo/buzamiento con la mano derecha o la
  izquierda, trend/plunge de polos) y les sumará la declinación declarada (spec 002, RF-10).
- **RF-3** (ubicuo): EL SISTEMA leerá las definiciones de familias del archivo (o de su archivo de
  vistas acompañante) y asignará cada polo a su familia; los no asignados, aparte.
- **RF-4** (ubicuo): EL SISTEMA leerá los planos de usuario y los planos medios de familias que el
  archivo guarde.
- **RF-5** (ubicuo): EL SISTEMA leerá CSV con columnas de buzamiento y dirección de buzamiento (o
  rumbo y buzamiento con su regla, o trend y plunge de polo), cabeceras en inglés o español,
  separador coma, punto y coma o tabulador, y columna opcional de familia y de peso.
- **RF-6** (no deseado): SI una fila no se puede leer o está fuera de rango, ENTONCES EL SISTEMA la
  omitirá y la listará con su número de línea y el motivo, sin detener la importación.
- **RF-7** (no deseado): SI el archivo es de un tipo o versión que no se reconoce, ENTONCES EL
  SISTEMA no importará nada y dirá qué encontró.

Estadística:

- **RF-8** (ubicuo): EL SISTEMA dará de cada familia la orientación media por la media vectorial de
  los polos (Fisher 1953), con los polos llevados al mismo hemisferio antes de sumar.
- **RF-9** (ubicuo): EL SISTEMA dará de cada familia N, la longitud de la resultante R, K de Fisher
  (N − 1)/(N − R), la desviación angular y los semiángulos de los conos de confianza y de
  variabilidad al nivel pedido (por defecto 68 %).
- **RF-10** (opcional): DONDE se pida ponderación de Terzaghi, EL SISTEMA dará a cada polo el peso
  1/|cos α| respecto a la línea de muestreo, con un ángulo mínimo de sesgo (por defecto 15°, el del
  archivo si lo trae) (Terzaghi 1965).

Opciones de importación:

- **RF-11** (ubicuo): EL SISTEMA devolverá la lista de familias (nombre, color si lo hay, polos,
  media, N, K, conos), los planos de usuario y los polos no asignados, para que el programa elija
  qué tomar.
- **RF-12** (opcional): DONDE se pida descartar duplicados, EL SISTEMA quitará los planos repetidos
  (misma orientación a la precisión de lectura) y dirá cuántos.
- **RF-13** (ubicuo): EL SISTEMA dirá, en un resumen, qué se importó (familias, polos, planos) y qué
  no se importa nunca (RF-14).

Lo que no se importa:

- **RF-14** (ubicuo): EL SISTEMA no importará sondeos y testigos orientados, cuantías, columnas
  adicionales distintas de familia y peso, ventanas de familias curvas, contornos, análisis
  cinemático, vistas, gráficos ni informes, y lo dirá en el resumen si el archivo los trae.

## Requisitos no funcionales

- **Validación numérica**:
  - Manual de verificación del programa de redes estereográficas de referencia: media de 10 planos
    (68/118 … 67/113) = 65,4771/111,4391, a 1e-4°.
  - Archivos de los tutoriales de importación de los programas de referencia de taludes y túneles:
    número de polos (114 en el de taludes), familias y medias; frente a lo que muestran esos
    programas tras importarlos [NECESITA ACLARACIÓN: capturar sus medias y K].
  - K de Fisher: muestras sintéticas de la spec 010 con K conocida.
  - Terzaghi: caso a mano con tres polos y una línea de muestreo.
- **Seguridad**: los archivos se leen como datos; un archivo comprimido con rutas fuera de su
  carpeta o con tamaño descomprimido desproporcionado se rechaza.
- **Rendimiento**: 10⁴ polos en menos de 1 s.
- Ningún nombre del programa de origen en el código ni en los textos (regla 9): se dice «formato de
  proyecto de redes estereográficas» y se reconoce por su contenido, no por su nombre.

## UX

No toca la interfaz; el diálogo de opciones lo hace cada programa con estos datos. Textos fijados:
«Import joints…» / «Importar juntas…», «Replace» / «Reemplazar», «Append» / «Añadir», «Keep joint
sets» / «Conservar las familias», «Import unassigned poles» / «Importar los polos sin familia»,
«Terzaghi weighting» / «Ponderación de Terzaghi», «Skip duplicates» / «Omitir duplicados».

## Casos límite

- Familia con un solo polo (K sin definir: se dice); familia vacía.
- Polos casi horizontales repartidos a los dos lados (media mal definida sin llevarlos al mismo
  hemisferio).
- Archivo sin familias (solo polos): todo «sin familia».
- CSV con coma decimal y separador punto y coma; con BOM; con filas vacías.
- Declinación no nula y datos ya corregidos (se dice que se aplicó).

## Fuera de alcance

- Escribir archivos en el formato del programa de redes estereográficas.
- Definir familias en nuestros programas dibujando ventanas sobre la red (podría venir con la
  spec 014 en una versión posterior).
- Agrupamiento automático de polos en familias.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] La media del manual de verificación a 1e-4°; los archivos de los tutoriales leídos sin error.
- [ ] Los archivos de muestra no se versionan aquí (material de terceros): los tests los buscan en
      `../Referencias/` y se omiten con motivo si no están; un CSV sintético propio cubre la suite.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿hay muestras del formato de texto anterior y del archivo de resultados
  exportados (versión 9 en adelante)? Solo hay del formato actual comprimido en los tutoriales.]
- [NECESITA ACLARACIÓN: las definiciones de familias, ¿están en el archivo de datos o en el de
  vistas que lo acompaña? La ayuda de importación del programa de taludes dice que el acompañante
  guarda «información de familias».]
- [NECESITA ACLARACIÓN: el programa de taludes pide además el «método de ponderación de Terzaghi»
  al importar planos medios; ¿qué opciones hay además de sí/no?]
- [NECESITA ACLARACIÓN: el nivel de los conos de confianza y variabilidad por defecto (68 %, 95 %,
  99 %) y su fórmula (Fisher 1953) con la del programa de redes estereográficas.]
