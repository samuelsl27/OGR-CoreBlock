# Spec 012 — Unidades

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el
> mismo día a petición de la propietaria (adaptarla al estado del código, de la bibliografía y de la
> documentación, planificarla y hacer todas sus tareas). Las decisiones de la reevaluación están al final, con su
> evidencia, para su revisión; las que no tienen fuente están marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-23 (RF-12 cambiado: los decimales por defecto van con la unidad, a petición de OGR InfraBlock):
> decidido por la propietaria e **implementado** el mismo día (T10), sin publicar.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 1 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto del paquete, runner de tests y reglas del repositorio | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): S-001, S-002, I-001. Como blanda: S-005 (roadmap de Block; coincide
con esta tabla). Las piezas de interfaz 014–016 la usan para escribir la unidad junto a cada número,
sin dependencia declarada en el roadmap.

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra C-001, hecha, y contra el código de todas las
terminadas que fijan unidades internas o las escriben en sus tablas: 005 (`MODELS`, con `kPa`, `°` y
`kPa^(1−b)`), 007 (`WATER_UNIT_WEIGHT` = 9,81 kN/m³), 008 (`BOLT_PARAMETERS`, con `kN`, `kN/m` y `m`,
y las constantes de la gunita), 009 y 010 (adimensionales o en la unidad de la variable); la tabla
pública `ogr_coreblock/public.py` (97 cálculos) y sus docstrings; `ogr_ui.numbers` de OGR-GUI 0.2.0
(la etiqueta que fija el extra `[gui]`); el módulo de unidades de OGR-Core (solo como referencia de
coherencia en la suite: este paquete no lo importa); y la documentación de los programas de
referencia en `../../SupraBlock/Referencias/` y `../../InfraBlock/Referencias/`: las ayudas de
«Units» de los programas de taludes, de cuñas en taludes, de vuelco y de túneles, la de «Decimals»
del de taludes, la de presión de agua embalsada (peso específico del agua por defecto), las capturas
020 del de taludes y `03` del de túneles y sus notas de sesión; y Wyllie y Mah (2004), apéndice IV,
en `../Referencias/Bibliografia/`). C-001 está hecha (`spec/completed/`, «Hecho» en el roadmap).

## Contexto y objetivo

Los programas de referencia ofrecen los mismos sistemas de unidades: métrico con tensiones en MPa,
kPa o t/m², e imperial en tons/ft², ksf o psf (el de túneles no ofrece psf en su diálogo). El sistema
fija a la vez las unidades de longitud, fuerza, fuerza por longitud, tensión y peso específico. Uno
arranca en kPa y el otro en MPa, y la guía de interfaz (B12) pide una sola elección para todo el
programa, escrita junto a cada número. El de taludes da además los decimales por magnitud.

Las unidades internas ya están decididas (`AGENTS.md`, `spec/constitution/tech-stack.md`): kN, kPa,
m, kN/m³ y grados. Esta spec fija los sistemas de usuario, sus factores exactos, que la conversión se
hace **solo en la frontera** (la interfaz, la API y el servidor MCP de cada programa: ningún cálculo
del núcleo convierte) y los decimales y la forma de escribir cada magnitud, para que los dos programas
muestren lo mismo.

Fuentes de los factores: las definiciones exactas del pie internacional (0,3048 m), de la libra
(0,45359237 kg) y de la gravedad normal g_n = 9,80665 m/s² (CGPM 1901), recogidas en NIST SP 811
(2008), *Guide for the Use of the International System of Units*, apéndice B; contraste con las
cifras de Wyllie y Mah (2004), apéndice IV.

## Usuarios / actores

- Las interfaces, API y servidores MCP de OGR SupraBlock y OGR InfraBlock, que convierten en su
  frontera.
- Las piezas de `ogr_coreblock.ui` (specs 014–016), que escriben la unidad junto a cada número.
- El geotécnico que trabaja en unidades imperiales o en t/m².

## Historias de usuario

- H1: Como geotécnico quiero elegir el sistema de unidades del proyecto y verlo en cada campo y cada
  resultado.
- H2: Como geotécnico quiero cambiar de sistema y que los datos se conviertan sin perder precisión.
- H3: Como programa quiero un solo sitio con los factores y los nombres de cada unidad, para no
  repetirlos.
- H4: Como geotécnico quiero fijar cuántos decimales veo de cada magnitud.

## Requisitos funcionales (EARS)

Magnitudes y sistemas:

- **RF-1** (ubicuo): EL SISTEMA definirá las magnitudes longitud, coordenada, área, volumen, fuerza,
  peso, fuerza por longitud, tensión (y presión), peso específico, ángulo, factor de seguridad, escala
  y adimensional, cada una con su unidad interna (m, m, m², m³, kN, kN, kN/m, kPa, kN/m³, grados y,
  las tres últimas, sin unidad). Coordenada y peso son magnitudes aparte de longitud y fuerza porque
  tienen sus propios decimales (RF-11), con las mismas unidades.
- **RF-2** (ubicuo): EL SISTEMA definirá los seis sistemas de usuario de los programas de referencia,
  con estas unidades de longitud, fuerza, fuerza por longitud, tensión y peso específico (de ellas
  salen las de coordenada, área, volumen y peso):

  | Sistema | Longitud | Fuerza | Fuerza por longitud | Tensión | Peso específico |
  |---|---|---|---|---|---|
  | «Metric, stress as MPa» | m | MN | MN/m | MPa | MN/m³ |
  | «Metric, stress as kPa» | m | kN | kN/m | kPa | kN/m³ |
  | «Metric, stress as tonnes/m²» | m | tonnes | tonnes/m | tonnes/m² | tonnes/m³ |
  | «Imperial, stress as tons/ft²» | ft | tons | tons/ft | tons/ft² | tons/ft³ |
  | «Imperial, stress as ksf» | ft | kips | kips/ft | ksf | kips/ft³ |
  | «Imperial, stress as psf» | ft | lbs | lbs/ft | psf | lbs/ft³ |

  El ángulo es siempre el grado; el factor de seguridad, la escala y el adimensional no tienen unidad.
- **RF-3** (ubicuo): EL SISTEMA dará para cada sistema y magnitud el factor exacto a la unidad interna
  y el símbolo de la unidad, con la tonelada métrica como tonelada-fuerza (1000 kg · g_n =
  9,80665 kN), la «ton» imperial como tonelada corta (2000 lbf), el kip como 1000 lbf y la libra
  fuerza como 0,45359237 kg · g_n.
- **RF-4** (ubicuo): EL SISTEMA usará por defecto «Metric, stress as kPa» (kN, kPa, m, kN/m³ y
  grados), el mismo en OGR SupraBlock y en OGR InfraBlock (decisión de la propietaria del
  2026-12-06).
- **RF-5** (ubicuo): EL SISTEMA dará el peso específico del agua por defecto de cada sistema, en la
  unidad interna: 9,81 kN/m³ en los métricos (el `WATER_UNIT_WEIGHT` de la spec 007) y 62,4 lbf/ft³ en
  los imperiales, como los programas de referencia.

Conversión:

- **RF-6** (ubicuo): EL SISTEMA convertirá escalares y arrays de cualquier forma entre la unidad
  interna y la del sistema elegido, por magnitud, en los dos sentidos; la magnitud y el sistema pueden
  ser uno para todos los valores o uno por valor.
- **RF-7** (opcional): DONDE se dé un exponente, EL SISTEMA convertirá la magnitud elevada a él (uno
  por valor si se quiere), para las unidades compuestas como la del parámetro a de la curva potencial
  (kPa^(1−b), spec 005).
- **RF-8** (ubicuo): EL SISTEMA convertirá sin cambiar los valores que recibe y conservará NaN e
  infinitos, de modo que cambiar de sistema y volver al anterior devuelva los mismos números
  mostrados (los internos no se tocan).
- **RF-9** (no deseado): SI se pide una magnitud o un sistema que no existe, o un exponente que no es
  finito, ENTONCES EL SISTEMA lo rechazará con un error que nombra lo que no reconoce.
- **RF-10** (ubicuo): EL SISTEMA dará la magnitud de cada símbolo de unidad interna que usan las tablas
  del núcleo (`kPa`, `°`, `kN`, `kN/m`, `m`, `m²`, `m³`, `kN/m³` y el vacío, adimensional), para
  convertir sus parámetros; el `kPa^(1−b)` de la curva potencial se convierte como tensión con el
  exponente 1 − b (RF-7).
- **RF-11** (ubicuo): EL SISTEMA hará cada cálculo del núcleo en unidades internas, sin conversiones
  dentro: ningún módulo del núcleo salvo el de unidades y `ui` usará el de unidades, y cada cálculo
  público documentará en su docstring la unidad interna de sus argumentos y resultados.

Decimales y formato:

- **RF-12** (ubicuo): EL SISTEMA dará los decimales por defecto de cada magnitud —coordenada 2, factor
  de seguridad 3, peso 2, área 2, longitud 2, fuerza 2, ángulo 2, escala 2, volumen 2, adimensional
  2, y tensión, peso específico y fuerza por longitud 2— y de las gráficas, 4; y permitirá cambiar cada
  uno de 0 a 8.
- **RF-13** (no deseado): SI se piden unos decimales fuera de 0 a 8 o que no son un entero, ENTONCES
  EL SISTEMA los rechazará con un error que nombra la magnitud.
- **RF-14** (ubicuo): EL SISTEMA escribirá un valor interno en el sistema elegido con los decimales de
  su magnitud, con punto decimal y sin separador de miles (como `ogr_ui.numbers` de OGR-GUI), seguido
  de un espacio y el símbolo de su unidad (el grado, pegado: «45.00°»; sin unidad, solo el número);
  redondeará solo al escribir, sin «−0»; un infinito se escribirá «∞» o «-∞» y un NaN «—», sin unidad.
- **RF-15** (no deseado): SI un valor finito distinto de cero se escribiría como cero con los
  decimales de su magnitud, ENTONCES EL SISTEMA lo escribirá con los decimales que muestren su primera
  cifra significativa y las dos siguientes, hasta 8.
- **RF-16** (ubicuo): EL SISTEMA dará cada sistema y cada magnitud con una clave estable (la que guarda
  un archivo y la que traduce la interfaz con `tr()`) y el nombre en inglés de los programas de
  referencia; los símbolos de unidad no se traducen.

Lotes:

- **RF-17** (ubicuo): EL SISTEMA dará las conversiones de RF-6 y RF-7 como cálculos por lotes de la
  tabla pública (spec 001, RF-7).

## Requisitos no funcionales

- **Validación numérica**:
  - Los 78 factores, contra su valor exacto (con fracciones) de las definiciones (NIST SP 811, 2008,
    apéndice B: 1 ft = 0,3048 m; 1 lb = 0,45359237 kg; g_n = 9,80665 m/s²), a 1e-15 relativo; y
    estos diez, a las cifras que se escriben (1e-12 relativo): 1 lbf = 4,4482216152605 N;
    1 kip = 4,4482216152605 kN; 1 ton (corta) = 8,896443230521 kN; 1 tonne-fuerza = 9,80665 kN;
    1 psf = 0,04788025898034 kPa; 1 ksf = 47,88025898034 kPa; 1 ton/ft² = 95,76051796067 kPa;
    1 tonne/m² = 9,80665 kPa; 1 lbf/ft³ = 0,1570874638462 kN/m³; 1 lbf/ft = 0,01459390293721 kN/m.
  - Las cifras de NIST SP 811 (apéndice B.8, siete cifras) y de Wyllie y Mah (2004, apéndice IV,
    cuatro cifras), a su precisión.
  - Ida y vuelta de 10⁶ valores aleatorios en cada sistema y magnitud: diferencia ≤ 2 ulp.
- El núcleo no importa nada de interfaz (capa) y ningún cálculo importa el módulo de unidades (RF-11).

## UX

Guía de interfaz, B12: una sola elección de unidades para todo el programa, escrita junto a cada
número. Esta spec no tiene ventana; la lista se marca en las piezas que la usen (014–016) y en los
programas:

- [ ] Cada número lleva su unidad o criterio.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).

Nombres: «Units» / «Unidades», «Metric» / «Métrico», «Imperial», «Decimals» / «Decimales»; los
símbolos de unidad no se traducen.

## Casos límite

- Valores infinitos (FS de un bloque estable) y NaN: se conservan al convertir y se escriben «∞» /
  «—» (RF-8, RF-14).
- Ángulos: nunca se convierten (grados en todos los sistemas).
- Peso específico en tonnes/m³ (métrico de toneladas): es peso (tonelada-fuerza por m³), no densidad.
- Un valor que redondea a «−0.00» se escribe «0.00» (RF-14).
- Un valor pequeño en MN o MPa (la fuerza de 4 kN de un bloque pequeño, 0,004 MN) no se escribe
  «0.00 MN» sino «0.00400 MN» (RF-15); el peso específico del agua en MPa se escribe «0.01 MN/m³» con 2
  decimales (no es un cero) y «0.00981 MN/m³» con 5.
- Magnitud o sistema que no existe, exponente no finito, decimales fuera de rango: error que lo nombra
  (RF-9, RF-13).
- Lote vacío: resultado vacío.
- Cambio de sistema con datos aún sin validar en un editor abierto: lo resuelve el editor (016) o el
  programa; el núcleo solo convierte.

## Fuera de alcance

- Radianes y grados centesimales en la interfaz; unidades de tiempo y de masa.
- Unidades pequeñas (cm, mm, pulgadas) y las magnitudes que Block no usa (rigideces, momentos,
  caudales).
- La persistencia del sistema y de los decimales elegidos en el archivo de proyecto o en las
  preferencias (cada programa).
- Los valores por defecto de los datos de cada programa en imperial (peso específico de la roca, etc.),
  salvo el del agua (RF-5).
- Leer números escritos por el usuario (`ogr_ui.numbers.read_number` en la interfaz).
- Conversiones de coordenadas geográficas.

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Tabla de sistemas y factores en la documentación (`docs/unidades.md`), contrastada con las
      ayudas de los programas de referencia (sin nombrarlos, regla 9).
- [x] Un test que recorre los cálculos públicos del núcleo y comprueba que cada uno documenta sus
      unidades.

## Decisiones de la reevaluación

[PROPUESTO 2026-12-07 en la reevaluación, con su evidencia; la propietaria pidió adaptar la spec y
seguir. Para su revisión.]

- **Unidades de cada sistema (era duda abierta)**: las ayudas de «Units» de los programas de cuñas en
  taludes y de vuelco dan la tabla completa de los seis (longitud, fuerza, tensión, peso específico):
  tons = 2000 lbs, kips = 1000 lbs, tonnes = 1000 kg; la del de túneles da la misma para los suyos.
  La fuerza por longitud es la fuerza entre la longitud del sistema (las notas del diálogo de taludes y
  de túneles la dan para kPa y MPa: kN/m, MN/m). RF-2 escribe la tabla; la «ton» es la corta (RF-3).
- **Peso específico del agua (era RF-5 sin fuente)**: la ayuda de la presión de agua embalsada del
  programa de taludes: «9.81 kN/m3 for metric units, 62.4 lbs/ft3 for Imperial Units»; el de túneles
  muestra 0,00981 MN/m³ en MPa (la misma, convertida).
- **Decimales (era duda abierta: ¿por programa o por proyecto?)**: el núcleo da los de por defecto,
  los comprueba y escribe con ellos; dónde se guardan lo decide cada programa (fuera de alcance, como
  el sistema elegido).
- **Decimales de tensión, peso específico y fuerza por longitud**: el programa de taludes no tiene
  categoría de decimales para ellas (su diálogo: coordenadas, factor de seguridad, gráficas, peso,
  área, longitud, fuerza, ángulo, escala, volumen y adimensional). Se les da 2, como a todas salvo el
  factor de seguridad y las gráficas **[SIN FUENTE]**. «Gráficas 4» sale de la captura de la versión
  instalada (notas de sesión del programa de taludes); la figura de su ayuda en línea, de una versión
  posterior, ya no la tiene: se conserva.
- **Ningún cero falso (RF-15)** **[SIN FUENTE]**: con 2 decimales, la fuerza de un bloque pequeño en
  MN (4 kN = 0,004 MN) o una presión de agua pequeña en MPa se escribirían «0.00»: un número que existe
  mostrado como cero. Se escribe entonces con tres cifras significativas, hasta 8 decimales. No arregla
  la pérdida de cifras de un valor que no redondea a cero (0,00981 MN/m³ sale «0.01» con 2 decimales):
  para eso están los decimales de cada magnitud, que el usuario sube.
- **Formato (antes «el separador que fije la suite»)**: `ogr_ui.numbers` fija el punto decimal siempre
  y ningún separador de miles (decisión de la propietaria del 2026-11-28). El núcleo no puede importar
  `ogr_ui` (es del extra `[gui]`): escribe igual y un test de interfaz comprueba que coincide con
  `ogr_ui.numbers.format_number`. Leer lo que escribe el usuario queda en `ogr_ui.numbers.read_number`.
- **Símbolos y claves como en la suite**: OGR-Core (de OGR Slip2D y OGR FEM2D) ya tiene estos seis
  sistemas con las claves `metric_mpa`, `metric_kpa`, `metric_tonnes`, `imperial_tons`,
  `imperial_ksf`, `imperial_psf` y los símbolos «tonnes», «tons», «kips», «lbs» (los de los programas
  de referencia). Se usan los mismos para que un archivo y una pantalla digan lo mismo en toda la
  suite; este paquete no importa OGR-Core (decisión de la propietaria del 2026-12-06). Sus factores
  están redondeados y una clave desconocida cae en silencio a kPa: aquí son exactos y una clave
  desconocida es un error (RF-3, RF-9).
- **El módulo de unidades dentro del núcleo**: `AGENTS.md` dice que el núcleo «no sabe de idiomas o
  unidades de usuario», pero su tabla de estructura pone `ogr_coreblock/units/` (spec 012) en él. Se
  resuelve así: las unidades de usuario viven solo en `ogr_coreblock.units`, sin Qt (las API y los
  servidores MCP de los programas, que no cargan la interfaz, también convierten), y ningún otro módulo
  del núcleo lo importa (RF-11, con un test de capas). `AGENTS.md` lo dice en su línea de capas.
- **Unidades compuestas (desfasado)**: la spec 005 da al parámetro a de la curva potencial la unidad
  `kPa^(1−b)`, que no se convierte con un factor fijo: RF-7 añade el exponente.
- **Magnitudes de las tablas (desfasado)**: las tablas de parámetros de las specs 005 y 008 escriben
  la unidad interna de cada parámetro como texto (`kPa`, `°`, `kN`, `kN/m`, `m`, vacío); RF-10 da su
  magnitud para que los editores (016) y los programas las conviertan sin repetir la tabla.
- **Documentar unidades (desfasado)**: de los 97 cálculos públicos, muchos no dicen sus unidades en el
  docstring (los de orientación dan grados sin decirlo, por ejemplo `normalize_azimuth`). El criterio
  de finalización pide un test: se añade a cada uno un párrafo «Units:» con las unidades internas.
- **El de túneles y psf**: su diálogo no ofrece psf; su ayuda lo pone en la tabla. El núcleo da los
  seis; cada programa ofrece los que quiera.

## Cambio 2026-12-23: los decimales por defecto van con la unidad (RF-12)

[PEDIDO 2026-12-20 por OGR InfraBlock, en
`../../Promps/_completados/coreblock/2026_12_20_infrablock_pide_coreblock_decimales_segun_unidad.md`. Encargado por la propietaria el 2026-12-23: «Revisa los avisos […] que van referidos a CoreBlock, y realiza los
cambios necesarios para integrarlos».
DECIDIDO 2026-12-23, propietaria: «Por defecto según unidad». Cierra C-012, que dejaba 2 decimales en tensión.]

Con 2 decimales en todos los sistemas, una tensión de 24,17 kPa se escribía «0.02 MPa»: un paso de la última cifra eran
10 kPa.

- **RF-12**, cambiado: CUANDO el programa no dé decimales, EL SISTEMA usará los del sistema de unidades
  (`Decimals.of_system`): para cada magnitud, máx(d₀, ⌈d₀ + log₁₀ f⌉), con d₀ el decimal por defecto de antes y f el
  factor de la unidad (1000 kPa por MPa), 8 como mucho. Un paso de la última cifra nunca es mayor que en la unidad
  interna.

| Sistema | Fuerza, peso | Fuerza por longitud | Tensión | Peso específico |
|---|---|---|---|---|
| `metric_mpa` | 5 | 5 | 5 | 5 |
| `metric_kpa` | 2 | 2 | 2 | 2 |
| `metric_tonnes` | 3 | 3 | 3 | 3 |
| `imperial_tons` | 3 | 4 | 4 | 5 |
| `imperial_ksf` | 3 | 4 | 4 | 5 |
| `imperial_psf` | 2 | 2 | 2 | 2 |

Longitudes, áreas, volúmenes, ángulos, factor de seguridad, escala, números sin unidad y gráficas, como antes.

Decisiones del cambio:

- **Con la unidad y no con el valor**: las columnas de una tabla quedan alineadas. Es la regla que OGR InfraBlock ya
  usa. Descartado: cifras significativas para todo.
- **`DEFAULT_DECIMALS` y `Decimals()` no cambian**: son los de las unidades internas, y los que un programa guarda en
  sus proyectos siguen siendo los suyos. Un programa que da sus decimales recibe los que da.
- **Los editores comunes** (`Units` sin decimales, spec 016) toman los de su sistema.
- La regla del cero falso (RF-15) sigue igual; se aplica menos.

## Dudas abiertas

Ninguna. Las decisiones marcadas **[SIN FUENTE]** quedan para la revisión de la propietaria.
