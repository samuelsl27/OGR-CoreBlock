# Plan 003 — Proyección estereográfica (geometría)

> Estado: aprobado (2026-12-06). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): la única dependencia, C-002, es dura y
está hecha (`spec/completed/002-orientaciones-y-planos/`, «Hecho» en el roadmap, PR #2). No hay
blandas. Última reevaluación de la spec: 2026-12-06.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un módulo `ogr_coreblock/orientation/stereonet.py`**, reexportado por `ogr_coreblock.orientation`, como dice la tabla de estructura de `AGENTS.md` («estereografía, spec 002, 003»). | Un subpaquete `ogr_coreblock/stereonet/`: contradice `AGENTS.md` y separa lo que comparte convenio y códigos. | todos |
| **Las entradas son vectores** (N × 3) de cualquier longitud no nula: polos, intersecciones, líneas, ejes de cono y de red. | Trend y plunge: obligaría a repetir la validación de la spec 002 y a convertir dos veces; todo lo de la 002 sale ya como vector. | RF-1, RF-4, RF-10, RF-12 |
| **La proyección en forma vectorial**: con el vector u llevado al hemisferio que se dibuja, θ es su ángulo con la vertical hacia ese hemisferio (θ = 90° − plunge) y el punto es r(θ) · (u_x, u_y) / √(u_x² + u_y²), con r = tan(θ/2) en igual ángulo y √2 · sen(θ/2) en igual área. Sin trend: el punto va en la dirección horizontal del vector. En el hemisferio superior el vector se lleva hacia arriba, y así el punto sale girado 180° (RF-3). | Pasar por trend y plunge: más conversiones y el trend de la vertical es arbitrario. | RF-1, RF-2, RF-3 |
| **θ con `atan2`** (θ = atan2(horizontal, vertical)), igual que en la 002. | `arccos(−u_z)`: pierde precisión cerca del centro. | RF-1, RF-6 |
| **La inversa por la proyección completa**: θ = 2 · atan(r) en igual ángulo (θ ∈ [0°, 180°), fuera del disco es el otro hemisferio) y θ = 2 · asen(r / √2) en igual área (hasta r = √2). Da el vector con sentido que se proyecta allí (del hemisferio dibujado dentro del disco, del otro fuera), con la marca `outside` si r > 1. | Devolver siempre la línea del hemisferio inferior: el widget no podría distinguir dentro de fuera; recortar al borde: rompe el arrastre más allá del borde de la spec 014. | RF-6, RF-7 |
| **Curvas de tamaño fijo con NaN** (RF-17): una llamada fija M a partir del paso; los tramos se separan con NaN y el final se rellena con NaN. | Listas de arrays de longitud variable: no son lotes (regla 3) y la comprobación de `tests/test_package.py` no las admite. | RF-8, RF-10, RF-12, RF-17 |
| **Círculo máximo = cono de 90° alrededor de su normal**, con la misma polilínea que los conos: ω ∈ [0°, 360°], ⌈360 / paso⌉ + 1 muestras y 6 sitios para los cortes por el borde. Medio giro está en el hemisferio dibujado y el otro medio, por sus opuestas, repite el mismo arco (inocuo). En un plano horizontal el giro completo es el borde entero. *(Corregido al implementar: sin los cortes con NaN, el paso de una mitad a la otra trazaba una recta a través del disco.)* | ω ∈ [0°, 180°]: el plano horizontal se quedaría en medio borde y haría falta otro M. | RF-8 |
| **Cono**: v(ω) = cos θ · a + sen θ · (cos ω · e₁ + sen ω · e₂) para ω ∈ [0°, 360°], proyectado con el paso al opuesto de las líneas del otro hemisferio; donde una muestra y la siguiente están en hemisferios distintos, se inserta el punto del borde de ese lado, NaN y el punto opuesto del borde. Un círculo menor corta el plano horizontal como mucho dos veces: M = ⌈360 / paso⌉ + 1 + 6. | Recortar el cono al borde sin continuar: pierde la parte del otro lado (RF-10). | RF-10, RF-11 |
| **Circunferencias exactas (RF-9) por los dos puntos del cono en el plano vertical de su eje**: con s(p) = tan((90° − p)/2) a lo largo del acimut del eje (positivo hacia él), los extremos son s(p − θ) y s(p + θ) y el centro y el radio son su semisuma y su semidiferencia (Priest 1985, notas de Amadei, ec. 5–6). s es continua más allá del nadir (p > 90°), así que vale para todo θ. Un extremo infinito (p − θ = −90°: el cono pasa por el foco) es la marca `straight`. El círculo máximo es el cono de θ = 90° alrededor de la normal (comprobado con la ec. 9–10). En el hemisferio superior, centro opuesto. | Fórmulas aparte para círculo máximo y cono: dos caminos que pueden discrepar; la 9–10 queda como test. | RF-9 |
| **Una sola red con eje** (RF-12, RF-13): meridianos = círculos máximos de los planos que contienen el eje (normales a k · intervalo alrededor de él, k < 180° / intervalo); paralelos = conos de semiángulo intervalo, 2 · intervalo… por debajo de 90°. Cada paralelo dibuja sus dos lados (el cono de θ y el de 180° − θ son el mismo conjunto de líneas sin sentido). Polar = eje 000/90; ecuatorial = eje 000/00. | Tres funciones (polar, ecuatorial, personalizada): tres caminos para la misma geometría, como muestra la ayuda de referencia. | RF-12, RF-13 |
| **Opciones como texto** (`method="equal_angle"` o `"equal_area"`, `hemisphere="lower"` o `"upper"`), con esos valores por defecto, y `ValueError` para cualquier otro. | Un `Enum` público: más nombres para dos opciones de dos valores; los programas guardan el texto en sus proyectos. | RF-2, RF-3, RF-18 |
| **Códigos nuevos al final de `Code`**: `SEMI_ANGLE_NOT_FINITE` (20), `SEMI_ANGLE_OUT_OF_RANGE` (21), `FRICTION_ANGLE_NOT_FINITE` (22), `FRICTION_ANGLE_OUT_OF_RANGE` (23), `BEYOND_PROJECTION` (24). Los puntos no finitos usan `POINT_NOT_FINITE` y los acimuts `AZIMUTH_NOT_FINITE`, de la 002. | Reutilizar `DIP_OUT_OF_RANGE` para el semiángulo: el código no nombraría el dato (RF-7 de la 002). | RF-7, RF-10, RF-11 |
| **`_batch.to_batch` acepta puntos de 2 componentes**: el tamaño del caso pasa a darse como forma (p. ej. `(2,)`), y el entero de antes sigue valiendo para 3 componentes. | Un helper aparte para el disco: dos formas de hacer lotes. | RF-6, RF-15 |
| **El rendimiento del círculo máximo, por lotes**: 1000 círculos en menos de 0,1 s (cambio de la spec). | Uno en 0,1 ms: la llamada suelta cuesta más por la validación de lotes, y el widget nunca dibuja uno solo. | RF-8, RNF |

## Capas y archivos

Todo en el núcleo, sin Qt ni VTK (`tests/test_layers.py` lo comprueba) y sin textos (las letras del
borde son de la 014).

- `ogr_coreblock/_batch.py`: `to_batch` con casos de 2 componentes. — RF-6, RF-15
- `ogr_coreblock/orientation/codes.py`: los cinco códigos nuevos. — RF-7, RF-10, RF-11
- `ogr_coreblock/orientation/results.py`: `DiscPointResult` (punto, «del otro hemisferio»),
  `DiscLineResult` (vector, trend, plunge, «fuera de la red», «vertical»), `CurveResult`
  (N × M × 2), `CircleResult` (centro, radio, «recta»), `NetResult` (meridianos y paralelos),
  `SegmentResult` (inicio y fin). Todos con `valid` y `code`. — RF-15, RF-17
- `ogr_coreblock/orientation/stereonet.py`:
  - `project(vectors, method, hemisphere, keep_sense)` — RF-1 a RF-5
  - `unproject(points, method, hemisphere)` — RF-6, RF-7
  - `great_circle(normals, method, hemisphere, step)` — RF-8
  - `great_circle_arc(normals, hemisphere)` y `small_circle_arc(axes, semi_angles, hemisphere)`
    (igual ángulo) — RF-9
  - `small_circle(axes, semi_angles, method, hemisphere, step)` — RF-10
  - `friction_cone(friction_angles, kind, method, hemisphere, step)` con `kind="poles"` o
    `"planes"` — RF-11
  - `net(axes, interval, method, hemisphere, step)` — RF-12, RF-13
  - `border_point(azimuths)` — RF-14
  - `azimuth_line(azimuths, hemisphere, diameter)` — RF-16
- `ogr_coreblock/public.py`: una entrada por nombre, en la misma tarea que el nombre.

**Interfaz pública que cambia**: solo añade nombres y códigos (al final): compatible. Llega a los
programas con la `v0.1.0`; la usa la spec 014 (v0.2.0).

## Modelo de datos

Ningún fichero ni tabla. Formas: puntos del disco (N, 2); curvas (N, M, 2); redes (N, K, M, 2), con K
el número de meridianos o de paralelos; centros (N, 2) y radios (N,). Coordenadas en radios del disco
(R = 1): el widget escala.

## Validación numérica

Cada caso de la tabla de la spec en `tests/test_stereonet_validation.py`, con su fuente en el
docstring:

| RF | Referencia | Tolerancia |
|---|---|---|
| RF-1, RF-2 | Notas de Amadei (Priest 1985), ec. 1, 2 y 8; tesis, ec. 3.2 y código `RADIALTOWORLD` | 1e-12 |
| RF-3 | Notas de Amadei, ec. 4; ayuda de la estereografía («equivalent to a Lower hemisphere plot rotated by 180 degrees») | 1e-12 |
| RF-4 | Notas de Amadei, ec. 12 (polo a R · tan(δ/2) hacia α + 180°) | 1e-12 |
| RF-7 | Notas de Amadei, ec. 1 y 3 (Oa · Oa' = R²); Brady y Brown (2004), ec. 9.1–9.2 | 1e-12 |
| RF-9 | Notas de Amadei, ec. 5–6, 9–11 y §3–4; tesis, fig. 3.4 | 1e-12 |
| RF-10 | Notas de Amadei, §2.3: área de un cono en igual área = π (1 − cos θ) | 1e-6 relativo |
| RF-12, RF-13 | Ayuda de la estereografía: red de eje 000/45, convergencia a 0,414 al Norte | ±0,05 (lectura) |

Más los tests propios: equidistancia de las polilíneas a su circunferencia (1e-9), conservación del
área con 10⁵ direcciones (3σ), ida y vuelta (1e-10°), polo a 90° de su círculo máximo, y la regla 7
para cada opción.

## Estrategia de tests

Núcleo sin Qt; no hay ventana, idioma ni tema (la spec no dibuja).

- `tests/test_stereonet.py`: RF-1 a RF-18 por bloques (proyección, inversa, círculos máximos,
  circunferencias exactas, conos, conos de fricción, redes, borde y trazos), con los casos límite de
  la spec.
- `tests/test_stereonet_validation.py`: los casos externos (no se toca para hacer pasar un cambio).
- `tests/test_orientation_batches.py`: ya recorre todas las funciones públicas de
  `ogr_coreblock.orientation` (N = 0 y un caso inválido en medio): cubre las nuevas sin cambios,
  salvo el número de funciones que fija y la lista de códigos; el rendimiento de la 003 va en
  `tests/test_stereonet.py`.
- `tests/test_package.py`: comprueba sin cambios cada entrada nueva de `public.py`.

## Riesgos

- **Separar tramos por el signo de z** en muestras justo en el horizonte (|z| ≤ cero numérico): se
  toman como del hemisferio dibujado, para no partir un círculo máximo por su extremo.
- **El paso real** es 360° / (M − 1) ≤ el pedido: los tests usan ese paso, no el pedido.
- **Coste fijo por llamada** (validación de lotes): las medidas de rendimiento son por lotes.
- **La lectura de la figura de la red 000/45** solo vale a ±0,05; el resto de la validación es
  cerrada.
- **La circunferencia exacta de un cono que contiene el foco** es una recta: se marca y el widget usa
  la polilínea; un cono casi tangente al foco da un radio enorme (correcto, pero el widget debe
  recortarlo).
