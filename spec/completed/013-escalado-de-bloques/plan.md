# Plan 013 — Escalado de bloques

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec, planificarla y hacer
> todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-004, está hecha
(`spec/completed/`, «Hecho» en el roadmap). Última reevaluación de la spec: 2026-12-07, sin cambios en
C-004 desde entonces. No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un módulo `ogr_coreblock/geometry/scaling.py`** con cuatro cálculos por lotes y sus resultados en `geometry/results.py`. | Un subpaquete aparte: el escalado son medidas y semiespacios de la spec 004, con su lote, su tolerancia y su `BlockLayout`. | todos |
| **`block_measures(normals, ds, unit_weight=NaN, direction=NaN, *, layout=None, trace="longest", rel_tol=REL_TOL)`** → `MeasuresResult`: `trace` y `persistence` (N, m), `volume`, `weight`, `exposed_area`, `apex_height`, `extent` (N,). Traza sobre los semiespacios `FREE` que dan cara (`trace_lengths`, «longest» o «total»); área expuesta, la suma de sus caras; altura de vértice, la mayor distancia de un vértice (de todas las partes) al más cercano de esos planos; peso NaN sin peso específico válido; longitud NaN sin dirección. | Un argumento por medida: la spec 004 ya da cada una suelta; aquí se juntan las que se limitan, con la misma definición en los dos programas. | RF-1 |
| **`scaled_half_spaces(normals, ds, centre, factor, *, layout=None, moves=None)`** → `HalfSpacesResult`: dᵢ′ = nᵢ · c + s (dᵢ − nᵢ · c) en los que se mueven (`moves`, m booleanos; por defecto los `JOINT` de `layout`, y todos sin `layout`), los demás igual. Códigos: `POINT_NOT_FINITE` (centro), `SCALE_FACTOR_INVALID` (s fuera de (0, 1]), `SCALE_CENTRE_OUTSIDE` (el centro fuera de un semiespacio que se mueve, a la tolerancia). | Mover las caras libres también (homotecia pura): con una bóveda o una berma el bloque escalado dejaría de estar en la superficie (spec, «Decisiones»). | RF-2, RF-3 |
| **`scale_block(normals, ds, centre, trace_limit, persistence_limit, volume_limit, weight_limit, area_limit, apex_limit, extent_limit, unit_weight, direction, *, layout, moves, trace, rel_tol)`** → `ScaleResult`: `factor`, `governing` (`ScaleParameter`), `face` (el semiespacio de una traza o persistencia, −1 si no), `ds` (N, m) escalados y las medidas de `MeasuresResult` del bloque escalado. Límites NaN (por defecto) no actúan; los de traza y persistencia, (N, m) o (m,). | Un límite por llamada y que el programa tome el menor: repetiría la regla de RF-5 en los dos programas. | RF-4–RF-8, RF-10 |
| **`ScaleParameter`** (`IntEnum`): `NONE` 0, `TRACE_LENGTH` 1, `PERSISTENCE` 2, `VOLUME` 3, `WEIGHT` 4, `EXPOSED_AREA` 5, `APEX_HEIGHT` 6, `EXTENT` 7; −1 en un caso inválido (como los índices de la spec 004). Es también el orden de los empates (RF-5). | Cadenas: no caben en un array del lote. | RF-5, RF-6 |
| **El factor de cada límite**: si cada semiespacio quieto pasa por el centro (|n̂ · c − d̂| ≤ `rel_tol` · L, con L la diagonal de la caja de los vértices del bloque máximo), el bloque escalado es el homotético y s = (límite/actual)^(1/k) con k = 1 (trazas, persistencias, altura, longitud), 2 (área) o 3 (volumen, peso). Si no, el mayor de 16 factores k/16 que cumple y una bisección de 46 pasos hacia el siguiente (s a 1e-15) con `block_measures` sobre los semiespacios escalados, quedándose con el lado que cumple (cambiado en T5: la traza y la persistencia de una junta que se mueve no siempre crecen con s). Un parámetro 0 en el máximo no gobierna; uno que ya cumple da s = 1. | Bisección siempre: 50 llamadas a `block` por límite no caben en 2 s para 10⁴ bloques; solo la fórmula: no sirve con bóvedas o bermas. | RF-4, RF-5, «Rendimiento» |
| **Códigos al final de `Code`**: `SCALE_CENTRE_OUTSIDE` 105, `SCALE_FACTOR_INVALID` 106, `SCALE_LIMIT_INVALID` 107 (un límite ≤ 0 o infinito); y los que ya hay: `POINT_NOT_FINITE` (centro o punto de la recta), `VECTOR_NOT_FINITE`/`VECTOR_ZERO` (dirección de la longitud con límite, dirección de la recta), `UNIT_WEIGHT_INVALID` (peso limitado sin peso específico válido), los del bloque de la spec 004. | Mensajes: el lote sigue (RF-10, AGENTS.md regla 3). | RF-3, RF-8 |
| **`scale_to_line(normals, ds, centre, point, direction, *, layout=None, moves=None)`** → `LineScaleResult(factor, found, valid, code)`: por cada parte convexa, el problema lineal en (t, s) de que el punto p + t u de la recta esté en el bloque escalado (cada semiespacio da una recta a t + b s ≤ e), con 0 ≤ s ≤ 1 y |t| acotado; su máximo en s, por los vértices (intersecciones de pares de rectas que cumplen todas), el mayor entre partes. `found` False y `factor` NaN si no hay s > 0. | `scipy.optimize.linprog` caso a caso: lento en lotes y con su propia tolerancia; buscar por bisección: la región de s puede no ser un intervalo que empiece en 0. | RF-9 |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`); sin unidades de usuario (spec 012).

- `ogr_coreblock/geometry/scaling.py` — `block_measures`, `scaled_half_spaces`, `scale_block`,
  `scale_to_line`, `ScaleParameter`.
- `ogr_coreblock/geometry/results.py` — `MeasuresResult`, `ScaleResult`, `LineScaleResult`.
- `ogr_coreblock/geometry/__init__.py` — los reexporta.
- `ogr_coreblock/orientation/codes.py` — los tres códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 013 (cuatro cálculos con ejemplo, tipos).
- `AGENTS.md` — la fila de `geometry/` cita también la spec 013.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.2.0`; S-015 e I-010 escalan con
  ella; S-004 reduce las cuñas de encaje con `scale_to_line` cuando elija el centro.

## Modelo de datos

Ningún formato nuevo. Resultados por lotes ((N,) o (N, m); NaN en un caso inválido; −1 en sus
índices).

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Volumen × s³, áreas × s², trazas, persistencias, altura y longitud × s | Homotecia (solución cerrada) | 1e-12 relativo |
| s de cada parámetro lineal = límite/actual; de volumen y peso, (V*/V)^(1/3); de área, (A*/A)^(1/2) | Tutorial de tamaño de cuña del programa de cuñas en taludes (versión 4) | 1e-12 relativo |
| Gobierna el menor s; con varios, el primero del orden | Ayudas de escalado de los tres programas | exacto |
| Bloque plano por defecto: persistencia 27,67 m, volumen 555,5 m³, peso 14 443,1 kN | Notas de sesión y captura 122 del programa de taludes | media unidad de la última cifra |
| Cuña de techo del §9: 5,208 m³ y 5,103 m² por junta | Manual de teoría del programa de túneles, §9 | media unidad de la última cifra |
| Escalado no homotético: la bisección da s con el parámetro en el límite | La propia medida | 1e-9 relativo |
| Recta y cubo escalado desde un punto exterior: s = 1/2 | A mano | 1e-12 |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_geometry_scaling.py` (medidas, semiespacios escalados, cada parámetro
  gobierna cuando es el más restrictivo, empates, límites ausentes o que ya cumplen, parámetro nulo,
  `moves` y `trace` mueven el número —regla 7—, códigos, no homotético, monotonía en 100 bloques,
  cuñas de encaje), `tests/test_geometry_scaling_validation.py` (los casos externos, con su fuente en
  el docstring y sin nombrar el programa de referencia, regla 9).
- `tests/test_geometry_batches.py` sube su cuenta de cálculos y prueba el lote vacío y el caso inválido
  de los cuatro; el rendimiento (10⁴ bloques, dos límites, < 2 s) en `TIMED`.
- `tests/test_orientation_batches.py`: los valores de `Code`.
- `tests/test_package.py` comprueba las entradas de `public.py`; `tests/test_units_documented.py`, sus
  párrafos «Units:».
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Monotonía fuera de la homotecia** (se dio en T5): con una cara fija que no pasa por el centro, la
  traza y la persistencia de una junta que se mueve no siempre crecen con s. El barrido de 16 factores
  encuentra el mayor que cumple salvo que la medida cruce el límite dos veces entre dos factores del
  barrido (1/16 de s); se prueba contra una rejilla de 991 factores en los bloques aleatorios en que la
  traza no es monótona.
- **Decisiones sin fuente** (qué se mueve en una rotura plana, el centro de las cuñas de encaje, el
  factor lineal en túneles): las decide cada programa con los argumentos de esta spec.
