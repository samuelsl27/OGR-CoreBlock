# Tareas 012 — Unidades

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-001, la dependencia dura, está hecha; no
hay blandas.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_units_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea; los cálculos, con su
  ejemplo de un caso.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Magnitudes y sistemas: el subpaquete `ogr_coreblock/units/` con `UnitError`, `Quantity`,
  `QuantityInfo`, `QUANTITIES`, `UnitSystem`, `SystemInfo`, `SYSTEMS` y `DEFAULT_SYSTEM`; sus
  entradas en `public.py`; la regla de capas de `units` en `tests/test_layers.py` y en `AGENTS.md`. —
  RF-1–RF-5, RF-11 (capas), RF-16
  - Hecho cuando están en verde: las 13 magnitudes con su clave, símbolo interno y base, sin valor 0;
    los seis sistemas con su clave, nombre y los símbolos de la tabla de RF-2; el de por defecto es
    `METRIC_KPA`; el agua, 9,81 kN/m³ (igual que `WATER_UNIT_WEIGHT`) y 62,4 lbf/ft³; ángulo en grados
    y sin unidad las tres adimensionales en todos; las tablas son de solo lectura; un módulo del núcleo
    que importa `units` es una violación y hoy no hay ninguna.

- [x] **T2** Conversión: `to_internal` y `from_internal` con exponente, difusión y errores; los
  factores exactos y su contraste externo; la ida y vuelta. — RF-3, RF-6–RF-9, RF-17
  - Hecho cuando están en verde: los diez factores de la spec a 1e-15; NIST SP 811 y Wyllie y Mah a su
    precisión; un escalar, un array (2, 3) y uno por valor de magnitud y sistema; el exponente mueve el
    número (regla 7) y convierte el a de la curva potencial (a_MPa = a_kPa · 1000^(b−1) a mano); NaN e
    infinitos pasan; los argumentos no cambian; 10⁶ valores ida y vuelta ≤ 2 ulp en cada sistema y
    magnitud; magnitud, sistema y exponente malos dan `UnitError` con lo que no reconoce; los dos
    cálculos en la tabla pública, con el lote vacío.

- [x] **T3** `Quantity.of_unit` con los símbolos de las tablas de las specs 005 y 008. — RF-10
  - Hecho cuando están en verde: cada símbolo interno da su magnitud base; todos los de `MODELS` y
    `BOLT_PARAMETERS` se reconocen salvo `kPa^(1−b)`, que es `UnitError` que dice cómo convertirlo; un
    símbolo de usuario («MPa») es `UnitError`.

- [x] **T4** Decimales y escritura: `Decimals`, `DEFAULT_DECIMALS`, `MAX_DECIMALS`,
  `UnitSystem.symbol` y `UnitSystem.format`; la comparación con `ogr_ui.numbers`. — RF-12–RF-15
  - Hecho cuando están en verde: los decimales por defecto de RF-12 y `chart` 4; 0 y 8 valen, −1, 9,
    2,5 y `True` no, con la magnitud en el error; cambiar los decimales mueve el texto (regla 7);
    «12.50 kN», «45.00°», «1.751» (FS), «0.26 ft» con el sistema; «−0.00» sale «0.00»; ∞, −∞ y NaN;
    0,00981 MN/m³ sale «0.00981 MN/m³» y 1e-12 «0.00000000»; un array da un array de textos de su
    forma; `tests/test_ui_units.py` coincide con `format_number` en 10⁴ valores y 0–8 decimales.

- [x] **T5** El comprobador del párrafo «Units:» (`tests/test_units_documented.py`, con su propia
  prueba) y los párrafos de los 43 cálculos de `orientation` (specs 002 y 003). — RF-11
  - Hecho cuando están en verde: el comprobador rechaza un docstring sin el párrafo y uno que nombra
    una unidad de usuario; todos los cálculos de `orientation` lo pasan.

- [x] **T6** Los párrafos «Units:» de `geometry`, `strength`, `mechanics` y `water` (specs 004–007).
  — RF-11
  - Hecho cuando están en verde: el comprobador, con esos subpaquetes también.

- [x] **T7** Los párrafos «Units:» de `support`, `design`, `statistics` y `units` (specs 008–012); el
  comprobador sobre toda la tabla pública. — RF-11
  - Hecho cuando está en verde el comprobador sobre todos los cálculos públicos, sin lista de
    subpaquetes.

- [x] **T8** `docs/unidades.md`: los seis sistemas con sus símbolos y factores, y de dónde salen. —
  criterio de finalización
  - Hecho cuando: la tabla del documento coincide con `SYSTEMS` (un test la lee y la compara) y la
    suite de la regla 9 sigue en verde.

- [x] **T9** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test), la suite entera pasa, la spec y el
    roadmap dicen «Hecho» y la carpeta pasa a `spec/completed/`.

---

## Validación (`/sdd-validate`, 2026-12-07)

Dependencias duras (regla 10): C-001 hecha (`spec/completed/`, «Hecho» en el roadmap).
Suite entera: `Passed: 723  Failed: 0  Skipped: 0`, en paralelo y en serie (antes de la spec, 678).

Archivos de test: Y = `test_units_systems.py`, C = `test_units_convert.py`, D = `test_units_display.py`,
V = `test_units_validation.py`, B = `test_units_batches.py`, U = `test_units_documented.py`,
O = `test_units_docs.py`, L = `test_layers.py`, G = `test_ui_units.py` (con el extra `[gui]`).

| RF | Test que lo cubre | Resultado |
|---|---|---|
| RF-1 | Y `test_the_thirteen_quantities_with_their_keys_internal_symbols_and_bases` | verde |
| RF-2 | Y `test_the_six_systems_in_the_order_of_the_dialog_with_their_keys_and_names`, `test_the_symbols_of_each_system_are_those_of_rf_2`, `test_angles_and_numbers_without_unit_are_never_converted`, `test_the_internal_system_has_every_factor_one_and_the_internal_symbols`; O `test_the_table_of_the_systems_is_that_of_the_code` | verde |
| RF-3 | C `test_every_factor_is_its_exact_value` (78 factores, fracciones exactas, 1e-15), `test_the_ten_factors_written_in_the_spec`; V `test_nist_sp_811_appendix_b8`, `test_wyllie_and_mah_2004_appendix_iv`; Y `test_the_factors_are_positive_and_finite`, `test_the_tables_cannot_be_changed`; O `test_the_table_of_the_factors_is_that_of_the_code` | verde |
| RF-4 | Y `test_the_default_system_is_metric_with_stress_in_kpa` | verde |
| RF-5 | Y `test_the_unit_weight_of_water_of_each_system` (igual a `WATER_UNIT_WEIGHT`); V `test_the_unit_weight_of_water_in_the_units_of_each_system` | verde |
| RF-6 | C `test_a_scalar_an_array_and_one_quantity_and_system_per_value`, `test_the_quantity_and_the_system_may_be_given_as_plain_integers`, `test_shapes_that_do_not_fit_together_raise` | verde |
| RF-7 | C `test_the_power_moves_the_number_and_converts_the_a_of_the_power_curve` (regla 7; la τ de la spec 005 escrita en MPa) | verde |
| RF-8 | C `test_nan_and_infinities_go_through_and_the_arguments_do_not_change`, `test_a_million_values_there_and_back_in_every_system_and_quantity` | verde |
| RF-9 | C `test_an_unknown_quantity_system_or_power_is_an_error_that_names_it`; D `test_an_unknown_quantity_is_an_error` | verde |
| RF-10 | Y `test_each_internal_symbol_gives_its_base_quantity`, `test_the_units_of_the_parameter_tables_of_the_core_are_recognised`, `test_a_symbol_of_the_user_or_unknown_is_an_error_that_names_it` | verde |
| RF-11 | L `test_reading_finds_a_calculation_that_imports_the_units`, `test_no_calculation_of_the_core_imports_the_units`; U `test_the_check_finds_a_missing_an_empty_and_a_wrong_paragraph`, `test_every_public_calculation_documents_its_units` (los 99 cálculos públicos) | verde |
| RF-12 | D `test_the_default_decimals_of_each_quantity_and_of_the_charts`, `test_decimals_cannot_be_changed_but_replaced`, `test_the_decimals_move_the_text` (regla 7) | verde |
| RF-13 | D `test_decimals_from_zero_to_eight_and_nothing_else`, `test_bad_decimals_given_as_an_integer_are_an_error` | verde |
| RF-14 | D `test_a_value_with_its_decimals_and_its_unit`, `test_no_minus_zero_infinities_and_nan`, `test_an_array_gives_texts_of_its_shape`; G `test_the_figures_are_those_of_the_suite_for_every_number_of_decimals` (10⁴ valores × 9 decimales), `test_what_is_written_reads_back` | verde |
| RF-15 | D `test_a_value_that_is_not_zero_is_never_written_as_zero`; G (los ceros falsos, con más decimales) | verde |
| RF-16 | Y `test_the_thirteen_quantities_with_their_keys_internal_symbols_and_bases`, `test_the_six_systems_in_the_order_of_the_dialog_with_their_keys_and_names` | verde |
| RF-17 | B `test_the_calculations_of_the_spec_are_in_the_public_table`, `test_an_empty_batch_gives_an_empty_result`, `test_a_batch_mixes_quantities_systems_and_powers`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |

«Validación numérica»:

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| 78 factores de los seis sistemas | Definiciones exactas (NIST SP 811, 2008, apéndice B), con fracciones | 1e-15 relativo | verde |
| Los diez factores escritos en la spec | Los mismos | 1e-12 relativo | verde |
| lbf, kip, ton-force, kgf, lbf/ft, lbf/ft², lb/ft³ · g_n | NIST SP 811 (2008), B.8 | media unidad de la 7.ª cifra | verde |
| 18 factores e inversos | Wyllie y Mah (2004), apéndice IV | 1e-3 relativo | verde |
| Agua: 9,81 kN/m³, 62,4 lbs/ft³, 0,00981 MN/m³ | Ayudas de los programas de referencia de taludes y de túneles | 1e-12 | verde |
| Ida y vuelta de 10⁶ valores (13 magnitudes × 6 sistemas × 2 sentidos) | IEEE 754 | ≤ 2 ulp | verde |
| Escritura | `ogr_ui.numbers.format_number` (OGR-GUI 0.2.0) | idéntica | verde |

Lista UX de la spec: esta spec no tiene ventana; la lista se marca en las piezas que la usen (014–016)
y en los programas. Criterios de finalización: todos los RF con su test en verde y la suite entera en
verde; `docs/unidades.md` con la tabla de sistemas y factores contrastada con las ayudas de los
programas de referencia (sin nombrarlos; la suite de la regla 9 la recorre); el comprobador del
párrafo «Units:» sobre todos los cálculos públicos.

Veredicto: **completa**. Queda para la propietaria revisar las decisiones de la reevaluación (spec,
«Decisiones»), en especial las marcadas **[SIN FUENTE]** (los decimales de tensión, peso específico y
fuerza por longitud; la regla del cero falso), los símbolos de la suite («lbs», «tonnes») frente a los
del SI («lbf», «tf») y la frase de capas añadida a `AGENTS.md`.

## Cambio del 2026-12-23: los decimales por defecto van con la unidad (RF-12)

Comprobación (regla 10): C-001 sigue hecha; nada nuevo.

- [x] **T10** `Decimals.of_system`, `UnitSystem.format` y `Units` de los editores sin decimales; los tests que esperaban 2
  decimales en MPa, toneladas y kips, cambiados a propósito. — RF-12
  - Hecho cuando: la tabla del cambio sale de los factores y kPa no cambia.
  - Hecho el 2026-12-23.

### Validación del cambio del 2026-12-23

D `test_units_display.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-12 | D `test_the_default_decimals_of_a_system_go_with_its_units`, `test_a_stress_reads_the_same_in_mpa_as_in_kpa`, `test_the_default_decimals_of_each_quantity_and_of_the_charts` | verde |
| RF-15 | D `test_a_value_that_is_not_zero_is_never_written_as_zero` | verde |
