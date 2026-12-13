# Stack y convenciones

Decisiones de la propietaria del 2026-12-06 (marcadas «decidido») y
propuestas pendientes de su OK (marcadas «propuesta»).

| Decisión | Estado | Motivo | Alternativa descartada |
|---|---|---|---|
| **Todo Python 3.11+** | decidido (ADR-0001) | La carga de cálculo de bloques cabe en NumPy; la mayor parte del trabajo es interfaz y modelo; misma pila que la suite | Núcleo en Rust (como OGR FEM2D): se reabre solo con medidas (ADR-0001); todo Rust: rompe con la suite |
| **Independiente de `ogr-core`** | decidido | La geometría de bloques es 3D (poliedros y planos) y no comparte nada con la 2D del núcleo; así OGR Slip2D y OGR FEM2D no cargan con la suite de Block al etiquetar su núcleo | Fijar una etiqueta de `ogr-core` para reusar unidades y distribuciones: obliga a probar cada versión del núcleo contra Block |
| **Apariencia común de OGR-GUI** (`ogr-gui`, `ogr_ui`) | decidido | Una sola apariencia en la suite: temas, `tr()`, diálogos, barra de estado, tareas con progreso | Un `OGR-BlockGUI` aparte: un repositorio más que fijar |
| **Piezas de interfaz de Block en `ogr_coreblock.ui`**, extra `[gui]` | decidido | La estereográfica, la vista 3D y los editores de juntas y bulones son iguales en los dos programas; el núcleo sigue sin Qt | Cada programa los suyos: duplicados |
| **3D con VTK por pyvista y pyvistaqt** | decidido | Estándar del 3D científico, licencias BSD/MIT compatibles con AGPL, transparencias, selección, cortes, exportación; se integra en PySide6 | Qt 3D / Qt Quick 3D: menos apto para datos científicos y con menos soporte en Python |
| **Automatización común en el núcleo** (spec 017): mensajes, llamadas, trabajos y canal sin Qt; generador MCP con el extra `[mcp]`; lado de la ventana con `[gui]` | decidido (2026-12-13) | OGR InfraBlock y OGR SupraBlock la habían escrito dos veces y las copias ya se separaban (principio 4) | Cada programa su copia: dos copias que divergen; en OGR-GUI: no admite `mcp` y OGR Slip2D usa otro canal (TCP local) |
| **NumPy y SciPy** | decidido | Álgebra, muestreo, ajustes de distribución, Kolmogorov-Smirnov | — |
| **Gráficas 2D con matplotlib** embebido | decidido (2026-12-06) | Como OGR Data (decisión de la propietaria del 2026-11-22) | pyqtgraph |
| **Tests con runner propio** `tests/_runner.py`, sin pytest | decidido | Regla de la suite | pytest |
| **Versión por etiquetas `vX.Y.Z`** que fijan los programas | decidido | Como OGR-Core y OGR-GUI | Instalación editable desde el árbol |
| **Licencia AGPL-3.0-or-later** | decidido | Como toda la suite | — |
| **Metodología SDD** (hello-sdd) | decidido | Como toda la suite: constitución, specs con RF en EARS, plan, tareas, una tarea cada vez | — |

## Dependencias

| Paquete | Para qué | Licencia | Dónde |
|---|---|---|---|
| numpy | Cálculo | BSD-3 | núcleo |
| scipy | Estadística, ajustes | BSD-3 | núcleo |
| PySide6 | Interfaz | LGPL-3 | extra `[gui]` |
| ogr-gui | Apariencia común | AGPL-3 | extra `[gui]`, por etiqueta |
| pyvista, pyvistaqt (VTK) | 3D | MIT / BSD-3 | extra `[gui]` |
| matplotlib | Gráficas de los editores | PSF/BSD | extra `[gui]` |
| mcp (2.x, trae pydantic) | Servidor MCP de los programas (spec 017) | MIT (y sus dependencias MIT, BSD, Apache-2.0 o PSF) | extra `[mcp]`, `mcp>=2.1,<3`; instalado en el `.venv` y en la integración continua (2026-12-13) |

## Unidades y ejes

- Internas: kN, kPa, m, kN/m³, grados.
- Por defecto en pantalla, en los dos programas: las mismas, Sistema
  Internacional (decisión de la propietaria del 2026-12-06).
- Ejes globales: x Este, y Norte, z arriba; orientaciones como dip / dip
  direction (planos) y trend / plunge (líneas), en grados desde el Norte en
  sentido horario.

## Separaciones que no deben romperse

- **Núcleo ↔ interfaz**: solo `ogr_coreblock.ui` importa Qt o VTK.
- **Núcleo ↔ programas**: lo propio de un talud o de un túnel no entra aquí.
- **Automatización** (spec 017): su parte sin extras no importa Qt, VTK, `ogr_ui` ni `mcp`;
  `mcp` solo en su parte del extra `[mcp]`; ningún cálculo del núcleo la importa.
