# Spec 002 — Orientaciones y planos

> Estado: **completada** (2026-12-06). Aprobada el mismo día, con el cambio posterior (casos de
> Wyllie y Mah 2004 en «Validación numérica» y RF-12 con un plano vertical en su rumbo).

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

La necesitan (dependencia dura): C-003, C-004, C-010, C-011, C-016a, I-003, I-004, S-002, S-003.

Última reevaluación: 2026-12-06 (`/sdd-clarify` contra el código de la spec 001, las specs 003–016
de este repositorio, las de OGR SupraBlock y OGR InfraBlock y la documentación de referencia de los
dos programas; las dudas, resueltas por la propietaria el mismo día: ver «Decisiones de la
reevaluación»).

## Contexto y objetivo

Todo lo que calculan los dos programas de bloques empieza por orientaciones: buzamiento y dirección
de buzamiento de las juntas y de las caras libres (talud, cara superior, excavación), trend y plunge
de líneas (eje del túnel, bulones, dirección de deslizamiento, intersecciones). Si el convenio, las
normales o la intersección de dos planos fallan en un grado, fallan la cuña, la estereográfica y el
FS. Esta spec fija un solo convenio para la suite de bloques, las conversiones con los que usan los
datos de campo, y las operaciones geométricas elementales sobre planos y líneas, todas por lotes.

Fuentes de las fórmulas: Hoek y Bray (1981), *Rock Slope Engineering*, 3.ª ed., cap. 3 y
apéndice 2 (vectores); Wyllie y Mah (2004), *Rock Slope Engineering: Civil and Mining*, 4.ª ed.,
cap. 2 y apéndice III, cuyas ecuaciones son las del apéndice 2 de Hoek y Bray (1981) (su §III.2);
Priest (1985), *Hemispherical Projection Methods in Rock Mechanics*; Priest (1993),
*Discontinuity Analysis for Rock Engineering*; Goodman (1989), *Introduction to Rock Mechanics*.
Wyllie y Mah (2004) está en `../Referencias/Bibliografia/`; Hoek y Bray (1981) no, y se contrasta
a través de él. Los tests usan los casos de contraste de «Validación numérica», todos en
`../Referencias/` y en las de los dos programas.

**Reparto con los programas.** El núcleo es una biblioteca: normaliza los acimuts (RF-6) y rechaza
lo demás fuera de rango (RF-7). Qué acepta cada campo de la pantalla (normalizar o rechazar lo que
teclea el usuario) lo decide cada programa y lo valida antes de llamar al núcleo.

## Usuarios / actores

- OGR SupraBlock y OGR InfraBlock, que pasan orientaciones de juntas, caras, ejes y bulones.
- Las specs 003 (estereográfica), 004 (poliedros), 006 (equilibrio), 007 (agua), 008 (bulones),
  010 (muestreo de orientaciones), 011 (importación), 013 (escalado), 014 (widget de
  estereográfica), 015 (vista 3D) y 016 (editores), que usan este convenio y estas operaciones.
- El geotécnico, indirectamente: lee en pantalla los números que salen de aquí.

## Historias de usuario

- H1: Como programa quiero convertir dip/dip direction en la normal de un plano y al revés, para
  construir bloques y leer resultados en el convenio del usuario.
- H2: Como programa quiero la línea de intersección de dos juntas en trend/plunge, para dibujarla
  en la estereográfica y como dirección de deslizamiento por dos planos.
- H3: Como programa quiero el punto común a tres planos, para los vértices de una cuña.
- H4: Como programa quiero convertir rumbo y buzamiento (regla de la mano derecha o de la
  izquierda) y polos al convenio de la suite, para leer datos de campo (spec 011) y, si un editor lo
  ofrece, lo que teclee el geotécnico.
- H5: Como programa de túneles quiero pasar de los ejes globales a los ejes locales de mi
  excavación (definidos por el eje del túnel) y volver, sin reinventar la rotación.

## Requisitos funcionales (EARS)

La numeración es estable (otras specs citan estos RF): los requisitos añadidos en la reevaluación
llevan los números 21 a 23 y van en la sección que les toca.

Convenio:

- **RF-1** (ubicuo): EL SISTEMA usará ejes globales cartesianos dextrógiros x Este, y Norte, z
  arriba, en metros.
- **RF-2** (ubicuo): EL SISTEMA describirá un plano por su buzamiento δ ∈ [0°, 90°] y su dirección
  de buzamiento α ∈ [0°, 360°), medida desde el Norte en sentido horario.
- **RF-3** (ubicuo): EL SISTEMA describirá una línea por su trend ∈ [0°, 360°), desde el Norte en
  sentido horario, y su plunge ∈ [−90°, 90°], positivo hacia abajo. Una línea con sentido (un
  vector: dirección de deslizamiento, fuerza) conserva su plunge negativo, que apunta hacia arriba;
  una línea sin sentido (un eje, un polo) se lleva al hemisferio inferior con RF-23 cuando la
  operación lo pida.
- **RF-4** (ubicuo): EL SISTEMA dará como normal de un plano el vector unitario hacia arriba
  n = (sen δ · sen α, sen δ · cos α, cos δ) (Hoek y Bray 1981), y como polo la línea de la normal
  hacia abajo: trend α + 180° (módulo 360°) y plunge 90° − δ. Esta es la normal canónica, y el lado
  superior (U) del plano es el lado al que apunta. Con δ = 90° la normal es horizontal hacia α: un
  plano vertical conserva la α dada, y 90/α y 90/(α + 180°) son el mismo plano con los lados U y L
  intercambiados.
- **RF-5** (ubicuo): EL SISTEMA convertirá entre línea (trend, plunge) y vector unitario en los dos
  sentidos, y entre plano y polo en los dos sentidos. Al pasar de un vector normal a un plano, lo
  llevará hacia arriba (z ≥ 0); una normal horizontal conserva su sentido (RF-4).
- **RF-6** (evento): CUANDO reciba un acimut finito (dirección de buzamiento, rumbo, trend) fuera
  de [0°, 360°), EL SISTEMA lo normalizará módulo 360°. Normalizar no cambia un dato válido: un
  plano horizontal conserva la α dada y una línea vertical el trend dado.
- **RF-7** (no deseado): SI recibe un buzamiento fuera de [0°, 90°], un plunge fuera de
  [−90°, 90°], un valor no finito o un vector nulo, ENTONCES EL SISTEMA lo rechazará con un código
  de error que nombra el dato y su índice en el lote. Un buzamiento negativo no se reinterpreta como
  el plano de dirección opuesta.
- **RF-8** (evento): CUANDO una orientación salga de un vector, EL SISTEMA dará α = 0° a una normal
  vertical (plano horizontal) y trend 0° a un vector vertical, y marcará el caso como horizontal o
  vertical.
- **RF-23** (evento): CUANDO se pida una línea sin sentido, EL SISTEMA la llevará al hemisferio
  inferior: una línea con plunge negativo pasa a su opuesta (trend + 180° módulo 360°, −plunge); una
  con plunge 0° conserva el trend dado.

Conversiones de convenio:

- **RF-9** (ubicuo): EL SISTEMA convertirá entre dip/dip direction y rumbo/buzamiento con la regla
  de la mano derecha (rumbo = α − 90°) y con la de la izquierda (rumbo = α + 90°), en los dos
  sentidos.
- **RF-10** (evento): CUANDO se le pasen acimuts y una declinación magnética, EL SISTEMA sumará la
  declinación a cada acimut, positiva al Este y negativa al Oeste, y normalizará el resultado
  (RF-6). Qué orientaciones llevan declinación lo decide quien llama (p. ej. la spec 011 al
  importar).

Operaciones:

- **RF-11** (ubicuo): EL SISTEMA dará la ecuación de un plano que pasa por un punto dado,
  n · x = d, con n la normal de RF-4.
- **RF-21** (ubicuo): EL SISTEMA dará la normal de un plano orientada hacia un punto P: la de RF-4
  o su opuesta, la que cumple n · P > d; y «indeterminada» para ese caso del lote cuando P está en
  el plano (|n · P − d| ≤ 1e-9 m).
- **RF-12** (ubicuo): EL SISTEMA dará el buzamiento aparente de un plano en una dirección β,
  tan ψ = tan δ · cos(α − β) (Hoek y Bray 1981), con signo negativo cuando el plano sube en esa
  dirección. Un plano vertical en la dirección de su rumbo (δ = 90°, β = α ± 90°) no tiene
  buzamiento aparente definido (el plano vertical de la dirección β es él mismo): ese caso del lote
  se devuelve como «indeterminado».
- **RF-13** (ubicuo): EL SISTEMA dará la línea de intersección de dos planos como vector unitario
  n₁ × n₂ orientado hacia abajo y en trend/plunge. Si la intersección es horizontal (componente
  vertical del vector unitario ≤ sen(tol), con la tol de RF-14), la dará con trend en [0°, 180°).
- **RF-14** (no deseado): SI los dos planos son paralelos, |n₁ × n₂| < sen(tol), ENTONCES EL
  SISTEMA devolverá «sin intersección» para ese caso del lote, sin interrumpir el resto. La
  tolerancia angular tol va en grados, vale 1e-4° por defecto y quien llama la puede cambiar (un
  programa que trate como paralelas las juntas a menos de 1° pasa tol = 1°).
- **RF-15** (ubicuo): EL SISTEMA dará el punto común a tres planos dados por normal y d, y
  «sin punto único» cuando |n₁ · (n₂ × n₃)| < sen(tol) (dos planos paralelos, o los tres por una
  misma recta), con la tol de RF-14.
- **RF-16** (ubicuo): EL SISTEMA dará el ángulo entre dos planos (entre sus normales de RF-4, en
  [0°, 90°]), el ángulo entre dos líneas sin sentido (en [0°, 90°]) y entre dos vectores con
  sentido (en [0°, 180°]), y el ángulo entre una línea y un plano (en [0°, 90°]; el complementario
  del ángulo entre la línea y la normal).
- **RF-17** (ubicuo): EL SISTEMA dará la proyección de un vector sobre un plano (componente
  tangencial) y su componente normal.
- **RF-22** (ubicuo): EL SISTEMA dará la diferencia con signo entre dos acimuts, β − α, en
  (−180°, 180°], y el acimut opuesto, α + 180° módulo 360°.

Ejes locales:

- **RF-18** (ubicuo): EL SISTEMA dará, para una línea de trend t y plunge p que hace de eje
  longitudinal, los ejes locales dextrógiros
  - X = (cos t, −sen t, 0): horizontal, a la derecha de quien mira hacia el trend;
  - Y = (sen p · sen t, sen p · cos t, cos p): la vertical proyectada sobre el plano perpendicular
    al eje (la línea t / (p − 90°));
  - Z = (−cos p · sen t, −cos p · cos t, sen p): a lo largo del eje, en contra del trend (hacia
    quien mira);

  con un origen opcional en coordenadas globales, y aplicará esa rotación en los dos sentidos a
  puntos, vectores, orientaciones (planos y líneas) y tensores de segundo orden (σ' = R σ Rᵀ). Los
  ejes se construyen con el par (t, p) tal como se da, no con su vector: con p = 90° el trend sigue
  orientando Y.
- **RF-19** (ubicuo): EL SISTEMA documentará que el convenio de RF-18 es el de OGR InfraBlock
  (I-003, RF-2 y RF-3: X a la derecha, Y arriba con plunge 0 o hacia el trend con plunge mayor que
  0, Z hacia quien mira la sección), que declara su origen y lo pasa a RF-18; y que OGR SupraBlock
  usa los ejes globales de RF-1 con su origen en el punto medio de la cresta (S-002, RF-1).

Lotes:

- **RF-20** (ubicuo): EL SISTEMA aceptará en toda operación de esta spec arrays de N orientaciones
  (o N pares, N tríos) y devolverá arrays de N resultados con un indicador de validez por caso.

## Requisitos no funcionales

- **Validación numérica** (regla 1 de `AGENTS.md`). Cada caso, con su fuente citada en el test:

  | RF | Caso de contraste | Tolerancia |
  |---|---|---|
  | RF-4 | Normales de los 10 planos del manual de verificación del programa de referencia de estereografía (`../Referencias/`; p. ej. 68/118 → (0,818655, −0,43529, 0,374607)) | media unidad de la última cifra impresa (6 cifras significativas: ±5e-6 como mucho) |
  | RF-4 | Wyllie y Mah (2004), apéndice III, ejemplo: normales de 45/105, 70/235, 12/195, 65/185 y 70/165 → (0,68301, −0,18301, 0,70711), (−0,76975, −0,53899, 0,34202), (−0,05381, −0,20083, 0,97815), (−0,07899, −0,90286, 0,42262), (0,24321, −0,90767, 0,34202) | ±5e-6 (5 decimales) |
  | RF-4, RF-9 | Tabla 2.1 de la tesis del programa de referencia de estereografía (`../Referencias/`): 55/300 = rumbo 210/55 (mano derecha) = rumbo 030/55 (mano izquierda) = polo 120/35 | exacto (1e-12°) |
  | RF-12 | Cuñas simétricas de los manuales de verificación del programa de referencia de taludes (`../../SupraBlock/Referencias/`): la inmersión de la intersección es el buzamiento aparente de cada junta en su dirección (45/141 en β = 180° → 37,8524°; 50/119 en β = 180° → 30,0182°); y los casos cerrados ψ(β = α) = δ, ψ(β = α ± 90°) = 0, ψ(β = α + 180°) = −δ | ±1e-4° |
  | RF-13 | Tutorial 01 del programa de referencia de túneles (`../../InfraBlock/Referencias/`, análisis de interfaz, `04`): J1 60/030, J2 60/150, J3 60/270 → J1–J3 = 330/41 y J2–J3 = 210/41 (la tabla redondea al grado) | ±0,5° |
  | RF-13 | Manual de teoría del programa de referencia de túneles, §7.3: 45/000, 45/060, 45/300 → 030/40,89, 330/40,89 y 000/26,57 | ±0,005° |
  | RF-13 | Manuales de verificación del programa de referencia de taludes: 45/195 y 70/105 → 175/43,2192; 75/33,5 y 75/248 → 320,75/47,8996; 41/030 y 41/150 → 090/23,4919 | ±1e-4° |
  | RF-13 | Wyllie y Mah (2004), apéndice III, mismo ejemplo: direcciones de las intersecciones 1–2, 1–4, 1–5, 3–4 y 3–5 (vectores i, g, g5, j, j5; p. ej. i ∝ (−0,31853, 0,77790, 0,50901), que hacia abajo es 157,73/31,20) | ±1e-4 en el vector unitario, salvo el sentido |
  | RF-13, RF-16 | Wyllie y Mah (2004), cap. 2, construcciones en la red: 50/130 y 30/250 → 200,5/20,5 (fig. 2.14); 78/305 y 40/081 → 029/27 (ejemplo 2.1); ángulo entre las líneas de inmersión/dirección 54/240 y 40/140 = 64° (fig. 2.15); entre los polos de 78/305 y 20/163 = 86° (ejemplo 2.1) | ±1° (lectura gráfica) |
  | RF-16 | Ángulo entre normales de 45/141 y 45/219 = 52,8463° (manual de verificación del programa de referencia de taludes) | ±1e-4° |
  | RF-16 | Ángulo del vértice del Tutorial 01 de túneles = 79,11°: ángulo entre la intersección de dos juntas y la tercera (I-005, RF-12) | ±0,005° |
  | RF-17 | Dirección de deslizamiento sobre una sola junta = proyección del peso sobre ella: J1 60/030 → 030/60 (Tutorial 01, cuña 9); 45/000 → 000/45 (manual de teoría de túneles, §7.3, s₁) | ±0,5° y ±0,005° |
  | RF-18 | Manual de teoría de túneles, §7.2: túnel 000/00 con ejes x Este, y arriba, z Sur; normales hacia dentro de la cuña n₁ = (0, 0,7071, −0,7071) = +R n(45/000), n₂ = (−0,6124, −0,7071, 0,3536) = −R n(45/060), n₃ = (0,6124, −0,7071, 0,3536) = −R n(45/300) | ±1e-4 |

  - Casos cerrados de RF-18: eje 000/00 → (Este, arriba, Sur); eje 000/90 → X Este, Y Norte,
    Z arriba; R · Rᵀ = I y det R = +1; un tensor conserva traza y valores propios, y con el eje
    000/00 se permuta como los ejes.
  - Identidades: polo de polo = plano; ida y vuelta en todas las conversiones y rotaciones a
    1e-12°; n₁ × n₂ perpendicular a las dos normales; punto de tres planos que cumple las tres
    ecuaciones a 1e-9 m.
  - RF-10 y RF-22: casos cerrados (350° + 15° E → 005°; diferencia entre 359,9999° y 0° = 0,0001°).
  - Regla 7: la tol de RF-14 mueve el resultado (dos planos a 0,5°: intersección con la tol por
    defecto, «sin intersección» con tol = 1°).
- **Rendimiento**: 10⁶ conversiones o intersecciones en menos de 0,5 s en el PC de desarrollo.
- Sin textos de interfaz: los errores son códigos que traduce la interfaz (regla 2).

## UX

No toca la interfaz. Los nombres y el formato que verá el usuario se fijan aquí para que los dos
programas digan lo mismo:

- Nombres: «Dip» / «Buzamiento», «Dip direction» / «Dirección de buzamiento», «Strike» /
  «Rumbo», «Trend» / «Dirección», «Plunge» / «Inmersión», «Pole» / «Polo».
- Formato: un plano como buzamiento/dirección de buzamiento (60/030) y una línea como
  dirección/inmersión (330/41), con los acimuts a tres cifras.

## Casos límite

- Planos horizontales (conservan la α dada; desde una normal, α = 0° y marca de horizontal) y
  verticales (conservan la α dada; 90/α y 90/(α + 180°) son el mismo plano con U y L
  intercambiados, RF-4).
- Dos planos de igual rumbo: intersección horizontal, con trend en [0°, 180°) (RF-13).
- Línea vertical: conserva el trend dado; desde un vector, trend 0° y marca de vertical (RF-8). El
  eje de un pozo (p = 90°) sigue orientando Y con su trend (RF-18).
- Plunge exactamente 0°: al llevarla al hemisferio inferior conserva el trend dado (RF-23).
- Plunge negativo: válido en una línea con sentido; buzamiento negativo, rechazado (RF-7).
- Ángulos cerca de 0° y de 360° (359,9999° frente a 0°): RF-6 y RF-22.
- Tres planos con dos paralelos; tres planos que se cortan en una recta (prismas): RF-15.
- Punto sobre el plano al orientar una normal: «indeterminada» (RF-21).
- Plano vertical en la dirección de su rumbo: buzamiento aparente «indeterminado» (RF-12).
- Lotes vacíos (N = 0) y lotes con casos inválidos mezclados.

## Fuera de alcance

- La proyección estereográfica (spec 003) y la estadística de orientaciones (specs 010 y 011).
- El origen de los ejes de cada programa: lo declara cada programa (RF-19).
- Los formatos de entrada propios de cada programa: coeficientes Norte/Este/Abajo (I-003, RF-20),
  el «Vector» de las cargas (S-008, RF-4), las orientaciones «locales» de bulones respecto al eje
  del túnel (I-009, RF-6), y el ajuste de buzamiento aparente de OGR SupraBlock (S-001, RF-15;
  S-005, RF-6), que se construye con RF-12: un ψ negativo equivale al plano (|ψ|, β + 180°).
- Orientaciones en sondeos (alfa/beta de testigo orientado) y en formatos de cuadrante (N30E).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Los casos de «Validación numérica» con su fuente citada en el test.
- [x] Docstrings con la referencia de cada fórmula y el convenio de ejes.

## Decisiones de la reevaluación

[DECIDIDO 2026-12-06, propietaria, tras `/sdd-clarify`]

- **Ejes locales** (era duda abierta): el núcleo fija el convenio de I-003 (RF-18, RF-19), que
  coincide con la ayuda y el manual de teoría del programa de referencia de túneles. Una página de
  su ayuda (fuerza sísmica) dice «Z positivo mirando por el eje», que con X a la derecha e Y arriba
  sería levógiro: se sigue el manual de teoría (túnel al Norte → z Sur) y la regla de la mano
  derecha.
- **Buzamiento aparente** (era duda abierta): el ajuste es de OGR SupraBlock (S-001, RF-15;
  S-005, RF-6) y se mide en la dirección de buzamiento de la cara; el núcleo da RF-12 con su signo.
- **Tolerancia** (era duda abierta): numérica, en grados, 1e-4° por defecto y parámetro (RF-14,
  RF-15); las reglas de ingeniería (1° de I-004, 0,5° de I-008) son de cada programa.
- **Sentido de la normal**: la de RF-4 es la canónica; el sentido que pida un bloque (hacia
  dentro, hacia fuera, hacia la excavación) se obtiene con RF-21.
- **Plunge negativo**: válido en líneas con sentido; RF-23 las lleva al hemisferio inferior.
  Buzamiento negativo: se rechaza.
- **Declinación**: se suma a los acimuts, positiva al Este (ayuda del programa de referencia de
  estereografía y convenio geodésico; la tesis de 1989 de ese programa usa el signo contrario y no
  se sigue).
- **Añadidos**: diferencia de acimuts (RF-22, para los límites laterales de S-003) y rotación de
  tensores (RF-18, para I-008).
- **Validación**: los casos de Hoek y Bray (1981, cap. 3) y las normales de ORWA se sustituyen por
  casos de `../Referencias/`: Wyllie y Mah (2004), añadido ese día por la propietaria, trae las
  ecuaciones y el ejemplo vectorial de Hoek y Bray (1981); ORWA usa la misma fórmula que RF-4 y no
  contrasta nada (vuelve en las specs 004 y 006).

## Dudas abiertas

Ninguna.
