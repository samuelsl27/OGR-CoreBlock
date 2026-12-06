# Spec 003 — Proyección estereográfica (geometría)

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

Fase 2 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-002 Orientaciones y planos | este repositorio | **dura** | `002-orientaciones-y-planos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

La necesitan (dependencia dura): C-014, S-010.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de bloques enseñan sus juntas en una red estereográfica: planos como círculos
máximos etiquetados, polos, intersecciones de pares de juntas, el eje del túnel, las caras del
talud, los polos muestreados en el probabilístico y los que dan rotura resaltados. Los dos
programas de referencia ofrecen proyección de igual ángulo (por defecto) o de igual área,
hemisferio inferior (por defecto) o superior, y rejillas polar, ecuatorial o personalizada
(análisis de interfaz del programa de taludes, `../../SupraBlock/Referencias/`, capturas 062–064).

Esta spec es **solo la geometría**: de una orientación a un punto del disco unidad y del disco a la
orientación, con las curvas (círculos máximos, menores, conos y rejillas) como polilíneas listas
para dibujar. El dibujo, la leyenda y la edición con el ratón son de la spec 014. Sin Qt.

Fuentes: Priest (1985), *Hemispherical Projection Methods in Rock Mechanics*, y Priest (1993),
*Discontinuity Analysis for Rock Engineering*; Hoek y Bray (1981), cap. 3 (cono de fricción sobre
la red de polos); Fisher (1953) para los conos de una familia (sus semiángulos los calcula la spec
010/011). La tesis de Diederichs (1990, Universidad de Toronto) describe ambas proyecciones y su
implementación (`../Referencias/Bibliografia/`).

## Usuarios / actores

- La spec 014 (widget de estereográfica) y, a través de ella, los dos programas.
- Los informes de los programas, que dibujan la estereográfica sin interfaz (exportación de imagen).

## Historias de usuario

- H1: Como widget quiero las coordenadas en el disco de cada polo, intersección y círculo máximo,
  en igual ángulo o igual área y en el hemisferio elegido, para dibujarlos.
- H2: Como widget quiero saber qué orientación hay bajo el cursor, para mostrarla y para editar un
  plano arrastrando su polo o su círculo.
- H3: Como geotécnico quiero ver el cono de fricción y los conos de una familia, para juzgar de un
  vistazo la cinemática.
- H4: Como widget quiero las rejillas polar y ecuatorial (y una ecuatorial girada a una orientación
  dada) como polilíneas, para superponerlas.

## Requisitos funcionales (EARS)

Proyección de un punto:

- **RF-1** (ubicuo): EL SISTEMA proyectará una línea (trend, plunge) del hemisferio inferior en un
  punto del disco de radio unidad con el Norte arriba y el Este a la derecha:
  x = r · sen(trend), y = r · cos(trend).
- **RF-2** (ubicuo): EL SISTEMA usará en igual ángulo r = tan((90° − plunge)/2) y en igual área
  r = √2 · sen((90° − plunge)/2) (Priest 1985), de modo que la vertical cae en el centro y la
  horizontal en el borde (r = 1) en las dos.
- **RF-3** (opcional): DONDE se elija el hemisferio superior, EL SISTEMA proyectará cada línea por
  su opuesta (trend + 180°, −plunge) vista desde arriba, de forma que un mismo plano se vea en el
  hemisferio superior como el simétrico respecto al centro del que se ve en el inferior.
- **RF-4** (ubicuo): EL SISTEMA proyectará el polo de un plano (spec 002, RF-4) y la línea de
  intersección de dos planos (spec 002, RF-13) con RF-1 a RF-3.
- **RF-5** (evento): CUANDO una línea tenga plunge negativo (apunta hacia arriba), EL SISTEMA
  proyectará su opuesta, salvo que se pida conservar el sentido, en cuyo caso la marcará como
  «del otro hemisferio».

Proyección inversa:

- **RF-6** (ubicuo): EL SISTEMA dará, para un punto del disco, la línea (trend, plunge) que se
  proyecta en él con la proyección y el hemisferio elegidos, y el plano del que es polo.
- **RF-7** (no deseado): SI el punto queda fuera del disco unidad, ENTONCES EL SISTEMA devolverá
  «fuera de la red» y, si se pide, el punto del borde más cercano.

Curvas:

- **RF-8** (ubicuo): EL SISTEMA dará el círculo máximo de un plano como polilínea de las
  proyecciones de las líneas contenidas en él, de borde a borde, con un paso angular máximo dado
  (por defecto 1°).
- **RF-9** (ubicuo): EL SISTEMA dará, en igual ángulo, además el centro y el radio exactos del arco
  de cada círculo máximo y de cada círculo menor (en esa proyección son circunferencias; Priest
  1985), y una recta (el diámetro) para los planos verticales.
- **RF-10** (ubicuo): EL SISTEMA dará el cono de eje (trend, plunge) y semiángulo dado como una o
  varias polilíneas cerradas o abiertas, partiendo la curva por el borde y continuándola por el lado
  opuesto cuando el cono cruza el plano horizontal.
- **RF-11** (ubicuo): EL SISTEMA dará el cono de fricción para una red de polos: el círculo menor de
  eje vertical y semiángulo φ, que en la red de polos delimita los polos de planos con buzamiento
  menor que φ (Hoek y Bray 1981).
- **RF-12** (ubicuo): EL SISTEMA dará la rejilla polar (círculos de igual plunge y radios de igual
  trend) y la rejilla ecuatorial (círculos máximos de rumbo Norte–Sur y círculos menores de eje
  Norte–Sur), con el intervalo que se pida (por defecto 10°) en la proyección elegida.
- **RF-13** (opcional): DONDE se dé una orientación (trend, plunge), EL SISTEMA dará la rejilla
  ecuatorial girada para que su eje quede en esa orientación (rejilla personalizada).
- **RF-14** (ubicuo): EL SISTEMA dará las marcas del borde (cada 10° y cada 90° con N, E, S, O).

Lotes:

- **RF-15** (ubicuo): EL SISTEMA proyectará N orientaciones en una llamada y devolverá un array
  N × 2, con un indicador por caso (válido, fuera de la red, del otro hemisferio).

## Requisitos no funcionales

- **Validación numérica**:
  - Soluciones cerradas: plunge 90° → (0, 0); plunge 0° → r = 1; plunge 45° → r = tan 22,5° =
    0,414214 (igual ángulo) y √2 · sen 22,5° = 0,541196 (igual área); a 1e-12.
  - Igual área conserva el área: la proporción de N = 10⁵ direcciones uniformes sobre la semiesfera
    que cae en una corona de la red es igual a su área relativa (tolerancia estadística 3σ).
  - Igual ángulo: cada punto de un círculo máximo o menor proyectado equidista del centro de RF-9 a
    1e-9; el círculo de un plano vertical es un diámetro; el de uno horizontal, el borde.
  - Inversa ∘ directa = identidad a 1e-10° en todo el disco (salvo trend en el centro).
  - El polo y el círculo máximo de un mismo plano: el polo dista 90° de cada línea del círculo
    (comprobado con la inversa).
  - Figuras de Priest (1985) para la construcción de un plano, su polo y un cono: coordenadas leídas
    de la figura con la tolerancia de la lectura (por fijar al leerla).
- **Rendimiento**: 10⁵ polos en menos de 50 ms; un círculo máximo con paso de 1° en menos de
  0,1 ms; la rejilla completa en menos de 20 ms.
- Sin dependencia de Qt (capa núcleo).

## UX

No dibuja: la spec 014 aplica la guía de interfaz. Los nombres de las opciones se fijan aquí para
los dos programas: «Equal angle» / «Igual ángulo», «Equal area» / «Igual área», «Lower hemisphere» /
«Hemisferio inferior», «Upper hemisphere» / «Hemisferio superior», «Polar grid» / «Rejilla polar»,
«Equatorial grid» / «Rejilla ecuatorial».

## Casos límite

- Planos y líneas horizontales: los dos extremos del círculo máximo están en el borde, opuestos.
- Conos con semiángulo 0° (un punto) y ≥ 90°; conos cuyo eje está en el plano horizontal.
- Polo de un plano horizontal (centro) y de uno vertical (borde, con dos representaciones
  opuestas: se da una y el widget puede dibujar la otra).
- Paso angular que no divide el intervalo; paso no positivo (error).
- Puntos del borde en la inversa (plunge 0°: dos líneas opuestas equivalentes).

## Fuera de alcance

- El dibujo, la leyenda, las etiquetas, el menú contextual y la edición con el ratón (spec 014).
- Los contornos de densidad de polos, las ventanas de familias y el análisis cinemático completo
  (rotura plana, cuña y vuelco sobre la red): pueden venir después con su propia spec.
- Otras proyecciones (ortográfica, polar de igual distancia).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Las soluciones cerradas y las identidades de «Validación numérica» con su fuente en el test.
- [ ] Ninguna importación de Qt (test de capas de la spec 001).

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿los contornos de densidad de polos (conteo de Fisher o de Schmidt) entran
  en el núcleo? Los programas de referencia de taludes y túneles no los muestran; el de redes
  estereográficas sí.]
- [NECESITA ACLARACIÓN: la rejilla personalizada del programa de taludes pide «Trend and Plunge»;
  ¿es la ecuatorial girada (RF-13) o una polar centrada en esa orientación?]
- [NECESITA ACLARACIÓN: en el hemisferio superior, ¿el Norte sigue arriba y el Este a la derecha
  (vista desde arriba, como se propone) o el Este pasa a la izquierda (vista desde abajo)?]
