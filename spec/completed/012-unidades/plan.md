# Plan 012 — Unidades

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec, planificarla y hacer
> todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-001, está hecha
(`spec/completed/`, «Hecho» en el roadmap). Última reevaluación de la spec: 2026-12-07, sin cambios en
C-001 desde entonces. No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/units/`, sin Qt, que ningún otro módulo del núcleo importa** (un test de capas lo comprueba, como el de Qt). Lo usan `ui` y los programas en su frontera (interfaz, API, MCP). | En `ui`: la API y el servidor MCP de los programas convierten sin cargar la interfaz. En cada programa: dos copias de los factores (H3). | RF-11 |
| **`Quantity`** (`IntEnum`, sin valor 0): `LENGTH` 1, `COORDINATE` 2, `AREA` 3, `VOLUME` 4, `FORCE` 5, `WEIGHT` 6, `FORCE_PER_LENGTH` 7, `STRESS` 8, `UNIT_WEIGHT` 9, `ANGLE` 10, `SAFETY_FACTOR` 11, `SCALE` 12, `DIMENSIONLESS` 13. **`QUANTITIES`**: `QuantityInfo(key, symbol, base)` de cada una (clave en minúsculas, símbolo interno, la magnitud cuya unidad comparte: `COORDINATE` → `LENGTH`, `WEIGHT` → `FORCE`). | Cadenas como en OGR-Core: un error de tecleo no se ve hasta que convierte; sin valor 0, un array a cero no es una longitud por accidente (como `StrengthModel`, plan 005). | RF-1, RF-16 |
| **`UnitSystem`** (`IntEnum`): `METRIC_MPA` 1, `METRIC_KPA` 2, `METRIC_TONNES` 3, `IMPERIAL_TONS` 4, `IMPERIAL_KSF` 5, `IMPERIAL_PSF` 6 (el orden del diálogo de los programas de referencia); **`SYSTEMS`**: `SystemInfo(key, label, symbols, factors, water_unit_weight)`, con `symbols` y `factors` de solo lectura por magnitud y `water_unit_weight` en kN/m³. **`DEFAULT_SYSTEM`** = `METRIC_KPA`. Cada miembro da `key`, `label`, `water_unit_weight`, `symbol(q)` y `format(…)`. | Un diccionario por clave de texto: la clave es para los archivos y la traducción, el código usa el enum; un `dataclass` por sistema con métodos: los factores quedan dispersos. | RF-2–RF-5, RF-16 |
| **Factores desde las definiciones exactas** (`FOOT` = 0,3048 m, `POUND_FORCE` = 0,45359237 kg · 9,80665 m/s² = 0,0044482216152605 kN, `TONNE_FORCE` = 9,80665 kN; kip = 1000 lbf, ton = 2000 lbf), en código como productos y cocientes de esas tres; valor_interno = valor_usuario · factor. | Escribir los factores ya calculados (OGR-Core): redondeados y sin rastro de su origen. | RF-3 |
| **Símbolos y claves como OGR-Core** (`metric_kpa`…, «tonnes», «tons», «kips», «lbs», «psf», «ksf», «tons/ft²», superíndices Unicode). | Símbolos del SI estricto («lbf», «tf»): la misma pantalla diría otra cosa en OGR Slip2D y aquí (B12, spec, «Decisiones»). | RF-2, RF-16 |
| **`to_internal(values, quantity, system, power=1.0)` y `from_internal(…)`**: `values` de cualquier forma; `quantity`, `system` y `power` se difunden con ella por las reglas de NumPy (uno para todos o uno por valor); el factor sale de una tabla (sistema, magnitud) elevado a `power`; ida multiplica, vuelta divide (no por el inverso: un redondeo menos). Devuelven un `ndarray` de la forma difundida; NaN e infinitos pasan. | Un tipo resultado con `valid` y `code`: la conversión no tiene casos inválidos, solo errores del programador (RF-9); métodos solo en `UnitSystem`: la tabla pública de la 001 prueba los lotes con funciones. | RF-6–RF-8, RF-17 |
| **Errores: `UnitError(ValueError)`** con lo que no reconoce: una magnitud o un sistema que no es uno de sus códigos enteros, un exponente no finito, unos decimales fuera de 0–8 o no enteros (con la magnitud), un símbolo desconocido o compuesto. | Códigos por caso como en los cálculos: aquí no hay datos del usuario que puedan estar mal, solo llamadas mal hechas. | RF-9, RF-13 |
| **`Quantity.of_unit(symbol)`**: la magnitud base de un símbolo interno de las tablas (`kPa`, `°`, `kN`, `kN/m`, `m`, `m²`, `m³`, `kN/m³`, `""`); `kPa^(1−b)` es `UnitError` que dice «STRESS con power 1 − b» (spec 005). | Devolver `STRESS` para `kPa^(1−b)`: quien olvide el exponente convertiría mal sin aviso. | RF-10 |
| **`Decimals`**: `dataclass` inmutable con un entero por magnitud (los nombres de `QuantityInfo.key`) y `chart`; valores por defecto los de RF-12; comprueba cada uno al crearse; `of(quantity)`. **`DEFAULT_DECIMALS`** = `Decimals()`, **`MAX_DECIMALS`** = 8. Se cambia con `dataclasses.replace`. | Un diccionario: no se comprueba al crearse; los decimales de las gráficas no son una magnitud (las gráficas muestran cualquiera). | RF-12, RF-13 |
| **`UnitSystem.format(values, quantity, decimals=None)`**: convierte (sin exponente), escribe con `format(x, ".{d}f")` (lo mismo que `ogr_ui.numbers.format_number`), añade « símbolo» (el «°» pegado; sin unidad, nada); `decimals` es un `Decimals`, un entero o `None` (los de por defecto). Escalar → `str`; array → array de `str` de la misma forma. Un `-0.00` pierde el signo; `∞`/`-∞` y `—` (NaN) sin unidad. Cero falso: si el texto vale 0 y el valor no, d = mín(8, máx(d, 2 − ⌊log₁₀|x|⌋)). | Una función de módulo en la tabla pública: devuelve textos y la comprobación de lotes de la 001 compara números; el método va con el sistema, que es quien sabe el símbolo. | RF-14, RF-15 |
| **Cada cálculo público lleva un párrafo «Units:»** en su docstring con las unidades internas de sus argumentos y resultados; un test recorre `public.PUBLIC` y comprueba que lo tiene y que solo nombra unidades internas. | Una tabla de unidades por argumento en `public.py`: los resultados son tipos con muchos campos y la tabla se separaría del código; buscar símbolos sueltos en el docstring: «m» aparece en cualquier frase. | RF-11 |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`); ningún módulo del núcleo fuera de `units` y `ui` importa
`units`.

- `ogr_coreblock/units/__init__.py` — reexporta lo público.
- `ogr_coreblock/units/systems.py` — `UnitError`, `Quantity`, `QuantityInfo`, `QUANTITIES`,
  `UnitSystem`, `SystemInfo`, `SYSTEMS`, `DEFAULT_SYSTEM`, las tres definiciones exactas.
- `ogr_coreblock/units/convert.py` — `to_internal`, `from_internal` y la tabla de factores.
- `ogr_coreblock/units/display.py` — `Decimals`, `DEFAULT_DECIMALS`, `MAX_DECIMALS` y la escritura
  que usa `UnitSystem.format`.
- `ogr_coreblock/public.py` — las entradas de la spec 012 (dos cálculos con ejemplo, tipos y
  constantes).
- Los docstrings de los 97 cálculos públicos de las specs 002–011: el párrafo «Units:» (sin cambiar
  su comportamiento).
- `tests/test_layers.py` — la regla de RF-11 sobre `units`.
- `AGENTS.md` — la línea de capas dice dónde viven las unidades de usuario.
- `docs/unidades.md` — la tabla de sistemas, símbolos y factores (criterio de finalización).
- Interfaz pública: solo se añade. Los programas la reciben con la `v0.1.0`; S-001, S-002 e I-001
  eligen el sistema con ella y lo guardan en su proyecto; 014–016 escriben con `format` y `symbol`.

## Modelo de datos

Ningún formato nuevo. Lo que un programa guarde en su archivo es la clave del sistema
(`SystemInfo.key`, p. ej. `"metric_kpa"`) y, si quiere, los decimales por la clave de cada magnitud
(`"safety_factor": 3`); los valores, siempre en unidades internas.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| Los 78 factores de los seis sistemas, y los diez valores escritos en la spec | Definiciones exactas, NIST SP 811 (2008), apéndice B, calculadas con fracciones | 1e-15 relativo; los diez escritos, 1e-12 |
| lbf, kip, ton-force (2000 lbf), kgf, lbf/ft, lbf/ft², lb/ft³ (· g_n) | NIST SP 811 (2008), apéndice B.8 (siete cifras) | media unidad de la séptima cifra |
| lbf, kip, tonf (2000 lb), tonf/ft, lbf/ft, psf, tonf/ft², lbf/ft³ y los inversos | Wyllie y Mah (2004), apéndice IV | 1e-3 relativo (cuatro cifras, a veces de entradas ya redondeadas: su tonf/ft es 8,896/0,3048) |
| Peso específico del agua: 9,81 kN/m³ y 62,4 lbf/ft³ | Ayuda de presión de agua embalsada del programa de taludes de referencia | 1e-12 |
| Ida y vuelta de 10⁶ valores aleatorios (13 magnitudes × 6 sistemas) | Aritmética IEEE 754 | ≤ 2 ulp |
| Escritura | `ogr_ui.numbers.format_number` (OGR-GUI 0.2.0) | idéntica, carácter a carácter |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_units_systems.py` (magnitudes, sistemas, claves, símbolos de la tabla de
  RF-2, agua, `of_unit` con los símbolos de las tablas de las specs 005 y 008), `tests/test_units_convert.py`
  (factores, exponente —que mueve el número, regla 7—, formas y difusión, NaN e infinitos, argumentos
  intactos, errores, ida y vuelta), `tests/test_units_display.py` (decimales, formato, cero falso,
  «−0», ∞ y NaN, arrays, errores), `tests/test_units_validation.py` (NIST y Wyllie y Mah, con su
  fuente en el docstring), `tests/test_units_documented.py` (el párrafo «Units:» de cada cálculo
  público y la prueba del propio comprobador) y `tests/test_units_batches.py` (los dos cálculos en la
  tabla pública, lote vacío).
- `tests/test_layers.py`: ningún módulo del núcleo fuera de `units` y `ui` importa `units`.
- `tests/test_ui_units.py` (con el extra `[gui]`): la escritura coincide con
  `ogr_ui.numbers.format_number` en 10⁴ valores y todos los decimales.
- `tests/test_package.py` comprueba las entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Decimales sin fuente** (tensión, peso específico, fuerza por longitud) y **la regla del cero
  falso**: decisiones de la reevaluación marcadas **[SIN FUENTE]**; cambiarlas es cambiar un valor por
  defecto o una línea de la escritura, sin tocar la conversión.
- **Los docstrings de 97 cálculos**: un cambio grande de texto en código ya validado. Solo se añade un
  párrafo; la suite entera comprueba que nada más cambia.
- **Símbolos de la suite frente al SI** («lbs», «tonnes» por fuerza): elegidos por coherencia con OGR
  Slip2D; si la propietaria prefiere «lbf» y «tf», es un cambio de la tabla de símbolos.
