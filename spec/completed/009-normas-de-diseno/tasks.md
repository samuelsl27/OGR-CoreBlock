# Tareas 009 — Normas de diseño y coeficientes parciales

> Estado: aprobadas y hechas (2026-12-07), todas seguidas, a petición de la propietaria.

En orden de dependencia. Cada tarea ≤ 30 min, tests primero, y se marca `[x]` al terminarla con la
suite en verde. Una tarea cada vez.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): C-006, la dependencia dura, está hecha;
no hay blandas.

**Lo que vale para todas las tareas** (plan, «Decisiones» y «Capas y archivos»):

- Los tests se escriben antes que el código y se ven en rojo; cada caso de contraste externo va en
  `tests/test_design_validation.py`, con su fuente en el docstring y sin nombrar el programa de
  referencia (regla 9).
- Cada nombre público entra en `ogr_coreblock/public.py` en la misma tarea, con su ejemplo de un caso;
  `tests/test_design_batches.py` fija cuántos cálculos hay: se sube en la misma tarea.
- Cada función pública tiene un docstring con la referencia de sus fórmulas (EN 1997-1, anejo A, y
  los tutoriales de los programas de referencia, sin nombrarlos) y las unidades.
- Hecho, en todas: la suite entera con `Failed: 0`.

---

- [x] **T1** Códigos, coeficientes y resultados: `Code` gana 78–81; el subpaquete
  `ogr_coreblock/design/` con `Factor`, `FactorInfo`, `FACTORS`, `FACTOR_SLOTS`, `LoadAction`,
  `LoadEffect` y los tres resultados; sus entradas de tipo y constante en `public.py`. — RF-1, RF-15
  (forma)
  - Hecho cuando están en verde: `test_the_code_values_are_fixed` con los cuatro valores nuevos; la
    tabla tiene los quince coeficientes de RF-1 en su orden con clave, símbolo, grupo, sentido y
    «admite 0» solo en el favorable variable; los enums sin valor 0; los campos de los resultados son
    los del plan; `tests/test_layers.py` sigue en verde.

- [x] **T2** `DesignStandard` (validación, solo lectura, `factor`, `over_design`, `derive`,
  `unique_name`, `invalid_factor`), `FactorError`, `STANDARDS` con las cinco predefinidas y `NONE`;
  sus entradas en `public.py`. — RF-2, RF-3, RF-5, RF-6, RF-7, RF-14, RF-15
  - Hecho cuando están en verde: «Ninguna» con todo a 1; la tabla de RF-3 para las cuatro del
    Eurocódigo; no se puede cambiar una norma ni el mapa; `derive` copia la de partida, aplica los
    cambios por clave y da un nombre único («nombre (2)»…); un coeficiente NaN, infinito, ≤ 0 (o < 0
    el favorable variable) o una clave desconocida da `FactorError` con la clave; `over_design` es
    falso solo en «Ninguna».

- [x] **T3** `StandardsFile.write` y `StandardsFile.read`, `ImportResult` y `StandardFileError`; sus
  entradas en `public.py`. — RF-8, RF-10, RF-17
  - Hecho cuando están en verde: escribir y leer devuelve las mismas normas (bit a bit) como de
    usuario; el texto lleva formato, versión y las quince claves; un nombre que ya existe o se repite
    en el archivo se renombra y sale en `renamed`; cada motivo de rechazo (no JSON, otro formato,
    versión mayor, estructura, sin nombre, coeficiente desconocido, que falta, no válido) con su clave.

- [x] **T4** `block_equilibrium(..., strength_factor=None)` (spec 006). — RF-18, RF-19
  - Hecho cuando están en verde: sin él, los resultados de la 006 no cambian (su suite); con un
    divisor k en una cara, su Sᵢ y su tracción salen divididos por k y el FS sin soporte de un bloque
    sin cohesión que desliza sobre una cara es FS/k; entra en el FS de caída (tracción) y en la presión
    necesaria; un divisor NaN, ≤ 0 o infinito da `STRENGTH_FACTOR_INVALID` sin tocar los demás casos.

- [x] **T5** `design_joint` y su entrada en `public.py`. — RF-11, RF-16, RF-19
  - Hecho cuando están en verde: c = 10 kPa, φ = 35° con M2 → 8 kPa y 29,256°; σt/γc′; la ondulación
    de Mohr-Coulomb por γφ′; Barton-Bandis y la curva potencial sin cambiar con divisor γotros · γRe;
    con coeficientes 1 todo sale bit a bit; γc′, γφ′, γotros y γRe mueven el número (regla 7); datos
    de junta y coeficientes malos con su código.

- [x] **T6** `design_weight`, `design_load`, `design_water`, `design_seismic` y sus entradas en
  `public.py`. — RF-12, RF-16, RF-19
  - Hecho cuando están en verde: el peso por γG,desf/γγ; cada una de las seis clases de carga (y la
    neutra ×1) con su coeficiente; el favorable variable 0 anula la carga; agua y sismo por el suyo;
    γG desf y fav, γQ desf y fav, γγ, agua y sismo mueven el número (regla 7); una clase que no existe
    y los datos malos con su código.

- [x] **T7** `design_bolts`, `design_shotcrete` y sus entradas en `public.py`. — RF-13, RF-16, RF-19
  - Hecho cuando están en verde: T, P (y F del simple) y la tabla por γa de tracción y placa, A y B
    por el de adherencia, S por el de corte, Lb sin cambiar; la capacidad de la 008 con los
    parámetros divididos es la de sin dividir entre su coeficiente en cada modo de fallo; la gunita por
    su coeficiente; los tres γa y el de la gunita mueven el número (regla 7); datos malos con su código.

- [x] **T8** Lotes y rendimiento: `tests/test_design_batches.py`. — RF-16, RF-19, «Rendimiento»
  - Hecho cuando están en verde: los siete cálculos están en la lista; un lote vacío da resultados
    vacíos; un caso inválido no cambia los demás y tiene NaN en sus reales; una norma por caso da lo
    mismo que cada caso con la suya; 10⁶ juntas mezcladas y 10⁶ pesos en menos de 0,5 s (en `TIMED`).

- [x] **T9** Validación externa: `tests/test_design_validation.py`. — RF-2, RF-3, RF-11, RF-12, RF-13
  - Hecho cuando están en verde: «Ninguna» bit a bit en ORWA y en el caso de partida de túneles; los
    ángulos de los tutoriales (29,256°, 33,87°, 27,45°, 32,48°); los seis FS del tutorial de cuñas en
    taludes (1,0110, 0,8072, 0,8562, 0,8838, 0,8034, 0,7686) a ±0,0001 con las normas predefinidas;
    los coeficientes de DA1-C1, DA1-C2 y DA2 contra las capturas y los de las cuatro contra EN 1997-1.

- [x] **T10** Validación final — todos los RF
  - Hecho cuando: cada RF tiene su test en verde (tabla RF → test → resultado en este archivo), la
    suite entera pasa, la spec queda en `spec/completed/`, el roadmap la marca «Hecho» y los avisos a
    OGR SupraBlock y OGR InfraBlock están en la carpeta de prompts de Block.

Todos los RF están en alguna tarea (RF-4 y RF-9, retiradas en la reevaluación, no).

## Validación (2026-12-07)

Dependencias (regla 10): C-006, la única dura, está hecha (`spec/completed/`, «Hecho» en el roadmap,
PR #6). Suite entera: **Passed: 544, Failed: 0, Skipped: 0** (en paralelo; 11 tests de tiempos al
final). La spec no toca la interfaz: no hay lista UX que marcar.

Archivos de test: A `tests/test_design_apply.py`, L `tests/test_design_batches.py`, F
`tests/test_design_files.py`, N `tests/test_design_standards.py`, V `tests/test_design_validation.py`.

| RF | Tests que lo cubren | Resultado |
|---|---|---|
| RF-1 | N `test_the_factors_are_the_fifteen_of_the_spec_in_its_order`, `test_only_the_favourable_variable_factor_may_be_zero` | verde |
| RF-2 | N `test_the_predefined_standards_are_none_and_the_four_of_eurocode_7`; A `test_with_every_factor_one_the_joint_is_the_same_to_the_bit`, `test_without_the_divisor_spec_006_does_not_change_and_a_divisor_of_one_neither`; V `test_none_is_the_calculation_without_a_standard_to_the_bit_on_orwa_and_the_tunnel_case` | verde |
| RF-3 | N `test_the_predefined_standards_are_none_and_the_four_of_eurocode_7`; V `test_the_predefined_standards_are_annex_a_of_en_1997_1`, `test_the_predefined_standards_are_those_of_the_dialogues_of_the_reference_programs` | verde |
| RF-4 | Retirada en la reevaluación (BS 8006 fuera de alcance) | — |
| RF-5 | N `test_the_standards_cannot_be_changed`, `test_a_user_standard_starts_from_its_base_with_a_unique_name` (la base no cambia) | verde |
| RF-6 | N `test_a_user_standard_starts_from_its_base_with_a_unique_name`, `test_a_unique_name_adds_the_first_free_number` | verde |
| RF-7 | N `test_a_bad_factor_is_refused_with_its_key`, `test_the_first_bad_factor_is_told_without_an_exception` | verde |
| RF-8 | F `test_the_file_is_readable_json_with_its_format_its_version_and_every_factor_by_key`, `test_what_is_written_is_read_back_exactly_as_user_standards`, `test_an_empty_file_of_standards_is_no_standard` | verde |
| RF-9 | Retirada en la reevaluación (formato del programa de referencia fuera de alcance) | — |
| RF-10 | F `test_a_name_that_exists_is_renamed_without_overwriting_it`, `test_two_standards_of_the_same_name_in_one_file_get_two_names` | verde |
| RF-11 | A `test_mohr_coulomb_with_m2_is_the_hand_calculation`, `test_the_earth_resistance_is_the_divisor_of_every_model`, `test_barton_bandis_and_the_power_curve_are_divided_as_a_whole`, `test_each_factor_of_the_joint_moves_its_number` (regla 7: γc′, γφ′, otros modelos, γRe); V `test_the_design_friction_angles_of_the_tutorials`, `test_design_approach_2_of_the_tutorial_and_its_equivalent_model` (γRe) | verde |
| RF-12 | A `test_the_weight_takes_the_unfavourable_permanent_factor_whole_and_the_weight_density`, `test_a_load_takes_the_factor_of_its_class` (las seis clases), `test_a_favourable_variable_load_vanishes_with_eurocode_7`, `test_water_and_the_seismic_coefficient_take_their_own_factors`, `test_each_factor_of_the_actions_moves_the_factor_of_safety` (regla 7: γG desf. y fav., γQ desf. y fav., γγ, agua, sismo); V `test_design_approach_2_of_the_tutorial_and_its_equivalent_model` | verde |
| RF-13 | A `test_each_capacity_of_a_bolt_takes_its_anchorage_factor`, `test_the_table_of_a_user_defined_bolt_takes_the_tensile_factor`, `test_the_capacity_of_spec_008_is_divided_in_each_failure_mode`, `test_each_anchorage_factor_moves_the_capacity_or_the_shear` (regla 7: los tres γa), `test_the_shotcrete_takes_its_own_factor` (regla 7: gunita); V `test_design_approach_1_combination_2_of_the_tutorial` | verde |
| RF-14 | N `test_only_the_standard_none_gives_a_factor_of_safety` | verde |
| RF-15 | N `test_the_factors_are_the_fifteen_of_the_spec_in_its_order`, `test_a_factor_is_found_by_its_key_or_its_position`, `test_the_factors_of_a_standard_as_an_array_for_the_calculations`, `test_the_results_have_the_fields_of_the_plan` | verde |
| RF-16 | L `test_every_calculation_of_the_spec_is_checked`, `test_an_empty_batch_gives_empty_results`, `test_one_standard_for_all_the_cases_or_one_per_case`; `test_package::test_the_public_interface_is_declared_in_one_place_and_works_in_batches` | verde |
| RF-17 | F `test_a_bad_file_is_refused_whole_with_its_reason` (los ocho motivos) | verde |
| RF-18 | A `test_without_the_divisor_spec_006_does_not_change_and_a_divisor_of_one_neither`, `test_the_divisor_divides_the_shear_resistance_of_its_face`, `test_each_face_has_its_own_divisor`, `test_the_divisor_divides_the_tension_of_a_falling_block`, `test_the_required_pressure_grows_with_the_divisor_and_gives_the_design_factor`; la suite de la 006 sin cambios | verde |
| RF-19 | A `test_a_bad_divisor_is_refused_without_touching_the_other_cases`, `test_bad_joints_and_bad_factors_have_their_codes`, `test_bad_actions_have_their_codes`, `test_bad_bolts_and_bad_shotcrete_have_their_codes`; L `test_an_invalid_case_inside_a_batch_does_not_change_the_others`; `test_orientation_batches::test_the_code_values_are_fixed` | verde |

«Validación numérica» y «Rendimiento»:

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| «Ninguna» igual a sin norma en ORWA y las seis cuñas del caso de partida de túneles | specs 006 | bit a bit | verde |
| 8 kPa y 29,256° (29,2561°); 33,87°; 27,45°; 32,48° | A mano; tutoriales de diseño de los programas de cuñas en taludes, rotura plana y vuelco | lo que imprimen | verde |
| Modelo por defecto FS 0,9886; con bulón 1,0110 → DA1-C2 0,8072 | Tutorial de diseño con el Eurocódigo 7 del programa de cuñas en taludes, §4–5 | ±0,0001 | verde |
| Con carga 0,8562 → 0,8838 → 0,8034 → DA2 0,7686 | El mismo tutorial, §6 (su modelo equivalente) | ±0,0001 | verde |
| Coeficientes de las cuatro predefinidas | EN 1997-1, anejo A (Frank et al. 2004) | exactos | verde |
| Coeficientes de DA1-C1, DA1-C2 y DA2 | Capturas de los diálogos (ayuda de vuelco; tutoriales de cuñas en taludes y de vuelco) | exactos | verde |
| 10⁶ juntas mezcladas y 10⁶ pesos | «Rendimiento» de la spec | < 0,5 s | verde (0,20 s el mejor de tres) |

Criterios de finalización: todos los RF vigentes con su test en verde y la suite entera en verde;
cada norma predefinida contrastada con EN 1997-1 y, donde hay captura (DA1-C1, DA1-C2, DA2), con el
programa de referencia; cada coeficiente con su test de la regla 7 (RF-11, RF-12, RF-13 arriba).

Veredicto: **completa**. Queda para la propietaria revisar las decisiones marcadas **[SIN FUENTE]**
en la spec (carga neutra, ondulación y tracción de la junta, agua, gunita y anclajes de DA3); ninguna
cambia un número de la validación.

## Cambio del 2026-12-17: BS 8006-1:2010, sección 7 (RF-4)

Comprobación (regla 10): C-006 sigue hecha; spec y plan del cambio aprobados por la propietaria el 2026-12-17.

- [x] **T11** Test primero: en `tests/test_design_standards.py`, la lista de predefinidas con la clave nueva al
  final; en `tests/test_design_validation.py`, los quince valores contra la tabla 21 (cada uno con su cláusula
  en el test) y la rotura plana a mano (FS 0,975101413222629 con la norma y 1,0908751045693506 sin ella, a 1e-12
  relativo, por `design_joint`, `design_weight` y `block_equilibrium` con una cara), y una carga permanente
  × 1,2 y una variable × 1,3 en sus dos efectos y la adherencia del bulón / 1,3 por `design_load` y
  `design_bolts`. Luego `STANDARDS["bs_8006_1_2010_section_7"]` con sus comentarios y los docstrings al día;
  su nombre en `standard_name` y su español en `ui/i18n/es_editors.py`; la lista del editor en
  `tests/test_ui_editors_standards.py`. — RF-4, RF-5, RF-15
  - Hecho cuando: los tests nuevos fallan sin la norma y pasan con ella; el de RF-31 (cada nombre entero en
    la lista, en inglés y en español) y `test_ui_texts.py` en verde; la suite entera en verde.
  - Hecho el 2026-12-17. Los tres tests nuevos de `test_design_validation.py` fallaban sin la norma
    (`KeyError`) y pasan con ella; el FS de la rotura plana sale 0,9751014132226296 (7e-16 de la cuenta a
    mano). `test_design_batches.py` contaba cinco normas predefinidas a mano: ahora cuenta las que hay (sin
    cambiar lo que comprueba). Nota: 1,2 / 0,8 es 1,5 menos una ulp en binario; el peso sale × 1,4999999999999998,
    dentro de la tolerancia de la validación. Suite entera (en paralelo, con el procesador al 100 % por otros
    trabajos: un proceso, 24 min): `Passed: 1267  Failed: 2`, el test de las cinco normas (arreglado y en
    verde después) y el de tiempos de la regla 9 (3,17 s para 319 archivos, < 3 s pedido), que falla igual sin
    este cambio (3,10–3,55 s en el árbol limpio): no es de esta tarea. Los siete archivos de diseño, de normas
    de la interfaz y de textos, otra vez después del arreglo: 0 fallos.
- [x] **T12** Validación del cambio — RF-4
  - Hecho cuando: la tabla RF → test → resultado de este cambio está en este archivo, la suite entera
    pasa, el roadmap y el `CHANGELOG.md` lo dicen, y el aviso a OGR SupraBlock (con copia a OGR InfraBlock)
    está en la carpeta de prompts de Block con la versión, si la propietaria pide la etiqueta.

### Validación del cambio del 2026-12-17 (2026-12-18)

Dependencias (regla 10): C-006 sigue hecha. N `tests/test_design_standards.py`, V `tests/test_design_validation.py`,
L `tests/test_design_batches.py`, U `tests/test_ui_editors_standards.py`.

| RF | Tests | Resultado |
|---|---|---|
| RF-4 | V `test_bs_8006_section_7_is_table_21_of_the_standard` (los quince valores, cada uno con su cláusula), `test_bs_8006_section_7_on_a_dry_plane_failure_by_hand`, `test_bs_8006_section_7_on_the_loads_and_a_bolt` | verde |
| RF-5 | N `test_the_predefined_standards_are_none_the_four_of_eurocode_7_and_bs_8006` (la nueva, predefinida y la última), `test_the_standards_cannot_be_changed` | verde |
| RF-15 | U `test_the_list_has_none_the_predefined_standards_and_those_of_the_user`, `test_the_name_of_bs_8006_section_7_in_spanish`, `test_the_list_of_standards_gives_each_name_whole` (cabe entero, en inglés y en español) | verde |
| RF-16 | L `test_one_standard_for_all_the_cases_or_one_per_case` (todas las predefinidas, ahora seis) | verde |

| Caso | Fuente | Tolerancia | Resultado |
|---|---|---|---|
| Los quince valores | BS 8006-1:2010, tabla 21, 7.2.5, 7.2.6 y 7.4.4.3 | exactos (el peso, 1,5 a 1e-15) | verde |
| Rotura plana en seco, FS 0,975101413222629 con la norma y 1,0908751045693506 sin ella | Cuenta a mano de la spec (Hoek y Bray 1981 con la tabla 21) | 1e-12 relativo | verde (7e-16) |
| Cargas × 1,2 y × 1,3 en sus dos efectos; adherencia / 1,3 | Tabla 21 (ff, fq, fp) | exactos | verde |

Suite entera (2026-12-18, en paralelo): ver la de T31 de la spec 016, la misma corrida. Veredicto: **completa**.
Queda la duda abierta de la spec (la modificación A1:2016 de BS 8006-1, que no está en `Referencias/`), que no
cambia ningún número de esta validación. El aviso a OGR SupraBlock, con la versión, cuando la propietaria pida la
etiqueta.
