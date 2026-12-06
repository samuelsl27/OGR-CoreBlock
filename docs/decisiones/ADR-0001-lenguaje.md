# ADR-0001 — Lenguaje de los programas de bloques

- **Estado:** **ACEPTADA** (2026-12-06, propietaria): **opción A, todo Python**.
  El paso a la opción B solo se reabre con medidas, por el procedimiento de
  «Cómo se reabre» (abajo); no hay spec planificada para ello.
- **Afecta a:** OGR-CoreBlock, OGR-InfraBlock y OGR-SupraBlock.
- **Pregunta de la propietaria (2026-12-06):** cuánto costaría hacer los
  programas en Rust, en todo o en parte, y qué se ganaría.

## Contexto

Los programas de la suite están en Python (PySide6, NumPy, SciPy). OGR FEM2D
lleva en Rust (PyO3 + maturin) solo su núcleo numérico, tras una prueba de
concepto con criterios fijados antes de medir (su ADR-0001: Rust al menos ×10
más rápido que NumPy vectorizado en la integración constitutiva; salió ≈ ×9.6
y se aceptó).

Medidas de la suite el 2026-12-06:

| Programa | Código | Reparto |
|---|---|---|
| OGR FEM2D | 54 000 líneas de Python (con tests), 1 884 de Rust | Rust ≈ 3 %: leyes constitutivas, matrices dispersas, ensamblado del triángulo. Motor Python 19 %, interfaz 34 % |
| OGR Data | 19 900 líneas de Python | Cálculo 38 %, interfaz 46 %, API y MCP 10 % |

La mayor parte del trabajo de un programa de la suite no es cálculo: es
interfaz, modelo, ficheros, informe y API.

### Carga de cálculo de los programas de bloques

| Cálculo | Coste por caso | Cuántas veces |
|---|---|---|
| Cuña, plana o vuelco determinista | microsegundos (intersección de planos, volumen, áreas, FS vectorial) | una por combinación de juntas |
| Probabilístico | geometría y FS de cada bloque, con recorte de poliedros (grieta, berma, excavación, persistencia) | 1 000–10 000 muestras × bloques |
| Analizador de orientación del túnel | 8 cuñas por combinación | 37 × 10 orientaciones × combinaciones de juntas |
| Diseño de banco y persistencia | muestreo por celdas | ángulos × celdas × muestras |
| Tensiones de la sección (elementos de contorno 2D) | sistema denso de ~200 incógnitas | una por geometría |

Lo caro son los **bucles repetidos con geometría ramificada** (recortes de
poliedros con casos especiales), que vectorizan mal en NumPy.

## Opciones

| Opción | Coste relativo estimado | Gana | Pierde |
|---|---|---|---|
| **A. Todo Python** (PySide6, NumPy, VTK) | 1,0 | La pila de la suite: OGR-GUI, la estética de OGR Slip2D, `tr()`, servidor MCP, runner de tests; iteración rápida con agentes | Probabilístico y barridos en segundos y no en décimas |
| **B. Python + núcleo Rust en OGR-CoreBlock** (PyO3 + maturin, como OGR FEM2D) | ≈ 1,15–1,25 | ×10–100 en los bucles repetidos; la implementación Python queda como oráculo | Núcleo escrito dos veces, cadena cargo + MSVC + maturin, ruedas para tres sistemas en la CI |
| **C. Todo Rust** (interfaz con Slint, egui o cxx-qt; 3D con wgpu) | ≈ 2–2,5 | Un ejecutable pequeño (~30 MB frente a ~300–500 MB congelado con Qt y VTK), arranque inmediato, seguridad de memoria en todo | Rompe con la suite: sin OGR-GUI, sin VTK, sin SciPy, sin el SDK MCP de Python; otra estética; iteración más lenta (compilación) y menos legible para un ingeniero |

Los costes son estimaciones de orden de magnitud a partir del reparto medido
de arriba, no medidas: la interfaz (≈ 45 % del código) es lo que más encarece
la opción C.

## Decisión

**Opción A: todo Python** (aceptada por la propietaria el 2026-12-06). El
cálculo se escribe en Python puro (legible, citado) y en NumPy vectorizado
donde se pueda.

La opción C se descarta: la velocidad que aporta solo se necesita en unos
pocos bucles, y rompe la unidad de la suite.

## Cómo se reabre (opción B)

Solo si un cálculo medido resulta demasiado lento para el uso (probabilístico
de 10 000 muestras, barrido de orientaciones del túnel, diseño de banco):

1. Se escribe una spec de prueba de concepto con criterios fijados **antes**
   de medir, como hizo OGR FEM2D: casos de taludes y de túneles de las
   referencias privadas, en Python de referencia, NumPy vectorizado y Rust.
2. Si Rust gana al menos ×10 a NumPy vectorizado, el núcleo de bloques pasa a
   Rust (PyO3 + maturin) con su propio ADR, frontera de una llamada por lote de
   muestras y la implementación Python como oráculo de sus tests.

## Consecuencias

- Un solo lenguaje mientras no se demuestre lo contrario; mismas herramientas
  que OGR Data y OGR Slip2D.
- La interfaz pública del núcleo se diseña desde el principio para lotes
  (arrays de muestras), para que cambiar el lenguaje por dentro no cambie a los
  programas.
