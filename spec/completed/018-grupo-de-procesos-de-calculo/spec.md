# Spec 018 — Grupo de procesos de cálculo: el vigilante del programa

> Estado: **completada** (2026-12-15), publicada en la `v0.1.9`. Aprobada (2026-12-14), por la propietaria, sin cambios sobre el borrador. Reevaluada el mismo
> día (regla 10); la propietaria aprobó el mismo día los cambios de «Decisiones de la reevaluación» (R1 a
> R14).
>
> Nace del aviso de OGR SupraBlock del 2026-12-14, punto 2
> (`../../Promps/2026_12_14_suprablock_avisa_ogr_gui_y_coreblock_barra_que_ensancha_y_procesos_huerfanos.md`
> desde la carpeta del repositorio), defecto R01-36 de su revisión 01. Decisiones de la propietaria en la
> entrevista del mismo día, al final («Decisiones de la entrevista», E1 y E2).

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (regla 10 de
> `AGENTS.md`). Si una dependencia **dura** no está hecha, no se empieza: se
> avisa a la propietaria. Una **blanda** no bloquea. Antes del plan, la spec se
> reevalúa contra el estado actual (`/sdd-clarify`).

Fase 6 del roadmap de Block (`../../00_ROADMAP.md`), «Probabilístico»: los grupos de procesos de los dos
programas son los de sus cálculos probabilísticos y de orientación del túnel. C-018 está añadida allí
desde el 2026-12-14, con la aprobación de la propietaria.

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-001 Esqueleto, runner de tests y reglas | este repositorio | **dura** | `001-esqueleto-runner-y-reglas` está en `spec/completed/` y el roadmap la marca «Hecho» |

La necesitan: ninguna como dura. Como blanda, S-012 de OGR SupraBlock (su grupo de procesos ya lleva una
copia del vigilante) e I-012 e I-013 de OGR InfraBlock (sus dos grupos no lo llevan todavía): cada programa
la adopta cuando quiera, en un commit suyo, y quita su copia.

Última reevaluación: 2026-12-14, con `/sdd-clarify`. Dependencia dura: C-001 hecha (`spec/completed/`,
«Hecho» en el roadmap). Contrastada con la matriz de la integración continua (`.github/workflows/tests.yml`),
`tests/test_layers.py`, `ogr_coreblock/public.py`, `tests/test_package.py`, el runner
(`ogr_coreblock/testing/_suite.py`), el plan de la 017 y los grupos de procesos de los dos programas
(`ogr_suprablock/core/probabilistic/pool.py`; `ogr_infrablock/core/probabilistic/engine.py` y
`core/orientation/engine.py`), leídos sin cambiarlos. La propietaria delegó las dudas («evalúa tú… y
decide lo más adecuado»); quedan resueltas con su evidencia en «Decisiones de la reevaluación» (R1 a R14).

## Contexto y objetivo

Los dos programas reparten sus cálculos probabilísticos y de orientación entre varios procesos del
sistema. Si el programa termina de golpe (lo mata el sistema operativo, lo aborta la biblioteca de
interfaz, sale sin pasar por su limpieza), esos procesos no se enteran: cada uno espera trabajo para
siempre. En OGR SupraBlock cada cierre así dejaba 16 procesos y unos 670 MB ocupados, y lo mismo pasa
con un proceso de tests que sale de golpe con el grupo abierto. OGR SupraBlock lo ha arreglado con una
copia propia; OGR InfraBlock tiene el mismo fallo en dos sitios. Por la regla 1 de «Un núcleo y dos
programas», la pieza que lo arregla vive en el núcleo y los programas la usan en vez de copiarla.

El núcleo da **solo el vigilante** (E1): una pieza que el programa instala en cada proceso de su grupo al
arrancarlo y que termina ese proceso cuando termina el programa. Crear el grupo, cuántos procesos tiene,
cuándo se abre y cuándo se cierra sigue siendo cosa de cada programa, porque sus ciclos de vida son
distintos: OGR SupraBlock mantiene un grupo abierto toda la sesión y OGR InfraBlock abre uno por cálculo,
con su propio inicializador.

## Usuarios / actores

- Programador de OGR SupraBlock u OGR InfraBlock que reparte un cálculo entre procesos.
- Geotécnico que usa uno de los programas y no debe quedarse con procesos y memoria ocupados cuando el
  programa se cierra mal.
- La integración continua y el runner de tests de los tres repositorios, que no deben acumular procesos de
  tests que terminan de golpe.

## Historias de usuario

- H1: Como programador de un programa de Block quiero instalar el vigilante en los procesos de mi grupo
  para que no sobrevivan a mi programa, termine como termine.
- H2: Como programador de OGR InfraBlock quiero instalarlo desde mi propio inicializador de procesos para
  no tener que cambiar cómo cargo el proyecto en cada proceso.
- H3: Como geotécnico quiero que al cerrarse mal el programa no me queden procesos ocupando memoria para
  no tener que buscarlos y matarlos a mano.

## Requisitos funcionales (EARS)

- **RF-1** (ubicuo): EL SISTEMA ofrecerá a los programas un vigilante que se instala en un proceso de un
  grupo de cálculo cuando ese proceso arranca.
- **RF-2** (evento): CUANDO el proceso que creó el grupo muera a la fuerza (lo mata el sistema operativo),
  EL SISTEMA terminará cada proceso del grupo que tenga el vigilante en menos de 5 s, contados desde que
  consta que el padre ha muerto.
- **RF-3** (evento): CUANDO el proceso que creó el grupo salga de golpe sin ejecutar su limpieza de
  salida, EL SISTEMA terminará cada proceso del grupo que tenga el vigilante en menos de 5 s, contados
  desde que consta que el padre ha muerto.
- **RF-4** (estado): MIENTRAS un proceso del grupo esté calculando una tarea, EL SISTEMA lo terminará
  igualmente si muere el proceso que creó el grupo, sin esperar a que acabe la tarea.
- **RF-5** (evento): CUANDO el vigilante termine un proceso, EL SISTEMA lo terminará sin ejecutar su
  limpieza de salida y sin escribir nada en su salida de error.
- **RF-6** (estado): MIENTRAS viva el proceso que creó el grupo, EL SISTEMA dará, con el vigilante, un
  cálculo del núcleo por lotes repartido en tareas entre los procesos del grupo idéntico bit a bit y en el
  mismo orden que sin él, con los mismos procesos de principio a fin.
- **RF-7** (evento): CUANDO el programa cierre el grupo de forma ordenada, EL SISTEMA lo cerrará igual que
  sin el vigilante, sin errores ni avisos nuevos.
- **RF-8** (opcional): DONDE el programa tenga su propio inicializador de procesos, EL SISTEMA permitirá
  instalar el vigilante desde ese inicializador, con el mismo efecto que instalado solo.
- **RF-9** (no deseado): SI el vigilante se instala en un proceso que no creó la biblioteca de procesos del
  lenguaje (el proceso principal del programa, un programa lanzado aparte), ENTONCES EL SISTEMA no hará
  nada y no fallará.
- **RF-10** (no deseado): SI el vigilante se instala más de una vez en el mismo proceso, ENTONCES EL
  SISTEMA tendrá en ese proceso un solo hilo vigilante.
- **RF-11** (ubicuo): EL SISTEMA ofrecerá el vigilante fuera de la interfaz y de la automatización, sin
  importar nada más que la biblioteca estándar del lenguaje.
- **RF-12** (evento): CUANDO el vigilante se instale en un proceso del grupo después de arrancar (desde una
  tarea), EL SISTEMA vigilará al padre desde ese momento, con el efecto de RF-2 y RF-3.

## Requisitos no funcionales

- **Validación (regla 1).** No es una fórmula y no tiene referencia numérica externa. La referencia es el
  comportamiento documentado de la biblioteca estándar del lenguaje sobre cómo sabe un proceso quién es su
  padre. Lo dicen la spec y el docstring de cada test de terminación (R12). Cada RF de terminación se
  prueba con un programa aparte, como en el aviso: arranca un grupo de dos procesos con el vigilante,
  espera a que los dos hayan arrancado y contestado una tarea, termina como dice el RF y, a los 5 s, no
  queda ninguno de sus procesos. El mismo test sin el vigilante debe ver los procesos vivos: así se
  demuestra que el test detecta el fallo (regla 7).
- **Identidad de los procesos.** «No queda ninguno» se comprueba sobre los mismos procesos que arrancó el
  grupo, no sobre su número de proceso a secas, que el sistema puede reutilizar (R1).
- **Plataformas.** Las de la integración continua de hoy: Windows y Linux con Python 3.11 a 3.13, y macOS
  con Python 3.12 (R3); con el arranque de procesos «spawn» (E2).
- **Tests.** Ningún test deja procesos vivos, tampoco si falla (regla 5): el test de control mata, al
  terminar y pase lo que pase, los procesos que deja vivos a propósito (R7). La comprobación de si un
  proceso sigue vivo no puede terminarlo ni depender de una biblioteca nueva. Ningún test espera a leer
  una salida que hayan podido heredar los procesos del grupo (R8). Ningún test espera más de un plazo
  fijo.
- **Interfaz pública.** Como `ogr_coreblock.testing` y la automatización (spec 017), el vigilante es
  estable pero no es cálculo ni trabaja por lotes: `AGENTS.md` lo añade a las excepciones de la regla 3,
  y la tabla «Estructura» dice dónde vive. Se declara estable como lo estable de la 017: en una tabla de
  nombres y parámetros de un test y en el `CHANGELOG.md`; `public.py`, que es la tabla del cálculo por
  lotes, no cambia (R4). El principio 6 de la constitución («Por lotes») habla del cálculo y no cambia
  (R13).
- **Uso desde los programas.** Su documentación dice que, en el inicializador de un programa, el vigilante
  se instala lo primero, antes de cualquier cosa que pueda fallar o tardar (R9).
- **Versión.** Es un añadido compatible: sube el tercer número (`v0.1.9`) y se avisa a los dos programas
  con un prompt en la carpeta de prompts de Block.

## UX

No toca la interfaz.

## Casos límite

- El programa muere mientras el grupo todavía está arrancando procesos (en Windows, cada uno tarda unos
  2 s en importar el programa): un proceso que llega a instalar el vigilante con su padre ya muerto termina
  en ese momento. El plazo de RF-2 y RF-3 no cuenta el arranque, y RF-5 no se aplica a un proceso que no
  llegó a arrancar: la biblioteca de procesos del lenguaje puede escribir su propio error (R2).
- En Linux y macOS, los procesos del grupo heredan la salida estándar y de error de su padre. Quien lee esa
  salida (el runner de la 001 con un proceso de tests, o un test con su programa aparte) espera a que
  mueran: con el vigilante, como mucho el plazo de RF-2 y RF-3 (R8).
- El inicializador del programa falla antes de instalar el vigilante: ese proceso no llega a trabajar y
  el grupo lo da por roto; por eso el vigilante va lo primero (R9).
- El programa cierra un grupo y abre otro con otro número de procesos (OGR SupraBlock lo hace): los
  procesos del primero se cierran como siempre (RF-7) y los del segundo llevan su vigilante.
- El proceso que crea el grupo no es el programa sino un proceso de tests lanzado por el runner: el padre
  que vigila es ese proceso de tests, no el runner.
- El padre termina de forma ordenada pero el grupo sigue abierto (nadie lo cerró): los procesos terminan
  igual, por RF-2 o RF-3 según cómo salga.

## Fuera de alcance

- Crear, dimensionar, abrir o cerrar el grupo de procesos: sigue siendo de cada programa (E1).
- Los arranques de procesos «fork» y «forkserver»: con ellos la spec no promete nada (E2).
- Los procesos que creen a su vez los procesos del grupo.
- Los procesos lanzados como programas aparte (no por la biblioteca de procesos del lenguaje).
- Lo que deja a medias una tarea terminada por RF-4 (un fichero a medio escribir): las tareas de los dos
  programas devuelven su resultado al padre, que ya no existe; lo que una tarea escriba por su cuenta es
  cosa del programa (R10).
- Los programas empaquetados como un ejecutable congelado: ninguno lo está ni lo planea (R11).
- Cambiar el runner de la 001.
- Buscar y terminar procesos huérfanos que ya existan de antes.
- El punto 1 del mismo aviso (rótulos de la barra de estado): es de OGR-GUI.
- Cambiar OGR SupraBlock u OGR InfraBlock: cada uno adopta el vigilante en un commit suyo.

## Criterios de finalización

- Todos los RF con su test en verde y la suite entera en verde en los tres sistemas de la integración
  continua.
- `AGENTS.md` dice dónde vive el vigilante y lo añade a las excepciones de la regla 3.
- El prompt de aviso a los dos programas está escrito, y el aviso de OGR SupraBlock tiene la respuesta de
  OGR-CoreBlock.

## Decisiones de la entrevista

- **E1** (2026-12-14, la propietaria): el núcleo da solo el vigilante, no una fábrica del grupo de
  procesos; cada programa sigue gestionando su grupo y puede instalar el vigilante desde su propio
  inicializador.
- **E2** (2026-12-14, la propietaria): se garantiza y se prueba solo con el arranque «spawn», el que usan
  los dos programas en los tres sistemas.

## Decisiones de la reevaluación

Del 2026-12-14, con `/sdd-clarify`; la propietaria delegó la decisión «con criterio geotécnico y
matemático». El vigilante no calcula nada: el criterio geotécnico es que un cálculo cuyo programa ha
muerto no tiene a nadie que lea su resultado, así que pararlo enseguida no pierde nada y libera la máquina;
el matemático, que su presencia no puede mover ni un bit del resultado mientras el programa vive.

- **R1** — «En menos de 5 s» (RF-2, RF-3) se cuenta desde que consta que el padre ha muerto (quien lo mató
  lo ha esperado), no desde la orden de matarlo, que el sistema puede tardar en cumplir. Se comprueba sobre
  los mismos procesos: un número de proceso puede reutilizarse, y un proceso nuevo con el mismo número no
  es uno de los del grupo vivo.
- **R2** — Un proceso que no ha terminado de arrancar no puede tener vigilante. El plazo no cuenta el
  arranque (unos 2 s en Windows, más en una máquina cargada de la integración continua) y RF-5 no se le
  aplica; lo que se garantiza es que termina en cuanto instala el vigilante. Los tests matan al padre solo
  cuando los procesos han contestado una tarea.
- **R3** — Las plataformas son las que la integración continua prueba hoy: macOS solo con Python 3.12. No
  se promete lo que no se prueba.
- **R4** — Lo estable que no es cálculo se declara como en la 017 (su plan, «Lo estable se declara como en
  `testing`»): tabla de nombres y parámetros en un test y `CHANGELOG.md`. `public.py` no cambia: su test
  apila ejemplos por lotes, que aquí no hay. Así RF-7 de la 001 sigue diciendo lo mismo que en la 017.
- **R5** — RF-6 se mide con un cálculo de verdad del núcleo, por lotes, repartido en tareas, comparado bit
  a bit y en el mismo orden con el mismo reparto sin vigilante; y comprobando que el grupo no ha cambiado
  de procesos (un vigilante que matara un proceso sano lo haría reaparecer o rompería el grupo).
- **R6** — «Grupo de cálculo» en RF-9 era impreciso: el vigilante no puede distinguir un proceso de un
  grupo de otro creado suelto por la misma biblioteca, y vigilar al padre es correcto en los dos. RF-9
  habla ahora de los procesos que no creó la biblioteca de procesos del lenguaje; RF-10 cuenta hilos
  vigilantes, que es lo que se observa.
- **R7** — El test de control deja procesos vivos a propósito; los mata él mismo al terminar, también si
  falla, por la identidad que guardó al arrancarlos (regla 5).
- **R8** — En Linux y macOS los procesos del grupo heredan la salida del padre. Los tests no esperan a leer
  esa salida (el programa aparte da los datos de sus procesos por otro camino) y ninguna espera es sin
  límite. El runner de la 001 no cambia: con el vigilante su espera queda acotada por el plazo de RF-2.
- **R9** — Si el inicializador de un programa falla antes de instalar el vigilante, el grupo lo da por roto
  y el programa ya se entera por el error; lo que importa es que lo que tarda (InfraBlock carga el proyecto
  en su inicializador) vaya después. La documentación del vigilante lo dice; el núcleo no puede imponerlo.
- **R10** — Terminar a mitad de una tarea (RF-4) es lo correcto: los dos programas devuelven el resultado
  al padre, que ya no existe. Lo que una tarea escriba por su cuenta queda fuera de alcance.
- **R11** — Ningún programa de Block se empaqueta congelado ni lo planea (ni el roadmap de Block ni las
  constituciones de los tres repositorios lo citan); queda fuera de alcance.
- **R12** — Regla 1: no hay referencia numérica externa; la spec lo dice y lo dirá cada test de
  terminación, como pide la regla.
- **R13** — El principio 6 de la constitución habla del cálculo; el vigilante no calcula y no lo cambia,
  como no lo cambiaron `testing` ni la automatización. La salvedad va en la regla 3 de `AGENTS.md`.
- **R14** — RF-11: el vigilante vive fuera de `ui` y de `automation` (no es automatización ni necesita sus
  extras) e importa solo la biblioteca estándar; RF-12 nuevo: instalarlo después de arrancar es legítimo
  (RF-1 decía «cuando arranca» y no prohibía lo demás) y vigila desde ese momento.

## Dudas abiertas

Ninguna.
