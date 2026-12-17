# Plan 009 — Normas de diseño y coeficientes parciales

> Estado: aprobado e implementado (2026-12-07), a petición de la propietaria (adaptar la spec,
> planificarla y hacer todas sus tareas). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): la dependencia dura, C-006, está hecha
(`spec/completed/006-equilibrio-de-bloque-rigido/`, «Hecho» en el roadmap, PR #6). Última
reevaluación de la spec: 2026-12-07, sin cambios en C-006 desde entonces. No tiene blandas.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/design/`**, como dice la tabla de estructura de `AGENTS.md`: un módulo con los coeficientes y las normas, uno con los archivos, uno con los cálculos y uno con los resultados. Reexporta lo público. | Repartirlo entre `strength/`, `mechanics/` y `support/`: cada programa tendría que saber qué coeficiente va a cada sitio (H4). | todos |
| **Los coeficientes se aplican antes del cálculo** («partial factors are applied prior to the analysis», las ayudas): funciones que dan los valores de cálculo (parámetros de junta, peso, cargas, agua, sismo, bulones, gunita) y el programa llama a la 006 y a la 008 con ellos. | Una función `design_equilibrium` que lo haga todo: cada programa junta de forma distinta sus fuerzas (agua por cara, cargas por clase, bulones activos y pasivos), y la 008 ya espera sus parámetros divididos (RF-19 de la 008). | RF-11–RF-13 |
| **Una norma, en los cálculos, es un array de 15 coeficientes** `factors` (15,) o (N, 15) en el orden de `Factor`, como los parámetros de una junta (005): el lote funciona igual con una norma común o una por caso, y `public.py` lo comprueba con ejemplos de un caso. Las funciones aceptan también un `DesignStandard` y usan sus coeficientes. | Pasar el objeto norma por nombre: no se puede comprobar en lotes con la tabla pública (spec 001, RF-7) y no deja una norma por muestra. | RF-16 |
| **`Factor` (`IntEnum` 0–14) y `FACTORS`**, una tabla de `FactorInfo` (clave, símbolo, grupo, divide o multiplica, admite 0) en ese orden, como `MODELS` de la 005. Las claves y los grupos, en inglés, los traduce la interfaz. | Constantes sueltas (como las ranuras de los bulones de la 008): el editor (016c) necesita recorrer la tabla con su grupo y su sentido. | RF-1, RF-15 |
| **`DesignStandard`, una clase de datos inmutable** (`name`, `factors` tupla de 15, `predefined`) que comprueba sus coeficientes al crearse (`FactorError` con la clave, RF-7) y da `over_design` (RF-14), `factor(clave)`, `derive(nombre, existentes, **cambios)` (una de usuario a partir de otra con nombre único, RF-6), `unique_name` e `invalid_factor` (la primera clave mala, para el editor sin excepciones). `STANDARDS` es un mapa de solo lectura con las cinco predefinidas; `NONE` es la primera. | Un `NamedTuple`: no puede comprobar nada al crearse. Funciones sueltas para crear y comprobar: la tabla pública (spec 001) solo admite cálculos por lotes, tipos y constantes; un tipo con sus métodos cabe sin cambiar la 001. | RF-2, RF-3, RF-5–RF-7, RF-14, RF-15 |
| **Nombres de las predefinidas como claves** (`none`, `eurocode_7_da1_c1`, `…_da1_c2`, `…_da2`, `…_da3`) que traduce la interfaz; las de usuario llevan el nombre que se les dé. Un nombre repetido pasa a «nombre (2)», «(3)»… | Guardar el texto en inglés: el núcleo no tiene textos (regla 2). | RF-6, RF-10 |
| **`StandardsFile.write(standards) → str` y `StandardsFile.read(texto, existentes=()) → ImportResult`** (`standards`, `renamed` como pares viejo–nuevo), en JSON con `format` = `ogr-coreblock-design-standards`, `version` = 1 y cada norma como `{"name": …, "factors": {clave: valor}}`. Un error rechaza el archivo entero con `StandardFileError` (`reason`: `not_json`, `unknown_format`, `newer_version`, `bad_structure`, `missing_name`, `unknown_factor`, `missing_factor`, `invalid_factor`; y `factor` y `index`). Lo leído es siempre de usuario. | Leer lo que se pueda y saltar lo malo: una norma a medias da números sin aviso. Valores por defecto para lo que falta: un 1 silencioso no es un valor de la norma. | RF-8, RF-10, RF-17 |
| **`design_joint(model, params, waviness, factors)`** → `params`, `waviness` y `strength_factor` por junta. Mohr-Coulomb: c/γc′, σt/γc′, φ e i por arctan(tan/γφ′); Barton-Bandis y curva potencial: parámetros y ondulación sin cambiar, divisor γotros; los tres, divisor × γRe. Con un coeficiente igual a 1 el ángulo se devuelve tal cual (arctan(tan φ) no siempre devuelve φ bit a bit). | Meter γRe en los parámetros de Mohr-Coulomb (c/(γc′·γRe)): Barton-Bandis no se puede, y un camino distinto por modelo para el mismo coeficiente da redondeos distintos. | RF-11, RF-2 |
| **`block_equilibrium(..., strength_factor=None)`** (spec 006): un divisor por cara, (m,) o (N, m) o un valor, que divide Sᵢ y la tracción de la cara (σt · A o d · A) dentro de `_Block`, así que entra en los tres FS, en las fuerzas que da y en la presión necesaria. Sin él no se divide nada. Código `STRENGTH_FACTOR_INVALID` si no es finito y positivo, el último en el orden de los argumentos. | Dividir el FS al final: γRe divide solo la resistencia de las juntas, no el sostenimiento ni la caída, y la caída no tiene Sᵢ. | RF-18, RF-19 |
| **Acciones**: `design_weight(weight, factors)` = W · γG,desf / γγ; `design_load(force, action, effect, factors)` con `LoadAction` (`PERMANENT` 1, `VARIABLE` 2) y `LoadEffect` (`UNFAVOURABLE` 1, `FAVOURABLE` 2, `NEUTRAL` 3) por caso; `design_water(force, factors)`; `design_seismic(coefficient, factors)`. Valores 0 de los enums no existen (como `StrengthModel`). | Que el núcleo decida si una carga es favorable por su proyección sobre ŝ: el programa de taludes lo deja al usuario, y la dirección depende de la propia carga factorizada. | RF-12 |
| **Bulones y gunita**: `design_bolts(kind, params, table, factors)` divide T y P por γa de tracción y placa, A y B por el de adherencia, S por el de corte, la columna de capacidad de la tabla del de usuario por el de tracción (la fuerza F del simple está en la ranura T); `design_shotcrete(strength, factors)` por cara (m,) o (N, m). | Dividir las capacidades que da la 008: la 008 ya garantiza que son lineales en los parámetros (su RF-19); dividir los parámetros es una sola vez por propiedad. | RF-13 |
| **Códigos al final de `Code`**: `FACTOR_INVALID` (78), `LOAD_ACTION_UNKNOWN` (79), `LOAD_EFFECT_UNKNOWN` (80), `STRENGTH_FACTOR_INVALID` (81). Los datos que se factorizan, con los códigos de su spec (`WEIGHT_INVALID`, `FORCE_NOT_FINITE`, `SEISMIC_COEFFICIENT_INVALID`, los de junta, bulón y gunita), y en el orden de los argumentos, los coeficientes los últimos. | Un código «dato de diseño inválido»: no dice qué dato. | RF-19 |

## Capas y archivos

Sin Qt ni VTK (capas de `AGENTS.md`).

- `ogr_coreblock/design/__init__.py` — reexporta lo público.
- `ogr_coreblock/design/standards.py` — `Factor`, `FactorInfo`, `FACTORS`, `FACTOR_SLOTS`,
  `LoadAction`, `LoadEffect`, `FactorError`, `DesignStandard`, `STANDARDS`, `NONE` y la lectura de
  `factors` de los cálculos (privada).
- `ogr_coreblock/design/files.py` — `StandardsFile`, `ImportResult`, `StandardFileError`.
- `ogr_coreblock/design/apply.py` — los siete cálculos.
- `ogr_coreblock/design/results.py` — `JointDesignResult`, `DesignValueResult`, `BoltDesignResult`.
- `ogr_coreblock/mechanics/equilibrium.py` — el argumento `strength_factor` (RF-18).
- `ogr_coreblock/orientation/codes.py` — los cuatro códigos nuevos.
- `ogr_coreblock/public.py` — las entradas de la spec 009, con ejemplos de un caso.
- `tests/test_layers.py` ya comprueba que `design` no importa Qt.
- Interfaz pública: solo se añade (y un argumento opcional a `block_equilibrium`). Los programas la
  reciben con la `v0.3.0`; S-004, S-008, S-009, I-003 e I-009 calculan con ella; la 016c edita con
  `FACTORS`, `STANDARDS`, `DesignStandard` y `StandardsFile`.

## Modelo de datos

Un formato nuevo, el archivo de normas de usuario (texto UTF-8, JSON):

```json
{
  "format": "ogr-coreblock-design-standards",
  "version": 1,
  "standards": [
    {"name": "Mi norma", "factors": {"permanent_unfavourable": 1.35, "permanent_favourable": 1.0,
                                     "...": "las quince claves de FACTORS"}}
  ]
}
```

Compatibilidad: un archivo de versión mayor que la que se lee se rechaza (`newer_version`); una
versión nueva que añada un coeficiente subirá el número y leerá las anteriores dando a lo que falte el
valor neutro, decidido en su spec.

Resultados (N primero; NaN en los reales de un caso inválido):

- `JointDesignResult`: `params` (N, 4), `waviness` (N,), `strength_factor` (N,), `valid`, `code`.
- `DesignValueResult`: `value` (la forma del dato: (N,), (N, 3) o (N, m)), `valid`, `code`.
- `BoltDesignResult`: `params` (N, M, 6), `table` (N, M, K, 2), `valid`, `code`.

Unidades: las del dato (kN, kPa, kN/m, grados); los coeficientes, adimensionales.

## Validación numérica

| Qué | Referencia | Tolerancia |
|---|---|---|
| «Ninguna» idéntica a sin norma | ORWA (FS 1,751) y el caso de partida de túneles (6 cuñas) de la 006, todo por las funciones de cálculo | bit a bit |
| φ de cálculo y c de cálculo | A mano (spec) y los ángulos de los tutoriales de los programas de referencia: 29,256°, 33,87°, 27,45°, 32,48° | ±0,0005° (lo que imprimen); 1e-12 en c |
| FS 1,0110 → 0,8072 (DA1-C2); 0,8562 → 0,8838 → 0,8034 → 0,7686 (DA2) | Tutorial de diseño con el Eurocódigo 7 del programa de cuñas en taludes, con su modelo por defecto (FS 0,9886) y la 006 | ±0,0001 |
| Coeficientes de las cuatro predefinidas | EN 1997-1, anejo A (Frank et al. 2004) y las capturas de los diálogos (DA1-C1, DA1-C2, DA2) | exactos |
| Cada coeficiente mueve el número | Regla 7: el valor con el coeficiente frente al de sin él | exacto |

## Estrategia de tests

- Núcleo, sin Qt: `tests/test_design_standards.py` (tabla de coeficientes, enums, normas
  predefinidas, `DesignStandard`: validación, solo lectura, `derive`, nombres únicos,
  `over_design`), `tests/test_design_files.py` (escribir y leer, nombres repetidos, cada motivo de
  rechazo), `tests/test_design_apply.py` (los siete cálculos y el divisor de la 006, regla 7 para cada
  coeficiente y para las clases de carga, códigos), `tests/test_design_validation.py` (los casos
  externos, con su fuente en el docstring y sin nombrar el programa de referencia, regla 9) y
  `tests/test_design_batches.py` (cuántos cálculos hay, lote vacío, un caso inválido no cambia los
  demás, una norma por caso, rendimiento en `TIMED`).
- `tests/test_orientation_batches.py`: los cuatro códigos nuevos en `CODE_VALUES`.
- `tests/test_package.py` comprueba los cálculos en lotes por sus entradas de `public.py`.
- No hay ventana: ni idioma ni tema.

## Riesgos

- **Decisiones sin fuente** (spec, «Decisiones»): la carga neutra sin coeficiente, la ondulación y la
  tracción de la junta, y el agua, la gunita y los anclajes de DA3. Ninguna cambia un número de la
  validación; si la propietaria consigue una captura de DA3 o de una carga neutra, se contrastan.
- **El principio de origen único aplicado al peso entero**: multiplicar el peso por 1,35 puede subir
  el FS cuando otra acción desestabiliza más que él (el tutorial: 0,8562 → 0,8838 con la carga
  externa, antes de factorizar la carga). Es lo que hacen los programas de referencia; el Eurocódigo lo
  admite (EN 1997-1, 2.4.2(9)P, nota). Lo que pesa más en DA2 es la carga variable ×1,5.
- **Cambio en la 006**: `strength_factor` es opcional y no toca el camino sin él (los tests de la 006
  siguen igual); la suite de la 006 lo protege.

## Cambio 2026-12-17: BS 8006-1:2010, sección 7, como norma predefinida (RF-4)

Petición de OGR SupraBlock (su R01-20, parte B), aprobada por la propietaria el 2026-12-17 con las tres
decisiones de la spec («Cambio 2026-12-17»: el peso por γγ = 0,8, las favorables como las desfavorables, y
la norma visible también en OGR InfraBlock). Comprobación previa (regla 10): C-006, la única dependencia,
sigue hecha; reevaluada el 2026-12-17.

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Una entrada más en `STANDARDS`, `"bs_8006_1_2010_section_7"`, la última** (después de DA3), con `_standard` y los quince valores de la tabla de la spec: 1,2; 1,2; 1,3; 1,3; 1,6; 1,0; 0,8; 1,0; 1,0; 1,0; 1,3; 1,0; 1,0; 1,0; 1,0. Un comentario por grupo de valores con su cláusula (tabla 21, 7.2.5, 7.2.6, 7.4.4.3), y el docstring de `STANDARDS` y el del módulo al día: ya no son «none y el Eurocódigo 7». | Ponerla antes del Eurocódigo: el orden de `STANDARDS` es el de la lista del editor y el de `predefined_standards` de OGR InfraBlock; al final no mueve ninguna fila. | RF-4, RF-5 |
| **Sin cambio en `apply.py`**: `design_weight` ya da W · γG,desf / γγ (= 1,5 W) y `design_load` ya toma el favorable de su clase. | Un caso especial de la norma en el código: lo que la spec descartó (decisión 1). | RF-4, RF-12 |
| **Su nombre en `standard_name`** (`ui/editors/standards.py`): «BS 8006-1:2010, Section 7 (reinforced slopes)», con su español en `ui/i18n/es_editors.py`. Es el único cambio de `ui` de esta parte. | Dejar la clave como nombre: la interfaz enseñaría «bs_8006_1_2010_section_7». | RF-15 |
| **Tests**: `test_design_standards.py`, la lista de predefinidas pasa a ser «none», las cuatro del Eurocódigo y esta (cambia por la spec, no para hacer pasar el código); `test_design_validation.py`, dos tests nuevos: cada valor contra la tabla 21 escrita en el test con su cláusula, y la rotura plana a mano. `test_ui_editors_standards.py`: la lista con el nombre nuevo, que cabe entero en inglés y en español (el test de RF-31 que ya recorre todos). | Un test de la norma en `test_design_apply.py`: la aplicación no cambia; lo nuevo son los valores y la validación. | RF-4 |

Validación numérica (regla 1), contra la cuenta a mano de la spec y la tabla 21, no contra el programa de
referencia:

| Caso | Fuente | Tolerancia |
|---|---|---|
| Los quince valores | BS 8006-1:2010, tabla 21, 7.2.5 y 7.2.6 (llevados a las filas por la tabla de la spec) | exactos |
| Rotura plana en seco: `design_joint` (c / 1,6, φ igual, divisor 1) y `design_weight` (1,5 W) pasados a `block_equilibrium` con una sola cara (la de `test_mechanics_equilibrium`, Hoek y Bray 1981): FS 0,975101413222629; sin norma 1,0908751045693506 | A mano con la tabla 21 (spec), W = γH²(cot ψp − cot ψf)/2 y L = H/sen ψp | 1e-12 relativo |
| Una carga permanente × 1,2 y una variable × 1,3, favorables y desfavorables; la adherencia de un bulón / 1,3 y su tracción sin cambiar | Tabla 21 (ff, fq, fp) y decisión 2 | exactos |

Riesgo: la modificación A1:2016 de BS 8006-1 no se ha podido comprobar (duda abierta de la spec). Si cambia
la tabla 21, es otro cambio de la spec; los valores de 2010 quedan citados en el código y en el test.
