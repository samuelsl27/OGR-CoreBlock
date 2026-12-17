# Plan 016 — Editores comunes

> Estado: aprobado por encargo (2026-12-07): la propietaria pidió adaptar la spec, planificarla y hacer
> todas sus tareas. Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-07): las dependencias duras de las tres partes
—C-002, C-005 y C-012 (a), C-008 (b), C-009 y C-010 (c)— están hechas (`spec/completed/`, «Hecho» en
el roadmap). OGR-GUI `v0.2.0` (la etiqueta del extra `[gui]`) trae todo lo que se usa. Última
reevaluación de la spec: 2026-12-07, sin cambios en sus dependencias desde entonces. Las blandas de
cada parte son duras de otra y están hechas: no hay nada que conectar después.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un subpaquete `ogr_coreblock/ui/editors/`** con un módulo por editor y tres piezas comunes: `model.py` (datos, unidades, pegar, CSV, sin Qt), `fields.py` (caja numérica, diálogo base) y `chart.py` (gráfica). | Un archivo por editor sin piezas comunes: cinco copias de la caja, del diálogo y de la gráfica, que se quedarían distintas (B8). | todos |
| **Datos como clases inmutables** (`dataclass(frozen=True)`) en unidades internas: `JointRow`, `JointProperty`, `BoltProperty`, `Shotcrete`, `DistributionValue`, más `DesignStandard` de la spec 009. Cada editor tiene `set_…`/`…()` (cargar y leer) y emite `changed`; el diálogo emite `applied(valores)`. `JointProperty` guarda los parámetros **de los tres modelos** (`parameters: {modelo: 4 valores}`) y `BoltProperty` los de los siete tipos, para que cambiar y volver los conserve. | Editar objetos del programa en sitio: RF-4 pide no tocar su modelo (deshacer es del programa, B9). | RF-4, RF-10, RF-13, casos límite |
| **Unidades**: `Units(system, decimals)` convierte con `to_internal`/`from_internal` (spec 012); cada caja sabe su `Quantity` (y la potencia 1 − b del `a` de la curva potencial) y lleva el símbolo como sufijo; `set_units` reescribe lo mostrado sin cambiar lo interno. La unidad de cada parámetro sale de `MODELS`, `BOLT_PARAMETERS` (`Quantity.of_unit`). | Convertir en el programa: cada programa repetiría la tabla (spec 012 lo pidió aquí). | RF-1 |
| **`ValueBox`**, una `NumberBox` de OGR-GUI que selecciona al entrar, deshace con Escape solo su texto sin confirmar (y si no hay nada que deshacer deja la tecla al diálogo), y dice su motivo (`invalid_reason`). El rango de la caja es el del núcleo; los rangos abiertos (φ < 90°, JCS > 0) dan el motivo en línea. | `AngleBox` de la 014: solo ángulos. | RF-2, RF-3, B8 |
| **`EditorDialog`**: `QDialog` no modal con el editor, una línea de motivo y Apply/OK/Cancel; OK y Apply se deshabilitan con el motivo (`invalid_reason()` del editor) en su `toolTip` y en la línea; Intro con una celda en edición no acepta (la celda la confirma); Escape sin editor activo cierra sin aplicar. Abre con `open_at_content_size` de OGR-GUI. | El `QDialogButtonBox` solo: Intro en una celda aceptaría el diálogo (Qt pasa la tecla al botón por defecto). | RF-2, RF-3, RF-4 |
| **Gráfica `Chart`**: `FigureCanvasQTAgg` de matplotlib dentro del editor, colores del tema (`canvas_bg`, `ink`, `grid_major`) al pintar, números con punto (como `ogr_ui.xy_chart`), mensaje en el centro sin datos, y la posición del cursor como señal. Guarda lo pintado (`series()`) para los tests. | `ogr_ui.xy_chart`: abre una ventana aparte. Pintar con `QPainter`: ejes, marcas y leyenda a mano (la decisión del 2026-12-06 fue matplotlib). | RF-11, RF-14, RF-15, RF-18 |
| **Órdenes como `QAction`** (`actions()`, `fill_menu(menu)`) con su atajo y su porqué (`disabled_reasons.gate`), y los botones de las barras de cada editor son esas acciones (`QToolButton.setDefaultAction`). | Botones sueltos: no se podrían poner en el menú y el buscador del programa (B7). | RF-22, RF-6, RF-10, RF-21 |
| **Tabla de orientaciones**: `QTableView` sobre un modelo propio (`QAbstractTableModel`), columnas: buzamiento, dirección, propiedad (nombre y su color), las del programa (`ExtraColumn(key, title, quantity, default, choices)`) y las del probabilístico (`statistics`: `"none"`, `"dip_dip_direction"` —dos columnas que abren el editor de distribución y escriben «Normal, σ = 5°»— o `"fisher"` —una columna, desviación (°) o K según `fisher_option`—). La propiedad se edita con un desplegable que se abre al primer clic (el editor se crea al pulsar y llama a `showPopup`). | Un desplegable fijo por fila (`openPersistentEditor`): 1000 widgets al pegar 1000 filas. | RF-5, RF-8, RF-9 |
| **Pegar**: el separador es el primero de «;», tabulador y «,» de la primera línea, como el CSV de la spec 011 (con los dos primeros, coma decimal), desde la celda actual hacia la derecha y hacia abajo, sobrescribiendo y añadiendo filas; cada fila se lee entera y, si falla, no se pega y queda en el informe (`PasteIssue(línea, motivo)`: no numérica, buzamiento fuera de [0°, 90°], propiedad desconocida, columnas de menos); la dirección se lleva a [0°, 360°); las filas vacías se saltan; las columnas de más se ignoran y se dice. El informe se ve bajo la tabla (no un mensaje modal) y lo devuelve `paste_text`. Un solo `beginResetModel` por pegado. | Detenerse en la primera fila mala: RF-7 pide pegar las válidas. Un `QMessageBox`: modal. | RF-6, RF-7, «Rendimiento» |
| **Propiedades de junta**: lista con color (`QListWidget`) y, de la elegida, nombre (único), color (menú con la paleta de Okabe e Ito y «Más colores…», un `QColorDialog` no modal), modelo, rejilla de parámetros (etiqueta, caja con su unidad, botón de distribución en probabilístico), ondulación, fórmula (`MODELS[...].formula` + `WAVINESS_FORMULA`), aviso B11 si c o σt > 0, gráfica τ–σn (`strength_curve`, 101 puntos) con su rango (dos cajas) y la lectura del cursor (`instantaneous`). Páginas del programa como pestañas (`add_page(page)` con `title()`, `load(prop)`, `store(prop)`, `invalid_reason()`), que guardan en `prop.extra`. «Mostrar solo las usadas» con `set_used(keys)`; borrar una usada o la última se impide con su motivo. | Calcular la curva aquí: duplicaría la spec 005 (y su validación). | RF-10–RF-12 |
| **Propiedades de bulón**: lista igual que la de juntas; tipo con su dibujo (un icono pintado con `QPainter`: placa, barra, tramo adherido o anclaje), parámetros que usa el tipo (`BOLT_TYPES[...].slots`), longitud adherida con «Whole length» (infinita), aplicación, eficiencia (casilla y método), capacidad a corte (casilla y valor; no en fuerza simple); diagrama con `force_diagram` (201 puntos sobre `diagram_length`, 15 m), un tramo de color por modo de fallo y su nombre en la leyenda; pestaña «Design factors» / «Coeficientes de diseño» con `FactorsTable` en solo lectura de los tres coeficientes de anclaje de `set_standard(DesignStandard)`. Bulón de usuario: tabla distancia–capacidad (añadir, borrar, pegar) con su gráfica, `import_csv(path)`/`export_csv(path)` (botones con `QFileDialog` no modal) y la validación de `bad_table`. | Un diálogo aparte para la tabla de usuario (el programa de referencia lo hace): un nivel más de ventanas; va como pestaña del tipo «User-defined». | RF-13–RF-16 |
| **Gunita**: espesor, resistencia a corte y peso específico con los valores de la spec 008; ayuda f'c → τ = 0,2·√f'c (MPa) (`shotcrete_strength_from_compressive`, en `model.py`, sin Qt), que no es parte del cálculo y no va al núcleo (spec 008 lo dejó así). | Llevar la fórmula al núcleo: cambiaría una spec terminada para algo que el cálculo no usa. | RF-17 |
| **Distribución**: tipo (las ocho de `DISTRIBUTIONS`), media, desviación (deshabilitada con su motivo donde `uses_std` es falso), mínimo y máximo relativos con los absolutos (`check_distribution`), «3σ» (`three_sigma`), gráfica de `distribution_density` en 201 puntos entre los límites con las líneas del mínimo, la media y el máximo; con un código del núcleo, el motivo junto al campo que lo causa (`STANDARD_DEVIATION_INVALID` → desviación, `MEAN_NOT_POSITIVE` y `TRIANGULAR_MODE_OUTSIDE` → media, `BETA_MOMENTS_INVALID` → desviación, `TRUNCATION_EMPTY` y `RELATIVE_LIMIT_NEGATIVE` → mínimo relativo) y la gráfica vacía con él. La unidad, la del dato (`quantity`). | Reimplementar los límites: duplicaría la spec 010. | RF-18, RF-19 |
| **Norma**: lista (ninguna, las cuatro del Eurocódigo 7 con su nombre traducido, las de usuario), `FactorsTable` (grupo, coeficiente, símbolo, × o ÷, valor; editable solo en las de usuario, con `DesignStandard.invalid_factor`), nombre (único), aviso de sobredimensionamiento (`over_design`), «Add» con una lista «Start from», «Delete», «Import…»/«Export…» (`StandardsFile`; `import_file(path)`/`export_file(path)`; el error de lectura, traducido por su `reason`). Emite las normas de usuario y la elegida. | Un diálogo de pregunta al añadir: modal. | RF-20, RF-21 |
| **Motivos traducidos**: `reasons.py` da el texto de cada código del núcleo que pueden dar estos editores (`Code`) y de cada `reason` de `StandardFileError` y del pegado. | Escribir el código: no se entiende (regla 2: el núcleo da códigos, la interfaz los traduce). | RF-2, RF-7, RF-19, RF-21 |
| **Idioma y tema en vivo** como las specs 014 y 015: un oyente de `on_language_changed` para todos los editores vivos (`WeakSet`, saltando los borrados) que llama a `retranslate()`; `changeEvent` (paleta, estilo) repinta las gráficas. | Un oyente por editor: queda colgado al cerrarlo. | RF-23 |

## Capas y archivos

Solo `ogr_coreblock/ui` importa Qt, matplotlib y `ogr_ui` (`tests/test_layers.py`). El núcleo no cambia.

- `ogr_coreblock/ui/__init__.py` — matplotlib entra en la lista de lo que pide el extra.
- `ogr_coreblock/ui/editors/__init__.py` — lo público.
- `ogr_coreblock/ui/editors/model.py` — `Units`, `JointRow`, `ExtraColumn`, `JointProperty`, `BoltProperty`,
  `Shotcrete`, `DistributionValue`, `parse_rows`/`PasteIssue`, `read_table_csv`/`write_table_csv`,
  `shotcrete_strength_from_compressive` (sin Qt).
- `ogr_coreblock/ui/editors/reasons.py` — textos de los códigos.
- `ogr_coreblock/ui/editors/fields.py` — `ValueBox`, `EditorDialog`, el oyente de idioma, el menú de color.
- `ogr_coreblock/ui/editors/lists.py` — `PropertyEditor`, la lista con color y sus órdenes que comparten los
  editores de juntas y de bulones.
- `ogr_coreblock/ui/editors/chart.py` — `Chart`.
- `ogr_coreblock/ui/editors/orientations.py` — `JointOrientationTable`, `JointOrientationDialog`.
- `ogr_coreblock/ui/editors/joint_properties.py` — `JointPropertiesEditor`, `JointPropertiesDialog`.
- `ogr_coreblock/ui/editors/bolts.py` — `BoltPropertiesEditor`, `UserBoltTable`, `BoltPropertiesDialog`.
- `ogr_coreblock/ui/editors/shotcrete.py` — `ShotcreteEditor`, `ShotcreteDialog`.
- `ogr_coreblock/ui/editors/distribution.py` — `DistributionEditor`, `DistributionDialog`.
- `ogr_coreblock/ui/editors/standards.py` — `FactorsTable`, `DesignStandardEditor`, `DesignStandardDialog`.
- `ogr_coreblock/ui/i18n/es.py` — el español.
- `ogr_coreblock/public.py` — las entradas de la spec 016 («type»).
- `AGENTS.md` — la fila de `ui/` cita `ui/editors/`.
- Interfaz pública: solo se añade. Los programas la reciben con la versión que la publique (S-003,
  S-009, S-012, I-004, I-009, I-012).

## Modelo de datos

Ningún formato de proyecto: los editores reciben y devuelven objetos. Dos archivos de intercambio:

- **CSV del bulón de usuario** (RF-15): UTF-8, cabecera `Distance (m),Capacity (kN)` con las unidades del
  sistema activo, una fila por punto, punto decimal. Al leer: separador punto y coma, tabulador o coma
  (el primero que aparece; con los dos primeros, coma decimal), cabecera opcional, filas vacías fuera, en
  las unidades del sistema activo; una fila que no se lee rechaza el archivo con su línea.
- **Normas**: el JSON de la spec 009 (`StandardsFile`), sin cambios.

## Validación numérica

No hay fórmulas nuevas salvo la de la gunita; las gráficas enseñan lo que calcula el núcleo, ya validado.

| Qué | Referencia | Tolerancia |
|---|---|---|
| Curva de Mohr-Coulomb dibujada = c + σn·tan φ + σn·tan i | Solución cerrada (spec 005, RF-1, RF-4) | 1e-9 relativo |
| Curva de Barton-Bandis dibujada = σn·tan(JRC·log₁₀(JCS/σn) + φr) | Barton y Choubey (1977), solución cerrada | 1e-9 relativo |
| Cohesión y fricción instantáneas en el cursor = `instantaneous` y, en Mohr-Coulomb, c y φ | Solución cerrada | 1e-9 |
| Diagrama del bulón inyectado por defecto (L = 15 m): min(B·(L − x), T, P + B·x) y su modo | Ayudas de los dos programas (spec 008, ec. 1–4) | 1e-9 |
| Densidad dibujada = `distribution_density`; uniforme 1/(b − a); normal truncada φ((x−μ)/σ)/(σ·m) | Solución cerrada (Law y Kelton 1991) | 1e-9 relativo |
| Límites absolutos = media ∓ relativos; «3σ» = 3·desviación | Spec 010, RF-2 y RF-5 | exacto |
| Gunita: f'c = 35 MPa → τ = 1,183 MPa | CSA A23.3, forma simplificada, citada por la ayuda de teoría de la gunita del programa de túneles («≈ 1,2 MPa») | 1e-3 MPa |
| Unidades mostradas: 30 000 kPa → 30 MPa; 240 kN → 24,47 tonnes | Spec 012 (NIST SP 811) | 1e-9 relativo |
| Contraste de los colores del texto de motivo y de la gráfica | WCAG 2.1 (OGR-GUI ya lo cumple con `error` e `ink`) | ≥ 4,5:1 |

## Estrategia de tests

- Sin Qt (`tests/test_ui_editors_model.py`): unidades, `JointProperty` que conserva los parámetros al
  cambiar de modelo, `BoltProperty` con sus parámetros por tipo, pegar (coma decimal, filas vacías,
  columnas de más y de menos, buzamiento fuera de rango, 360°, propiedad desconocida), CSV del bulón
  (ida y vuelta, una fila, distancias repetidas), gunita CSA.
- Piezas comunes (`test_ui_editors_fields.py`): la caja selecciona al entrar, Escape deshace solo el
  campo y si no la deja pasar, motivo en línea; el diálogo: Apply emite sin cerrar, OK con un campo
  malo deshabilitado con su motivo, Intro en una celda no acepta, Escape en una celda la cierra y el
  diálogo sigue, Escape sin editor cierra sin aplicar; la gráfica pinta series y mensaje, con el fondo
  del tema.
- Un archivo por editor (`test_ui_editors_orientations.py`, `_joint_properties.py`, `_bolts.py`,
  `_shotcrete.py`, `_distribution.py`, `_standards.py`): cada RF con su caso, las acciones en el menú
  de una ventana (`ogr_ui.testing.menus`: ninguna inalcanzable ni gris sin porqué), cada opción mueve el
  número o la gráfica (regla 7), los valores de la tabla de validación.
- Idioma y tema (`tests/test_ui_texts.py`, que recorre todo `ui`): censo vacío, cada clave con su
  español; un editor abierto cambia de idioma y de tema sin perder lo editado.
- Tiempos (`TIMED`): redibujar cada gráfica < 100 ms y pegar 1000 filas < 1 s.
- Cada test restaura idioma, tema y portapapeles (regla 5) y cierra lo que abre.
- Capturas en los dos idiomas y temas a 1366 × 768 con un script en el scratchpad
  (`QT_QPA_FONTDIR=C:/Windows/Fonts`).

## Cambios hechos durante las tareas

- T2: la caja escribe hasta 8 decimales sin ceros de más, no los decimales de la spec 012 (que son de los
  resultados): pasar por una caja con Tab nunca redondea un dato. El diálogo toma su tamaño al enseñarse
  por primera vez (antes, una gráfica o una fila oculta piden menos).
- T5 y T11: «None» ya lo traduce OGR-GUI como «Ninguno»; la distribución dice «No distribution» y la norma
  «No standard», que son «Ninguna», el nombre de las specs 009 y 010.
- T6: la tabla da `OrientationValues(rows, statistics, fisher_option)`; cambiar entre desviación y K convierte
  la dispersión de cada fila con K = (81°/θ)² (Butler 1992, spec 010), para que no cambie de significado.
- T7: «Copy values to» abre un menú emergente de las otras propiedades (una entrada con submenú no se
  puede poner como acción en el menú del programa); las órdenes de la lista van en dos filas, y
  subir/bajar son «Move up»/«Move down» («Up» ya es «Arriba» en la vista 3D).
- T9 y T10: la capacidad a corte tiene su casilla y su caja aparte; en el editor de bulones la tabla del
  bulón de usuario no lleva gráfica propia: el diagrama de al lado es esa tabla a lo largo del bulón.
- T13 (capturas): los márgenes de la gráfica en píxeles (70 y 46) y no en fracción, para que los números
  y el título del eje quepan a cualquier tamaño; las columnas de la tabla de orientaciones a lo ancho de
  su título y de sus 50 primeras filas; la tabla de coeficientes tan ancha como sus columnas.
- PR (CI con Python 3.13, 2026-12-08): dos `JointRow` sin dispersión (NaN) eran distintas, porque la
  igualdad de una dataclass compara la NaN con `==` (desde 3.13, también la NaN por defecto). `JointRow`
  tiene su igualdad: la dispersión NaN es igual a otra NaN (RF-4); su test, en `test_ui_editors_model.py`.

## Riesgos

- **matplotlib en la CI**: el backend QtAgg con Qt sin pantalla pinta en memoria; si en algún sistema
  tarda más de 100 ms, el test de tiempos lo dirá (se mide con el lienzo de 600 × 400).
- **Desplegable al primer clic**: depende de cómo Qt entrega el clic a una vista; se prueba con eventos
  de ratón reales en la celda, no llamando a `edit`.
- **Reglas sin fuente**: el rango de 0 a 1000 kPa de la gráfica τ–σn, marcado **[SIN FUENTE]** en la spec.

## Cambio 2026-12-17 (2): a qué se aplica cada coeficiente (RF-34 a RF-36)

Petición de OGR SupraBlock (su R01-20, RF-2; parte A), aprobada por la propietaria el 2026-12-17.
Comprobación previa (regla 10): C-009, C-010 y C-012 siguen hechas; el cambio no necesita nada nuevo de
OGR-GUI. Reevaluada el 2026-12-17 contra `ui/editors/standards.py` y `ui/editors/bolts.py` (`v0.1.16`) y contra
cómo los crean los dos programas (OGR SupraBlock: `DesignStandardEditor(users, name)`; OGR InfraBlock: ese y
`BoltPropertiesDialog`).

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un argumento por nombre `factor_uses`** (`Mapping[str, Callable[[], str]] \| None`, por defecto `None`) en `FactorsTable`, `DesignStandardEditor`, `DesignStandardDialog`, `BoltPropertiesEditor` y `BoltPropertiesDialog`, que los editores pasan a su tabla. La clave es la de `FACTORS`; la función devuelve el texto en el idioma activo. | `uses`, como proponía la petición: el editor de bulones ya tiene `used` (las propiedades que usan los patrones) y se confundirían. Textos ya traducidos: no cambiarían de idioma (RF-35). | RF-34, RF-35 |
| **La tabla crea su línea, `use_note`** (`note_label` con ajuste de línea y texto seleccionable), y cada editor la pone bajo la tabla en su disposición. Sin `factor_uses` la línea no se crea en la disposición ni se enseña. | Un widget nuevo que envuelva tabla y línea: cambiaría el tipo de `editor.factors`, que usan los programas y los tests. Que la tabla se meta la línea dentro (un viewport con margen): pelea con el desplazamiento y con `fit_columns`. | RF-34, RF-36 |
| **La línea no pide ancho**: política horizontal `Ignored` y altura por el ancho que le dan (`heightForWidth`), así que el diálogo mide lo mismo con textos que sin ellos (RF-31, RF-32). Su altura mínima, dos líneas, para que la tabla no salte al cambiar de fila. | Una columna o una línea sin ajuste: ensanchan el diálogo. | RF-34 |
| **Qué enseña**: al cambiar la fila elegida (`currentCellChanged`), el texto de su coeficiente, o nada si el programa no da el suyo; sin fila elegida, «Choose a partial factor to see what it acts on». La ayuda de las celdas de grupo, coeficiente, símbolo y valor de cada fila es su texto; la de «×»/«÷» sigue siendo la suya. | El texto también en la celda de «×»/«÷»: taparía su ayuda, que es de la 016 y no depende del programa. | RF-34, RF-36 |
| **En `retranslate` se vuelven a llamar las funciones** (lo hace ya `_fill`, que rellena las celdas y su ayuda) y se rehace la línea de la fila elegida. Una función que falla, falla: es un error del programa y se ve en sus tests. | Atrapar la excepción y enseñar nada: escondería el error. | RF-35 |
| **Textos nuevos** en `ui/i18n/es_editors.py`: «Choose a partial factor to see what it acts on» → «Elige un coeficiente para ver a qué se aplica». Los textos de cada coeficiente son del programa. | — | regla 2 |

Capas: solo `ui/editors/standards.py`, `ui/editors/bolts.py` y la traducción; el núcleo no cambia por esta parte.

Tests (primero), en `test_ui_editors_standards.py` y `test_ui_editors_bolts.py`:

- Sin `factor_uses`: la tabla, el editor y los dos diálogos como antes (no hay línea visible; las celdas sin
  ayuda salvo «×»/«÷»), RF-36.
- Con textos: la ayuda de cada fila es su texto; al elegir una fila la línea dice el suyo; una clave sin
  texto deja la fila sin ayuda y la línea vacía; sin fila, el texto de «elige» (RF-34, RF-36).
- Idioma: una función que devuelve según el idioma activo; al cambiarlo la línea y las ayudas cambian (RF-35).
- Bulones: la pestaña de coeficientes con las tres filas de anclajes y su línea.
- Ancho: el diálogo de normas, con textos tan largos como el más largo del borrador de OGR SupraBlock
  (R01-20_plan.md) en los dos idiomas, mide lo mismo de ancho que sin ellos y cabe en 1366 × 768 (con la letra
  de Windows, como el test de RF-31).
- `test_ui_texts.py`: el censo de textos sin traducción sigue vacío.

Validación: sin fórmulas; contra la propia spec (RF-34 a RF-36) y la guía de interfaz (se lee entero en los dos
idiomas a 1366 × 768, temas claro y oscuro). Captura de los dos diálogos con textos en el scratchpad para la
revisión de la propietaria.

Versión: las dos partes (009 y 016) van juntas en la `v0.1.17`, compatible; después, el aviso a OGR SupraBlock
(y copia a OGR InfraBlock) en `../../Promps/`.
