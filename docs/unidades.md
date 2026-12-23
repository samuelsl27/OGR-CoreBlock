# Unidades

Los sistemas de unidades de usuario de OGR-CoreBlock (spec 012), sus símbolos
y sus factores. La verdad es `ogr_coreblock/units/systems.py`; esta tabla la
repite para leerla sin abrir el código, y `tests/test_units_docs.py` comprueba
que coinciden.

## Cómo se usan

- **El núcleo calcula siempre en unidades internas**: m, m², m³, kN, kN/m,
  kPa, kN/m³ y grados. Ningún cálculo convierte: ningún módulo del núcleo salvo
  `units` y `ui` importa `ogr_coreblock.units` (`tests/test_layers.py`), y cada
  cálculo público dice sus unidades en el párrafo «Units:» de su docstring
  (`tests/test_units_documented.py`).
- **Los programas convierten en su frontera** (interfaz, API, servidor MCP):
  `to_internal(valores, magnitud, sistema)` al leer lo que da el usuario,
  `from_internal(…)` al enseñarlo, y `UnitSystem.format(valores, magnitud,
  decimales)` para escribirlo con su unidad. Los valores guardados en un
  proyecto están siempre en unidades internas; el sistema se guarda por su
  clave (`"metric_kpa"`). Cambiar de sistema no toca ningún valor interno.
- **Unidad compuesta**: el parámetro a de la curva potencial (spec 005), en
  kPa^(1−b), se convierte como tensión con `power=1 − b`.
- **Por defecto**: «Metric, stress as kPa», en los dos programas (decisión de
  la propietaria del 2026-12-06).

## Los seis sistemas

Las unidades de las ayudas de «Units» de los programas de referencia de taludes,
de cuñas en taludes, de vuelco y de túneles: «tonnes» de 1000 kg, «tons» de
2000 lbs, «kips» de 1000 lbs; la fuerza por longitud es la fuerza entre la
longitud del sistema. El ángulo es siempre el grado y el factor de seguridad,
la escala y los adimensionales no tienen unidad. Las mismas claves y los mismos
símbolos que el resto de la suite. El peso específico del agua por defecto es
9,81 kN/m³ en los métricos y 62,4 lbs/ft³ en los imperiales (ayuda de la
presión de agua embalsada del programa de referencia de taludes).

| Clave | Nombre | Longitud | Fuerza | Fuerza por longitud | Tensión | Peso específico | Agua por defecto |
|---|---|---|---|---|---|---|---|
| `metric_mpa` | Metric, stress as MPa | m | MN | MN/m | MPa | MN/m³ | 0,00981 MN/m³ |
| `metric_kpa` | Metric, stress as kPa | m | kN | kN/m | kPa | kN/m³ | 9,81 kN/m³ |
| `metric_tonnes` | Metric, stress as tonnes/m² | m | tonnes | tonnes/m | tonnes/m² | tonnes/m³ | 1,00034 tonnes/m³ |
| `imperial_tons` | Imperial, stress as tons/ft² | ft | tons | tons/ft | tons/ft² | tons/ft³ | 0,0312 tons/ft³ |
| `imperial_ksf` | Imperial, stress as ksf | ft | kips | kips/ft | ksf | kips/ft³ | 0,0624 kips/ft³ |
| `imperial_psf` | Imperial, stress as psf | ft | lbs | lbs/ft | psf | lbs/ft³ | 62,4 lbs/ft³ |

El programa de referencia de túneles no ofrece «psf» en su diálogo; el núcleo da
los seis y cada programa ofrece los que quiera.

## Factores

Valor interno = valor del usuario · factor. Salen de tres definiciones exactas
(NIST SP 811, 2008, apéndice B): el pie, 0,3048 m; la libra, 0,45359237 kg; y
la gravedad normal g_n = 9,80665 m/s² (CGPM 1901), que da el peso de una masa.
Así 1 lbf = 0,45359237 · 9,80665 N = 4,4482216152605 N, y una «tonne» es una
tonelada-fuerza, 9,80665 kN. Contrastados con las cifras de NIST SP 811 (B.8) y
de Wyllie y Mah (2004, apéndice IV) en `tests/test_units_validation.py`.

| Clave | Longitud | Área | Volumen | Fuerza | Fuerza por longitud | Tensión | Peso específico |
|---|---|---|---|---|---|---|---|
| `metric_mpa` | m = 1 m | m² = 1 m² | m³ = 1 m³ | MN = 1000 kN | MN/m = 1000 kN/m | MPa = 1000 kPa | MN/m³ = 1000 kN/m³ |
| `metric_kpa` | m = 1 m | m² = 1 m² | m³ = 1 m³ | kN = 1 kN | kN/m = 1 kN/m | kPa = 1 kPa | kN/m³ = 1 kN/m³ |
| `metric_tonnes` | m = 1 m | m² = 1 m² | m³ = 1 m³ | tonnes = 9.80665 kN | tonnes/m = 9.80665 kN/m | tonnes/m² = 9.80665 kPa | tonnes/m³ = 9.80665 kN/m³ |
| `imperial_tons` | ft = 0.3048 m | ft² = 0.09290304 m² | ft³ = 0.028316846592 m³ | tons = 8.896443230521 kN | tons/ft = 29.18780587441 kN/m | tons/ft² = 95.76051796067 kPa | tons/ft³ = 314.1749276925 kN/m³ |
| `imperial_ksf` | ft = 0.3048 m | ft² = 0.09290304 m² | ft³ = 0.028316846592 m³ | kips = 4.4482216152605 kN | kips/ft = 14.59390293721 kN/m | ksf = 47.88025898034 kPa | kips/ft³ = 157.0874638462 kN/m³ |
| `imperial_psf` | ft = 0.3048 m | ft² = 0.09290304 m² | ft³ = 0.028316846592 m³ | lbs = 0.0044482216152605 kN | lbs/ft = 0.01459390293721 kN/m | psf = 0.04788025898034 kPa | lbs/ft³ = 0.1570874638462 kN/m³ |

Coordenada y peso tienen las unidades de longitud y fuerza.

## Decimales y escritura

Decimales por defecto en las unidades internas (`DEFAULT_DECIMALS`): coordenada 2, factor de seguridad 3,
gráficas 4 y 2 todos los demás (los del programa de referencia de taludes; él
no tiene tensión, peso específico ni fuerza por longitud, que llevan 2), cada
uno de 0 a 8. En otro sistema, si el programa no da los suyos, van con la
unidad (`Decimals.of_system`): máx(d₀, ⌈d₀ + log₁₀ f⌉), con f el factor de la
tabla de arriba, para que un paso de la última cifra no sea mayor que en kPa y
kN. Fuerza y peso, fuerza por longitud, tensión y peso específico llevan 5 en
`metric_mpa`; 3 en `metric_tonnes`; 3, 4, 4 y 5 en `imperial_tons` e
`imperial_ksf`; 2 en los otros dos («0.02417 MPa»). Se escribe con punto decimal y sin separador de miles, como
`ogr_ui.numbers` de OGR-GUI, un espacio y el símbolo («12.50 kN»; el grado
pegado, «45.00°»; sin unidad, solo el número); «∞», «-∞» y «—» (NaN), sin
unidad. Un valor que no es cero pero se escribiría como cero lleva los
decimales de tres cifras significativas, hasta 8. Dónde guarda
cada programa el sistema y los decimales elegidos lo decide él.
