# Plan 008 — Sostenimiento: bulones, gunita y presión

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): las dependencias duras, C-004 y C-006,
están hechas (`spec/completed/004-poliedros-convexos/` y `spec/completed/006-equilibrio-de-bloque-rigido/`,
«Hecho» en el roadmap, PR #4 y #6). Última reevaluación de la spec: 2026-12-07, sin cambios en C-004
ni en C-006 desde entonces. La blanda, C-009, no está hecha; se conecta como dice «Cómo llegan las
blandas».

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/support/`**, como dice la tabla de estructura de `AGENTS.md`: un módulo con los tipos, la tabla de parámetros y su validación; uno con los bulones; uno con la gunita y la presión; uno con los resultados. Reexporta lo público. | Meterlo en `mechanics/`: es otra spec; la 006 recibe las sumas sin importarlo. | todos |
| **Tres pasos para los bulones, tres funciones**: `bolt_crossing` (geometría: Lw, La, cara y normal de salida, motivo), `bolt_forces` (capacidad, modo de deformación, eficiencia, fuerza y sumas, a partir de Lw, La, la normal de salida y ŝ) y `bolt_capacity` (solo el diagrama en Lw, La), más `force_diagram` (el diagrama a lo largo de un bulón). El programa llama `bolt_crossing`, `sliding_direction` (006) y `bolt_forces`. | Una sola función con bloque, bulones y fuerzas: el §7 de túneles y la interfaz (016) necesitan la capacidad y la fuerza sin geometría; y el programa necesita ŝ de la 006 entre medias (sin fuerzas activas de bulones, ver «Bulón activo»). | RF-1, RF-8, RF-15 |
| **La propiedad de un bulón como arrays con ranuras**, como la junta de la 005: `kind` (`BoltType`, sin valor 0), `params` (…, 6) en el orden fijo [tracción T (o fuerza F de la simple), placa P, anclaje A, adherencia B (kN/m), longitud adherida Lb (m, `inf` = todo el bulón), corte S], `table` (…, K, 2) distancia–capacidad con NaN de relleno solo para el de usuario, y las opciones `efficiency` (`EfficiencyMethod`: NONE, COSINE, LINEAR, BINARY), `shear` y `active` (booleanos). La ranura que un tipo no usa se ignora; el corte solo se mira con `shear`. | Una clase `BoltProperty`: no se apila en lotes (probabilístico, regla 3) ni se declara con un ejemplo de arrays en `public.py`. Un array por parámetro: catorce argumentos. | RF-3–RF-7, RF-9, RF-20 |
| **`BOLT_TYPES`**: por tipo, su clave (que traduce la interfaz), las ranuras que usa y sus valores por defecto (RF-9, de la tabla 2.1.5 del manual de verificación); **`BOLT_PARAMETERS`**: clave, símbolo y unidad de cada ranura. | Valores sueltos en la 016: cada programa los repetiría. | RF-9 |
| **Lotes N × M**: el caso es un bloque con sus M bulones. Un dato de bulón tiene la forma de M (`(M,)`, `(M, 3)`, `(M, 6)`) y se reparte a los N bloques, o (N, M, …) por bloque. `valid` y `code` por bloque (el primer dato malo en el orden de los argumentos y, dentro de uno, del primer bulón); el motivo de que un bulón no actúe (RF-2) va aparte, por bulón, en `reason`. | `valid` por bulón: la suma de un bloque con un bulón malo no tendría sentido y la 006 la recibiría igual. | RF-20, RF-21 |
| **`bolt_crossing(normals, ds, kinds, heads, directions, lengths, *, layout=None)`** sobre `segment_crossing` (004, RF-21) con el segmento desde la boquilla retrasada 10⁻⁶ · L (una boquilla en la cara, o redondeada un poco dentro, entra por ella). `kinds` (m,) o (N, m) de `FaceKind`; `layout` da las partes convexas. Motivos: no toca el bloque, no entra por una cara libre (empieza dentro o entra por otra), termina dentro, sale por una cara que no es junta. Lw = distancia entre entrada y salida; La = distancia de la salida al final; con motivo, La = 0 y Lw la longitud dentro si la hay. | Exigir la boquilla exactamente en la cara: el redondeo de los programas la deja a 10⁻¹² dentro o fuera. Recortar con un algoritmo propio: la 004 ya lo hace, también con partes convexas. | RF-1, RF-2 |
| **Capacidad (RF-4–RF-7)** con x = L − La: anclado mín(T, P, A); inyectado y los de adherencia total, F1 = B · mín(La, Lb), F2 = T, F3 = P + B · Lw′ con Lw′ la parte de [x − Lw, x] en [L − Lb, L]; empate por este orden: rotura, arrancamiento, stripping. Usuario: interpolación lineal en x, nula fuera de [primera, última distancia]. Simple: F. La = 0: capacidad 0 en todos los tipos (también la simple y el anclado). | Calcular sobre una malla del diagrama: no es exacto en los quiebros. | RF-2–RF-7, RF-19 |
| **Modo de deformación por la normal de salida, no por índices**: la junta es de deslizamiento si |ŝ · n̂| ≤ 10⁻⁹ (la 006 pone ŝ en el plano de las caras sobre las que desliza); con c = −b̂ · ŝ: D (c > 10⁻⁹), E, F (c < −10⁻⁹); si se abre: B (c ≥ 1 − 10⁻⁹), A (|b̂ · n̂| < |ŝ · n̂|) o C. ŝ todo NaN: bloque estable, modo NONE. | Recibir el modo y los índices de la 006: la 006 numera solo las juntas que se le pasan y la 004 todas las caras; el programa tendría que casarlos. | RF-10 |
| **Tabla de fuerza (RF-11) y eficiencia (RF-12)** con las fórmulas de la spec; e recortada a [0, 1]; f + g = 0 da e = 0. Dirección: tracción b̂, corte −ŝ. Modo de fallo: el del diagrama, salvo corte aplicado (SHEAR), F con eficiencia y sin corte (COMPRESSION), usuario (USER_DEFINED) y simple (SIMPLE_FORCE); NONE sin anclaje. | Aplicar la eficiencia también al corte: las ayudas dicen que no. | RF-11–RF-13, RF-15 |
| **Sumas**: `active` y `passive` (N, 3), la suma de las fuerzas de los bulones de cada clase. | Devolver solo las fuerzas por bulón: cada programa sumaría. | RF-14 |
| **`force_diagram(kind, params, lengths, distances, table=None)`**: una propiedad por caso, K distancias desde la boquilla (Lw = x, La = L − x), capacidad y modo de fallo (N, K); una distancia fuera de [0, L] es `BOLT_LENGTH_INVALID`. | Dar los quiebros exactos del diagrama: la interfaz dibuja con una malla fina, y el modo por tramo sale igual. | RF-8 |
| **`shotcrete_force(normals, areas, edge_lengths, kinds, shotcrete, thickness=0.1, strength=1000, unit_weight=26)`** con los arrays de la 004 (`face_normal`, `face_area`, `edge_length`): por cara con gunita (máscara (N, m)), perímetro = Σ de sus aristas con caras `JOINT`, capacidad τ · t · perímetro sobre −n̂; peso γg · t · A hacia abajo. Espesor, resistencia y peso por cara (varias capas). Una cara sin gunita o sin área no se mira (su normal puede ser NaN). | Perímetro del polígono entero: contaría la cresta y las aristas entre tramos, que no se cortan (el programa de taludes suma solo las trazas de las juntas). | RF-16, RF-17 |
| **`pressure_force(normals, areas, pressure, direction=None, *, active=False)`**: fuerza p · A por cara en la dirección dada o −n̂, y las sumas activa y pasiva. | Solo normal (como túneles): las ayudas de taludes dan dirección. | RF-18 |
| **Constantes `SHOTCRETE_THICKNESS` = 0,1 m, `SHOTCRETE_STRENGTH` = 1000 kPa, `SHOTCRETE_UNIT_WEIGHT` = 26 kN/m³**, valores por defecto de los argumentos. | Literales en la firma: la 016 y la 012 no sabrían de dónde salen. | RF-17 |
| **Códigos al final de `Code`**: `BOLT_TYPE_UNKNOWN` (65), `BOLT_PARAMETER_INVALID` (66), `BOLT_TABLE_INVALID` (67), `BOLT_LENGTH_INVALID` (68), `EFFICIENCY_METHOD_UNKNOWN` (69), los cuatro motivos `BOLT_MISSES_BLOCK` (70), `BOLT_NOT_FROM_FREE_FACE` (71), `BOLT_ENDS_INSIDE` (72), `BOLT_NOT_THROUGH_JOINT` (73), `SHOTCRETE_INVALID` (74), `SUPPORT_PRESSURE_INVALID` (75), `FACE_KIND_UNKNOWN` (76) y `EDGE_LENGTH_INVALID` (77). Puntos, vectores y áreas, con los de las specs 002, 004 y 006. | Un código «bulón inválido»: no dice qué dato. | RF-2, RF-21, RF-22 |

## Cómo llegan las blandas

- **C-009 (normas)**: divide `params` (T, P y A por el coeficiente de tracción y placa, B por el de
  adherencia, S por el de corte) y la resistencia de la gunita y la presión pasiva por el suyo antes
  de llamar; RF-19 lo garantiza porque cada capacidad es lineal en sus parámetros (lo prueba un test).
  Sin cambio aquí.
- **La 006** (hecha) recibe `active` y `passive` de bulones, gunita (el peso en `active`, la
  capacidad en `passive`) y presión. Sin cambio allí.

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/support/__init__.py` — reexporta lo público.
- `ogr_coreblock/support/properties.py` — `BoltType`, `EfficiencyMethod`, `DeformationMode`,
  `BoltFailure`, `BOLT_PARAMETER_SLOTS`, `BOLT_PARAMETERS`, `BOLT_TYPES`, las constantes de la gunita
  y la validación de las propiedades (privada).
- `ogr_coreblock/support/bolts.py` — `bolt_crossing`, `bolt_capacity`, `force_diagram`, `bolt_forces`.
- `ogr_coreblock/support/surface.py` — `shotcrete_force`, `pressure_force`.
- `ogr_coreblock/support/results.py` — `BoltCrossingResult`, `CapacityResult`, `BoltForceResult`,
  `ShotcreteResult`, `PressureForceResult`.
- `ogr_coreblock/orientation/codes.py` — los trece códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 008, con ejemplos de un caso.
- `tests/test_layers.py` ya comprueba que `support` no importa Qt.
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.2.0`; S-009 e I-009 calculan
  con ella; la 016b edita con `BOLT_TYPES` y dibuja con `force_diagram`.

## Modelo de datos

No cambia ningún formato de fichero ni tabla. Unidades internas: kN, kN/m, m, kPa, kN/m³.

- `BoltCrossingResult`: `inside` (Lw) y `anchored` (La) (N, M), `face` (N, M; −1 sin salida),
  `normal` (N, M, 3; NaN sin salida), `entry` y `exit` (N, M, 3), `reason` (N, M; 0 o un motivo),
  `valid`, `code`.
- `CapacityResult`: `capacity` (N, M), `failure` (N, M; `BoltFailure`), `valid`, `code`.
- `BoltForceResult`: `capacity`, `efficiency`, `deformation` (`DeformationMode`), `failure`,
  `magnitude` (N, M), `force` (N, M, 3), `active` y `passive` (N, 3), `valid`, `code`.
- `ShotcreteResult`: `perimeter`, `capacity` (N, m), `force` (N, 3), `weight` (N, 3), `area` (N,),
  `valid`, `code`.
- `PressureForceResult`: `force` (N, m, 3), `active`, `passive` (N, 3), `valid`, `code`.

Un caso inválido: NaN en los reales, `NONE` en los modos, −1 en las caras.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Los 18 FS de la tabla 2.1.5 | Manual de verificación de cuñas en taludes, §2, problema 1 (geometría de la 004, equilibrio de la 006) | ±0,0001 |
| e = 0,7071, fuerza 7,071 t y FS 0,933 | Manual de teoría de cuñas de túneles, §7 | ±1e-4 en e; ±0,001 en el FS |
| Diagramas por tramos | Soluciones cerradas de las ecuaciones 1–4 del inyectado y las figuras de las ayudas | 1e-12 |
| Eficiencias y tabla de fuerza | Las fórmulas y la tabla 1 de las ayudas, caso a caso | 1e-12 |
| Gunita 220 t; cara plana; peso | Ayuda de taludes; soluciones cerradas | 1e-12 |
| Presión; FS = FS de diseño con la presión necesaria | Solución cerrada; la 006 en el caso de partida de túneles | 1e-12; ±1e-6 en el FS |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_support_properties.py` (enums, tabla, valores por defecto, códigos),
  `tests/test_support_bolts.py` (cruce, capacidad, diagrama, modos, eficiencias, tabla de fuerza,
  sumas; regla 7 para `efficiency`, `shear`, `active`, Lb, la placa y la tabla),
  `tests/test_support_surface.py` (gunita y presión; regla 7 para la máscara, el espesor, la
  resistencia, el peso, la dirección y `active`), `tests/test_support_validation.py` (los casos
  externos, con su fuente en el docstring y sin nombrar el programa de referencia, regla 9) y
  `tests/test_support_batches.py` (cuántos cálculos hay, lote vacío, un caso inválido no cambia los
  demás, rendimiento).
- `tests/test_orientation_batches.py`: los trece códigos nuevos en `CODE_VALUES`.
- `tests/test_package.py` comprueba los cálculos en lotes por sus entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Modos A y C y la fórmula lineal** (spec, «Decisiones»): sin texto de la fuente; no cambian ninguna
  fuerza de los casos de verificación. Si la propietaria consigue Windsor (1996), se revisan.
- **Bulón activo**: la eficiencia se calcula con el ŝ sin los bulones activos; si un bulón activo
  cambia el modo de rotura, su fuerza no se recalcula. Si un programa lo necesita, iterar es suyo (o
  un cambio de spec).
- **Tolerancia 10⁻⁹ en |ŝ · n̂|**: una junta de la que el bloque se separa con un ángulo menor que
  10⁻⁷ ° se tomaría como de deslizamiento; no cambia la fuerza salvo con corte.
- **Memoria**: `bolt_crossing` repite el bloque para cada bulón (N · M · m · 3 reales): 10⁴ × 20 × 6
  son 29 MB.
