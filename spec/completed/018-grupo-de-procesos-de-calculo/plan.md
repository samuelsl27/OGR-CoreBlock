# Plan 018 — Grupo de procesos de cálculo: el vigilante del programa

> Estado: aprobado por la propietaria (2026-12-14); hecho (2026-12-15). Sin código. Cada apartado dice qué RF cubre.

Comprobación previa (regla 10 de `AGENTS.md`, 2026-12-14):

- **Spec:** aprobada (2026-12-14) y reevaluada el mismo día, con R1 a R14 aprobados.
- **Dependencia dura:** C-001 hecha (`spec/completed/`, «Hecho» en el roadmap). No ha cambiado desde la
  reevaluación.
- **Blandas:** S-012 de OGR SupraBlock e I-012 e I-013 de OGR InfraBlock. Cada programa la conecta cuando
  quiera (apartado «Cómo la adoptan los programas»).

Antes del plan se leyó el código de la biblioteca estándar del que depende el vigilante, en el Python del
`.venv` (3.12): `multiprocessing/spawn.py` (`spawn_main`), `multiprocessing/process.py`
(`_ParentProcess.join`) y `multiprocessing/popen_spawn_posix.py`. De ahí sale el testigo del padre que da
`multiprocessing.parent_process()` con arranque «spawn»:

- **Windows:** un manejador del proceso padre que el hijo abre al arrancar (`OpenProcess` con
  `SYNCHRONIZE`). Se señala cuando el padre termina. Como se abrió mientras el padre vivía, no se confunde
  con otro proceso que reciba después su número.
- **Linux y macOS:** una copia del extremo de lectura de la tubería por la que el padre mandó al hijo sus
  datos de arranque. El extremo de escritura lo tiene solo el padre (se pasa a cada hijo solo lo suyo,
  `spawnv_passfds`) hasta que se libera el objeto de ese proceso. Cuando el padre muere, el hijo lee el
  fin de la tubería.
- `_ParentProcess.join()` espera sobre ese testigo con `multiprocessing.connection.wait`, que suelta el
  GIL y no consume procesador.

Es el mismo mecanismo que la copia de OGR SupraBlock (`ogr_suprablock/core/probabilistic/pool.py`), que
lleva funcionando desde su revisión R01-36.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| **Un módulo nuevo `ogr_coreblock/processes.py`** con una función pública, `watch_parent()`, el nombre que propone el aviso. | Dentro de `ogr_coreblock.statistics`: es cálculo por lotes y su tabla de `public.py` apila ejemplos; el vigilante no calcula. Dentro de `automation`: RF-11 lo saca de allí, y no es automatización. Un subpaquete `parallel/`: para una función sobra; un módulo puede crecer si hace falta. | RF-1, RF-11 |
| **`watch_parent()` sin argumentos y sin resultado**, que vale tal cual como `initializer=` de `ProcessPoolExecutor` y se puede llamar desde el inicializador del programa o desde una tarea. | Una fábrica del grupo: la descartó E1. Un parámetro con el padre que vigilar: el proceso ya lo sabe por la biblioteca, y un dato más sería un parámetro que no hace nada (regla 7). | RF-1, RF-8, RF-12 |
| **El testigo es `multiprocessing.parent_process()`.** Si es `None`, `watch_parent()` vuelve sin hacer nada. | Comparar `os.getppid()` en un bucle: consume procesador, no ve morir al padre en Windows con la misma inmediatez y se confunde si el sistema reutiliza el número. Esperar en la cola de tareas: es justo lo que falla (el hijo tiene también su extremo de escritura). | RF-2, RF-3, RF-9 |
| **Un hilo *daemon* con nombre fijo (`ogr-coreblock-parent-watch`)** que espera `parent.join()` y luego llama a `os._exit(0)`. | Un hilo no *daemon*: impediría el cierre ordenado del proceso (RF-7). `sys.exit` o una excepción en el hilo: solo acaba ese hilo y ejecuta la limpieza de salida, que puede quedarse esperando a la cola o escribir en la salida de error (RF-5). Una señal al proceso: no existe igual en Windows. | RF-2, RF-3, RF-4, RF-5, RF-7 |
| **Código de salida 0.** | Un código propio: no lo lee nadie, porque el padre ya no existe. | RF-5 |
| **Una sola instalación por proceso**: un indicador del módulo protegido por un cerrojo. La segunda llamada vuelve sin hacer nada. | Buscar el hilo por su nombre en `threading.enumerate()`: dos llamadas a la vez desde dos hilos podrían no verse la una a la otra. | RF-10 |
| **El módulo importa solo `multiprocessing`, `os` y `threading`.** `test_layers.py` añade la comprobación: todo import del módulo está en `sys.stdlib_module_names`. | Añadir el módulo a `FORBIDDEN` uno a uno: no dice «solo biblioteca estándar» y deja pasar NumPy. | RF-11 |
| **Lo estable se declara como en la 017** (R4): tabla `STABLE` con `ogr_coreblock.processes: watch_parent()` sin parámetros, comprobada con `stable_problems` de `test_package.py`, y la misma lista en `CHANGELOG.md`. `public.py` no cambia. | Una entrada `type` o `calculation` en `public.py`: su test exige lotes y ejemplos. | RF-1 |
| **Los tests de terminación usan un programa aparte**, `tests/_parent_program.py`, lanzado con el intérprete del `.venv`. Él crea el grupo, hace lo que pida el escenario y deja sus datos en ficheros de una carpeta temporal que le da el test. Su salida estándar y de error van a ficheros de esa carpeta, nunca a tuberías (R8). | Que el test cree el grupo en su propio proceso: no se puede matar al padre sin matar el test, y los procesos del grupo reimportarían el `__main__` del runner. Leer la salida por tuberías: en Linux y macOS los procesos del grupo la heredan, y el test esperaría a que mueran. | RF-2 a RF-8, RF-10, RF-12 |
| **Todos los escenarios, también RF-6 y RF-7, corren en el programa aparte.** El proceso de tests nunca abre un grupo. | RF-6 y RF-7 en el proceso de tests: más rápido, pero un fallo dejaría procesos colgando del proceso de tests y del runner (regla 5). | RF-6, RF-7 |
| **Identidad de los procesos (R1), sin bibliotecas nuevas.** **Windows:** en cuanto el programa aparte da el número de cada proceso, el test abre un manejador con `OpenProcess` (por `ctypes`) y lo guarda. «Terminado» es que `WaitForSingleObject(manejador, 0)` dice señalado. Matar en el control es `TerminateProcess` sobre ese mismo manejador. **Linux y macOS:** cada proceso del grupo, en una tarea, abre un fichero propio de la carpeta temporal y lo bloquea con `fcntl.flock`, y lo mantiene abierto. «Terminado» es que el test puede bloquear ese fichero sin esperar, porque el sistema suelta el bloqueo al salir el proceso. Matar en el control es `os.kill(pid, SIGKILL)` solo si el bloqueo sigue tomado. | `os.kill(pid, 0)`: en Windows termina el proceso en vez de preguntar. Comprobar solo el número de proceso: el sistema lo puede reutilizar. `psutil`: es una dependencia nueva. `_winapi`: es un módulo interno sin documentar. `msvcrt.locking` en Windows: el sistema no promete cuándo suelta el bloqueo de un proceso que muere. | RF-2, RF-3, R1, R7 |
| **Cuándo se mata al padre (R2).** El programa aparte manda tareas cortas hasta que los dos procesos han contestado (cada uno con su fichero de identidad). En los escenarios ocupados (RF-4), manda luego a cada uno una tarea que escribe un fichero «ocupado» y se queda calculando 120 s. Cuando todo está, escribe «listo». El test espera «listo» con un límite de 60 s. | Matar al padre tras un tiempo fijo: en una máquina cargada de la CI, un proceso podría estar todavía arrancando, y el plazo no cuenta el arranque (R2). | RF-2, RF-4, R2 |
| **El reloj de los 5 s (R1)** empieza cuando `Popen.wait()` del programa aparte vuelve: tras `kill()` en RF-2, o tras su propio `os._exit` en RF-3. El test mira cada 50 ms hasta que todos han terminado o pasan 5 s. | Empezar en `kill()`: mezclaría el tiempo del sistema en matar al padre con el del vigilante. | RF-2, RF-3 |
| **Los tests de terminación no van en `TIMED`.** Los 5 s son un límite de corrección, no de rendimiento: el vigilante despierta en milisegundos, con dos o tres órdenes de magnitud de margen. | `TIMED`: la integración continua los saltaría (`--skip-timed`), y la spec exige correrlos en los tres sistemas. | RF-2, RF-3 |
| **El control sin vigilante mata lo que deja (R7)** en un `finally`, por la identidad que guardó. Si a los 5 s no ve vivos sus procesos, el test falla: el test no detecta lo que dice detectar (regla 7). | Dejarlos morir solos: no mueren nunca, que es el fallo. | regla 7, regla 5 |
| **RF-5 se observa igual en los tres sistemas** con un inicializador de test, que también sirve de inicializador «del programa» (RF-8). Hace tres cosas, en este orden: llama a `watch_parent()`, como dice R9; lleva `sys.stderr` y el descriptor 2 del proceso a un fichero propio; registra con `atexit` la escritura de un fichero «limpieza». Tras la muerte del padre, los ficheros de error deben estar vacíos y no debe existir ningún «limpieza». | Mirar la salida de error heredada: en Windows los procesos del grupo no heredan la del padre, y el test sería vacío allí. | RF-5, RF-8 |
| **RF-6 con un cálculo de verdad**: `mechanics.block_equilibrium` (spec 006), con 400 bloques del ejemplo de `public.py` y semilla fija, repartidos en 8 tareas, en un grupo con vigilante y en otro sin él. Se comparan los bytes de cada array del resultado, tarea a tarea y en orden. Cada tarea da su número de proceso: los del grupo con vigilante son, como mucho, los dos del principio, y el grupo no se rompe. | Un cálculo de juguete (sumar números): no muestra que el vigilante no toca un cálculo del núcleo con NumPy. Comparar con el cálculo en serie: RF-6 compara con el mismo reparto sin vigilante, y la igualdad entre serie y lotes ya la prueba `test_package.py`. | RF-6 |
| **RF-7**: en el mismo programa aparte, cada grupo se cierra con `shutdown(wait=True)` y el programa sale normalmente. Sin ningún aviso (`warnings` en modo error) y con los ficheros de error vacíos, con vigilante igual que sin él. Los procesos del grupo han terminado y el programa sale con 0. | Medir el tiempo del cierre: RF-7 no pide tiempos. | RF-7 |

## Capas y archivos

- `ogr_coreblock/processes.py` — nuevo: `watch_parent()`. Solo biblioteca estándar. Docstring con el
  porqué (el fallo de la cola, el testigo en cada sistema), la indicación de R9 (instalarlo lo primero en
  el inicializador del programa) y que solo se garantiza con «spawn» (E2). Sin fórmulas, así que sin
  referencia bibliográfica.
- `tests/_parent_program.py` — nuevo: el programa aparte de los tests. Hace un escenario por argumento:
  `idle`, `busy-exit`, `late`, `control`, `orderly`. Escribe sus datos en la carpeta temporal que se le da.
- `tests/test_processes_end.py` — nuevo: RF-1 a RF-5, RF-8, RF-10, RF-12 y el control.
- `tests/test_processes.py` — nuevo: RF-6, RF-7, RF-9 y la tabla `STABLE`. Va en otro archivo para que el
  runner los reparta en dos procesos.
- `tests/test_layers.py` — un test más: `processes.py` importa solo la biblioteca estándar (RF-11), y el
  mismo test sobre un módulo falso que importa NumPy lo detecta.
- `AGENTS.md` — tabla «Estructura» (fila de `ogr_coreblock/processes.py`), regla 3 (tercera excepción) y
  el párrafo de capas (solo biblioteca estándar).
- `CHANGELOG.md` — «Sin publicar»: la spec 018 y su nombre estable.
- `spec/constitution/roadmap.md` — al empezar, «En curso»; al terminar, «Hecho» con su versión.

**Interfaz pública:** se añade `ogr_coreblock.processes.watch_parent`, estable y fuera de la regla 3. Es
un cambio compatible: sube el tercer número (`v0.1.9`). Nada de lo que ya existe cambia.

## Cómo la adoptan los programas

No los cambia esta spec. Cada uno, en un commit suyo, tras subir a la `v0.1.9`:

- **OGR SupraBlock:** `initializer=watch_parent` en vez de su `_watch_parent`, que borra.
- **OGR InfraBlock:** `watch_parent()` como primera línea de `_start_worker`, en sus dos motores
  (`core/probabilistic/engine.py` y `core/orientation/engine.py`), antes de cargar el proyecto (R9).

Se avisa con un prompt en la carpeta de prompts de Block al publicar la versión, y `docs/consumidores.md`
se actualiza cuando cada programa suba la etiqueta.

## Modelo de datos

Sin cambios: no hay formato de proyecto, intercambio ni tablas.

## Validación numérica

No hay fórmula y no hay referencia externa (R12): el docstring de cada test de terminación lo dice. La
referencia de comportamiento es el código de la biblioteca estándar citado arriba. RF-6 se comprueba sin
tolerancia, por igualdad de bytes.

## Estrategia de tests

- **Núcleo, sin Qt.** Escenarios del programa aparte (dos procesos, «spawn»):

  | Escenario | Cómo muere el padre | Procesos | Vigilante | RF |
  |---|---|---|---|---|
  | `idle` | `kill()` del test | esperando trabajo | `initializer=watch_parent` | RF-1, RF-2 |
  | `busy-exit` | `os._exit(0)` propio tras «listo» | calculando | desde el inicializador de test (stderr y `atexit`) | RF-3, RF-4, RF-5, RF-8 |
  | `late` | `kill()` del test | calculando | instalado dos veces desde una tarea; la tarea cuenta los hilos vigilantes | RF-12, RF-10, RF-4 |
  | `control` | `kill()` del test | calculando | ninguno: a los 5 s siguen vivos, y el test los mata | regla 7 |
  | `orderly` | sale normalmente | — | con y sin, uno tras otro | RF-6, RF-7 |

  Y en el proceso de tests, sin grupo: `watch_parent()` en el proceso principal (que es un programa lanzado
  aparte por el runner) vuelve sin error y no crea ningún hilo (RF-9). También `STABLE` y la capa (RF-11).
- **Cada test de terminación** guarda la identidad de los procesos antes de matar al padre, y en un
  `finally` mata lo que quede vivo y cierra los manejadores (regla 5, R7). Ninguna espera es sin límite:
  60 s para «listo» y 5 s para el fin (R8).
- **Ventana:** no aplica.
- **Idioma y tema:** no aplican; no hay textos de interfaz.

## Riesgos

- **Tiempo de la suite.** Cada escenario arranca un intérprete y dos procesos «spawn», unos 3 a 4 s en
  Windows; cinco escenarios dan unos 20 s, en dos archivos que el runner corre en paralelo. Se mide en la
  tarea y se apunta en `AGENTS.md` si cambia la cifra de la suite.
- **Una máquina de la CI muy cargada.** El plazo de 5 s cuenta desde la muerte del padre y no incluye el
  arranque (R2). Si aun así falla allí, se dice con la evidencia antes de tocar el plazo (regla 6).
- **Una sola llamada en C que no suelta el GIL durante más de 5 s.** El hilo vigilante necesita el GIL
  para llamar a `os._exit`. Si la tarea está dentro de una operación de NumPy así, el fin espera a que
  vuelva. En los dos programas cada tarea son lotes de milisegundos (25 muestras en SupraBlock), así que
  no pasa. La tarea «ocupada» de los tests es un bucle de Python con operaciones pequeñas de NumPy, como
  las de los programas. El docstring del vigilante lo dice.
- **Número reutilizado en Windows entre «listo» y abrir el manejador.** Los procesos están vivos mientras
  el padre vive y el test abre los manejadores antes de matarlo, así que el hueco es nulo en la práctica.
- **Un cambio de la biblioteca estándar** en el testigo del padre en una versión futura de Python. Los
  tests de terminación lo verían en la CI, que prueba de 3.11 a 3.13 (macOS, 3.12).
- **macOS sin «spawn» por omisión en el futuro.** Los programas fijan «spawn» de forma explícita, y E2 no
  promete otro arranque.
