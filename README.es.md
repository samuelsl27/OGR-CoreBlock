<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

<div align="center">

# OGR CoreBlock

### parte de la suite **OpenGeoRock**

**Software geotécnico de código abierto, construido a la vista.**

El núcleo compartido de los programas de bloques de roca de la suite. Reúne
todo lo que es igual en un talud rocoso y alrededor de un túnel:
orientaciones y estereográficas, teoría de bloques, resistencia de juntas,
equilibrio límite de bloque rígido, agua, sostenimiento, normas de diseño y
análisis probabilístico, además de las piezas de interfaz que comparten los
dos programas. En Python, legible, probado y libre.

[![versión](https://img.shields.io/badge/versi%C3%B3n-v0.1.7-blue)](#instalar)
[![tests](https://img.shields.io/badge/tests-1202-brightgreen)](#tests)
[![specs](https://img.shields.io/badge/specs-17%20de%2017%20hechas-blue)](#cómo-se-construye)
[![licencia](https://img.shields.io/badge/licencia-AGPL--3.0--or--later-blue)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.13-informational)](#instalar)

[English](README.md) · **Español**

[opengeorock.org](https://opengeorock.org) ·
[Qué es](#qué-es) ·
[Qué incluye](#qué-incluye) ·
[Validación](#validación) ·
[Instalar](#instalar) ·
[Uso](#uso-desde-python) ·
[Licencia](#licencia)

<img src="docs/images/stereonet-es.png" alt="El widget común de estereográfica: dos familias de juntas con sus círculos máximos, sus polos y muestras de Fisher, el talud y la cara superior, la intersección de las juntas y un cono de fricción de 30 grados, con la tabla de la leyenda al lado" width="720">

</div>

---

## Por qué existe

Casi todos los programas de los que depende un ingeniero geotécnico son
cerrados, caros y opacos: una caja negra en el centro de decisiones sobre
presas, taludes, túneles y cimentaciones. Cuando una cuña sale con un factor
de seguridad de 1,3, no hay forma de leer *por qué*.

OpenGeoRock rehace esas herramientas a la vista: un núcleo de cálculo en
Python sencillo, una interfaz de escritorio y una batería de tests que
cualquiera puede revisar. Los resultados se pueden comprobar en lugar de
creerlos.

La familia de bloques de roca tiene dos programas: uno de **taludes rocosos**
y otro de **cuñas alrededor de excavaciones subterráneas**. Por debajo
resuelven el mismo problema. Los planos de junta y las caras libres cortan la
roca en bloques convexos. La teoría de bloques dice cuáles pueden moverse
(Goodman y Shi 1985), y el equilibrio límite de bloque rígido dice si lo harán
(Hoek y Bray 1981; Wyllie y Mah 2004). Escribirlo dos veces obligaría a
validarlo dos veces y a corregir cada error dos veces. **OGR CoreBlock** es la
parte que se escribe una sola vez.

---

## Qué es

Una biblioteca de Python (`ogr-coreblock`, que se importa como
`ogr_coreblock`) con tres capas:

| Capa | Instalación | Qué contiene | Depende de |
|---|---|---|---|
| **Núcleo de cálculo** | `ogr-coreblock` | Orientaciones, geometría estereográfica, bloques, resistencia, equilibrio, agua, sostenimiento, normas, estadística, importación de juntas, unidades | NumPy, SciPy |
| **Piezas de interfaz** | `ogr-coreblock[gui]` | Widget de estereográfica, vista 3D de bloques, editores comunes, colores de estado y de bloque, traducciones al español | PySide6, OGR GUI, VTK (pyvista), matplotlib |
| **Automatización** | `ogr-coreblock[mcp]` | Mensajes con código, llamadas por nombre, trabajos largos, el canal con la ventana y el servidor MCP que exponen los programas | el SDK de MCP |

Es una biblioteca, no un programa: no tiene ventana ni archivo de proyecto
propios, y no depende de `ogr-core`. La usan dos programas, y cada uno fija
una etiqueta publicada:

| Programa | Qué analiza | Fija |
|---|---|---|
| **OGR SupraBlock** | Taludes rocosos: rotura plana, en cuña y por vuelco | `v0.1.7` |
| **OGR InfraBlock** | Cuñas alrededor de túneles de eje cualquiera y pozos verticales | `v0.1.7` |

Lo que es de un solo programa se queda en ese programa: la geometría del
talud y las roturas plana y por vuelco (SupraBlock), y la sección de la
excavación, las cuñas de frente y las tensiones in situ (InfraBlock). El
núcleo tiene lo que es común a los dos.

### Principios que sigue el código

- **Todo trabaja por lotes.** Cada cálculo público recibe arrays de N casos y
  devuelve arrays cuya primera dimensión es N. Un bloque y diez mil muestras
  de Monte Carlo usan la misma llamada, y un test comprueba que un lote da,
  caso a caso, lo mismo que los casos uno a uno.
- **Ninguna excepción a mitad de un lote.** Cada resultado lleva `valid` y un
  `code` por caso (planos paralelos, un bloque no acotado, un buzamiento fuera
  de rango…). El lote sigue, y el programa convierte el código en un mensaje
  traducido.
- **Unidades internas, siempre:** m, kN, kPa, kN/m³ y grados. Ningún cálculo
  convierte. Los seis sistemas de unidades de usuario viven aparte, en
  `ogr_coreblock.units`, y los programas convierten en su frontera. Cada
  cálculo público dice sus unidades en su docstring, y un test comprueba que
  están.
- **Ejes:** x Este, y Norte, z arriba. Los planos van en buzamiento /
  dirección de buzamiento y las líneas en trend / plunge, en grados.
- **Cada fórmula cita su fuente** (autor y año) en su docstring.
- **Las capas van en un solo sentido.** Nada fuera de `ogr_coreblock.ui`
  importa Qt ni VTK, y ningún módulo de cálculo importa `units`, la interfaz
  ni la automatización. Lo exige `tests/test_layers.py`.
- **Una interfaz pública estable.** Los 298 nombres públicos (104 de ellos
  cálculos) están declarados en una sola tabla, `ogr_coreblock/public.py`. Un
  cambio incompatible sigue la regla de versiones y se anuncia una versión
  antes en el [`CHANGELOG.md`](CHANGELOG.md).

---

## Qué incluye

### Orientaciones y planos · `ogr_coreblock.orientation`

- Los convenios buzamiento / dirección de buzamiento y trend / plunge,
  normales y polos de planos, vectores de líneas, paso al hemisferio
  inferior, rumbo con la regla de la mano derecha o de la izquierda,
  declinación magnética y diferencias de acimut.
- Ecuación del plano, normal orientada hacia un punto, buzamiento aparente,
  línea de intersección de dos planos, punto común de tres planos, ángulos
  entre planos y líneas, y proyección sobre un plano.
- Ejes locales de una línea, y paso de vectores, puntos, tensores de tensión
  y orientaciones entre ejes locales y globales.

### Proyección estereográfica · `ogr_coreblock.orientation`

- Proyecciones de igual ángulo y de igual área en los dos hemisferios, con sus
  inversas (también fuera del disco).
- Círculos máximos y sus arcos, círculos menores y conos, y conos de fricción
  de polos y de planos.
- Redes polar, ecuatorial y de eje cualquiera, puntos del borde y trazos
  radiales. Las curvas salen como polilíneas de tamaño fijo con NaN entre
  tramos, listas para dibujar.

### Bloques y teoría de bloques · `ogr_coreblock.geometry`

- Poliedros convexos como intersección de semiespacios, y bloques de varias
  partes convexas (una cara entrante). El resultado da vértices, aristas,
  caras, volumen, centro de gravedad, áreas y centros de las caras, y
  persistencia de las juntas.
- Recortes, longitudes de traza, altura de vértice, extensión, ángulos de
  cara y cruces de segmentos (por dónde entra y sale un bulón de un bloque).
- **Teoría de bloques** (Goodman y Shi 1985): códigos de juntas (000–111) y
  sus semiespacios, pirámides de juntas, finitud y removibilidad.
- **Escalado de bloques**: por longitud de traza, persistencia, volumen, peso,
  área expuesta, altura de vértice o longitud. Es exacto por homotecia cuando
  las caras quietas pasan por el centro, y se busca por barrido y bisección
  cuando no; una cuña de encaje se reduce hasta una recta.

### Resistencia al corte de juntas · `ogr_coreblock.strength`

- **Mohr-Coulomb**, **Barton-Bandis** (Barton y Choubey 1977; Barton y Bandis
  1990) y la **curva potencial** (Miller 1988), cada uno con un ángulo de
  **ondulación** opcional. Un mismo lote puede mezclar modelos.
- Resistencia al corte τ(σn), fuerza resistente y de tracción de una cara en
  contacto, cohesión y fricción instantáneas, la curva τ–σn, y una tabla de
  modelos, parámetros, rangos y valores por defecto de la que salen los
  editores.

### Equilibrio límite de bloque rígido · `ogr_coreblock.mechanics`

- Modo y dirección de movimiento de un bloque de m caras (Goodman y Shi 1985,
  cap. 9): cae, se levanta, desliza sobre una cara o por la intersección de
  dos, o es estable.
- Fuerzas normales (Hoek y Bray 1981). Tres factores de seguridad: sin
  sostenimiento, con sostenimiento y de caída. El programa recibe el mayor y
  cuál gobierna; un bloque estable tiene FS infinito.
- Fuerzas activas y pasivas, sismo pseudoestático como vector o en la
  dirección de deslizamiento, coeficientes parciales sobre la resistencia de
  cada cara, la **presión de sostenimiento necesaria** para un factor de
  seguridad de diseño, y un filtro de modos de rotura.

### Presiones de agua · `ogr_coreblock.water`

- Presión desde un nivel freático con el factor Hu, desde una superficie de
  agua, o lineal entre puntos.
- La fuerza exacta del agua sobre un polígono plano convexo a partir de la
  presión en sus vértices, recortada en la presión nula (sin succión), o por
  subdivisión para cualquier función de presión. El resultado da el centro de
  presiones, el área mojada, las presiones media y máxima, y los polígonos de
  las caras de un bloque.

### Sostenimiento · `ogr_coreblock.support`

- **Siete tipos de bulón**: fuerza simple, de anclaje mecánico, barra
  cementada, cable, split set, swellex y de usuario, cada uno con sus
  parámetros y valores por defecto.
- Cómo cruza un bulón su bloque (longitudes dentro y anclada, o por qué no
  actúa), su diagrama de fuerza y su capacidad a tracción, los modos de
  deformación de Windsor (1996), la eficiencia coseno, lineal o binaria, la
  fuerza que aplica, su modo de fallo, y las sumas activa y pasiva para el
  equilibrio.
- **Gunita** (capacidad a corte y peso) y **presiones de sostenimiento** con
  dirección.

### Normas de diseño · `ogr_coreblock.design`

- Quince coeficientes parciales con su símbolo, su grupo y su sentido.
- Sin norma, **Eurocódigo 7** DA1-C1, DA1-C2, DA2 y DA3 con los valores del
  anejo A de EN 1997-1, y normas de usuario guardadas en un archivo JSON
  versionado.
- Valores de cálculo, por lotes, de juntas, peso, cargas por su clase, agua,
  sismo, bulones y gunita.

### Distribuciones, muestreo y resultados probabilísticos · `ogr_coreblock.statistics`

- Distribuciones normal, uniforme, triangular, beta, exponencial, lognormal y
  gamma, truncadas, con densidad, función de distribución, inversa, límites
  3σ y el estadístico de Kolmogorov-Smirnov.
- Orientaciones de **Fisher** a partir de K o de una desviación, y buzamiento
  y dirección de buzamiento muestreados por separado.
- Muestreo de **Monte Carlo** o **hipercubo latino** (McKay et al. 1979) con
  semilla fija o del reloj, una secuencia por variable, y correlación de
  rangos (Iman y Conover 1982).
- Resúmenes: estadísticos con los casos infinitamente estables aparte,
  probabilidad de rotura y de deslizamiento, índices de fiabilidad normal y
  lognormal, histogramas, percentiles y mejor ajuste.
- Estadísticas de familias de juntas: media vectorial, K de Fisher, conos de
  confianza y de variabilidad, y pesos de Terzaghi (1965) para una línea o un
  plano de muestreo.

### Importación de juntas · `ogr_coreblock.io`

- Datos de juntas desde los archivos de proyecto de un programa de redes
  estereográficas y desde tablas CSV en inglés o en español, en buzamiento /
  dirección de buzamiento, rumbo con la mano derecha o trend / plunge del
  polo. Lee la declinación, las cantidades, los tramos, las familias con su
  nombre y los planos de usuario, y avisa de cada fila omitida con su línea y
  su motivo.

### Unidades · `ogr_coreblock.units`

- Trece magnitudes y seis sistemas: métrico con MPa, kPa o toneladas, e
  imperial con tons/ft², ksf o psf. Los factores son exactos a partir del pie,
  la libra y la gravedad normal (NIST SP 811).
- Conversión por lotes en los dos sentidos, y una escritura de números igual
  a la de la interfaz de la suite. La tabla está en
  [`docs/unidades.md`](docs/unidades.md).

### Piezas de interfaz · `ogr_coreblock.ui` (extra `[gui]`)

- **Widget de estereográfica**: planos, polos con el color de su familia,
  intersecciones, líneas, conos y nubes de polos. Tiene rejillas polar,
  ecuatorial y personalizada, marca los elementos que rompen y su leyenda se
  puede mover. Los planos se editan arrastrando el polo o el círculo. Exporta
  PNG, SVG y al portapapeles, y cambia de tema y de idioma en vivo.
- **Vista 3D de bloques**: bloques con las caras del color de su junta,
  superficies de contexto translúcidas, bulones, flechas y campos escalares.
  Muestra planta, alzado, perfil y perspectiva, o las cuatro a la vez, con
  cubo de vista y flecha del norte. Los bloques se separan, se arrastran y se
  eligen. Las asas mueven los extremos de los bulones, las reglas miden las
  vistas ortogonales, y exporta PNG. VTK pinta fuera de pantalla y Qt dibuja
  lo demás.
- **Editores comunes**, cada uno como widget y como diálogo no modal:
  orientaciones de juntas (pegar desde una hoja de cálculo y distribuciones
  por fila), propiedades de junta con su gráfica τ–σn, bulones con su
  diagrama de fuerza, gunita, la distribución de un dato y la norma de diseño.
- Colores de estado y de bloque con contraste ≥ 3:1 (WCAG 2.1) y la paleta de
  Okabe e Ito (2008), que distinguen también los lectores con daltonismo.
  Todo texto visible pasa por `tr()` y tiene su entrada en español.

<div align="center">
<img src="docs/images/wedge-3d-es.png" alt="La vista 3D común: una cuña tetraédrica que sale de un talud de roca translúcido, con el cubo de vista, la flecha del norte y los ejes" width="720">
<br>
<img src="docs/images/joint-properties-es.png" alt="El editor común de propiedades de junta: una junta de Barton-Bandis con JRC 10, JCS 30000 kPa, fricción residual de 30 grados y 5 grados de ondulación, y su gráfica de resistencia al corte frente a tensión normal" width="720">
</div>

### Automatización · `ogr_coreblock.automation` (extra `[mcp]` para el servidor)

Lo que necesitan los programas para que un agente de IA, un script o un lote
los manejen:

- mensajes con un código, una plantilla en inglés y su traducción;
- el catálogo que declara cada programa, y llamadas a sus operaciones por
  nombre con los argumentos comprobados;
- trabajos largos con una espera corta, cancelación y los 50 últimos
  terminados;
- un canal local entre la ventana abierta y el servidor MCP (tubería o socket
  con clave);
- un servidor MCP que crea una herramienta por operación, con su esquema, su
  descripción y sus anotaciones, además de `server_info`, `job_*` y la guía
  como recurso.

El lado de la ventana (`ui/agent_bridge.py`) convierte cada cambio de un
agente en un paso que el usuario puede deshacer. Una petición del agente
espera mientras el usuario calcula, y un «cancelar» del agente nunca para un
cálculo que lanzó el usuario. Las operaciones y su catálogo son de cada
programa.

### Herramientas de prueba · `ogr_coreblock.testing`

El runner de tests que comparten los tres repositorios, y dos reglas del
proyecto convertidas en comprobaciones: la cabecera de licencia SPDX en cada
archivo, y que ningún archivo versionado nombre el programa de referencia ni
su empresa. Solo necesita la biblioteca estándar.

---

## Validación

### Cada cálculo contra una referencia externa

Los tests comprueban números contra **casos publicados, soluciones cerradas y
casos de verificación**, nunca contra una instantánea de lo que imprime la
propia biblioteca: una instantánea consagra el error que pueda haber. Donde la
referencia de comportamiento es un programa comercial, sus manuales y
tutoriales se leen pero no se publican ni se nombran (una regla del
proyecto), y las fórmulas se citan por su fuente científica original.

| Área | Referencia | Concordancia |
|---|---|---|
| Orientaciones e intersecciones | Hoek y Bray (1981), apénd. 2; Wyllie y Mah (2004), apénd. III | solución cerrada |
| Proyección estereográfica | ecuaciones de Priest (1985); Brady y Brown (2004) | 1e-12 en el disco |
| Volúmenes y áreas de bloques | sólidos con solución cerrada; la cuña por defecto de un programa de cuñas independiente (8262,8 m³, caras de 1018,1 y 1026,0 m²); Brady y Brown (2004); ejemplos resueltos de un manual de teoría de cuñas | ±0,05 en la cuña |
| Resistencia de juntas | Hoek (2007), cap. 4, fig. 9; los 96 casos de Miller (1988) de dos manuales de verificación | como publicados |
| Cuñas simétricas | Kovari y Fritz (1976), solución cerrada | 1e-9 relativo |
| Cuñas T30, castillo de Ankara y Dinar | Kumsar, Aydan y Ulusay (2000): FS 1,6325, 0,7123, 2,0203 | ±0,0001 |
| La misma cuña, su equilibrio | FS 1,751, deslizando por la intersección | ±0,001 |
| Caso de partida subterráneo | seis cuñas: modo, dirección, fuerzas normales y FS de cada una | como impresos |
| Fuerzas de agua | hidrostática con solución cerrada; Hoek (2007), Sau Mau Ping, con y sin grieta de tracción; Wyllie y Mah (2004); 16 FS de un manual de verificación | como publicados |
| Bulones y gunita | los 18 FS de una tabla de verificación; el §7 de un manual de teoría (FS 0,933) | como publicados |
| Eurocódigo 7 | EN 1997-1, anejo A (Frank et al. 2004); seis FS con y sin la norma de un tutorial de diseño | ±0,0001 |
| Distribuciones y muestreo | Hoek (2007), cap. 8 (Sau Mau Ping probabilístico: 1,34, 0,23, 6,4 %); Fisher (1953); McKay et al. (1979); Iman y Conover (1982); Massey (1951) | como publicados |
| Estadísticas de familias | un manual de verificación de redes estereográficas (65,4771 / 111,4391); siete archivos de muestra, 23 familias; Diederichs (1990); Terzaghi (1965) | sexta cifra |
| Unidades | NIST SP 811 (2008); Wyllie y Mah (2004), apénd. IV | factores exactos |
| Escalado de bloques | un bloque plano por defecto (27,67 m, 555,5 m³, 14 443,1 kN); la cuña de un manual de teoría (5,208 m³, 5,103 m²) | como publicados |
| Widget de estereográfica | las funciones de la proyección, ec. 12 de Priest (1985); contraste WCAG 2.1 | 1e-12; ≥ 3:1 |
| Vista 3D | la proyección que pinta VTK | 0,5 px |
| Automatización | las herramientas de los dos programas construidas con el núcleo, frente a las de sus propios servidores | esquemas iguales |

Los tests que leen los archivos de ejemplo de los propios programas de
referencia se omiten, diciendo por qué, donde esos archivos privados no están.
Los números transcritos corren en todas partes.

### Antes de cada versión

Una etiqueta solo se crea después de que **las suites enteras de los dos
programas pasen contra ella**. Cada entrada del [`CHANGELOG.md`](CHANGELOG.md)
dice si la versión es compatible, qué commits de cada programa se probaron, y
qué falló y por qué. La tabla de quién fija qué está en
[`docs/consumidores.md`](docs/consumidores.md), y la lista de publicación en
[`docs/publicar.md`](docs/publicar.md).

### Lo que no hace

Fuera del alcance de la serie 0.x: bloques no convexos, sistemas de bloques
acoplados (DDA, elementos discretos), el análisis tenso-deformacional del
macizo (eso es OGR FEM2D) y todo lo que usa un solo programa.

Como dice la licencia, **no hay garantía**: comprueba los resultados con un
cálculo independiente antes de basar un diseño en ellos. Un proyecto lo firma
una persona, no un programa.

---

## Instalar

Python **3.11 a 3.13**. El núcleo solo necesita NumPy y SciPy. Se instala
desde una etiqueta, nunca desde una rama:

```bash
python -m pip install "ogr-coreblock @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
python -m pip install "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
python -m pip install "ogr-coreblock[gui,mcp] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
```

| Extra | Añade | Para |
|---|---|---|
| — | NumPy, SciPy | todos los cálculos |
| `[gui]` | PySide6, OGR GUI (fijado en `v0.2.11`), pyvista, pyvistaqt, matplotlib | los widgets de `ogr_coreblock.ui` |
| `[mcp]` | el SDK de MCP (`mcp>=2.1,<2.4`, MIT) | el servidor de `ogr_coreblock.automation.mcp` |

Los programas reciben OGR GUI solo a través de este paquete, porque pip no
admite dos referencias git a la misma distribución.

### Desde el código fuente

```bash
git clone https://github.com/samuelsl27/OGR-CoreBlock.git
cd OGR-CoreBlock
python -m venv .venv
.venv/bin/python -m pip install -e ".[gui,mcp]"     # Windows: .venv\Scripts\python
.venv/bin/python tests/_runner.py
```

---

## Uso desde Python

Tres cuñas publicadas (Kumsar, Aydan y Ulusay 2000) en **una sola llamada**:
las normales de sus juntas, la línea de intersección y el equilibrio de cada
una.

```python
import numpy as np
from ogr_coreblock.orientation import plane_normal, intersection_line
from ogr_coreblock.strength import StrengthModel
from ogr_coreblock.mechanics import FailureMode, block_equilibrium

# buzamiento / dirección de buzamiento de las dos juntas de cada cuña, y su fricción
dip = np.array([[50.0, 50.0], [45.0, 70.0], [75.0, 75.0]])
dip_direction = np.array([[119.0, 241.0], [195.0, 105.0], [33.5, 248.0]])
friction = np.array([35.0, 30.0, 40.8])

up = plane_normal(dip.ravel(), dip_direction.ravel()).vector.reshape(3, 2, 3)
line = intersection_line(up[:, 0], up[:, 1])
params = np.zeros((3, 2, 4))
params[:, :, 1] = friction[:, None]                 # Mohr-Coulomb: c, φ, σt

result = block_equilibrium(-up, np.ones((3, 2)), StrengthModel.MOHR_COULOMB, params,
                           waviness=0.0, weight=np.full(3, 1000.0))
for k in range(3):
    print(f"line {line.trend[k]:6.1f}/{line.plunge[k]:4.1f}   "
          f"{FailureMode(result.mode[k]).name:<12} FS {result.fs[k]:.4f}")
```

```text
line  180.0/30.0   SLIDING_TWO  FS 1.6325
line  175.0/43.2   SLIDING_TWO  FS 0.7123
line  320.8/47.9   SLIDING_TWO  FS 2.0203
```

Son los tres valores publicados. La misma llamada con N = 10 000 filas es un
análisis probabilístico: las orientaciones se sortean con
`fisher_orientations`, la resistencia con `Sampling`, y los factores de
seguridad se resumen con `fs_statistics`.

Cada función pública documenta su fórmula, su fuente, sus argumentos y sus
unidades:

```python
help(block_equilibrium)
```

---

## Tests

```bash
python tests/_runner.py                  # toda la suite: la puerta de cada tarea
python tests/_runner.py --serial         # en serie, en un solo proceso
python tests/_runner.py --parallel       # en paralelo aunque toque la serie
python tests/_runner.py -j 8             # en paralelo con 8 procesos
python tests/_runner.py --skip-timed     # sin los tests de tiempos (la integración continua)
```

- **Runner propio** (`ogr_coreblock.testing.runner`, el mismo que usan OGR
  SupraBlock y OGR InfraBlock): **no hace falta pytest**. Los archivos de test
  son `tests/test_<área>.py` con funciones `test_*` sin argumentos.
- Corre en paralelo por defecto, un proceso por archivo, con la mitad de los
  procesadores lógicos menos lo que ya esté ocupado. Cada 100 commits corre
  en serie él solo.
- Cada corrida empieza con una línea `tree:` y **se niega** (código 2) si el
  paquete no resuelve en este árbol.
- Qt corre fuera de pantalla. Las preferencias van a una carpeta temporal por
  proceso, las ventanas de cada test se destruyen y todo diálogo modal falla
  en vez de esperar. Cada test restaura lo que cambia.
- Los tests de interfaz son `tests/test_ui_*.py`. Sin el extra `[gui]` se
  omiten, cada uno con su motivo.
- Los tests de tiempos (el «Rendimiento» de cada spec) se declaran en `TIMED`
  y corren al final, solos. La integración continua los omite porque sus
  límites son los del PC de desarrollo.

Además de los números, la suite hace cumplir las reglas del proyecto: las
capas en un solo sentido, que cada cálculo público diga sus unidades, que
cada lote sea igual a sus casos, que todo texto visible esté traducido, la
cabecera SPDX en cada archivo y que nunca se nombren los programas de
referencia.

La **integración continua** corre la suite entera con `[gui,mcp]` en Ubuntu y
Windows con Python 3.11, 3.12 y 3.13 (en macOS con 3.12 solo si se lanza a mano
pidiéndolo), y otra vez el núcleo de cálculo sin extras, para demostrar que se instala y corre sin Qt ni VTK.

En este commit: **1202 tests** en 100 archivos. Sin los 33 de tiempos pasan
1169 y fallan 0 en unos 50 segundos (7 procesos en el PC de desarrollo). El
paquete tiene unas 25 700 líneas y los tests unas 24 100.

---

## Estructura

| Ruta | Contenido |
|---|---|
| `ogr_coreblock/orientation/` | Convenios, normales, intersecciones, ejes locales, proyección estereográfica (specs 002, 003) |
| `ogr_coreblock/geometry/` | Poliedros convexos, recortes, medidas, trazas, códigos de la teoría de bloques (spec 004); escalado de bloques (spec 013) |
| `ogr_coreblock/strength/` | Resistencia al corte de juntas (spec 005) |
| `ogr_coreblock/mechanics/` | Equilibrio de bloque rígido, modos, FS, presión de sostenimiento necesaria (spec 006) |
| `ogr_coreblock/water/` | Presiones y fuerzas de agua sobre una junta (spec 007) |
| `ogr_coreblock/support/` | Bulones, gunita y presión (spec 008) |
| `ogr_coreblock/design/` | Normas de diseño y coeficientes parciales (spec 009) |
| `ogr_coreblock/statistics/` | Distribuciones, muestreo, resultados probabilísticos (spec 010); estadísticas de familias y pesos de Terzaghi (spec 011) |
| `ogr_coreblock/io/` | Importación de juntas (spec 011) |
| `ogr_coreblock/units/` | Unidades de usuario: magnitudes, sistemas, conversión y escritura (spec 012) |
| `ogr_coreblock/automation/` | Mensajes, programas, llamadas, trabajos y el canal con la ventana; el servidor MCP en `automation/mcp/` (spec 017) |
| `ogr_coreblock/testing/` | El runner de tests común, la regla 9 y la cabecera de licencia (spec 001) |
| `ogr_coreblock/ui/` | **Solo con `[gui]`**: `stereonet/` (spec 014), `view3d/` (spec 015), `editors/` (spec 016), `colours.py`, `i18n/`, `agent_bridge.py` (spec 017) |
| `ogr_coreblock/public.py` | La tabla de la interfaz pública |
| `tests/` | `test_<área>.py` y la entrada del runner, `_runner.py` |
| `docs/` | Decisiones (ADR), consumidores, lista de publicación, tabla de unidades |
| `spec/` | Constitución y especificaciones; las terminadas, en `spec/completed/` |

---

## Cómo se construye

Desarrollo guiado por especificaciones
([hello-sdd](https://github.com/mouredev/hello-sdd)), como el resto de la
suite. Cada funcionalidad es una especificación escrita con requisitos en
forma EARS; después, un plan, tareas pequeñas con los tests primero y un
informe de validación que lleva cada requisito a su test. Cada fase espera la
aprobación de la propietaria. Un programa que necesita algo del núcleo lo
pide por escrito; nunca edita ni copia su código.

| Spec | Qué | Hecha |
|---|---|---|
| 001 | Esqueleto, runner de tests y reglas | 2026-12-06 |
| 002 | Orientaciones y planos | 2026-12-06 |
| 003 | Proyección estereográfica (geometría) | 2026-12-06 |
| 004 | Poliedros convexos y teoría de bloques | 2026-12-06 |
| 005 | Resistencia de juntas | 2026-12-07 |
| 006 | Equilibrio de bloque rígido | 2026-12-07 |
| 007 | Presiones de agua sobre una junta | 2026-12-07 |
| 008 | Sostenimiento: bulones, gunita y presión | 2026-12-07 |
| 009 | Normas de diseño y coeficientes parciales | 2026-12-07 |
| 010 | Distribuciones, muestreo y resultados probabilísticos | 2026-12-07 |
| 011 | Importación de juntas | 2026-12-07 |
| 012 | Unidades | 2026-12-07 |
| 013 | Escalado de bloques | 2026-12-07 |
| 014 | Widget de estereográfica | 2026-12-07 |
| 015 | Vista 3D de bloques | 2026-12-07 |
| 016 | Editores comunes (a: orientaciones y juntas; b: bulones y gunita; c: distribuciones y normas) | 2026-12-08 |
| 017 | Automatización común: mensajes, llamadas, trabajos, canal con la ventana y servidor MCP | 2026-12-14 |

Las especificaciones están en [`spec/completed/`](spec/completed/), y el
[`CHANGELOG.md`](CHANGELOG.md) recoge cada versión desde la `v0.1.0`
(2026-12-07) hasta la `v0.1.7` (2026-12-14).

---

## La suite

OGR CoreBlock pertenece a la familia **Block** de OpenGeoRock:

| Programa | Qué hace |
|---|---|
| **OGR CoreBlock** | Núcleo compartido de los programas de bloques de roca |
| OGR SupraBlock | Taludes rocosos: rotura plana, en cuña y por vuelco |
| OGR InfraBlock | Cuñas en excavaciones subterráneas |

El resto de la suite: OGR Slip2D (estabilidad de taludes 2D, filtración por
elementos finitos y análisis probabilístico), OGR Data (propiedades de
materiales), OGR FEM2D (elementos finitos elastoplásticos 2D), OGR GUI (la
apariencia común de todas las ventanas), y OGR Slip3D y OGR FEM3D, previstos.

---

## Contribuir

Lee [`AGENTS.md`](AGENTS.md) antes de cambiar nada. Tiene el stack, los
comandos, «un núcleo y dos programas», las diez reglas, el flujo de trabajo y
lo que no se hace. La constitución está en
[`spec/constitution/`](spec/constitution/). La primera regla es la que más
importa: **el trabajo numérico se valida contra algo externo**, nunca contra
una instantánea de la salida actual. La contribución más valiosa es un caso de
validación: un bloque cuyo factor de seguridad conozcas por una publicación,
otro programa o un cálculo a mano.

El código asistido por IA se acepta con el mismo criterio que todo lo demás:
si no puedes explicar por qué está una línea, no la envíes.

---

## Licencia

**GNU Affero General Public License v3.0 o posterior** (AGPL-3.0-or-later). El
texto completo está en [`LICENSE`](LICENSE).

En la práctica:

- Puedes usar OGR CoreBlock libremente, **también para trabajos profesionales
  de ingeniería**, y facturar ese trabajo sin pagar ni publicar nada.
- Si lo **modificas** y dejas que otros usen tu versión **a distancia por una
  red** (un servicio web o SaaS), debes ofrecerles el código fuente de tu
  versión.
- Un programa que lo incluye y se distribuye queda bajo la misma licencia.
- **No hay garantía de ningún tipo.** Los resultados se deben comprobar con
  cálculos independientes antes de basar nada en ellos.

Cada archivo Python lleva su identificador SPDX, y un test falla si falta
alguno.

---

## Equipo

**Samuel Sáez López**: autor, titular del copyright y mantenedor. Ingeniero de
minas y doctorando en la **Universidad Politécnica de Cartagena (UPCT)**, en
el programa *Tecnología y Modelización en Ingeniería Civil, Minera y
Ambiental*.

**Prof. Emilio Trigueros Tornero**: director académico de la investigación
doctoral en la UPCT y colaborador en la dirección científica del proyecto.

Colaboradores: **Universidad Politécnica de Cartagena** (marco académico) e
**IMGA S.L.P.**, Ingeniería Minera, Geológica y Ambiental (colaborador
profesional).

---

## Cómo citarlo

```bibtex
@software{ogr_coreblock,
  author  = {Sáez López, Samuel},
  title   = {{OGR CoreBlock}: open-source shared core for rock-block stability
             analysis ({OpenGeoRock} suite)},
  year    = {2026},
  version = {0.1.7},
  url     = {https://github.com/samuelsl27/OGR-CoreBlock},
  note    = {Universidad Politécnica de Cartagena. AGPL-3.0-or-later}
}
```

---

<div align="center">

**[opengeorock.org](https://opengeorock.org)**

© 2026 Samuel Sáez López, Universidad Politécnica de Cartagena ·
AGPL-3.0-or-later

</div>
