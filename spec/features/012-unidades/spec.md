# Spec 012 — Unidades

> Estado: borrador (2026-12-06)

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

La necesitan (dependencia dura): I-001, S-001, S-002.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia ofrecen los mismos sistemas: métrico con tensiones en MPa, kPa o
t/m², e imperial en tons/ft², ksf o psf (el de túneles no tiene psf); el sistema fija a la vez las
unidades de longitud, fuerza, fuerza por longitud, tensión y peso específico (análisis de interfaz,
captura 020 del de taludes y `03` del de túneles). Uno arranca en kPa y el otro en MPa, y la guía de
interfaz (B12) pide una sola elección para todo el programa, escrita junto a cada número. El de
taludes da además los decimales por magnitud (coordenadas 2, factor de seguridad 3, gráficas 4,
peso, área, longitud, fuerza, ángulo, escala, volumen y adimensional 2).

Las unidades internas ya están decididas (`AGENTS.md`, `spec/constitution/tech-stack.md`): kN, kPa,
m, kN/m³ y grados. Esta spec fija los sistemas de usuario, sus factores exactos, que la conversión
se hace **solo en la interfaz** (el núcleo nunca convierte dentro de un cálculo) y los decimales
por magnitud, para que los dos programas muestren lo mismo.

Fuentes de los factores: NIST SP 811 (2008), *Guide for the Use of the International System of
Units*, apéndice B; la definición de g_n = 9,80665 m/s² (CGPM 1901) para la tonelada-fuerza.

## Usuarios / actores

- Las interfaces, API y servidores MCP de OGR SupraBlock y OGR InfraBlock, que convierten en su
  frontera.
- Las piezas de `ogr_coreblock.ui` (specs 014–016), que muestran unidades junto a cada campo.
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

- **RF-1** (ubicuo): EL SISTEMA definirá las magnitudes longitud, área, volumen, fuerza (y peso),
  fuerza por longitud, tensión y presión, peso específico, ángulo, factor de seguridad, escala y
  adimensional, cada una con su unidad interna (m, m², m³, kN, kN/m, kPa, kN/m³, grados, —).
- **RF-2** (ubicuo): EL SISTEMA definirá los sistemas de usuario «Metric, stress as MPa» (m, MN,
  MN/m, MPa, MN/m³), «Metric, stress as kPa» (m, kN, kN/m, kPa, kN/m³), «Metric, stress as
  tonnes/m²» (m, t, t/m, t/m², t/m³), «Imperial, stress as tons/ft²», «Imperial, stress as ksf» y
  «Imperial, stress as psf» (pies y la fuerza que corresponda) [NECESITA ACLARACIÓN: la tabla
  completa de unidades de cada sistema imperial que muestra el programa de referencia].
- **RF-3** (ubicuo): EL SISTEMA dará para cada sistema y magnitud el factor a la unidad interna y el
  símbolo de la unidad, con la tonelada como tonelada-fuerza (9,80665 kN) y la «ton» imperial como
  tonelada corta (2000 lbf) [NECESITA ACLARACIÓN].
- **RF-4** (ubicuo): EL SISTEMA usará por defecto el Sistema Internacional (kN, kPa, m, kN/m³ y
  grados), el mismo en OGR SupraBlock y en OGR InfraBlock (decisión de la propietaria del
  2026-12-06).
- **RF-5** (ubicuo): EL SISTEMA dará el peso específico del agua por defecto de cada sistema
  (9,81 kN/m³ en métrico y 62,4 lbf/ft³ en imperial, convertidos a la unidad interna), como los
  programas de referencia.

Conversión:

- **RF-6** (ubicuo): EL SISTEMA convertirá escalares y arrays de cualquier forma entre la unidad
  interna y la del sistema elegido, por magnitud, en los dos sentidos.
- **RF-7** (ubicuo): EL SISTEMA hará cada cálculo del núcleo en unidades internas, sin conversiones
  dentro; cada función pública documentará la unidad de cada argumento y resultado.
- **RF-8** (evento): CUANDO se cambie el sistema de un proyecto, EL SISTEMA convertirá los valores
  mostrados sin tocar los internos, de modo que volver al sistema anterior devuelva los mismos
  números mostrados.
- **RF-9** (no deseado): SI se pide convertir una magnitud que no tiene unidad en ese sistema o una
  magnitud desconocida, ENTONCES EL SISTEMA lo rechazará con el nombre de la magnitud.

Decimales y formato:

- **RF-10** (ubicuo): EL SISTEMA dará los decimales por defecto de cada magnitud: coordenadas 2,
  factor de seguridad 3, gráficas 4, peso 2, área 2, longitud 2, fuerza 2, ángulo 2, escala 2,
  volumen 2 y adimensional 2, y permitirá cambiarlos de 0 a 8.
- **RF-11** (ubicuo): EL SISTEMA formateará un número con su magnitud, sus decimales y su símbolo
  de unidad, con el separador decimal que fije la suite (`ogr_ui.numbers`), y redondeará solo al
  mostrar.
- **RF-12** (ubicuo): EL SISTEMA dará el nombre de cada sistema y de cada unidad como código
  traducible (la interfaz lo traduce con `tr()`).

## Requisitos no funcionales

- **Validación numérica** (factores exactos o de NIST SP 811 a 1e-12 relativo): 1 ft = 0,3048 m;
  1 lbf = 4,4482216152605 N; 1 kip = 1000 lbf; 1 tonf (corta) = 2000 lbf = 8,896443230521 kN;
  1 t-fuerza = 9,80665 kN; 1 psf = 0,04788025898 kPa; 1 ksf = 47,88025898 kPa; 1 ton/ft² =
  95,76051796 kPa; 1 t/m² = 9,80665 kPa; 1 lbf/ft³ = 0,1570874638 kN/m³.
- Ida y vuelta de 10⁶ valores aleatorios en cada sistema: diferencia ≤ 2 ulp.
- El núcleo no importa nada de interfaz (capa).

## UX

Guía de interfaz, B12: una sola elección de unidades para todo el programa, escrita junto a cada
número. Lista de comprobación que aplica a las piezas que usen esta spec (014–016):

- [ ] Cada número lleva su unidad o criterio.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).

Nombres: «Units» / «Unidades», «Metric» / «Métrico», «Imperial», «Decimals» / «Decimales»; los
símbolos de unidad no se traducen.

## Casos límite

- Valores infinitos (FS de un bloque estable) y NaN: se conservan al convertir y se muestran como
  «∞» / «—».
- Ángulos: nunca se convierten (siempre grados).
- Peso específico en t/m³ (métrico de toneladas) frente a densidad: es peso, no masa.
- Cambio de sistema con datos aún sin validar en un editor abierto.

## Fuera de alcance

- Radianes y grados centesimales en la interfaz; unidades de tiempo y de masa.
- La persistencia del sistema elegido en el archivo de proyecto (cada programa).
- Conversiones de coordenadas geográficas.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Tabla de sistemas y factores en la documentación, contrastada con el programa de referencia.
- [ ] Un test que recorre las funciones públicas del núcleo y comprueba que cada una documenta sus
      unidades.

## Dudas abiertas

- [NECESITA ACLARACIÓN: «tons» imperial, ¿tonelada corta (2000 lb) o larga (2240 lb)? La ayuda no
  lo dice; comprobar con la lista de unidades que muestra el programa de referencia al elegirlo.]
- [NECESITA ACLARACIÓN: ¿qué unidad de fuerza por longitud (adherencia de bulones) y de peso
  específico usa cada sistema imperial (kips/ft, lbf/ft; pcf, kcf)?]
- [NECESITA ACLARACIÓN: ¿los decimales se guardan por programa o por proyecto?]
