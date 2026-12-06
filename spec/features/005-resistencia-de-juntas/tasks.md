# Tareas 005 — Resistencia de juntas

> Estado: aprobadas (2026-12-06); se hacen todas seguidas, con un commit por tarea.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-06): C-001, la única dependencia (dura),
está hecha.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_strength_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un
  caso; `tests/test_strength_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de su fórmula (autor y año), el
  convenio (σn de compresión positiva) y las unidades (kPa, kN, m², grados).
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Modelos, parámetros y códigos: `Code` gana los quince códigos 32–46; el subpaquete
  `ogr_coreblock/strength/` con `StrengthModel`, `ParameterInfo`, `ModelInfo`, `MODELS`,
  `WAVINESS`, `HOEK_MAX_ANGLE` y la validación privada de modelo, parámetros y ondulación contra
  la tabla; sus entradas en `public.py`. — RF-5, RF-16, RF-18
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los quince valores nuevos;
    `MODELS` tiene los tres modelos con su fórmula y sus parámetros en el orden del plan, con los
    valores por defecto de RF-5 y unidades; la validación da a cada caso el código del primer dato
    malo (modelo 0 o 4, c < 0, φ = 90°, JCS = 0, b = 0, d < 0, i = 90°, NaN en cada casilla usada)
    y deja pasar NaN en la casilla que el modelo no usa; `tests/test_layers.py` sigue en verde.

- [x] **T2** Fórmulas de Mohr-Coulomb y de la curva potencial (`_criteria.py`, privado): τ y
  pendiente con la regla de signos y la ondulación. — RF-1, RF-3, RF-4, RF-7, RF-8
  - Hecho cuando están en verde: τ = c + σn tan φ; σn = 0 da c y c + a · d^b; σn < 0 da 0 con
    σt > 0 y d > 0; la ondulación de 5° suma σn · tan 5° (regla 7) y no cambia τ en σn = 0; la
    pendiente de la potencial con σn + d = 0 da ∞, a y 0 para b < 1, = 1 y > 1; ninguna τ < 0.

- [ ] **T3** Fórmula de Barton-Bandis con sus límites (`_criteria.py`): θ, JRC = 0, σn ≥ JCS,
  marcas de 70° y JCS, `max_angle`, 90° → 70° y pendiente (Hoek 2007, ec. 11). — RF-2, RF-9,
  RF-10
  - Hecho cuando están en verde: σn = JCS y JRC = 0 dan σn · tan φr; σn = 2 · JCS da σn · tan φr y
    marca; un caso a 75° sin `max_angle` da la fórmula tal cual y marca, y con `max_angle` = 70° da
    σn · tan 70° (regla 7); σn → 0⁺ con θ ≥ 90° da σn · tan 70°; σn = 0 da τ = 0 sin avisos de
    NumPy; la pendiente coincide con la derivada numérica a 1e-6 lejos de los quiebros.

- [ ] **T4** `StrengthResult` y `shear_strength(model, params, waviness, normal_stress,
  max_angle=…)`: validación, reparto por modelo, marcas y su entrada en `public.py`. — RF-17,
  RF-18, RF-19
  - Hecho cuando están en verde: un lote con los tres modelos da lo mismo que cada caso suelto; un
    σn NaN da `NORMAL_STRESS_NOT_FINITE` sin tocar los demás; un `max_angle` fuera de (0°, 90°) da
    `MAX_ANGLE_INVALID`; **validación**: §7 del manual de teoría de túneles (τ = 0,8186 t/m²), los
    96 FS de Miller (1988) a ±0,001 y τ = 15,1448 t/m² a 1e-4.

- [ ] **T5** `ForceResult` y `shear_force(model, params, waviness, normal_force, area,
  in_contact, max_angle=…)`. — RF-6, RF-11, RF-12, RF-13
  - Hecho cuando están en verde: sin contacto S = 0 con c > 0 (regla 7 para `in_contact`); A = 0
    da S = 0, tracción 0 y σn = 0; A < 0 da `AREA_INVALID`; tracción σt · A, d · A y 0;
    **validación**: caso de partida de túneles (773, 383, 485, 208, 247 kN a ±1 kN; J1 de la cuña
    6 sin contacto, 0) y S = 4,5118 t del §7.

- [ ] **T6** `InstantaneousResult`, `instantaneous(...)`, `StrengthCurveResult` y
  `strength_curve(..., points=101)`. — RF-14, RF-15
  - Hecho cuando están en verde: Mohr-Coulomb sin ondulación da cᵢ = c y φᵢ = φ; pendiente
    infinita da φᵢ = 90° y cᵢ = τ; σn < 0 da 0 y 0; la curva tiene `points` puntos (regla 7) y
    coincide con `shear_strength`; `stress_min` > `stress_max` da `STRESS_RANGE_INVALID`;
    **validación**: las 8 filas de la figura 9 de Hoek (2007), cap. 4.

- [ ] **T7** Lotes y rendimiento (`tests/test_strength_batches.py`). — RF-17, RF-18, RF-19,
  «Rendimiento»
  - Hecho cuando están en verde: cuatro cálculos públicos; lote vacío da resultados vacíos; un caso
    inválido en medio no cambia los demás y tiene NaN y False; 10⁶ evaluaciones mezcladas de
    `shear_strength` en menos de 0,2 s (si no, se mide y se informa antes de optimizar).

- [ ] **T8** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde, los casos de «Validación numérica» citan su
    fuente, la suite entera pasa y la spec, el roadmap y `docs/consumidores.md` dicen lo que hay.

Todos los RF aparecen en alguna tarea: RF-1 (T2), RF-2 (T3), RF-3 (T2), RF-4 (T2), RF-5 (T1),
RF-6 (T5), RF-7 (T2), RF-8 (T2), RF-9 (T3), RF-10 (T3), RF-11–13 (T5), RF-14–15 (T6), RF-16 (T1),
RF-17 (T4, T7), RF-18 (T1, T4, T7), RF-19 (T4, T7).
