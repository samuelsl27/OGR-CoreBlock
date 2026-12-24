# Plan 011 — Importación de juntas

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec, planificarla y hacer
> todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): las dependencias duras, C-002 y C-010,
están hechas (`spec/completed/`, «Hecho» en el roadmap). Última reevaluación de la spec: 2026-12-07,
sin cambios en ellas desde entonces. No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Las estadísticas de familia y Terzaghi van a `ogr_coreblock/statistics/sets.py`**, como funciones por lotes; **la lectura va a `ogr_coreblock/io/`** (la tabla de estructura de `AGENTS.md`), que las usa. | Todo en `io/`: el programa calcula también las estadísticas de una familia que el usuario edita a mano, y no debe pasar por la importación para eso. | RF-8–RF-10, RF-15 |
| **`set_statistics(dip, dip_direction, quantity, weight, levels=DEFAULT_CONE_LEVELS)`**: M familias de n polos, (M, n) cada uno (una lista (n,) es una familia); los polos con cantidad 0 no cuentan y no se comprueban (así se rellenan familias de distinto tamaño). Da `SetStatisticsResult`: `dip`, `dip_direction` (plano medio), `trend`, `plunge` (polo medio), `count` (N = Σq), `weight_sum` (Σwq), `mean_resultant` (R̄), `resultant` (R = N·R̄), `k`, `deviation` (81°/√K), `variability` y `confidence` (M, L). `DEFAULT_CONE_LEVELS` = (0,6826; 0,9544; 0,9974; 0,50). | Una función por estadística: la media, K y los conos salen de la misma resultante. Los niveles por caso: los programas usan los mismos para todas las familias. | RF-8, RF-9, RF-15 |
| **Alineación por el eje principal**: el vector propio mayor de la matriz de orientación Σ wq·n nᵀ (Woodcock 1977); cada polo se invierte si su producto escalar con él es negativo; luego se suma. | Sumar los polos del hemisferio inferior sin alinearlos (lo que hace la media global del informe): falla con polos casi horizontales a los dos lados; alinear iterando con la media: depende del polo de partida. | RF-8 |
| **K = (N − 1)/(N(1 − R̄))** con R̄ = |Σ wq n|/Σ wq (Fisher 1953; Diederichs 1990 con pesos). N ≤ 1: K y conos NaN con el caso válido; R̄ = 1: K = ∞ y conos 0. Sin ningún polo que cuente: `NOT_ENOUGH_VALUES`. | K con N = Σwq: no reproduce los informes (spec, «Decisiones»). | RF-9 |
| **Conos con la inversa exacta de Fisher**: 1 − cos θ = −ln(1 − P(1 − e^(−2κ)))/κ, con κ = K (variabilidad) o K·R (confianza), con `log1p`/`expm1` como en `fisher_orientations` (spec 010). | La aproximación cos θ = 1 + ln(1 − P)/K: sale de [−1, 1] con K pequeña; con K ≥ 28 (las muestras) las dos coinciden a 1e-10. La exacta de confianza de Fisher: no reproduce los informes. | RF-9 |
| **`terzaghi_weights(dip, dip_direction, traverse_kind, traverse_orientation, min_bias=DEFAULT_MIN_BIAS)`**: N polos (planos) con su tramo; `TraverseKind` `LINE` = 1 (trend, plunge) o `PLANE` = 2 (dip, dip direction), sin valor 0; `DEFAULT_MIN_BIAS` = 15°. W = 1/máx(sen a, sen a_mín) (Terzaghi 1965). Da `WeightResult(weight)`. | Un solo tipo de tramo con su normal: en un tramo plano el ángulo es entre planos, no entre el plano y la normal (spec, «Decisiones»). | RF-10, RF-15 |
| **Lectura: `JointImport.from_file(path, views=None, declination=None, min_bias=None)`** (cambiado en T7: los lectores son métodos de clase de `JointImport`, como `StandardsFile` en la 009, porque la tabla pública de la 001 solo admite cálculos por lotes, tipos y constantes; las funciones `read_joint_file` y `read_joint_csv` quedan en sus módulos) devuelve un `JointImport` (tipo inmutable) o lanza `JointImportError(reason, found)`. El archivo es un ZIP (sus miembros se leen en memoria con los límites de RF-7) o un texto; cada miembro o texto se reconoce por su primera línea («… Data File:», «… View States File:», escrita en el código sin el nombre del programa) y su versión 8. `views` es un texto de vistas suelto que completa o sustituye al del ZIP. `declination` y `min_bias` sustituyen los del archivo (para datos ya corregidos o para otro ángulo). | Reconocer por extensión: la regla 9 prohíbe escribirlas y el usuario puede renombrar el archivo; buscar sola el texto de vistas junto al de datos: dependería de la extensión. | RF-1–RF-4, RF-7 |
| **El texto se lee por secciones**: los pares «clave: valor» de los ajustes, los tramos («n Clave: "valor"»), las columnas, los datos (cada fila son tantas líneas «fila: valor» como columnas) y, en las vistas, las familias («set k start/end» con «ID» y la etiqueta de su plano medio sin pesos), y los planos de usuario («user plane k»: trend, plunge, id, label). Solo la primera vista guardada; si hay más, aviso. | Un analizador general del formato: no hay especificación pública; se lee lo que las 37 muestras enseñan. | RF-1, RF-3, RF-4 |
| **Formatos**: global `DIP/DIPDIRECTION`, `STRIKE/DIPR`, `TREND/PLUNGE` (polo); de tramo, 0 (dip/dip direction) y 1 (rumbo derecho). Tipos de tramo: 0 lineal, 4 sondeo con televisor (línea), 1 plano (plano en el formato de datos del tramo); 2 y 5 (testigo orientado), 6 (sondeo curvo con televisor) y 3 (clinorregla): sus filas se omiten con su código (RF-14). Otro formato global: error; otro de tramo: filas omitidas. `OrientationFormat` (`DIP_DIRECTION` 1, `STRIKE_RIGHT` 2, `POLE_TREND_PLUNGE` 3 y, añadido en T7 para el CSV, `STRIKE_LEFT` 4, que los archivos del programa no dan). | Suponer el orden de la ayuda para los códigos que no tienen muestra (rumbo izquierdo, trend/plunge de tramo): «no inventes»; queda fuera de alcance hasta tener una muestra. | RF-2, RF-6, RF-14 |
| **Cada polo como plano**: el plano de la fila con `normalize_plane` (spec 010, RF-9) tras sumar la declinación; en trend/plunge, el plano de su polo (`plane_from_pole`, spec 002) con el polo llevado al hemisferio inferior. Fuera de rango: aviso `ORIENTATION_NORMALIZED`. | Guardar los polos como vectores: los programas trabajan con buzamiento y dirección (spec 002). | RF-2 |
| **CSV: `JointImport.from_csv(path, orientation=None, strike_rule="right", declination=0.0)`**: BOM fuera; el separador, el primero que aparece de `;`, tabulador y `,` en la primera línea con datos (coma decimal si no es la coma); cabeceras normalizadas (minúsculas, sin acentos, espacios ni signos) contra una tabla en inglés y español; sin cabecera, las dos primeras columnas en el formato `orientation` (dip/dip direction por defecto). La familia es texto: los nombres, en el orden en que aparecen, son las familias 1, 2… | `csv.Sniffer`: se equivoca con la coma decimal y una sola columna; pedir siempre cabecera: las hojas de campo a menudo no la traen. | RF-5, RF-6 |
| **`JointImport`** guarda: `source` (`JointSource`: `ARCHIVE` 1, `DATA` 2, `CSV` 3), `version`, `orientation_format`, `declination`, `min_bias`; por polo (P,): `dip`, `dip_direction`, `quantity`, `terzaghi`, `set_id` (0 = sin familia), `line`, `traverse`; `sets` (`JointSet(id, name)`), `user_planes` (`UserPlane(id, label, dip, dip_direction)`), `skipped` y `notices` (`RowIssue(line, code, text)`), `not_imported` (claves). Métodos: `from_file` y `from_csv` (de clase), `set_statistics(weighted=False, levels=…)` (las M familias de `sets`, con `set_statistics`), `without_duplicates()` → (`JointImport`, cuántos) y `summary()` → `ImportSummary`. | Devolver diccionarios: la tabla pública de la 001 lista tipos y comprueba que existen. | RF-11–RF-13 |
| **Códigos al final de `Code`** (95–104): `ORIENTATION_NOT_NUMERIC`, `QUANTITY_INVALID`, `TRAVERSE_UNKNOWN`, `TRAVERSE_NOT_IMPORTED`, `DATA_FORMAT_UNKNOWN`, `ORIENTATION_NORMALIZED` (aviso), `SET_ID_INVALID` (aviso: el polo queda sin familia), `TRAVERSE_KIND_UNKNOWN`, `BIAS_ANGLE_INVALID`, `TERZAGHI_WEIGHT_INVALID` (`WEIGHT_INVALID`, 47, ya es el peso de un bloque). Los motivos de `JointImportError`, claves: `not_a_joint_file`, `version_unknown`, `orientation_format_unknown`, `archive_unsafe`, `archive_too_large`, `no_data`, `csv_columns_unknown`. | Mensajes en inglés: la interfaz los traduce (regla 2); los códigos dicen al programa qué fila señalar. | RF-6, RF-7, RF-15 |
| **Duplicados**: misma (dip, dip direction) redondeados a 1e-9° tras la lectura; se queda el primero. | Comparar con una tolerancia angular: «a la precisión de lectura» es la igualdad de lo leído. | RF-12 |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/statistics/sets.py` — `set_statistics`, `terzaghi_weights`, `TraverseKind`,
  `DEFAULT_CONE_LEVELS`, `DEFAULT_MIN_BIAS`; sus resultados en `statistics/results.py`
  (`SetStatisticsResult`, `WeightResult`); reexportados por `statistics/__init__.py`.
- `ogr_coreblock/io/__init__.py` — reexporta lo público.
- `ogr_coreblock/io/model.py` — `JointImport`, `JointSet`, `UserPlane`, `RowIssue`, `ImportSummary`,
  `JointSource`, `OrientationFormat`, `JointImportError`.
- `ogr_coreblock/io/stereonet.py` — el ZIP, los textos de datos y de vistas, `read_joint_file` (detrás de `JointImport.from_file`).
- `ogr_coreblock/io/table.py` — `read_joint_csv` (detrás de `JointImport.from_csv`).
- `ogr_coreblock/io/_rows.py` — lo común: de las dos columnas al plano, declinación, normalización.
- `ogr_coreblock/orientation/codes.py` — los diez códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 011 (dos cálculos con ejemplo, tipos y
  constantes).
- `AGENTS.md` — la fila de `statistics/` cita también la spec 011.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.3.0`; S-003 e I-004 importan
  con ella; S-012 e I-012 toman la media y K para muestrear con Fisher (spec 010).

## Modelo de datos

Ningún formato nuevo: se leen los del programa de redes estereográficas (versión 8) y CSV. Ejemplo de
CSV que se acepta:

```
Buzamiento;Dirección de buzamiento;Familia;Cantidad
45,5;120;J1;1
62;300;J2;2
```

Resultados por lotes ((M,) o (N,) primero; NaN en un caso inválido): `SetStatisticsResult` y
`WeightResult` (arriba), con `valid` y `code`.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Media de 10 planos | Manual de verificación del programa de redes estereográficas: 65,4771/111,4391 | 1e-4° |
| Media, N, Σw, K, conos de cada familia, sin y con pesos, de cinco archivos de muestra | Su informe (spec, «Validación numérica») | ±0,005°; ±0,5 en N y Σw; media unidad de la sexta cifra en K y conos |
| Media global de dos archivos sin familias | Su informe (suma de polos en el hemisferio inferior, calculada en el test) | ±0,005° |
| Tutorial de importación de túneles | Su informe (versión 6.016: acimutes +0,5°, spec, «Decisiones») | buzamientos y K como arriba; acimutes 0,5 ± 0,005° |
| K estimada | Muestras de Fisher de la spec 010, N = 10⁴, K = 20 (Fisher 1953) | ±5 % |
| Conos | Las fórmulas cerradas de Fisher (1953) a mano para K = 2 y K = 50 | 1e-10 |
| Terzaghi | A mano: tres polos y una línea; un polo y un tramo plano; el ángulo mínimo | 1e-12 |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_statistics_sets.py` (media, alineación, K, conos, casos límite,
  Terzaghi, códigos), `tests/test_io_stereonet.py` (archivos sintéticos escritos por el test: ZIP,
  textos, formatos, declinación, cantidad, tramos, familias, planos de usuario, filas omitidas y
  avisos, errores y límites del ZIP, duplicados, resumen), `tests/test_io_table.py` (CSV: cabeceras,
  separadores, coma decimal, BOM, filas vacías, sin cabecera, familias, cantidad, regla del rumbo,
  declinación), `tests/test_io_validation.py` (los casos externos, con su fuente en el docstring y sin
  nombrar el programa de referencia, regla 9; los archivos de muestra se buscan por su contenido en
  `../Referencias/` y en las de los programas, y el test se omite con su motivo si no están) y
  `tests/test_io_batches.py` (los cálculos de la spec en lotes, lote vacío, caso inválido; el
  rendimiento en `TIMED`).
- `tests/test_statistics_batches.py` sube su lista de cálculos con los dos nuevos;
  `tests/test_orientation_batches.py`, sus valores de `Code`.
- `tests/test_package.py` comprueba las entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Formato sin especificación pública**: se lee lo que enseñan 37 muestras de la versión 8; otro
  archivo puede traer secciones nuevas. Lo desconocido se ignora y lo que no se puede leer se dice
  (RF-6, RF-7).
- **Formatos sin muestra** (rumbo izquierdo, trend/plunge de tramo, clinorregla): se rechazan
  diciéndolo; con una muestra se añaden en un cambio de la spec.
- **Archivos de muestra fuera del repositorio**: los tests de validación se omiten si no están; la
  suite sigue cubierta por los archivos sintéticos.

---

## Cambio del 2026-12-24: los proyectos de la versión 7 y el archivo de resultados (RF-1, RF-7, RF-16 a RF-19)

> Estado: aprobado por encargo (2026-12-24): la propietaria pidió cambiar la spec, planificar, hacer las tareas y pedirle
> el visto bueno antes de la etiqueta. Sin código.

Comprobación (regla 10): C-002 y C-010 siguen hechas; sin blandas.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **La versión 7, en el lector de la 8**: `_version` acepta 7 y 8, en los dos textos. | Un lector aparte: sería el mismo código. | RF-1 |
| **`io/results.py`** lee el archivo de resultados y **`io/_bson.py`** el BSON; `read_joint_file` mira primero los bytes: ZIP, TAR o texto. `JointSource.RESULTS` = 4. | Otra función pública: los programas ya mandan a `from_file` todo lo que no es CSV y no tienen que cambiar. | RF-16 |
| **El TAR se reconoce por la suma de control de su primera cabecera** (`tarfile.TarInfo.frombuf`): las muestras son del formato antiguo, sin la marca «ustar». Dentro, los documentos BSON se reconocen porque sus cuatro primeros bytes son su tamaño; el de datos, por su tipo; el índice, por su versión. | Por el nombre de los miembros: el proyecto tampoco se lee por nombres (RF-1). | RF-16, RF-19 |
| **BSON propio**: número, texto, documento, lista, binario, identificador, booleano, fecha, nulo y enteros de 32 y 64 bits; cada lectura comprueba que cabe en su documento; 32 niveles de anidamiento como mucho. | `pymongo`/`bson`: una dependencia nueva para 60 líneas. Saltarse los tipos raros: sin saber su tamaño no se puede seguir. | RF-19 |
| **Motivos nuevos de `JointImportError`**: `archive_damaged` (TAR cortado, BSON que no se puede leer) y `option_not_applicable` (`views` o `min_bias` con este archivo). Los demás, los que hay: `not_a_joint_file`, `version_unknown`, `archive_unsafe`, `archive_too_large` y `no_data`. | Usar `not_a_joint_file` para un archivo cortado: diría al usuario que se equivocó de archivo. | RF-19 |
| **Código nuevo `SET_NAME_AMBIGUOUS`** (109, aviso): el nombre es de varias familias. Lo demás, con los que hay: `ORIENTATION_NOT_NUMERIC`, `QUANTITY_INVALID`, `SET_ID_INVALID` (la familia no es un texto), `TERZAGHI_WEIGHT_INVALID` y `ORIENTATION_NORMALIZED`. | `SET_ID_INVALID` también para eso: los programas lo traducen como «no es un número entero desde 1». | RF-16, RF-17, RF-19 |
| **Claves nuevas de `not_imported`**: `user_planes`, `traverses`, `set_statistics`, `spacing_statistics`, `persistence_statistics` y `other_data`. Las que hay: `extra_columns` (X, Y, Z, persistencia, distancia u otro campo de un polo, si alguno no es nulo ni cero) y `other_files` (la base de datos). | Decir X, Y y Z siempre: en las muestras son todos cero y no se pierde nada. | RF-18 |
| **De radianes a grados, con el redondeo recogido**: un valor que se sale de su rango menos de 1e-9° se lleva al límite antes de normalizar. | Avisar de un buzamiento de 90,00000000000001°: es la conversión, no el dato. | RF-16 |

Archivos: `io/results.py` y `io/_bson.py` (nuevos), `io/stereonet.py`, `io/model.py`, `io/__init__.py`,
`orientation/codes.py`. Sin nombres públicos nuevos. Interfaz: solo se añade; compatible.

Tests: `tests/test_io_results.py` (nuevo; archivos sintéticos que escribe el test, con su propio codificador de BSON),
`tests/test_io_stereonet.py` (versión 7), `tests/test_io_validation.py` (muestras), `tests/test_io_batches.py`
(rendimiento) y `tests/test_orientation_batches.py` (el código 109).

Riesgo: un archivo con planos de usuario, tramos o espaciado puede traer algo que las muestras no enseñan. Se dice en
`not_imported`; para leerlos hará falta una muestra.
