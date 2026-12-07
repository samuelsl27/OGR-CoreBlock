# Plan 007 — Presiones de agua sobre una junta

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-004, está hecha
(`spec/completed/004-poliedros-convexos/`, «Hecho» en el roadmap, PR #4). Última reevaluación de la
spec: 2026-12-07, sin cambios en C-004 desde entonces. La blanda, C-012, no está hecha; se conecta como
dice «Cómo llegan las blandas». La validación conjunta usa la 006, también hecha (PR #6).

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/water/`**, como dice la tabla de estructura de `AGENTS.md`: un módulo con las presiones de los modelos, uno privado con la integración, uno con las fuerzas y los polígonos y uno con los resultados. Reexporta lo público. | Meterlo en `mechanics/` o en `geometry/`: es otra spec; `water` usa la geometría y la 006 recibe su suma sin importarlo. | todos |
| **La presión entra de dos maneras en una sola función**, `water_force(polygons, pressure, *, outward=None, wet=None, rel_tol=1e-4, max_edge=None)`: `pressure` es la presión **nominal en los vértices** (N, F, K) —exacta— o una **función** de puntos —por subdivisión—. Un escalar es la misma presión en todo vértice; (F, K) es un caso. | Un código de modelo por cara con sus parámetros (como la 005): obligaría a una tabla de modelos que crece con cada programa (embalse, grieta, malla, superficie del terreno…) y no deja combinar modelos ni formar distribuciones a trozos. Dos funciones (vértices y función): mismo resultado, mismas validaciones y dos nombres que mantener. | RF-1, RF-4, RF-8, RF-9 |
| **Los modelos con nombre dan presión en puntos**: `water_table_pressure(points, elevation, hu=1, unit_weight=9.81)` (nivel por caso), `water_surface_pressure(points, surface, hu=1, unit_weight=9.81)` (cota de la superficie en cada punto) y `linear_pressure(points, at, values)` (plano de presión por J ≥ 3 puntos), con `points` (N, K, 3). Devuelven la presión recortada y la nominal. | Que `water_force` reciba Hu, γw y la cota: los contornos (RF-10) necesitarían otra función con las mismas validaciones; así una sola sirve para los vértices de RF-8, para la función de RF-9 y para pintar. | RF-2, RF-3, RF-5, RF-10, RF-12, RF-14 |
| **Integración exacta por triángulos del abanico desde el primer vértice**: la presión nominal es lineal en cada triángulo (sus tres vértices); el triángulo se recorta por la línea u = 0 en uno de cuatro casos según cuántos vértices tengan u > 0 (ninguno, uno: subtriángulo positivo; dos: el triángulo menos el subtriángulo negativo; tres: entero), con ∫u dA = A Σuᵢ/3 y ∫u x dA = A/12 (Σ uᵢ xᵢ + Σuᵢ Σxᵢ) (funciones de forma lineales, ∫φᵢφⱼ = A(1 + δᵢⱼ)/12). Coordenadas relativas al primer vértice (cotas UTM sin cancelación). | Recortar el polígono entero con Sutherland-Hodgman: solo vale si la presión es lineal en todo el polígono, y no permite las distribuciones a trozos. La fórmula de diferencias divididas de ∫max(0, u): inestable con valores casi iguales. | RF-8, RF-7, RF-11 |
| **La función, por subdivisión uniforme por polígono**: cada triángulo del abanico se divide en 4ᴸ subtriángulos (rejilla baricéntrica de 2ᴸ por lado); la función se evalúa en sus nudos y cada subtriángulo se integra con el motor exacto (interpolación lineal y recorte); los de un solo signo se suman punto a punto con pesos de la rejilla y solo se cortan los que cruza la línea u = 0. Se compara el nivel L + 1 con el L; un polígono para cuando el cambio relativo de la fuerza y del momento baja de `rel_tol` y sus subtriángulos tienen lados ≤ `max_edge`; nivel máximo 8. La precisión que se da es ese cambio (con convergencia O(h²) acota el error del nivel fino, que es un tercio). Una superficie plana es exacta desde el nivel 0. | Una regla de cuadratura de Gauss por subtriángulo: no ve el recorte a u = 0 ni las aristas de la superficie freática y converge peor que la interpolación lineal recortada. Subdivisión local adaptativa (refinar solo los triángulos con error): más rápida con aristas, pero un árbol por polígono en lotes; queda como optimización si hace falta (ver «Riesgos»). | RF-4, RF-9 |
| **Contrato de la función**: recibe los puntos (N, F, Q, 3) —el caso primero, para que dependa de la muestra— con NaN en los que no se piden (polígonos secos o ya convergidos, triángulos de relleno) y devuelve (N, F, Q); lo que devuelva en el relleno se ignora. | Llamarla polígono a polígono: N · F llamadas de Python, sin lotes (regla 3). Quitar el relleno: lotes irregulares que la función tendría que reconstruir. | RF-4, RF-13, RF-15 |
| **Normal exterior por defecto, la del orden de los vértices** (regla de la mano derecha: antihorario visto desde fuera, como la spec 004); `outward` (N, F, 3) solo decide el lado: la fuerza es −U · sign(outward · n̂) · n̂, con n̂ la normal unitaria del polígono. | Exigir siempre `outward`: la 004 ya ordena los vértices así. Tomar `outward` tal cual como dirección: si no es exactamente normal al polígono, la fuerza saldría torcida. | RF-6 |
| **Validación de polígonos**: un vértice es relleno si sus tres coordenadas son NaN; relleno antes de un vértice real o una coordenada no finita, `POLYGON_NOT_FINITE`; distancia de un vértice al plano del polígono (normal de Newell por el primer vértice) > 10⁻⁶ del diámetro, `POLYGON_NOT_PLANAR`; un giro de signo contrario entre aristas consecutivas, o la suma de las áreas del abanico mayor que el área (polígono estrellado), `POLYGON_NOT_CONVEX`. Menos de tres vértices o área ≤ 10⁻¹² · diámetro²: polígono vacío, fuerza nula, sin código. | Admitir no convexos con una triangulación general: las caras de la 004 son convexas (partes convexas) y un no convexo se pasa en trozos. Hacer error de un polígono vacío: las caras que no existen en una parte llegan todo relleno. | RF-17 |
| **Resultados por polígono** (N, F): `force` (N, F, 3), `magnitude`, `centre` (N, F, 3; NaN si U = 0), `area`, `wetted_area`, `mean_pressure` (U / área; 0 sin área), `max_pressure` (máximo de los vértices recortados; con función, de los puntos evaluados), `clipped` (alguna presión nominal < 0), `error` (0 con vértices); por caso `total` (N, 3), `valid`, `code`. | La presión media sobre el área mojada: el programa de cuñas en taludes imprime U/A («Average pressure on joint»). | RF-7, RF-11, RF-18 |
| **`wet`** (N, F) booleano: un polígono seco da todo nulo (salvo su área) y no se mira su presión ni se evalúa en él la función. | Pedir al programa que ponga presión 0: tendría que evaluarla igual y no se distinguiría «seco» de «sin presión». | RF-13 |
| **`face_polygons(vertices, faces)`** de un `BlockResult`: `vertices` (N, P, V, 3) y `faces` (N, P, m, W) dan `polygons` (N, m·P, W, 3), el polígono f = i · P + k de la cara i en la parte k, con `half_space` y `part` (N, m·P); un vértice referido no finito, `POINT_NOT_FINITE`; un índice fuera de rango es un error del llamador (`ValueError`). | Recibir el `BlockResult` entero: ata la firma a un tipo y no se puede declarar con un ejemplo de arrays (regla de `public.py`). Devolver (N, m, P, W, 3): `water_force` quiere (N, F, K, 3) y el programa tendría que remodelar. | RF-16 |
| **`linear_pressure`**: plano de los puntos `at` por SVD (si el segundo valor singular es ≤ 10⁻¹² del primero, `POINTS_COLLINEAR`), ajuste por mínimos cuadrados de u = a + b₁ξ + b₂η en los ejes del plano y residuo máximo > 10⁻⁶ · máx |valores|, `PRESSURE_NOT_LINEAR`. Un punto fuera del plano toma el valor de su proyección. | Exactamente tres puntos: un rectángulo con sus cuatro esquinas no se podría dar tal cual. | RF-5 |
| **Códigos al final de `Code`**: `POLYGON_NOT_FINITE` (55), `POLYGON_NOT_PLANAR` (56), `POLYGON_NOT_CONVEX` (57), `PRESSURE_NOT_FINITE` (58), `HU_INVALID` (59, NaN, infinito o fuera de [0, 1]), `UNIT_WEIGHT_INVALID` (60, no finito o ≤ 0), `WATER_ELEVATION_NOT_FINITE` (61, nivel o superficie), `POINTS_COLLINEAR` (62), `PRESSURE_NOT_LINEAR` (63) y `OUTWARD_IN_PLANE` (64). Puntos no finitos, `POINT_NOT_FINITE`; normal exterior, `VECTOR_NOT_FINITE` y `VECTOR_ZERO` (spec 002). El primero en el orden de los argumentos gana. | Un código «agua inválida»: no dice qué dato. | RF-12, RF-15, RF-17 |
| **Constante pública `WATER_UNIT_WEIGHT` = 9,81 kN/m³**, valor por defecto de `unit_weight`. | Un literal en cada firma: la 012 no sabría cuál sustituir. | RF-2, RF-3 |

## Cómo llegan las blandas

- **C-012 (unidades)**: dará el peso específico del agua de cada sistema (62,4 lbf/ft³ en imperial,
  convertido a kN/m³); el programa lo pasa en `unit_weight`. Si la 012 lo quiere como constante, puede
  reexportar `WATER_UNIT_WEIGHT`. Sin cambio aquí.
- **La 006** (hecha) recibe `total` en `active`. Sin cambio allí.

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/water/__init__.py` — reexporta lo público.
- `ogr_coreblock/water/pressure.py` — `WATER_UNIT_WEIGHT`, `water_table_pressure`,
  `water_surface_pressure`, `linear_pressure`.
- `ogr_coreblock/water/_integrate.py` — triángulos recortados (motor exacto), abanico, rejillas de
  subdivisión; sobre arrays ya validados.
- `ogr_coreblock/water/forces.py` — `water_force` (validación, vértices o función, resultados),
  `face_polygons`.
- `ogr_coreblock/water/results.py` — `PressureResult`, `WaterForceResult`, `PolygonsResult`.
- `ogr_coreblock/orientation/codes.py` — los diez códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 007, con ejemplos de un caso.
- `tests/test_layers.py` ya comprueba que `water` no importa Qt.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.2.0`; S-007 e I-007 calculan
  con ella; la 015 pinta con `water_*_pressure`.

## Modelo de datos

No cambia ningún formato de fichero ni tabla. Unidades internas: kN, kPa, m, m², kN/m³.

`PressureResult`: `pressure` (N, K) recortada, `nominal` (N, K), `valid`, `code`.
`WaterForceResult`: los campos de «Decisiones». `PolygonsResult`: `polygons` (N, F, W, 3),
`half_space` (N, F), `part` (N, F), `valid`, `code`. Un caso inválido: NaN en los reales, False en
`clipped`, −1 en los índices.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Rectángulo vertical, inclinado, triángulo lineal, nivel por encima, nivel que corta, centro de presiones | Soluciones cerradas (hidrostática) | 1e-10 relativo |
| Rotura plana sin grieta (máximo a media altura) y con grieta (U, V, z, W, A) y sus FS | Hoek (2007), «A slope stability problem in Hong Kong», ec. 1–11 (Hoek y Bray 1981): U = 15,6910 MN, FS 0,8184254 y 1,0654738 | 1e-10 en U y V; ±1e-7 en los FS |
| Cuña con grieta y agua constante | Wyllie y Mah (2004), apéndice III, ejemplo (1a): A1, A2, A5, W, V, N1, N2, S, Q, FS 1,1378 | ±0,0001 en el FS; ±0,05 % en áreas y fuerzas |
| Agua embalsada y juntas llenas | Manual de verificación de cuñas en taludes, §3, problemas 1–3: 1,9109 MN, 0,0981 MPa, D y R, y los 16 FS | ±0,0001 en los FS; ±0,001 MN |
| Presión media por junta | Mismo manual, §1, problemas 6 y 7 (Priest 1993): 0,206, 0,306, 0,860, 0,849 MN | ±0,001 MN |
| Convergencia de la función | Cerrada: superficie plana = nivel a 1e-10; paraboloide con integral exacta conocida: error real ≤ precisión dicha | — |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_water_pressure.py` (modelos, puntos, códigos, regla 7 para `hu`,
  `unit_weight`, `elevation`, `surface`), `tests/test_water_forces.py` (motor exacto, casos cerrados,
  normal exterior, `wet`, recorte, polígonos vacíos y malos, `face_polygons`, función y subdivisión,
  `rel_tol` y `max_edge` que mueven el número), `tests/test_water_validation.py` (los casos externos,
  con su fuente en el docstring y sin nombrar el programa de referencia, regla 9) y
  `tests/test_water_batches.py` (cuántos cálculos hay, lote vacío, un caso inválido no cambia los
  demás, rendimiento).
- `tests/test_orientation_batches.py`: los diez códigos nuevos en `CODE_VALUES`.
- `tests/test_package.py` comprueba los cálculos en lotes por sus entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Aristas de la superficie freática** (la del terreno con su cresta, el embalse): la subdivisión
  uniforme converge con O(h²) y necesita niveles altos (el caso de juntas llenas del manual llega a
  0,0001 en el FS hacia el nivel 8). Si a los programas les cuesta, dos salidas compatibles: partir el
  polígono por la arista (exacto con RF-8) o una subdivisión local adaptativa.
- **Memoria con la función**: nivel 8 son 33 153 puntos por triángulo del abanico, y la función recibe
  los de todos los polígonos de todos los casos a la vez (con NaN en los que no se piden); con muchos
  polígonos sin converger a ese nivel la memoria crece con N · F.
- **Malla de presiones con picos entre puntos**: ninguna subdivisión ve lo que no muestrea; por eso
  `max_edge`, que el programa fija con el paso de su malla.
- **Tolerancias de planitud y convexidad**: 10⁻⁶ del diámetro para polígonos que el programa
  construya a mano en grados redondeados; si un programa da caras con más error, se ve en el código.
