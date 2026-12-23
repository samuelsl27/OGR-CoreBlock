# OGR CoreBlock

Núcleo compartido de los programas de **bloques rígidos de roca** de la suite
OpenGeoRock: orientaciones y planos, proyección estereográfica, poliedros
convexos y teoría de bloques, resistencia de juntas, equilibrio de bloque
rígido, presiones de agua, sostenimiento, normas de diseño, distribuciones y
muestreo, importación de juntas, unidades y escalado de bloques; y, aparte, las
piezas de interfaz que comparten sus programas (estereográfica, vista 3D,
editores).

Lo usan **OGR SupraBlock** (taludes rocosos: rotura plana, en cuña y por
vuelco) y **OGR InfraBlock** (cuñas en excavaciones subterráneas). Paquete
instalable `ogr-coreblock`, paquete de importación `ogr_coreblock`. Es
**independiente de `ogr-core`** (decisión de la propietaria, 2026-12-06,
`spec/constitution/tech-stack.md`).

Autor y titular del copyright: Samuel Sáez López (UPCT). Licencia
AGPL-3.0-or-later.

> Este archivo es el **contrato de trabajo** con cualquier agente de IA. Se lee
> antes de cada acción, junto con la constitución (`spec/constitution/`) y la
> spec activa. Si algo aquí contradice lo que parece razonable, gana este
> archivo — y si de verdad está mal, dilo antes de saltártelo.

---

## Stack

- **Lenguaje**: Python 3.11+, todo Python (`docs/decisiones/ADR-0001-lenguaje.md`).
- **Numérico**: NumPy, SciPy. La interfaz pública trabaja **por lotes** (arrays
  de muestras): el probabilístico se vectoriza.
- **Interfaz (extra `[gui]`)**: PySide6 (Qt 6) sobre `ogr-gui` (`ogr_ui`), 3D con
  VTK por pyvista/pyvistaqt.
- **Automatización (extra `[mcp]`)**: el SDK de MCP 2.x para el servidor MCP
  de los programas (spec 017).
- **Tests**: runner propio `tests/_runner.py` (spec 001), sin pytest.

## Comandos

Todo con el intérprete del `.venv` del repositorio (`.venv\Scripts\python`,
Python 3.12 en el PC de desarrollo; la CI prueba 3.11–3.13).

```bash
python -m pip install -e ".[gui,mcp]"    # instalar en editable, una vez (y tras tocar pyproject.toml)
python tests/_runner.py                  # toda la suite: la puerta de cada tarea
python tests/_runner.py --serial         # en serie, en un solo proceso
python tests/_runner.py --parallel       # en paralelo aunque toque la serie
python tests/_runner.py -j 8             # en paralelo con 8 procesos
python tests/_runner.py --skip-timed     # sin los tests de tiempos (la integración continua)
```

En PowerShell: `.venv\Scripts\python tests\_runner.py`.

El runner es `ogr_coreblock.testing.runner` (spec 001), el mismo que usan
OGR SupraBlock y OGR InfraBlock: `tests/_runner.py` solo dice lo de este
repositorio y llama a `runner.cli`. Cada corrida empieza con una línea `tree:`
y se niega (código 2) si el paquete no resuelve en este árbol. Corre **en paralelo** por defecto, un proceso por
archivo de test, con la mitad de los procesadores lógicos reducida en lo que
el procesador ya esté ocupado, y dice cuántos usa y por qué. Corre **en serie**
él solo cuando han pasado 100 commits desde la última serie sin fallos de este
clon (o no hay ninguna); lo recuerda en la carpeta de git, nunca en el árbol.
Pone `QT_QPA_PLATFORM=offscreen` si no viene dado, lleva las preferencias de
`ogr_ui` a una carpeta temporal por proceso, destruye las ventanas que deja
cada test y hace fallar todo diálogo modal en vez de esperar. Los tests de
interfaz son `tests/test_ui_*.py`: sin el extra `[gui]` se omiten con su
motivo. Un proceso que muere a mitad es un fallo con su último test; uno que
sale mal después de acabar, un aviso. Los tests que miden tiempos (los de
«Rendimiento» de cada spec) se declaran en su archivo en `TIMED = ("test_…",)`
y el runner los corre al final, en un solo proceso y sin nada más en marcha,
en los dos modos; un nombre de `TIMED` que no existe es un fallo.

Tiempos medidos el 2026-12-14 en el PC de desarrollo (1215 tests, con el
extra `[gui,mcp]` y el procesador ocupado al 25–35 % por otros trabajos):
**2 min 08 s en serie** y **1 min 13 s en paralelo** (12 procesos), los 33
tests de tiempos incluidos.

## Estructura

| Ruta | Contenido |
|---|---|
| `ogr_coreblock/orientation/` | Convenios dip/dip direction y trend/plunge, normales, intersecciones, estereografía (spec 002, 003) |
| `ogr_coreblock/geometry/` | Poliedros convexos, recortes, volúmenes, áreas, trazas, códigos de semiespacios (spec 004); escalado de bloques (spec 013) |
| `ogr_coreblock/strength/` | Resistencia de juntas (spec 005) |
| `ogr_coreblock/mechanics/` | Equilibrio de bloque rígido, modos, FS, presión necesaria (spec 006) |
| `ogr_coreblock/water/` | Presiones de agua sobre una junta (spec 007) |
| `ogr_coreblock/support/` | Bulones, gunita, presión (spec 008) |
| `ogr_coreblock/design/` | Normas de diseño y coeficientes parciales (spec 009) |
| `ogr_coreblock/statistics/` | Distribuciones, muestreo, resultados probabilísticos (spec 010); estadísticas de familias de juntas y pesos de Terzaghi (spec 011) |
| `ogr_coreblock/io/` | Importación de juntas (spec 011) |
| `ogr_coreblock/units/` | Unidades de usuario: magnitudes, sistemas, conversión y escritura (spec 012) |
| `ogr_coreblock/testing/` | Lo que comparten las suites de los tres repositorios: el runner, la regla 9 y la cabecera de licencia (spec 001, RF-32 a RF-45); sin Qt |
| `ogr_coreblock/automation/` | La automatización común de los programas (spec 017): mensajes (`messages`), lo que da cada programa (`program`), la llamada por nombre (`calls`), los trabajos (`jobs`) y el canal con la ventana (`bridge`), sin Qt; el servidor MCP (`automation/mcp/`: `server`, `contract`, `cli`), con el extra `[mcp]` |
| `ogr_coreblock/colours.py` | La paleta de los bloques y las propiedades (Okabe e Ito 2008) y los colores de los modos de fallo de un bulón (spec 008), sin Qt, para el núcleo de un programa (spec 016, cambio del 2026-12-15 (2)); `ui/colours.py` da los mismos nombres |
| `ogr_coreblock/processes.py` | El vigilante del padre en los procesos de un grupo de cálculo (`watch_parent`, spec 018): un proceso del grupo termina cuando termina el programa que lo creó; solo biblioteca estándar |
| `ogr_coreblock/ui/` | **Solo con el extra `[gui]`**: estereográfica (`ui/stereonet/`, spec 014), vista 3D (`ui/view3d/`, spec 015), colores de estado y de bloque (`ui/colours.py`), traducciones (`ui/i18n/`); editores comunes (`ui/editors/`, spec 016: orientaciones, propiedades de junta, bulones, gunita, distribución y norma); el lado de la ventana del canal con el servidor MCP (`ui/agent_bridge.py`, spec 017) |
| `tests/` | `test_<área>.py`, funciones `test_*` sin argumentos |
| `docs/decisiones/` | ADR |
| `docs/consumidores.md` | Qué etiqueta fija cada programa |
| `spec/constitution/` | Misión, principios, stack, guía de interfaz y roadmap |
| `spec/features/NNN-nombre/` | Specs en curso: `spec.md`, `plan.md`, `tasks.md`; `000-plantilla/` |
| `spec/completed/NNN-nombre/` | Specs terminadas y validadas |
| `.claude/skills/` | Las fases del flujo SDD como *skills* |

Capas en un solo sentido: **todo `ogr_coreblock` salvo `ui` no importa Qt ni
VTK**, ni sabe de idiomas o unidades de usuario; `ui` importa el núcleo y
`ogr_ui`; el núcleo nunca importa `ui`. Los programas importan los dos. Las
unidades de usuario viven solo en `units` (spec 012), sin Qt, para que los
programas conviertan en su frontera (interfaz, API, MCP): ningún otro módulo
del núcleo lo importa, porque ningún cálculo convierte (`tests/test_layers.py`). La
automatización (spec 017, RF-2) tiene tres partes: `automation` sin extras no
importa Qt, VTK, `ogr_ui`, el SDK de MCP ni pydantic; `automation.mcp` importa
el SDK y no Qt, VTK ni `ogr_ui`; la tercera es `ui/agent_bridge.py`. Ningún
módulo de cálculo importa ninguna de las tres (`tests/test_layers.py`). El
vigilante de los grupos de procesos (`processes`, spec 018, RF-11) importa solo
la biblioteca estándar de Python (`tests/test_layers.py`).

Fuera del repositorio, en la carpeta del contenedor: `../Referencias/`
(material de terceros y la lista privada de la regla 9, spec 001, RF-51: nunca
se publica). Los programas tienen sus propias
`../Referencias/` en `../../InfraBlock/` y `../../SupraBlock/`.

---

## Un núcleo y dos programas

Las mismas reglas que OGR-Core con OGR Slip2D y OGR FEM2D, a escala de Block:

1. **El código de `ogr_coreblock` se cambia solo aquí.** Un programa que
   necesita algo del núcleo lo pide por escrito (un prompt en la carpeta de
   prompts de Block); no lo edita ni lo copia.
2. **Una sola rama `main`, siempre publicable, con etiquetas de versión.** Cada
   cambio en una rama corta con su PR.
3. **Cada programa fija una etiqueta** (`ogr-coreblock @ git+…@vX.Y.Z`) y la sube
   a propósito, en un commit propio. Nunca una rama.
4. **Antes de etiquetar una versión, la suite entera de los dos programas pasa
   contra ella** (cuando existan). La tabla de quién fija qué está en
   `docs/consumidores.md`.
5. Versiones: `X.Y.Z` en el commit etiquetado; mientras la serie sea 0.x, un
   cambio incompatible sube el segundo número y se anuncia una versión antes.

---

## Flujo SDD

Metodología [hello-sdd](https://github.com/mouredev/hello-sdd), como el resto
de la suite. Cada paso deja su artefacto en el repo y **termina esperando la
aprobación explícita de la propietaria**.

| # | Fase | Artefacto | Skill | Regla clave |
|---|---|---|---|---|
| 0 | Constitución | `spec/constitution/*.md` | — | Cambia poco y solo con OK |
| 1 | Especificación | `spec/features/NNN-x/spec.md` | `/sdd-spec` | Qué y por qué; RF en EARS; sin código ni stack |
| 2 | Clarificación | Lista de dudas, luego `spec.md` corregido | `/sdd-clarify` | Solo detecta |
| 3 | Plan | `plan.md` | `/sdd-plan` | Sin código; cada decisión con su alternativa descartada y sus RF |
| 4 | Tareas | `tasks.md` | `/sdd-tasks` | ≤ 30 min, en orden, con RF y «Hecho cuando» |
| 5 | Implementación | Código + tests | `/sdd-implement Tn` | **Una tarea**, tests primero, suite en verde, marcar `[x]` y **parar** |
| 6 | Validación | Informe RF → test → resultado | `/sdd-validate` | Veredicto con evidencia; si queda completa, a `spec/completed/` |
| 7 | Cambio | Diff de `spec.md` | `/sdd-spec` | **Primero la spec**, luego el código |

`/ux-review` revisa una pieza de `ui` contra la guía de interfaz.

Al empezar una feature, actualiza `spec/constitution/roadmap.md`; al
terminarla, márcala hecha allí. La numeración es una sola para
`spec/features/` y `spec/completed/`; el código cita las specs por número.

---

## Reglas

Las de la suite (salen de OGR Slip2D, cada una de un problema real),
adaptadas a una biblioteca.

### 1. El trabajo numérico se valida contra algo EXTERNO

Una fórmula necesita un valor de referencia: un caso publicado (Hoek y Bray
1981, Wyllie y Mah 2004, Goodman y Shi 1985…), una solución cerrada, un caso de
verificación o un programa de referencia con su captura en `../Referencias/`
(que no se nombra, regla 9). **Nunca** una instantánea de lo que el código
imprime hoy: consagra el bug. Si no hay referencia, se dice en la spec y en el
test.

### 2. Todo texto visible de `ui` pasa por `tr()` de `ogr_ui`

Con su traducción al español. El núcleo no tiene textos de interfaz: devuelve
códigos (modo de rotura, motivo de invalidez) que la interfaz traduce.

### 3. La interfaz pública es estable y por lotes

Toda función pública acepta y devuelve arrays (un bloque o N muestras con la
misma llamada), con unidades internas (kN, kPa, m, grados) documentadas. La
excepción es `ogr_coreblock.testing`: herramientas de prueba para los
repositorios de Block, estables pero no de cálculo ni por lotes (spec 001,
RF-45); y la automatización común de los programas (mensajes, llamadas,
trabajos, canal con la ventana y servidor MCP), estable pero tampoco de
cálculo (spec 017, RF-3); y el vigilante de los procesos de un grupo de
cálculo (`ogr_coreblock.processes`, spec 018), igual. Y una de cálculo:
`ogr_coreblock.strength.JointStrength` (spec 005, RF-20), una propiedad de
junta evaluada valor a valor con números sueltos, para lo que no puede ir por
lotes (el vuelco); da los mismos valores que las funciones por lotes y sus
tests lo comprueban punto a punto. Un
cambio incompatible sigue la regla 5 de «Un núcleo y dos programas».

### 4. Cabecera de licencia

```python
# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
```

como las dos primeras líneas de todo archivo Python y de todo YAML de la
integración continua (`.github/`). Lo comprueba `tests/test_license.py`
(spec 001, RF-23).

### 5. Los tests no filtran estado

Lo que un test cambia (semilla, caché, ajustes), lo restaura.

### 6. Las anomalías se reportan ANTES de corregirlas

Si algo parece incorrecto, dilo con la evidencia antes de cambiarlo.

### 7. Ningún parámetro puede no hacer nada

Si añades una opción, añade el test que demuestra que **mueve el número**.

### 8. Las piezas de `ui` cumplen la guía de interfaz

[`spec/constitution/guia-de-interfaz.md`](spec/constitution/guia-de-interfaz.md)
y la base común de OGR-GUI. Toda spec de `ui` marca su lista al validar.

### 9. Ninguna referencia a la empresa del programa de referencia ni a sus productos

Regla de la propietaria (2026-11-24), igual que en OGR Data. Ni la empresa ni
sus programas se nombran en el código, los comentarios, la interfaz, los datos
que se distribuyen, los tests, las specs ni la documentación del repositorio.
Sus manuales se pueden **leer** en `../Referencias/` para entender qué hace una
función, pero **no se citan**: las fórmulas se citan por su fuente científica
original. Donde haga falta, «el programa de referencia». Lo comprobará un test
sobre todo archivo versionado (spec 001).

Las palabras ordinarias de la geotecnia que coinciden con el nombre de un
programa («dip», «dips», «slide», «sliding»…) están permitidas en cualquier
forma (decisión de la propietaria del 2026-12-06): la regla prohíbe los
nombres de la empresa y de sus programas como nombres propios y sus
extensiones de fichero.

### 10. Las dependencias de una spec se comprueban antes de cada fase

Regla de la propietaria (2026-12-06). Cada spec tiene una sección
«Dependencias» con las specs que necesita, si cada una es **dura** o
**blanda** y cuándo cuenta como hecha. Antes de **cualquier** fase del flujo
SDD de esa spec (clarificación, plan, tareas, implementación, validación):

1. Se comprueba cada dependencia **dura**:
   - su carpeta está en `spec/completed/` y `spec/constitution/roadmap.md`
     la marca «Hecho» (las partes a, b y c de la 016 cuentan por separado);
   - si es una pieza de `ui` que necesita algo nuevo de OGR-GUI, la etiqueta de
     `ogr-gui` que fija el extra `[gui]` ya lo incluye.
2. Si falta alguna dura, **no se empieza**: se avisa a la propietaria con la
   lista de lo que falta (spec, repositorio y qué le falta para contar como
   hecha). Solo ella puede decidir seguir igualmente; si lo decide, se apunta
   en la sección «Dependencias» con la fecha.
3. Una **blanda** no bloquea: se sigue sin ella y el plan dice cómo se
   conecta cuando llegue.
4. **Antes del plan, la spec se reevalúa** con `/sdd-clarify` contra el código
   y las specs de las que depende tal como están ese día: el software avanza y
   lo que se escribió en borrador puede haber quedado atrás (nombres,
   unidades, interfaces, decisiones nuevas). La fecha queda en la línea
   «Última reevaluación» de su sección «Dependencias». Si después cambia
   alguna dependencia (se termina, se modifica o sale una etiqueta nueva del
   núcleo), se reevalúa otra vez antes de seguir.

El mapa de todas las dependencias está en el roadmap de Block
(`../../00_ROADMAP.md` desde la carpeta del repositorio; no se versiona). Si
no coincide con la sección «Dependencias» de una spec, se avisa antes de
seguir.

---

## Forma de trabajar

- **Antes de una tarea no trivial, propón un plan y espera el OK.**
- **Una tarea a la vez.** Al terminar, di qué cambiaste y qué probaste.
- **Si no estás seguro al 80 %, pregunta. No inventes**, sobre todo en
  fórmulas: una ecuación plausible pero incorrecta es el peor resultado
  posible, porque parece que funciona.
- **Sé escéptico con lo que te piden.** Si algo huele mal, dilo.
- Commit y push solo cuando la propietaria lo pida.

## Al terminar cualquier tarea

1. Ejecuta la suite entera y confirma `Failed: 0`.
2. Marca la tarea `[x]` en su `tasks.md`.
3. Di qué RF cubre, qué probaste y qué falta por probar.
4. Para. No empieces la siguiente.

## No hagas

- **No implementes nada que no esté en una spec aprobada.**
- **No instales dependencias sin preguntar**, y comprueba que su licencia es
  compatible con AGPL.
- **No uses `pytest`**.
- **No importes Qt ni VTK fuera de `ogr_coreblock/ui/`.**
- **No abras diálogos modales en código que ejecute un test.**
- **No toques los tests de validación** para hacer pasar un cambio.
- **No añadas telemetría ni llamadas de red.**
- **No cambies `LICENSE`** ni las cabeceras SPDX sin pedirlo.
- **No copies texto de manuales comerciales** (`../Referencias/`).

## Convenciones de código

- Comentarios que explican **por qué**, no qué; la spec que motiva un bloque se
  cita (`# spec 006: …`).
- Docstrings en funciones públicas, **con la referencia de toda fórmula**
  (autor y año).
- Nombres en inglés en el código; español solo en `spec/` y en las traducciones.
- Unidades internas: kN, kPa, m, kN/m³, grados. La conversión a la unidad de
  pantalla se hace solo en la interfaz (spec 012).
- Ejes globales: x Este, y Norte, z arriba (spec 002).

---

© 2026 Samuel Sáez López — UPCT — AGPL-3.0-or-later
