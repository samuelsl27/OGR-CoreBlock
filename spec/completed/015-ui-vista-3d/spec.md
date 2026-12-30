# Spec 015 — Vista 3D de bloques

> Estado: **completada** (2026-12-07). Reevaluada con `/sdd-clarify`, planificada e implementada el mismo día a
> petición de la propietaria (adaptarla al estado del código, de la bibliografía y de
> la documentación, planificarla y hacer todas sus tareas); la propietaria hizo la demostración manual el
> mismo día. Las decisiones de la reevaluación están
> al final, con su evidencia; las que no tienen fuente están marcadas **[SIN FUENTE]**.
>
> Cambio del 2026-12-11 (RF-23 a RF-37 nuevos: segmentos que se eligen, asas que mueven extremos de
> segmentos, dato rápido de un segmento, reglas, nombres de panel del programa, cámara fijada por el
> programa y datos nuevos sin encuadrar, a petición de OGR InfraBlock): **aprobado** (2026-12-11), y
> reevaluado y aprobado otra vez el mismo día con RF-23 a RF-36 corregidos y RF-37 nuevo; plan y tareas
> aprobados; **implementado** el mismo día (T14 a T33) y publicado en la `v0.1.3` (2026-12-11, PR #31, a
> petición de la propietaria). Pendientes: la serie de tiempos con la máquina libre y la demostración manual
> de la propietaria.
>
> Cambio del 2026-12-11 (2) (RF-38 nuevo: las reglas en los ejes del programa, por el aviso de OGR
> InfraBlock al adoptar la `v0.1.3`): **aprobado** (2026-12-11), con el nombre del eje; plan y tareas
> aprobados; **implementado** el mismo día (T34 a T37) y publicado en la `v0.1.4` (PR #34).
>
> Cambio del 2026-12-20 (RF-41 nuevo: la cara de un bloque delante de una superficie del contexto en su mismo
> plano, petición de OGR SupraBlock, su R01-38): **implementado** el mismo día (T47) y publicado en la `v0.1.20` (PR #77 y #78).
>
> Cambio del 2026-12-20 (2) (RF-15 ampliado: un programa congelado pregunta a un proceso hijo si VTK dibuja, petición
> de OGR SupraBlock, su spec 021, RF-20): **implementado** el mismo día (T48) y publicado en la `v0.1.21` (PR #80 y #81).

> Cambio del 2026-12-23 (RF-42 a RF-44 nuevos: rótulos junto al punto que da el programa, contornos con el color de su
> leyenda y leyenda de los segmentos, a petición de OGR InfraBlock): **implementado** el mismo día (T49 a T51), sin
> publicar.

> Cambio del 2026-12-25 (RF-45 a RF-47 nuevos: modo alámbrico y grosor de las aristas, a petición de OGR SupraBlock, su
> R02-28): **implementado** el mismo día (T52 a T54), sin publicar.

> Cambio del 2026-12-25 (2) (RF-7 ampliado: el sentido del giro con el ratón, a petición de la propietaria):
> **implementado** el mismo día (T55) y publicado en la `v0.1.31`.

> Cambio del 2026-12-28 (RF-48 nuevo: la vista no atiende avisos mientras se pinta; en Mac el programa se cerraba, ficha
> R03-53 de la Revisión 03 de OGR SupraBlock): **implementado** el mismo día (T56) y publicado en la `v0.1.33`.

> Cambio del 2026-12-29 (RF-49 y RF-50 nuevos: en Mac, las caras que se salen de la vista no desaparecen):
> **aprobado** (2026-12-29); plan y tareas (T57 a T62), también. T57, hecha: el recorte devuelve las
> caras, pero en Mac faltan además líneas: RF-49 y RF-50, **ampliados a las líneas** y aprobados el mismo día;
> el plan y las tareas de las líneas (T58 a T64), también. T63, hecha: el recorte devuelve también las líneas;
> dos ajustes de RF-50, aprobados el mismo día. T58, T64, T59, T60, T61 y T62, hechas; publicado en la `v0.1.34`.
> En Mac no falta nada con el recorte; sin probar en uno con tarjeta gráfica.

## Dependencias

> **Se comprueban antes de empezar cualquier fase de esta spec** (clarificación,
> plan, tareas, implementación), como dice la regla 10 de `AGENTS.md`. Si una
> dependencia **dura** no está hecha, no se empieza: se avisa a la propietaria
> con la lista de lo que falta. Una **blanda** no bloquea: la spec se hace sin
> ella y la conecta cuando llega (el plan dice cómo). Antes del plan, además, la
> spec se **reevalúa** contra el estado actual del código y de las specs de las
> que depende (`/sdd-clarify`): el software avanza y lo escrito hoy puede haber
> quedado atrás.

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock (`v0.2.0` al
hacerla; `v0.2.1` desde la `v0.1.1` del núcleo, sin cambios para la vista): la
vista usa lo que ya trae (`tr()`, `add_translations`, `on_language_changed`, temas y `theme_color`,
`ColourScaleLegend`, `ContourSettings` y sus paletas, `NumberBox`, `disabled_reasons`,
`testing.texts` y `testing.menus`); no necesita nada nuevo de OGR-GUI. VTK 9 y pyvista, del mismo
extra.

La necesitan (dependencia dura): I-011, S-010 (roadmap de Block; coincide con esta tabla). El cambio del
2026-12-11 no cambia esta tabla ni la dependencia externa (no necesita nada nuevo de OGR-GUI); I-011, ya
terminada (`spec/completed/011-vistas` de OGR InfraBlock), lo tiene como dependencia **blanda** (funciona
sin él con la `v0.1.2`).

Última reevaluación: 2026-12-29, para el cambio del mismo día (contra `scene.py` en la `v0.1.33` y las tres medidas en Mac
de `tasks.md`): C-004 sigue hecha y no necesita nada nuevo de OGR-GUI. Las anteriores:

Última reevaluación: 2026-12-28, para el cambio del mismo día (contra `scene.py` y `canvas.py` en la `v0.1.32`): C-004
sigue hecha y no necesita nada nuevo de OGR-GUI. Las anteriores:

Última reevaluación: 2026-12-25, para el cambio del mismo día (contra `ui/view3d/` en la `v0.1.29` y los contextos que
dan los dos programas): C-004 sigue hecha; no necesita nada nuevo de OGR-GUI. Para el cambio del 2026-12-25 (2), el
mismo día: contra `orbit` de `camera.py` en la `v0.1.30`; tampoco necesita nada nuevo. Las anteriores:

Última reevaluación: 2026-12-07 (`/sdd-clarify` contra C-004, hecha —`block` y `BlockResult` con
sus partes convexas, vértices, caras y el bloque no acotado o vacío como `valid` falso—; C-014, hecha
—`ui/colours.py`, que deja aquí sus estados nuevos, el patrón de acciones, menú contextual, idioma y
tema, y el texto de estado—; OGR-GUI `v0.2.0`; las specs que la necesitan (S-010 RF-2, RF-4, RF-6,
RF-7, RF-11, RF-22–RF-24 e I-011 RF-2, RF-6–RF-9, RF-12–RF-14, RF-17, RF-18, RF-22 y su requisito
de rótulos) y el análisis de interfaz de los dos programas de referencia: capturas 001, 060, 140 y
141 y el tutorial 1 de la ayuda del de taludes (`../../SupraBlock/Referencias/`), capturas 050–055 y
`04_resultados_y_salidas.md` del de túneles (`../../InfraBlock/Referencias/`)). C-004 está hecha
(`spec/completed/`, «Hecho» en el roadmap).

Última reevaluación: 2026-12-11, para el cambio del mismo día (`/sdd-clarify` contra el código de
`ogr_coreblock/ui/view3d` de la `v0.1.2`; C-004, que cambió el 2026-12-08 —RF-23 y RF-24, bloques
compuestos en lote— sin tocar `BlockResult` ni lo que usa `Block3D.from_result`; OGR-GUI `v0.2.1`; I-011
terminada y su petición; la ayuda del programa de túneles de referencia sobre bulones sueltos, medida de
longitudes y ángulos, coordenadas 3D y nombres de las vistas ortogonales, y su captura 050). 23 dudas,
resueltas en «Decisiones de la reevaluación del 2026-12-11» del cambio.

Última reevaluación: 2026-12-20, para el cambio del mismo día (contra `Scene._build` de `ui/view3d/scene.py` en la
`v0.1.19`, y cómo entregan el contexto OGR SupraBlock, la roca y la freática, y OGR InfraBlock, la excavación). C-004
sigue hecha; no necesita nada nuevo de OGR-GUI. Para el cambio del 2026-12-20 (2), el mismo día: contra `_probe` de
`scene.py` en la `v0.1.20` y la copia local de OGR SupraBlock (`gui/opengl_probe.py`, su spec 021).

## Contexto y objetivo

Los dos programas de referencia enseñan el resultado en 3D: el de taludes, el talud translúcido con
el bloque opaco, cubo de vista, ejes y bloques que se arrastran para separarlos (análisis de
interfaz, `../../SupraBlock/Referencias/`, capturas 001, 060, 140); el de túneles, cuatro vistas
(planta, perspectiva, alzado frontal y lateral) con cada cuña en su color y su número junto al
vértice, flecha de norte y un deslizador que saca las cuñas de su hueco
(`../../InfraBlock/Referencias/`, `04`, captura 050). En el de túneles las etiquetas de las vistas
salen corruptas («Sno» por «Top»); la guía de interfaz (B10) recoge lo que se toma y lo que no.

La vista es la misma pieza en los dos programas: va en `ogr_coreblock.ui`, con VTK por pyvista
(decisión del 2026-12-06), y recibe del programa la geometría (bloques de la spec 004, mallas de la
masa de roca, del talud o de la excavación, segmentos y flechas) con sus colores. No calcula nada del
análisis ni guarda nada: dibuja lo que le pasan y avisa con señales (bloque elegido, opciones
cambiadas, texto para la barra de estado).

## Usuarios / actores

- El geotécnico, que entiende el mecanismo viendo el bloque.
- OGR SupraBlock (talud, cuña, plana, vuelco) y OGR InfraBlock (excavación, cuñas de perímetro y de
  frente), que llenan la vista.

## Historias de usuario

- H1: Como geotécnico quiero ver la masa de roca translúcida y los bloques opacos en sus colores,
  para saber dónde está cada uno.
- H2: Como geotécnico quiero separar un bloque (o todos) de su hueco, para ver su forma.
- H3: Como geotécnico quiero girar con el cubo de vista, encuadrar y saltar a planta, alzado,
  perfil o perspectiva, o ver las cuatro a la vez.
- H4: Como geotécnico quiero hacer clic en un bloque y que se seleccione en la tabla y en la
  estereográfica.
- H5: Como geotécnico quiero sacar una imagen de la vista para el informe.

## Requisitos funcionales (EARS)

La numeración es estable: los requisitos añadidos en la reevaluación llevan los números 17 a 22.
Unidades internas: metros y grados (AGENTS.md); ejes globales x Este, y Norte, z arriba (spec 002).

Contenido:

- **RF-1** (ubicuo): EL SISTEMA dibujará las superficies de contexto que le pase el programa (masa de
  roca, talud, excavación) translúcidas, con opacidad por defecto 0,3 y ajustable entre 0 y 1 (la de
  cada superficie, si el programa la fija, manda sobre la general).
- **RF-2** (ubicuo): EL SISTEMA dibujará cada bloque opaco con su color (o un color por cara, I-011
  RF-9) y sus aristas, y una etiqueta con su nombre junto a su vértice más visible: de los vértices
  del contorno del bloque en pantalla, el más alejado del centro del bloque en pantalla, con la
  etiqueta por fuera; las etiquetas que se taparían entre sí no se dibujan.
- **RF-3** (ubicuo): EL SISTEMA dibujará capas opcionales que le pase el programa: segmentos
  (bulones, con un color por segmento, p. ej. por modo de fallo), flechas (fuerzas, dirección de
  deslizamiento) y valores escalares por cara o por vértice de un bloque o de una superficie
  (presión de agua) con los ajustes de contorno de OGR-GUI (`ContourSettings`) y su leyenda de
  color (`ColourScaleLegend`). Los segmentos y las flechas que el programa ata a un bloque se
  mueven con él al separarlo.
- **RF-4** (ubicuo): EL SISTEMA mostrará siempre en cada vista los ejes (E, N, arriba), una flecha de
  norte y un cubo de vista con sus seis caras etiquetadas y traducidas («Top», «Bottom», «N», «S»,
  «E», «W» / «Arriba», «Abajo», «N», «S», «E», «O»); al pulsar una cara, la vista mira esa cara
  desde fuera, en proyección paralela.

Vistas:

- **RF-5** (ubicuo): EL SISTEMA ofrecerá las vistas planta, alzado frontal, alzado lateral (perfil)
  y perspectiva, orientadas por la dirección de mirada del alzado frontal que da el programa como un
  azimut (p. ej. el trend del eje del túnel, o la dirección de buzamiento del talud más 180° para
  mirar la cara): el alzado frontal mira en horizontal hacia ese azimut; el perfil, hacia el azimut
  menos 90° (desde la derecha del alzado); la planta, hacia abajo con ese azimut arriba en la
  pantalla; la perspectiva, desde arriba y a un lado; y una disposición de cuatro vistas a la vez
  (planta arriba a la izquierda, perspectiva arriba a la derecha, alzado abajo a la izquierda, perfil
  abajo a la derecha), cada una con su nombre legible y traducido («Plan», «Perspective», «Front»,
  «Side» / «Planta», «Perspectiva», «Alzado», «Perfil»). Las tres vistas ortogonales van en
  proyección paralela y la perspectiva, en perspectiva cónica.
- **RF-6** (evento): CUANDO cambie la geometría o se pida «encuadrar», EL SISTEMA encuadrará lo que
  importa conservando la dirección de mirada: los bloques visibles (en su posición separada) con sus
  capas; si no hay bloques, las superficies de contexto (salvo los datos que el programa pasa pidiendo
  conservar las cámaras, RF-37, cambio del 2026-12-11).
  CUANDO unos datos nuevos traigan otro rumbo del frente, pondrá cada panel en su vista para ese rumbo
  y la encuadrará, salvo con RF-37 (cambio del 2026-12-15 (2)).
- **RF-7** (ubicuo): EL SISTEMA permitirá girar (arrastre con el botón izquierdo fuera de un bloque
  que se pueda arrastrar), desplazar (arrastre con el botón central, o con el izquierdo y Mayúsculas)
  y acercar (rueda) con el ratón, con el eje vertical siempre hacia arriba de la pantalla, y volver a
  la vista anterior. Al girar, la parte cercana de la escena sigue al cursor en los dos ejes: arrastrar
  hacia abajo levanta el ojo y arrastrar hacia arriba lo baja (cambio del 2026-12-25 (2)).

Separar y seleccionar:

- **RF-8** (ubicuo): EL SISTEMA trasladará los bloques fuera de su posición con un deslizador de −100
  % a 100 % (0 = en su sitio; el 100 % es la diagonal de la caja de los bloques en su sitio), cada uno
  en la dirección que le pase el programa (la de deslizamiento o la de caída; un bloque sin dirección
  no se mueve; un valor negativo los lleva hacia dentro, I-011 RF-14), sin cambiar la geometría
  calculada, y tendrá una orden que los devuelve a todos a su sitio.
- **RF-9** (opcional): DONDE el programa lo permita, EL SISTEMA dejará arrastrar un bloque con el
  ratón a lo largo de su dirección de separación, solo hacia fuera (bajar el cursor lo saca si la
  dirección se ve de frente). Un asa o un segmento elegible delante del bloque ganan al arrastre (RF-24,
  cambio del 2026-12-11).
- **RF-10** (evento): CUANDO se haga clic en un bloque, EL SISTEMA lo resaltará con sus aristas
  gruesas en el color de selección del tema (contraste ≥ 3:1 con el fondo en los dos temas) y emitirá
  su identificador; CUANDO se haga clic en el vacío, quitará la selección y emitirá un identificador
  vacío. El programa también puede elegir el bloque resaltado sin que se emita nada.
- **RF-11** (estado): MIENTRAS el cursor esté sobre un bloque, EL SISTEMA mostrará un dato rápido con
  el texto que el programa le pase para él (nombre, FS, peso, con sus unidades) y lo emitirá para la
  barra de estado; y un texto vacío al salir del bloque.
- **RF-12** (ubicuo): EL SISTEMA permitirá ocultar y mostrar cada capa (contexto, aristas, etiquetas,
  segmentos, flechas, valores escalares) y cada bloque, y mostrar de nuevo todos los ocultos.

Salida y tema:

- **RF-13** (ubicuo): EL SISTEMA copiará la vista al portapapeles y la guardará como PNG al tamaño
  pedido, con sus ejes, norte, cubo, etiquetas y título, con fondo del tema o transparente.
- **RF-14** (ubicuo): EL SISTEMA tomará el fondo, el texto, las aristas y los colores de estado del
  tema claro u oscuro de OGR-GUI y redibujará al cambiar de tema.
- **RF-15** (no deseado): SI no hay aceleración 3D o VTK no puede crear su contexto, ENTONCES EL
  SISTEMA mostrará en el sitio de la vista un mensaje que lo diga y qué hacer, sin cerrar el
  programa; las órdenes siguen funcionando.
- **RF-16** (ubicuo): EL SISTEMA pasará todo texto visible por `tr()` con su traducción al español, y
  rehará sus textos al cambiar de idioma.

Añadidos en la reevaluación:

- **RF-17** (no deseado): SI un bloque, una superficie, una capa o los datos traen coordenadas no
  finitas, caras con índices fuera de rango o con menos de tres vértices, una opacidad fuera de [0, 1],
  claves repetidas o una capa atada a un bloque o a una superficie que no existe, ENTONCES EL SISTEMA
  lanzará `ValueError` al recibir los datos (error del programador, como en la spec 014 RF-20).
- **RF-18** (estado): MIENTRAS no haya ningún bloque que dibujar, EL SISTEMA mostrará el contexto con
  el texto «No blocks to show» / «No hay bloques que mostrar»; y MIENTRAS haya bloques degenerados o
  no acotados (spec 004), no los dibujará y dirá cuántos («Blocks not drawn (empty or unbounded): 2» /
  «Bloques sin dibujar (vacíos o no acotados): 2»).
- **RF-19** (ubicuo): EL SISTEMA dará sus órdenes como acciones con nombre que el programa puede
  poner en su barra de menús (B7), las mismas que forman el menú contextual; una orden que no se
  puede usar estará deshabilitada y dirá por qué (B6).
- **RF-20** (evento): CUANDO se pulse Escape durante un giro, un desplazamiento o el arrastre de un
  bloque, EL SISTEMA lo cancelará y devolverá la vista y el bloque a como estaban, sin cerrar el
  diálogo que contenga la vista.
- **RF-21** (ubicuo): EL SISTEMA construirá un bloque de la vista a partir de un caso de un
  `BlockResult` de la spec 004, con todas sus partes convexas; uno no válido (vacío, plano o no
  acotado) queda sin geometría y cuenta para RF-18.
- **RF-22** (evento): CUANDO cambie una opción (disposición, opacidad, separación, capas, bloques
  ocultos), EL SISTEMA redibujará y emitirá una señal con las opciones nuevas, que se pueden escribir
  y leer como un diccionario para que el programa las guarde.

## Requisitos no funcionales

- **Rendimiento** (PC de desarrollo, la mejor de tres medidas, a 1366 × 768): primera imagen en
  menos de 1 s; girar a 30 imágenes por segundo o más (un paso de giro con su dibujo en menos de
  33 ms) con 200 bloques de hasta 12 caras y una superficie de contexto de 5000 triángulos; a 15 o
  más (67 ms) con 2000 bloques; cambiar la geometría de un bloque o la separación en menos de 100 ms.
  Segmentos que se eligen y asas: ver el cambio del 2026-12-11.
- **Exactitud**: lo que la vista dibuja encima (etiquetas, ejes, cubo) y lo que elige con el ratón
  cae a menos de 1 píxel de donde VTK proyecta el mismo punto.
- **Idiomas**: inglés y español, también en el cubo de vista y en los nombres de las vistas.
- **Tests**: sin pantalla, con renderizado fuera de pantalla; si el entorno no tiene OpenGL 3.2 para
  VTK, los tests que pintan en 3D se omiten con su motivo (spec 001, RF-16) y los demás corren.
  Con el renderizador por software de Apple (la máquina virtual de macOS de la integración continua)
  se omiten además, con su motivo, los que comparan con la imagen sin recortar, que allí sale incompleta
  (RF-49, cambio del 2026-12-29). Hasta entonces se omitía lo que comprueba el contexto translúcido.
- Licencias de VTK y pyvista compatibles con AGPL (`tech-stack.md`: BSD-3 y MIT).

## UX

Reglas de la guía de interfaz: B4 (los colores de cada bloque, los mismos que en la tabla, la
estereográfica y el informe —los da el programa—; estados con color y con forma: la selección, con
aristas gruesas), B5 (el bloque crítico destacado y su FS en el título de la vista, que da el
programa), B6 (lo deshabilitado dice por qué), B7 (cada orden de la vista también en el menú del
programa), B8 (Escape cancela solo el gesto en curso), B10 (translúcido lo que contiene y opaco lo
que se mueve; separar bloques; cubo, norte y ejes siempre visibles; etiquetas legibles; encuadre
automático), B12 (unidades en los datos rápidos, que escribe el programa).

Lista por pieza (marcada al validar, 2026-12-07, con capturas en los dos idiomas y los dos temas a
1366×768: un talud con una cuña, bulones, una flecha y presión de agua, y cuatro vistas de cuñas
alrededor de una excavación):

- [x] La acción está en un menú y en el buscador de órdenes: cada orden es una acción con clave que el
      programa pone en su barra de menús (`fill_menu`, RF-19; `ogr_ui.testing.menus` sin ninguna
      inalcanzable); el buscador de órdenes es de cada programa.
- [x] Lo deshabilitado dice por qué: las capas que no hay, «Previous view» sin historial, «Hide block»
      sin bloque elegido, «Show all blocks» sin ocultos, «Reset block translation» con los bloques en su
      sitio (`disabled_reasons.gate`, ninguna gris en silencio) y el deslizador sin direcciones (consejo).
- [x] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color: los colores son del programa (o la paleta de Okabe e Ito); la selección, con
      aristas gruesas además del color (`ui/colours.py`, contraste ≥ 3:1); cada bloque, con su etiqueta.
- [x] Cada número lleva su unidad o criterio: el deslizador y la opacidad en «%», la leyenda con el
      título y la unidad del programa, los datos rápidos con las unidades que escribe el programa.
- [x] Cambiar un dato recalcula y redibuja: separar, opacidad, capas y datos nuevos redibujan al
      momento (< 30 ms con 200 bloques).
- [x] Las entradas numéricas seleccionan al entrar y validan en línea (`NumberBox` de OGR-GUI con su
      rango; el deslizador y su campo, sincronizados).
- [x] Escape cierra solo el editor activo; todo se deshace: Escape deshace el giro, el desplazamiento o
      el arrastre en curso y no cierra el diálogo; la vista anterior vuelve con «Previous view».
- [x] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [x] Ningún nombre del programa de referencia (regla 9; `tests/test_rule9.py`).
- [x] La lista de OGR-GUI: textos por `tr()` sin nada fuera del censo; colores de `theme_color()`;
      leyenda `ColourScaleLegend` y ajustes `ContourSettings`; probada sin pantalla, sin `exec()` y sin
      dejar estado; menú contextual con `popup`.

## Casos límite

- Ningún bloque: la vista con el contexto solo y el texto de RF-18; sin nada, el mismo texto.
- Bloques diminutos junto a una masa enorme: el encuadre es el de los bloques, no el de la masa
  (RF-6).
- Bloques degenerados o no acotados (spec 004): no se dibujan y se dice cuántos (RF-18).
- Una dirección de separación que se ve de frente: el arrastre usa el movimiento vertical del cursor
  (RF-9).
- Ventana muy pequeña (en un diálogo, 200 px) o muy grande; pantallas de alta densidad (la imagen se
  pinta a la densidad de la pantalla).
- Cambio de tema o de idioma con la vista abierta.
- Planta exacta (mirada vertical): girar sigue sin voltear la imagen.

## Fuera de alcance

- Construir la geometría (cada programa y spec 004) y calcular colores por resultado (cada
  programa).
- Exportar la geometría 3D (DXF u otros formatos) y la animación de la caída (I-011 RF-15 la monta
  el programa con la separación de RF-8).
- Cortes y secciones 2D acotadas (cada programa).
- Medir longitudes y ángulos (I-011 RF-16) y anotaciones: del programa.
- Las coordenadas del cursor en la barra de estado de las vistas ortogonales (I-011 RF-8): del
  programa, que puede pedir la proyección de la cámara a la vista.
- Guardar las opciones en el proyecto (cada programa, con la señal de RF-22) y deshacer (la pila de
  cada programa).

## Criterios de finalización

- [x] Todos los RF con su test en verde y la suite entera en verde.
- [x] Medida de rendimiento con los números de arriba, apuntada en la validación.
- [x] La lista por pieza marcada, con capturas en los dos temas y los dos idiomas.
- [x] Demostración manual con pantalla: girar, separar, arrastrar y elegir un bloque (la
      propietaria, 2026-12-07).

## Decisiones de la reevaluación

[DECIDIDO 2026-12-07, en la reevaluación pedida por la propietaria; para su revisión]

- **Cuatro vistas en la pieza común** (era duda abierta). La disposición de cuatro vistas es una
  opción de la vista (`layout`), no cuatro instancias: I-011 la necesita (RF-6, RF-7: maximizar un
  panel) y hacerla una vez evita dos copias; el de taludes usa una sola. Un doble clic en un panel lo
  deja como única vista (maximizar) y la orden «Four views» vuelve a las cuatro.
- **Color por defecto de un bloque** (era duda abierta): los colores son del programa (B4: los
  mismos que en su tabla) y del resultado (fuera de alcance). Si el programa no da ninguno, el bloque
  toma por su orden uno de los ocho colores de la paleta de Okabe e Ito (2008), distinguibles con
  daltonismo, en `ui/colours.py`; y nunca va solo: lleva su etiqueta.
- **Renderizado sin pantalla en la integración continua** (era duda abierta): los tests que pintan
  preguntan antes, en un proceso aparte (para que un fallo de OpenGL no tumbe el de los tests), si
  VTK puede pintar fuera de pantalla; si no, se omiten con su motivo. El resto de la vista (datos,
  cámara, selección, órdenes, etiquetas) se prueba siempre.
- **El contexto translúcido con el renderizador por software de Apple** (cambio del 2026-12-07, para
  publicar la `v0.1.0`; la propietaria pidió «hacer los cambios necesarios para etiquetarla»). En la
  máquina virtual de macOS de la integración continua el contexto translúcido no se dibuja, ni con la
  translucidez independiente del orden de VTK ni con la mezcla simple (cinco intentos del 2026-12-07).
  Allí, y solo con ese renderizador, los tests omiten con su motivo lo que comprueba ese dibujo; en
  Windows, Linux (también llvmpipe) y en un Mac con tarjeta gráfica se sigue comprobando. Sigue
  pendiente diagnosticarlo y comprobarlo en un Mac con tarjeta gráfica (`tasks.md`). Alternativas
  descartadas: dejar la integración continua en rojo (la lista de publicación pide verde); omitir
  los tests enteros en macOS (se perdería lo demás que comprueban).
- **La vista se pinta como imagen** **[SIN FUENTE]** (desfasado: la spec daba por supuesto el widget
  nativo de pyvistaqt). Con Qt sin pantalla (`QT_QPA_PLATFORM=offscreen`, el de los tests) la ventana
  nativa de VTK no tiene contexto («Render window is not current», comprobado el 2026-12-07 con
  pyvistaqt 0.14 y VTK 9.7), así que el camino real no se podría probar. VTK pinta fuera de pantalla y
  Qt pinta esa imagen y, encima, el cubo, los ejes, el norte, las etiquetas y los títulos con sus
  fuentes, su tema y `tr()`: un solo camino en pantalla, en los tests y en el PNG. Medido: 6 ms por
  imagen con 200 bloques y 3 ms con 2000 en una malla. pyvistaqt queda en el extra sin usarse: quitarlo
  es un cambio de dependencias que decide la propietaria.
- **Ratón** (desfasado: «como en la vista 3D de la suite», que no existe): el de la ayuda del
  programa de taludes de referencia (tutorial 1: girar con el botón izquierdo fuera del bloque,
  arrastrar el bloque con el izquierdo, que sale al bajar el cursor; rueda para acercar; botón
  central para desplazar), con Mayúsculas y el izquierdo también para desplazar (un portátil sin
  botón central) **[SIN FUENTE]**. El giro es de plato: alrededor de la vertical y del eje horizontal
  de la pantalla, sin voltear la imagen.
- **Dirección de mirada** (RF-5): un azimut del programa, el de la mirada del alzado frontal; el
  perfil desde la derecha y la planta con ese azimut arriba, como la proyección del tercer diedro y
  como el programa de túneles de referencia (captura 050: el túnel vertical en planta). La
  perspectiva de partida mira con azimut el frontal más 30° y 30° hacia abajo **[SIN FUENTE]**.
- **Etiqueta junto al vértice más visible** (RF-2, era ambiguo): el vértice del contorno en pantalla
  más alejado del centro del bloque, con la etiqueta por fuera, como el número junto al vértice de la
  captura 050 **[SIN FUENTE]** para la regla exacta.
- **Separación** (RF-8, era ambiguo): la dirección es la del programa (S-010 RF-7, I-011 RF-14); la
  vista no sabe cuál es la cara libre, así que sin dirección el bloque no se mueve. El recorrido, en
  tanto por ciento de la diagonal de los bloques, para que el deslizador sirva igual en una cuña de
  1 m y en una de 50 m **[SIN FUENTE]**; negativo, hacia dentro (I-011 RF-14).
- **Encuadre** (RF-6, caso límite «Bloques diminutos»): a los bloques, y al contexto solo si no hay
  bloques.
- **Selección** (RF-10): aristas gruesas en un color de estado nuevo, `selection`, en `ui/colours.py`
  (contraste ≥ 3:1 con el fondo, como `failure`): forma y color (B4). La selección es del programa:
  la vista emite y el programa decide (como la spec 014 RF-14).
- **Datos rápidos** (RF-11): el texto es del programa, ya traducido y con unidades (B12); la vista lo
  enseña como dato emergente y lo emite para la barra de estado, como el texto de estado de la 014.
- **Capas atadas a un bloque** (RF-3): las flechas de fuerza y los bulones de un bloque se mueven
  con él; los de la roca, no.
- **Órdenes como acciones** (RF-19), **Escape** (RF-20), **datos inválidos** (RF-17), **estado
  vacío** (RF-18), **bloque desde la spec 004** (RF-21) y **opciones como diccionario** (RF-22): de
  B6–B8 y de la spec 014, que la spec citaba sin un RF que los pidiera, y de la tabla de
  dependencias (C-004).
- **Objetivos de rendimiento** (era duda): se aceptan los del borrador, medidos a 1366 × 768.
- **Fuera de alcance** (I-011 RF-8, RF-16): las coordenadas del cursor y la medida son del programa.

## Cambio 2026-12-11: segmentos que se eligen, asas, reglas, nombres de panel y cámara (RF-23 a RF-37)

[APROBADO 2026-12-11 por la propietaria (RF-23 a RF-36); reevaluado el mismo día con `/sdd-clarify`
(23 dudas, que la propietaria encargó resolver razonándolas con la ayuda del programa de túneles de
referencia, `../../InfraBlock/Referencias/`): RF-23 a RF-36 corregidos y RF-37 nuevo, **aprobados** por la
propietaria el mismo día.] Petición de OGR InfraBlock del 2026-12-11
(`../../Promps/2026_12_11_infrablock_pide_coreblock_vista_3d.md`), spec I-011, decisión 36 de su
reevaluación (y 13, 20, 23): mover un bulón suelto por las asas de su cabeza y de su final (I-009 RF-14,
I-011 RF-13), arrastrar los extremos de la medida (I-011 RF-16), el dato emergente de un bulón en 3D
(I-011 RF-18), reglas en los paneles ortogonales (I-011 RF-6), los nombres de panel de un pozo vertical
(I-011 decisión 12: el programa de túneles de referencia rotula los paneles ortogonales de otra forma desde
70° de inmersión) y fijar la cámara de un panel sin depender de que el objeto que devuelve la vista sea el
que usa (I-011 decisión 13). I-011 está terminada sin todo ello con la `v0.1.2` (una lista de bulones
sueltos, la medida por clics, las coordenadas en la barra de estado, el título de la vista en un pozo, los
campos copiados en la cámara) y lo conecta cuando llegue en una etiqueta. S-010 RF-22 (el dato del bulón
bajo el cursor) puede usar RF-25 sin depender de él.

Todo es opcional para el programa: sin elegir nada de esto, la vista hace lo mismo que antes (cambio
compatible).

Segmentos que se eligen:

- **RF-23** (opcional): DONDE el programa marque una capa de segmentos como elegible, CUANDO se haga clic
  sobre uno de sus segmentos (RF-24), EL SISTEMA lo elegirá, lo resaltará más grueso y en el color de
  selección del tema (RF-10) y emitirá la clave de la capa y el índice del segmento; si había un bloque
  elegido, lo quitará y emitirá antes la selección de bloque vacía de RF-10. Un clic en un bloque quitará
  el segmento elegido y emitirá antes una selección de segmento vacía; un clic en el vacío quitará lo que
  hubiera elegido y emitirá solo su selección vacía. El programa también puede elegir un segmento o un
  bloque sin que se emita nada, y elegir uno quita el otro.
- **RF-24** (ubicuo): EL SISTEMA tomará como segmento bajo el cursor, para el clic, el de una capa elegible
  y, para el dato rápido (RF-25), el de una capa con textos: el más cercano cuyo dibujo visible (no tapado
  por un bloque opaco, de una capa y un bloque mostrados) pase a menos de 5 píxeles del cursor. Al pulsar,
  el orden es: una cara del cubo de vista, un asa (RF-26), ese segmento, un bloque (elegirlo o arrastrarlo,
  RF-9, RF-10) y, si no hay nada, girar; los segmentos que no cuentan no tapan al bloque. El programa
  puede preguntar qué segmento hay bajo un punto de la pantalla, como con los bloques.
- **RF-25** (estado): MIENTRAS el cursor esté sobre un segmento (RF-24) para el que el programa haya dado un
  texto, EL SISTEMA mostrará ese texto como dato rápido y lo emitirá para la barra de estado, como RF-11 con
  los bloques; un segmento sin texto no tapa el dato del bloque que haya debajo.

Asas:

- **RF-26** (opcional): DONDE el programa dé asas, EL SISTEMA dibujará cada una en su punto como un cuadrado
  en el color que le dé el programa (por defecto, la tinta del tema, cambio del 2026-12-15 (2)), mientras los segmentos que
  mueve estén a la vista, y pondrá el cursor de mover en cuatro direcciones al pasar a menos de 6 píxeles
  de ella; pulsar ahí empezará a arrastrarla, sin cambiar la selección. Cada asa mueve los extremos de
  segmento que le asigne el programa, de una o de varias capas, todos con su mismo desplazamiento.
- **RF-27** (ubicuo): EL SISTEMA moverá cada asa según la restricción que le dé el programa: sobre una
  superficie de contexto, al punto de esa superficie que se ve más cerca del cursor (sobre ella, o a menos
  de 10 píxeles de su dibujo) y, entre los que se ven igual de cerca, al más cercano en 3D a donde estaba el
  asa (así sigue por la pared que se agarró y, con la superficie de canto, conserva su profundidad); sobre
  un plano, al punto del plano bajo el cursor; o libre, en el plano de la pantalla que pasa por el punto
  donde empezó el arrastre. La restricción vale aunque la superficie esté oculta.
- **RF-28** (opcional): DONDE el asa pida enganche a una o varias clases (vértices de bloques, de
  superficies o de segmentos), EL SISTEMA la llevará al vértice de esas clases más cercano al cursor en
  pantalla a menos de 10 píxeles, aunque no esté en su restricción, y, entre los que se ven igual de cerca,
  al más cercano en 3D a donde estaba el asa; si no hay ninguno, al punto de su restricción (RF-27). Solo
  cuentan los vértices dibujados y en su sitio (de bloques y capas mostrados, de superficies que se ven, de
  ningún bloque fuera de su sitio ni de segmentos atados a él) y nunca los de los segmentos que mueve el
  propio asa. Un asa enganchada se dibuja más grande y llena.
- **RF-29** (evento): CUANDO se mueva un asa, EL SISTEMA dibujará los extremos que mueve desplazados lo
  mismo que ella y emitirá la clave del asa y su punto nuevo (metros, ejes de la spec 002); CUANDO se
  suelte, emitirá lo mismo como arrastre terminado, y los segmentos quedarán así hasta que el programa le
  pase datos nuevos.
- **RF-30** (evento): CUANDO se pulse Escape durante el arrastre de un asa, o el programa pase datos nuevos
  o cambie la disposición de los paneles mientras se arrastra, EL SISTEMA devolverá los extremos a su punto
  de partida y emitirá que el arrastre se ha cancelado (como RF-20).
- **RF-31** (no deseado): SI alguno de los segmentos que mueve un asa está atado a un bloque fuera de su
  sitio (separado con el deslizador, hacia fuera o hacia dentro, o arrastrado, RF-8, RF-9), ENTONCES EL
  SISTEMA no dibujará el asa ni dejará arrastrarla, y al pasar sobre su punto lo dirá en el texto de
  estado («Put the blocks back in place to move the ends» / «Devuelve los bloques a su sitio para mover
  los extremos»).

Reglas:

- **RF-32** (ubicuo): EL SISTEMA dibujará en cada panel con reglas (RF-33) una banda en su borde inferior y
  otra en su borde izquierdo, con el fondo del tema, y moverá hacia dentro lo que dibuja encima (ejes,
  norte, nombre del panel); las numerará con la coordenada a lo largo del eje horizontal (hacia la
  derecha) y del vertical (hacia arriba) de la pantalla, medida desde un origen que da el programa (por
  defecto, el (0, 0, 0)) y escrita en la unidad que da el programa (un factor desde el metro y su símbolo,
  que la regla muestra; por defecto, metros, «m»). Las marcas numeradas irán a pasos de 1, 2 o 5 × 10ⁿ, el
  menor con el que queden separadas al menos 60 píxeles y más que el número más ancho; los números de la
  regla vertical, girados; con los decimales que pida el paso y punto decimal, como el resto de la suite.
- **RF-33** (estado): MIENTRAS un panel esté en proyección paralela mirando como su vista ortogonal
  (planta, alzado o perfil) o una cara del cubo, EL SISTEMA dibujará sus reglas; en la perspectiva, después
  de girar el panel con el ratón o con una cámara del programa que no mire así (RF-35), no las dibujará;
  desplazar y acercar las conservan, y elegir la vista o una cara del cubo las devuelve. Las reglas son una
  capa más que se oculta y se muestra con una orden siempre habilitada, «Rulers in orthogonal views» /
  «Reglas en las vistas ortogonales», cuyo nombre dice dónde salen (RF-12, RF-19); entran en la imagen
  (RF-13) y en las opciones (RF-22).

Nombres de panel y cámara:

- **RF-34** (opcional): DONDE el programa dé el nombre de una vista (planta, alzado, perfil o perspectiva),
  ya traducido, EL SISTEMA lo rotulará en su panel y en la imagen en lugar del suyo (RF-5); un nombre vacío
  vuelve al de la vista. Al cambiar de idioma, el programa da los nombres otra vez.
- **RF-35** (ubicuo): EL SISTEMA dejará al programa fijar la cámara de un panel (punto mirado, dirección de
  mirada, arriba, distancia, proyección paralela o cónica, escala y, si quiere, la vista que es), guardando
  o no la anterior para «Previous view» (RF-7), y redibujará y avisará del cambio de vista como con sus
  propias órdenes. La cámara cuenta como la vista que dice el programa (para RF-33 y el nombre del panel)
  solo si mira como ella (a 10⁻⁶ en la dirección unitaria; en una vista paralela, también en paralela); si
  no, cuenta como girada.
- **RF-37** (opcional): DONDE el programa pase datos nuevos pidiendo conservar las cámaras, EL SISTEMA no
  encuadrará (excepción de RF-6): para lo que se edita desde la vista, como un bulón movido por sus asas o
  una medida, sin que la vista salte.

Datos inválidos:

- **RF-36** (no deseado): SI los textos de una capa de segmentos no son tantos como sus segmentos, un asa no
  mueve ningún extremo o nombra una capa, un segmento o un extremo que no existen, dos asas tienen la misma
  clave, una restricción nombra una superficie que no existe o un plano de normal nula o no finita, un
  enganche nombra una clase que no existe, el origen o el factor de las reglas no son finitos o el factor no
  es positivo, se da un nombre a una vista que no existe, o la cámara que se fija es de un panel que no
  existe, no es finita o tiene la dirección de mirada nula o paralela a «arriba», ENTONCES EL SISTEMA
  lanzará `ValueError` al recibirlo (como RF-17).

Requisitos no funcionales del cambio:

- **Rendimiento** (las condiciones de arriba): arrastrar un asa, con enganche, a 30 imágenes por segundo o
  más (un paso con su dibujo en menos de 33 ms) con 200 bloques, una superficie de contexto de 5000
  triángulos y 2000 segmentos; hallar el segmento bajo el cursor entre 2000 en menos de 5 ms
  **[SIN FUENTE]**.
- **Exactitud**: el segmento elegido, las asas, el vértice enganchado y las marcas de las reglas caen a
  menos de 1 píxel de donde VTK proyecta el mismo punto, como lo demás que se dibuja encima; el punto de un
  asa sobre un plano o una superficie está en ella a 10⁻⁹ relativo al tamaño de la escena.
- **Idiomas**: el texto de RF-31, la orden de RF-33 y el símbolo por defecto de las reglas, por `tr()` en
  los dos idiomas.

UX del cambio: B4 (el segmento elegido con forma y color, como el bloque; el asa enganchada, con forma), B6
(las asas que no se pueden arrastrar dicen por qué, RF-31; la orden de las reglas nunca está gris y su
nombre dice dónde salen, RF-33), B8 (Escape cancela solo el arrastre del asa, RF-30), B10 (rótulos de panel
legibles también en un pozo, RF-34), B12 (las reglas con su unidad, RF-32). La lista por pieza se marca
otra vez al validar el cambio.

Decisiones del cambio (entrevista y aprobación de la propietaria, 2026-12-11):

- **Restricción de un asa**: plano, superficie de contexto o libre. La petición decía «sobre un plano dado,
  o libre», pero la cabeza de un bulón suelto va sobre la excavación, que es un tubo curvo: con un plano,
  el programa tendría que corregir el punto en cada movimiento. Descartadas: solo plano o libre (lo
  pedido); que el programa devuelva el punto corregido en cada movimiento.
- **Enganche en la vista**: el asa que lo pide va al vértice dibujado más cercano a 10 píxeles, la regla de
  I-011 (decisión 23), la misma para los dos programas. Descartadas: que corrija el programa en cada
  movimiento; sin enganche (el asa saltaría al soltar).
- **Reglas**: la distancia a lo largo de los ejes de la pantalla desde un origen del programa. Con azimut 0
  en planta son las coordenadas Este y Norte; en el túnel, sus coordenadas locales con el origen que elija
  I-011. Descartadas: coordenadas globales (con otro azimut no avanzan a paso constante a lo largo del
  borde). Ocultas en perspectiva (sin escala constante) y después de girar el panel: la distancia en
  pantalla ya no corresponde a ejes con sentido.
- **Una sola selección**: un bloque o un segmento, como la selección única del programa (RF-10).
  Descartadas: dos selecciones independientes; que la vista no resalte y lo haga el programa con sus
  datos.
- **La cámara que se pide hoy no cambia** (RF-35): devolver una copia en vez de la cámara que la vista usa
  rompería a I-011 (su decisión 13 copia campos en ella); es un cambio incompatible que, si se quiere, se
  anuncia una versión antes (regla 5 de «Un núcleo y dos programas»). No entra en este cambio.

Decisiones de la reevaluación del 2026-12-11 (la propietaria encargó resolver las dudas razonándolas; las
fuentes son la ayuda del programa de túneles de referencia —bulones sueltos, medida de longitudes y
ángulos, coordenadas 3D, nombres de las vistas ortogonales— y su captura 050; para su revisión):

- **Las asas no dependen de la selección** (cambia lo aprobado: «las asas solo en el segmento elegido»).
  En la referencia, al mover bulones sueltos se ven las asas de **todos** los bulones a la vez, y las de la
  medida se ven siempre; el programa decide cuándo las da (en su modo de mover bulones o de medir). Asas
  solo en el elegido obligarían a un clic más por bulón y no tapan menos, porque el programa ya las quita
  fuera de su modo. El cursor de mover en cuatro direcciones sobre el asa es el de la referencia.
- **Un asa mueve un conjunto de extremos con su desplazamiento** (RF-26, RF-29; dudas 12 y la del bulón
  entero). La referencia mueve la cabeza de un bulón suelto **trasladando el bulón entero** (longitud y
  orientación iguales; solo cambia el punto de instalación sobre la excavación) y el final, solo él (cambia
  orientación y longitud). Y el ángulo ABC de la medida de I-011 son dos segmentos que comparten B. Las
  tres cosas son la misma regla: un asa en P₀ con un conjunto de extremos; al llevarla a P, cada extremo
  se desplaza P − P₀. Cabeza: los dos extremos del bulón; final: uno; B: el final de AB y el principio de
  BC. Descartadas: un asa por extremo (no traslada el bulón ni mueve B de una vez); que la vista deduzca
  los extremos que coinciden (frágil con números reales).
- **Sobre una superficie, el punto que se ve más cerca y, a igualdad, el más cercano al anterior** (RF-27,
  duda 4). El rayo del cursor corta un tubo dos veces; un arrastre es un movimiento continuo, así que el
  asa sigue por la pared que se agarró (la intersección más cercana en 3D a la posición anterior). Y en el
  alzado que mira a lo largo del túnel la pared se ve de canto: el rayo no la corta, pero su dibujo es el
  contorno de la sección; tomar el punto de la superficie que se ve a menos de 10 píxeles y, entre todos
  los de la misma línea de mirada, el más cercano a la posición anterior, mueve la cabeza por el contorno
  **conservando su posición a lo largo del túnel**, que es lo que se espera en esa vista (la referencia
  aconseja mover los bulones en las vistas ortogonales). Los 10 píxeles, los mismos del enganche.
- **Plano bajo el cursor sin umbral de canto** (RF-27, duda 5). Con proyección paralela el rayo es una
  recta y con cónica una semirrecta: si no corta el plano (paralelo, o detrás del ojo), el asa no se mueve;
  si lo corta muy lejos, el punto es correcto aunque sensible. Un umbral de ángulo sería una cifra sin
  fuente que deja el asa quieta en casos válidos; descartado.
- **Enganche por clases, a lo dibujado y en su sitio, con desempate por continuidad** (RF-28, dudas 6 y
  7). La referencia engancha a vértices de cuñas, de la excavación y de bulones, con el enganche de cada
  clase activable por el usuario: las clases las pide el asa (el programa las enciende y apaga). Solo lo
  dibujado, porque engancharse a algo que no se ve sorprende; no se exige que no esté tapado, porque en las
  vistas ortogonales (donde la referencia aconseja medir) casi todo vértice está detrás de algo. En el
  alzado a lo largo del túnel los anillos de la excavación caen en el mismo píxel: entre los igual de
  cercanos en pantalla gana el más cercano en 3D al asa, por la misma razón que en RF-27. Los vértices de
  un bloque fuera de su sitio no cuentan: su punto dibujado no está en las coordenadas de los datos
  (le falta la separación), así que la medida sería de una geometría que no existe. Asa enganchada más
  grande y llena: la referencia la agranda y la pasa de punteada a llena.
- **Señales de la selección única** (RF-23, dudas 1, 2 y 14). Al quitar un bloque por elegir un segmento
  se emite su selección vacía, para que la tabla del programa no siga marcando el bloque; un programa sin
  capas elegibles nunca recibe nada nuevo (compatible). Elegir desde el programa no emite, como RF-10. Si
  unos datos nuevos ya no tienen el segmento elegido (o su capa deja de ser elegible), la selección se
  quita sin emitir, como hoy con los bloques.
- **Qué segmentos cuentan y el orden al pulsar** (RF-24, dudas 3, 10 y 11). Un segmento cuenta para el
  clic solo si su capa es elegible y para el dato rápido solo si tiene textos; si no, no tapa al bloque
  (hoy los bulones nunca le roban el clic a una cuña, y así sigue). Orden al pulsar: el cubo (se dibuja
  encima de todo), el asa (encima de la escena), el segmento y luego el bloque: entre dos blancos que se
  solapan gana el más pequeño (ley de Fitts: el bloque tiene mucha más superficie donde pulsar).
- **Datos nuevos a mitad de un arrastre** (RF-30, duda 13): el arrastre se cancela; lo arrastrado puede ya
  no existir. Por eso el programa no debe pasar datos durante el arrastre: la vista dibuja ella misma el
  movimiento (RF-29).
- **Encuadrar o no al recibir datos** (RF-37, duda 9). Encuadrar al cambiar el modelo es lo correcto (RF-6);
  al soltar un asa, el programa pasa datos que solo cambian lo que el usuario está editando, y encuadrar
  haría saltar la vista que el usuario acercó para afinar. Lo decide el programa, que sabe por qué cambian
  los datos. Descartada: encuadrar solo si la caja cambia «mucho» (otra cifra sin fuente).
- **Reglas en el sitio de lo de encima y con números largos** (RF-32, dudas 15 y 16). La referencia pone la
  regla abajo y a la izquierda (su orden de ejes); los ejes, el norte y el nombre se apartan para no
  quedar debajo. El paso de las marcas se elige también por el ancho del número, así que coordenadas UTM
  (7 cifras) no se solapan; girar los números de la regla vertical evita una banda ancha. Los pasos de
  1, 2 y 5 × 10ⁿ y los 60 píxeles **[SIN FUENTE]**.
- **Cuándo una cámara del programa lleva reglas** (RF-33, RF-35, duda 8). Lo dice la geometría, no solo la
  etiqueta: la cámara cuenta como la vista que dice el programa si mira como ella, y si no, como girada.
  Así una planta con el norte arriba sigue siendo planta y una perspectiva «con el norte arriba» de I-011,
  perspectiva.
- **La orden de las reglas nunca está gris** (RF-33, dudas 19 y 20). Es una preferencia (dibujarlas donde
  se puede), no un estado; su nombre dice dónde salen, así que no se apagan «sin decir por qué» (B6).
- **Las tolerancias de 5, 6 y 10 píxeles** y los 5 ms **[SIN FUENTE]**: del orden del grosor de un segmento
  (3 px) más un margen de pulso; los 10 de la medida, de I-011 (decisión 23).
- **Sin asas en un bloque separado** (RF-31): su punto en pantalla no está en las coordenadas de los datos
  ni sobre la superficie que lo restringe (el contexto no se separa).
- **Los nombres de panel son solo el rótulo** (RF-34): las órdenes («Plan», «Front»…) del menú y del
  contexto conservan los suyos **[SIN FUENTE]**; el pozo de I-011 solo necesitaba los rótulos.

Fuera de alcance de este cambio:

- Medir: sigue siendo del programa (I-011 RF-16). La vista da las asas y el enganche; el programa calcula la
  medida (longitud, trend y plunge, componentes, ángulo) y la dibuja como segmentos.
- Mover un segmento por un punto intermedio; asas en flechas, superficies o bloques.
- El menú contextual propio de un segmento (la referencia tiene editar y borrar un bulón con el botón
  derecho): el programa puede preguntar qué segmento hay bajo el cursor (RF-24) y montarlo.
- Reglas en la perspectiva, rejillas y cotas.
- Convertir unidades: el programa da el factor y el símbolo (spec 012).
- Los modos del dato emergente («Max», «Min», «None»): el programa decide el texto de cada segmento.

Criterios de finalización del cambio:

- [ ] RF-23 a RF-37 con su test en verde y la suite entera en verde, sin tocar los tests de esta spec. (RF-23 a
      RF-37 en verde el 2026-12-11; la suite, sin tiempos, en verde; fallan tiempos de otras specs con la
      máquina cargada: falta repetirlos con ella libre. Ver la validación en `tasks.md`.)
- [x] El rendimiento de esta spec y el del cambio, medidos y apuntados (`tasks.md`, T25 y la validación).
- [x] La lista por pieza marcada otra vez, con capturas en los dos temas y los dos idiomas.
- [ ] Demostración manual con pantalla: elegir un segmento, arrastrar la cabeza de un bulón por un tubo
      (en perspectiva y en el alzado a lo largo del eje), su final libre, el vértice compartido de dos
      segmentos y un extremo con enganche (la propietaria).
- [ ] Respuesta a OGR InfraBlock en su prompt, con la etiqueta que lo trae.

## Cambio 2026-12-11 (2): las reglas en los ejes del programa (RF-38)

[APROBADO 2026-12-11 por la propietaria, con el nombre del eje.] Aviso de OGR InfraBlock en
`../../Promps/2026_12_11_coreblock_avisa_infrablock_v0.1.3.md` («Dos cosas que no encajan», punto 1), al
adoptar la `v0.1.3`. Las reglas de RF-32 numeran a lo largo de los ejes de la pantalla. Los ejes locales de
un túnel (X a la derecha, Y arriba, Z a lo largo del eje y hacia quien mira la sección, como el programa de
túneles de referencia) son de mano derecha, igual que la pantalla. Aun así, con las vistas de RF-5 la
planta tiene arriba −Z y el perfil tiene a la derecha −Z. Comprobado aquí con `camera.view_direction` de la
`v0.1.3` para trend 0 y plunge 0 (cosenos 1) y para trend 30 y plunge 10 (cosenos 0,985). Esas dos reglas
numerarían −Z, y el origen y el factor de RF-32 no pueden cambiar el signo de un solo eje. Por eso
InfraBlock no ofrece las reglas (su decisión 46).

- **RF-38** (opcional): DONDE el programa dé sus ejes (tres vectores unitarios y ortogonales en los ejes
  globales, cada uno con un nombre), EL SISTEMA numerará cada regla de RF-32 con el signo del eje del
  programa más alineado con su borde: el de mayor |coseno| con la dirección del borde en la pantalla. Las
  cifras crecerán hacia donde apunta ese eje, también hacia la izquierda o hacia abajo. Seguirán siendo la
  distancia a lo largo del borde desde el origen del programa, en su unidad: con el eje paralelo al borde,
  su coordenada exacta. La regla escribirá el nombre de ese eje junto al símbolo de la unidad. Sin ejes, la
  regla es la de RF-32.
- RF-36 se amplía: SI los ejes no son tres, finitos, unitarios y ortogonales (a 10⁻⁹), o un nombre está
  vacío, ENTONCES `ValueError` al recibirlos.

Decisiones del cambio (2):

- **Solo el signo y el nombre siguen al eje del programa, no la medida.** Con el eje inclinado respecto al
  borde (un túnel con plunge, cuyo alzado sigue mirando en horizontal, RF-5), la coordenada del eje en un
  punto del borde depende de la profundidad del punto, y no hay una sola cifra para ese píxel. La distancia
  a lo largo del borde sí la tiene, y con el eje paralelo al borde coincide con la coordenada local.
  Descartadas: numerar la coordenada del eje en el plano del foco (depende de dónde quede el foco al
  desplazar la vista); numerar solo si el eje es paralelo al borde (en un túnel con plunge no habría
  reglas).
- **El nombre del eje en la esquina** (p. ej. «Z (m)»): con el signo cambiado, el usuario necesita saber
  qué coordenada lee. InfraBlock no lo pedía; si la propietaria no lo quiere, se quita sin tocar lo demás.
- **Empate** de dos ejes con el mismo |coseno| (a 10⁻⁹): el primero de los tres. En las vistas de RF-5
  con ejes de túnel no ocurre.
- Compatible: sin ejes, nada cambia. Irá en la `v0.1.4`.

Validación: el caso de InfraBlock con solución cerrada. Trend 0 y plunge 0, ejes X = Este, Y = arriba,
Z = Sur. La regla vertical de la planta numera Z (crece hacia abajo en la pantalla) y la horizontal del
perfil también Z (crece hacia la izquierda), con el valor exacto de la coordenada a 1e-9. Con trend 30 y
plunge 10, las mismas reglas con su signo y la distancia a lo largo del borde.

Criterios de finalización del cambio (2):

- [ ] RF-38 con su test en verde y la suite entera en verde. (RF-38 en verde; la suite, sin tiempos, en verde;
      fallan tiempos de otras specs con la máquina cargada.)
- [x] Captura del túnel de InfraBlock con las reglas en X, Y, Z en los dos idiomas.
- [ ] Respuesta a OGR InfraBlock en su aviso, con la etiqueta que lo trae.

## Cambio 2026-12-15: cada cambio de la escena repinta la vista (RF-22, RF-10, RF-9, RF-20)

[PEDIDO 2026-12-15 por la propietaria: «impleméntalos».] Petición de OGR SupraBlock en
`../../Promps/2026_12_15_suprablock_pide_coreblock_vista_3d_que_no_se_repinta.md` (su R01-06, prioridad alta);
OGR InfraBlock tiene el mismo defecto (su R01-26). No hay RF nuevo: es un defecto contra RF-22 («EL SISTEMA
redibujará»), RF-10 (la selección por clic), RF-9 (el arrastre de un bloque) y RF-20 (Escape deshace el gesto).

Desde la `v0.1.3` (cambio del 2026-12-11, `be63565`), el `update()` que cerraba `_stale()` del lienzo quedó
detrás del `return` de `_segment_points_map` y no se ejecutaba nunca. Tras `set_data`, `set_options`,
`set_selection`, `set_segment_selection`, `reset_drags`, `maximize`, el clic que elige un bloque, el arrastre
de un bloque y Escape a mitad de un gesto, el lienzo no se repintaba hasta que algo de fuera lo hacía (girar,
la rueda, otra pestaña): enseñaba el bloque y el FS de un modelo que ya no existía. Medido aquí con la `v0.1.9`:
0 repintados tras cambiar los datos. Las cámaras, las asas, el idioma y la copia llamaban a `update()` por su
cuenta, y por eso no fallaban; los tests de la 015 comprobaban el estado del lienzo y no que se pintara.

- `_stale()` pide el repintado otra vez y se quita la línea muerta. Qt junta las peticiones de una vuelta de
  eventos en un solo repintado y no pinta un widget oculto (al enseñarse se pinta entero): no hace falta más.
- Compatible: no cambia ningún nombre. Irá en la `v0.1.10`.

Validación: el test propuesto por OGR SupraBlock. Con la vista enseñada y sin VTK, cada cambio de la lista
pinta el lienzo una vez; varios seguidos, una; oculta, ninguna. Sin el arreglo, el primero da 0.

## Cambio 2026-12-15 (2): el color por defecto de un asa y las cámaras con otro frente (RF-26, RF-6)

[PEDIDO 2026-12-15 por la propietaria: «podemos solventar el resto de avisos para coreblock», y su «Sí,
adelante» al plan.] Dos cabos del aviso `../../Promps/2026_12_11_coreblock_avisa_infrablock_v0.1.3.md`, de la
respuesta de OGR InfraBlock:

1. **El color por defecto de un asa.** Un asa sin color tomaba el de selección del tema, que en el tema claro
   es un azul como el que los programas dan a otras asas (el final de un bulón); OGR InfraBlock tuvo que dar
   gris al vértice B de su medida. RF-26 cambia: «en el color que le dé el programa (por defecto, **la tinta
   del tema**)». La tinta contrasta con el fondo en los dos temas y no se confunde con la selección de un
   bloque.
2. **Las cámaras con otro frente.** Las cámaras se hacen con los primeros datos; unos datos nuevos con otro
   `front_trend` solo se encuadraban (RF-6: «conservando la dirección de mirada»), así que el alzado seguía
   mirando hacia el frente viejo. OGR InfraBlock lo compensaba poniendo las cuatro cámaras con `set_camera`.
   RF-6 se amplía:
   - **RF-6** (evento), añadido: CUANDO unos datos nuevos traigan otro rumbo del frente, EL SISTEMA pondrá cada
     panel en su vista para ese rumbo y la encuadrará, salvo que el programa pida conservar las cámaras
     (RF-37).

Decisiones del cambio:

- **La tinta, no un color fijo.** Descartado: un gris fijo: en el tema oscuro se confunde con el fondo. Un asa
  enganchada sigue siendo más grande y rellena (RF-28: forma además de color).
- **Otro rumbo pone las vistas estándar** y deja en el historial de cada panel la cámara que tenía, como
  cambiar de vista (RF-5), para poder volver. Un panel girado a mano también vuelve a su vista: con otro
  frente, la cámara vieja mira a un sitio que ya no significa nada. Con `keep_cameras` no cambia nada.
  Descartado: decirlo solo en la documentación: dejaba a cada programa la misma compensación.
- Compatible para los programas: no cambia ningún nombre. Un programa que ya ponía las cámaras al cambiar el
  rumbo puede dejar de hacerlo; si sigue, el resultado es el mismo. Irá en la `v0.1.11`.

Validación: un asa sin color se pinta con la tinta del tema y no con la selección; con otro `front_trend`, el
alzado mira hacia el nuevo rumbo (su dirección de mirada es la de `view_direction`), la cámara vieja queda en
el historial, y con el mismo rumbo o con `keep_cameras` no cambia la dirección.

## Cambio 2026-12-16: qué encuadra la vista y el encuadre al cambiar de tamaño (RF-6, RF-19, RF-39, RF-40)

[APROBADO 2026-12-16 por la propietaria: «Sí, adelante»; **implementado** el mismo día, T42 a T46.] Petición de OGR SupraBlock en
`../../Promps/2026_12_16_suprablock_pide_coreblock_encuadre.md` (su R01-09, «el talud se ve desde atrás y
cortado», prioridad alta), con copia a OGR InfraBlock (un túnel tiene el mismo caso). Blanda: SupraBlock lo
compensa en su lado y quitará la compensación cuando llegue en una etiqueta.

La parte «desde atrás» ya la resolvió la `v0.1.11`. Quedan dos defectos, medidos por SupraBlock con la
`v0.1.11` en su ventana a 1400 × 900 con el talud de su tutorial 1: en la primera imagen caen fuera del panel
4 de los 8 vértices del sólido del talud (cuña) y 3 de 8 (plana); al pasar la ventana a 700 × 1000, 8 de 8 en
las dos. En los 82 modelos instalados del programa de referencia (118 vistas), 52 tenían el talud cortado.

1. **Se encuadra solo el bloque.** RF-6 encuadra los bloques visibles y el contexto solo si no hay bloques;
   «Encuadrar» hace lo mismo. Un programa no puede pedir que la vista enseñe también el talud o el túnel.
2. **No se encuadra al cambiar de tamaño.** Las cámaras se hacen al primer `set_data`, con el tamaño que
   tiene entonces el lienzo (antes de que la ventana lo coloque), y el lienzo no atiende a su cambio de
   tamaño: al pasar de apaisado a vertical se corta lo que entraba por los lados, y maximizar la ventana o
   cambiar de tema (cambian los márgenes) lo deja descentrado o cortado.

Requisitos:

- **RF-6** (evento), ampliado: lo que se encuadra lo dice RF-39; con el objetivo por defecto, como hasta
  ahora.
- **RF-39** (ubicuo), nuevo: EL SISTEMA tendrá dos objetivos de encuadre, **el bloque** (los bloques
  visibles en su posición separada; si no hay ninguno, el contexto, como hasta ahora) y **todo** (los
  bloques visibles más las superficies de contexto si se muestran y los segmentos que se dibujan; sin
  nada de eso, el contexto). El objetivo es una opción de la vista (RF-22), «el bloque» por defecto, que
  el programa puede fijar y guardar con las demás; los datos nuevos (RF-6), las vistas (RF-5) y las caras
  del cubo (RF-4) encuadran el objetivo de la opción.
- **RF-19** (ubicuo), ampliado: junto a «Zoom to fit» / «Encuadrar», que encuadra el bloque, habrá «Zoom to
  fit all» / «Encuadrar todo», que encuadra todo, en las acciones y en el menú contextual. Cada una deja su
  objetivo como el de la opción (y emite las opciones, RF-22), para que el encuadre siguiente siga la
  última elección del usuario. «Encuadrar todo» estará deshabilitada, diciendo por qué (B6), si no hay
  contexto en la vista («There are no surroundings in this view», el texto que ya existe) o si está oculto
  («The surroundings are hidden»).
- **RF-40** (evento), nuevo: CUANDO cambie el tamaño de la vista, EL SISTEMA adaptará la cámara de cada
  panel al tamaño nuevo de su panel:
  - una cámara **tal como la dejó un encuadre** (datos nuevos, «Encuadrar», «Encuadrar todo», una vista,
    una cara del cubo) se encuadra otra vez, con el mismo objetivo, para el tamaño nuevo;
  - una que el usuario ha girado, desplazado o acercado, o que ha fijado el programa (RF-35) o que vuelve
    con «Previous view», conserva su punto mirado y lo que cabe en el lado corto del panel: en proyección
    paralela, la semialtura pasa de s₀ a s₀·min(1, a₀) / min(1, a₁); en perspectiva, la distancia de d₀ a
    d₀·sen(min(θv, θh₀)) / sen(min(θv, θh₁)), con a = ancho / alto, θv la mitad del ángulo de visión
    vertical y θh = atan(tan θv · a). Es la regla con la que el encuadre de RF-6 mete la esfera de lo
    encuadrado en el menor de los dos ángulos: lo que cabía en el lado corto sigue cabiendo, y en un panel
    que sigue apaisado nada cambia.

  No cambia el historial de «Previous view» ni se avisa de un cambio de vista: es la misma vista en otro
  tamaño.

Decisiones del cambio:

- **El objetivo es una opción, y las dos órdenes la cambian.** Así un programa elige el de partida (SupraBlock
  pedirá «todo») y el usuario lo cambia con la orden que use; la opción se guarda con las demás.
  Cambiar la opción con `set_options` no mueve ninguna cámara (como el resto de opciones): la usan el
  encuadre siguiente y el cambio de tamaño. Descartado: un argumento de `set_data`: el encuadre de las
  vistas, de las caras del cubo y del cambio de tamaño no lo veía.
- **«Todo» incluye los segmentos que se dibujan**, además del contexto: un bulón que sale del talud no se
  corta. No incluye las flechas ni los valores escalares (van sobre los bloques y las superficies).
  [SIN FUENTE]: la petición dice «el contexto mostrado»; los segmentos son propuesta de este cambio.
- **El cambio de tamaño compara cada cámara con la que dejó el último encuadre** de su panel: si es la
  misma, se encuadra otra vez; si no, se conserva. Si el tamaño ha cambiado sin que el lienzo lo atienda
  todavía (por ejemplo, oculto), se adapta antes de cualquier orden que encuadre y antes de pintar.
  **Cada cámara recuerda el tamaño para el que está**, y leerla no la adapta: un programa que todavía adapta
  las cámaras él mismo en un filtro del cambio de tamaño (como OGR SupraBlock antes de este cambio) las lee
  como estaban y las fija para el tamaño nuevo, y la vista no las adapta otra vez. Encontrado al probar la
  `v0.1.12` contra OGR SupraBlock: con la primera versión, que adaptaba al leer, sus cámaras se adaptaban dos
  veces (2 fallos de su suite).
  Descartado: encuadrar siempre al cambiar de tamaño: deshacía el giro o el acercamiento del usuario.
- **Fuera de este cambio: órdenes del programa en el menú contextual** (el punto 3 de la petición, «si se
  ve útil»). Con RF-39 y la orden nueva de RF-19, las dos órdenes de encuadre de SupraBlock son las de la
  vista y ya están en su menú contextual; no hay otro caso que lo pida. Se especificará cuando un programa
  necesite una orden suya en ese menú.
- Compatible para los programas: no cambia ningún nombre; la opción nueva toma «el bloque» por defecto y unas
  opciones guardadas sin ella la toman también (RF-22). Publicado en la `v0.1.12` (2026-12-16, PR #61 y #62).

Validación:

- RF-39: con un talud de contexto mucho mayor que el bloque, los vértices del contexto caen dentro del panel
  con «todo» y fuera con «el bloque», tras `set_data`, una vista, una cara del cubo y las dos órdenes; la
  opción va y vuelve por el diccionario; una guardada sin ella da «el bloque».
- RF-19: las dos órdenes están en las acciones y en el menú contextual en el idioma activo, cada una cambia
  el objetivo y emite las opciones; «Encuadrar todo» deshabilitada con su motivo sin contexto y con el
  contexto oculto.
- RF-40: el caso medido por SupraBlock (de 1400 × 900 a 700 × 1000): ningún vértice de lo encuadrado fuera de
  su panel tras el cambio, en una vista y en las cuatro; con el cambio deshecho, alguno fuera. Una cámara
  girada, desplazada o acercada conserva su punto mirado y la fórmula de arriba en las dos proyecciones (en
  un panel que sigue apaisado, la perspectiva no cambia); el historial no cambia.

## Cambio 2026-12-20: la cara de un bloque delante del contexto en su mismo plano (RF-41)

[PEDIDO 2026-12-19 por OGR SupraBlock (su R01-38, «la cara superior del bloque se dibuja dentada», prioridad baja),
en `../../Promps/2026_12_19_suprablock_pide_coreblock_caras_coincidentes_en_3d.md`; copia a OGR InfraBlock, que
dibuja la excavación como contexto con la cara libre de cada cuña en su plano. Blanda: SupraBlock lo compensa en
local. Encargado por la propietaria el 2026-12-20: «realiza los cambios necesarios para integrarlos».]

Una cara de un bloque suele estar en el plano de una superficie del contexto: la cara del talud, la superficie del
terreno, la freática que va por ella, la pared de la excavación. En esas caras la profundidad del bloque y la del
contexto empatan, y cada píxel decide cuál gana: la cara del bloque sale con dos tonos, con una frontera en dientes de
sierra o rayada, y cambia al girar. OGR SupraBlock lo midió con la `v0.1.19` (VTK 9.7.2, con tarjeta gráfica): de 99,9
a 100 % de los píxeles de esas caras distintos de lo que se debe ver, a 1, 10, 100 y 1000 m. La causa:
`SetResolveCoincidentTopologyToPolygonOffset` es un método estático de VTK; desplaza igual todos los polígonos, los
del bloque y los del contexto, y el empate sigue.

- **RF-41** (ubicuo): EL SISTEMA dibujará cada cara de un bloque que esté en el plano de una superficie del contexto
  (con color propio o con un campo por cara o por vértice) por delante de esa superficie, en cualquier proyección,
  desde cualquier lado y a cualquier escala: dentro de esa cara se verá lo mismo que sin la parte coincidente del
  contexto.

Decisiones del cambio:

- **El contexto se desplaza hacia atrás, por mapeador**: cada superficie del contexto suma a la profundidad común un
  desplazamiento relativo propio, (2, 2) en factor y unidades (`CONTEXT_OFFSET`), el valor que midió SupraBlock.
  Descartado: desplazar los bloques hacia delante: las aristas y los segmentos tienen ya su desplazamiento hacia la
  cámara respecto a los bloques, y habría que mover también el suyo. El desplazamiento va por la resolución de la
  profundidad, no por el tamaño: lo mismo a 1 m que a 1000 m.
- **El modo común se pone siempre** al construir la escena (antes, solo si había bloques sin campo), porque el
  desplazamiento relativo de cada superficie se suma al común.
- Un contexto que está de verdad delante del bloque sigue delante: el desplazamiento es de unas unidades de la
  profundidad, mucho menos que cualquier distancia que se vea.
- Compatible: no cambia ningún nombre público. Dependencias sin cambio. OGR SupraBlock puede quitar su compensación
  (`GAP`, `_gap`) al subir la etiqueta; OGR InfraBlock no tiene nada que hacer. Publicado en la `v0.1.20`.

Validación (la que propuso OGR SupraBlock): un cubo como bloque y, como contexto translúcido, un prisma mayor que
comparte con él la cara superior y una lateral; ocho giros en perspectiva; dentro de cada cara compartida (sin su
borde de 2 px), la imagen igual, ±8 niveles en el 99,5 % de los píxeles, a la de la misma escena sin esas caras del
contexto. A 1 m, a 1000 m y con un campo por vértice en el contexto. Sin el cambio, del 31 al 99,9 % de los píxeles
difieren según el lado.

## Cambio 2026-12-20 (2): un programa congelado pregunta a un proceso hijo si VTK dibuja (RF-15)

[PEDIDO 2026-12-20 por OGR SupraBlock (su spec 021, RF-20: la v0.1.0 con ejecutable e instaladores de Windows), en
`../../Promps/2026_12_20_suprablock_pide_coreblock_prueba_de_opengl_congelado.md`; copia a OGR InfraBlock, que lo
necesitará cuando tenga ejecutable. Blanda: SupraBlock lo resuelve en local. Encargado por la propietaria el
2026-12-20: «solventa la nueva petición para CoreBlock».]

RF-15 pregunta a un proceso hijo de Python si VTK dibuja fuera de pantalla, porque en un ordenador sin OpenGL 3.2 VTK
puede decir que lo tiene y luego terminar el proceso al pintar. Un programa congelado (PyInstaller, `sys.frozen`) no
tiene intérprete, y la vista lo preguntaba en el propio proceso (`SupportsOpenGL()`). Ahí pasó lo que la prueba quería
evitar: el ejecutable de OGR SupraBlock se cerró con `0xC0000005` al pintar la vista 3D en el Windows de la integración
continua de GitHub, donde con pip la vista dice que no puede arrancar.

- **RF-15** (no deseado), ampliado: también en un programa congelado, EL SISTEMA preguntará a un proceso hijo si VTK
  dibuja: el propio ejecutable con la opción `--opengl-probe` (`PROBE_OPTION`) y un archivo de informe, donde el hijo
  escribe lo que dice la prueba de siempre. Si el hijo no dice que dibuja, o termina sin decir nada, la vista enseña
  el mensaje de RF-15, sin cerrar el programa.
- **El programa**, para que haya ese hijo: cuando sus argumentos sean `[PROBE_OPTION, informe]`, llamará antes de nada
  (antes de su instancia única y de su ventana) a `ogr_coreblock.ui.view3d.probe_main(informe)` y terminará con lo que
  devuelva (0 si dibuja, 1 si no). Un programa congelado que no lo haga se abriría otra vez como hijo; no hay forma de
  que el núcleo lo evite, por eso es parte de la interfaz pública y se dice en el aviso de la versión.

Decisiones del cambio:

- **El propio ejecutable como hijo, con una opción y un archivo**, como lo propuso SupraBlock y como lo tiene ya en
  local. El informe va a un archivo porque un ejecutable sin consola no tiene salida estándar; el archivo y su carpeta
  temporal se borran al leerlo. Descartado: seguir preguntando en el propio proceso: es el cierre que la prueba
  existe para evitar. Descartado: que cada programa lo resuelva solo: los dos tendrían la misma copia.
- **La misma prueba** (`PROBE`) en los dos hijos, el de Python y el del ejecutable: el informe dice lo mismo
  («ok», el modo de transparencias y el renderizador), así que la vista elige igual la transparencia.
- **Sin palabra, el código de salida** en las dos formas (decimal y hexadecimal, `0xc0000005` es una violación de
  acceso en Windows), para el registro; nunca para el usuario, que lee el mensaje de la vista.
- Compatible: dos nombres nuevos (`PROBE_OPTION`, `probe_main`), ninguno cambia. Fuera de un programa congelado nada
  cambia. OGR SupraBlock puede quitar su copia (`gui/opengl_probe.py` y sus dos llamadas) y llamar a `probe_main`
  desde su `__main__` con la opción del núcleo.

Validación: con hijos simulados, un programa congelado lee el informe del hijo y no pregunta en su proceso: «ok»
deja la vista con VTK, su renderizador y su modo de transparencias; un hijo que dice por qué no, o que termina sin
decir nada (`os._exit(5)`), la deja sin VTK y con su motivo; el informe y su carpeta se borran; por defecto el hijo es
`[sys.executable, "--opengl-probe", informe]`. Y con `probe_main` como hijo de verdad, la respuesta en este equipo es
la misma que la del hijo de Python; una prueba que se para con un motivo o con un error se lo da al padre.

## Cambio 2026-12-23: rótulos por un punto, contornos planos y leyenda de los segmentos (RF-42 a RF-44)

[PEDIDO por OGR InfraBlock: 2026-12-22 (su R01-10, spec 011, decisiones 65 y 66), en
`../../Promps/_completados/coreblock/2026_12_22_infrablock_pide_coreblock_rotulos_y_contornos_3d.md`; y 2026-12-20 (su R01-08, punto 3), en
`../../Promps/_completados/coreblock/2026_12_20_infrablock_pide_coreblock_diagrama_de_bulon.md`. Blandas; copia a OGR SupraBlock. Encargado por la propietaria el 2026-12-23: «Revisa los avisos […] que van referidos a CoreBlock, y realiza los
cambios necesarios para integrarlos».]

- **RF-42** (opcional): DONDE el programa dé el punto del rótulo de un bloque (`Block3D.label_point`), EL SISTEMA pondrá
  el rótulo junto a él, con su centro a menos de 20 px si hay sitio, por el lado de fuera del bloque; si está ocupado,
  alrededor del punto; y no quitará ninguno. El punto se mueve con el bloque. El rótulo lleva un halo del color del
  fondo y es más pálido CUANDO otro bloque visible tapa el punto. Los bloques sin punto siguen como hasta ahora (RF-2)
  y dejan sitio a los otros.
- **RF-43** (opcional): DONDE se pida (`View3DOptions.flat_fields`), MIENTRAS haya campos a la vista, EL SISTEMA dibujará
  las caras sin luz y las superficies del contexto que no lleven valores como líneas, con al menos 3:1 de contraste con
  el fondo, de modo que una cara tenga el color exacto de su valor en la leyenda. Una superficie con opacidad 0 sigue
  sin verse.
- **RF-44** (opcional): DONDE el programa dé la leyenda de los segmentos (`View3DData.segment_legend`: nombre ya
  traducido y color), EL SISTEMA la dibujará en el primer panel mientras se vean los segmentos, también en las imágenes.

Decisiones del cambio:

- **Bloques con el mismo punto son piezas de uno solo**: OGR InfraBlock dibuja una cuña y, aparte, sus caras con
  contornos; esas caras no tapan el punto de su propia cuña. Así no hace falta otro campo.
- **Contornos planos como opción, apagada**: OGR SupraBlock pinta campos sobre superficies translúcidas del contexto y
  su aspecto no cambia. Una superficie con valores sigue siendo superficie.
- **Los sitios alrededor del punto** (ocho giros a 3 y 7 px), los 20 px y el halo de 3 px **[SIN FUENTE]**: los de la
  copia local de OGR InfraBlock, medidos allí en seis modelos y cuatro vistas.
- `View3DCanvas.point_labels(panel)` dice qué rótulos hay, dónde y cuáles están detrás, para los tests de los programas.

Validación: cada rótulo a menos de 20 px de la proyección de su punto en las cuatro vistas y sin tapar a otro; el
«detrás», contra el rayo de la vista (otra cuenta) en 25 bloques al azar en perspectiva; el color de un píxel de una
cara, el de la leyenda a ±1 nivel, donde sin la opción difiere en más de 5; 200 rótulos en menos de 0,1 s.

## Cambio 2026-12-25: modo alámbrico y grosor de las aristas (RF-45 a RF-47)

[PEDIDO 2026-12-24 por OGR SupraBlock (su R02-28), en
`../../Promps/2026_12_24_suprablock_pide_coreblock_simbolos_y_alambrico.md`, punto 2; copia a OGR InfraBlock, que usa
la misma pieza. Confirmado por la propietaria el 2026-12-25.]

La vista solo tiene «Show edges» / «Mostrar aristas», y las aristas miden siempre 1,5 px.

- **RF-45** (estado): MIENTRAS esté puesto el modo alámbrico (`View3DOptions.wireframe`, apagado por defecto), EL SISTEMA
  dibujará solo los contornos del modelo, sin ninguna cara: las aristas de los bloques visibles, también las de detrás,
  en el color de la tinta; y las del contexto que se vea, en su color, con al menos 3:1 de contraste con el fondo.
- **RF-46** (ubicuo): EL SISTEMA dibujará las aristas con el grosor de `View3DOptions.edge_width`, de 1 a 10 px y 1,5 por
  defecto. Las aristas del bloque elegido serán siempre más gruesas: 4 px, o 2,5 más que las otras si es mayor.
- **RF-47** (ubicuo): EL SISTEMA ofrecerá el modo alámbrico como una orden más («Wireframe» / «Alámbrico», RF-19), y
  llevará los dos valores en las opciones que se escriben y leen como diccionario (RF-22). Unas opciones escritas antes
  de este cambio se leen con los valores por defecto. Un grosor que no se admite es un `ValueError` (RF-17).

En modo alámbrico, además:

- **Selección**: el bloque elegido lleva sus aristas gruesas en el color de la selección, como siempre. Se elige, se
  arrastra y da su dato rápido con el cursor en cualquier punto de su silueta, no solo sobre una arista.
- **Contornos de valores**: no se pintan, porque necesitan una cara, ni sale su leyenda. «Show contours» queda
  deshabilitada y dice por qué. `flat_fields` no tiene efecto. Al salir del modo vuelven como estaban.
- **Contexto (el talud translúcido)**: sus líneas son opacas, como en RF-43. Con opacidad 0 sigue sin verse, y «Show
  surroundings» lo quita. La casilla de la opacidad lo dice en su consejo.
- **«Show edges» apagado**: el modo alámbrico manda y las aristas se ven; si no, la vista quedaría vacía. La orden queda
  deshabilitada, dice por qué y conserva su valor para cuando se salga del modo.
- **Lo que tapaba una cara** deja de estar tapado: un bulón detrás de un bloque se puede elegir y el rótulo por un punto
  (RF-42) no palidece.
- Los bulones, las flechas, las asas, los ejes y los rótulos se dibujan igual.

Decisiones del cambio:

- **Dos opciones independientes**: el grosor vale también con caras.
- **Las líneas del contexto son su contorno**: una arista entre dos caras del mismo plano (la triangulación de una cara
  plana) no se dibuja. Las de un bloque son las de «Show edges», sin cambio. Las líneas de RF-43 tampoco cambian.
- **De 1 a 10 px** **[SIN FUENTE]**: por debajo de 1 px la tarjeta gráfica no afina más la línea.
- **Con caras y aristas gruesas**, el extremo de una arista de detrás asoma unos píxeles junto a un vértice. Ya pasaba con
  los 4 px del bloque elegido; en alámbrico no se nota, porque esas aristas se ven enteras.
- **El grosor no tiene orden propia**: es un número y la vista no tiene diálogo de opciones. Lo pone cada programa en el
  suyo, como `flat_fields`.
- Compatible: dos campos nuevos al final de `View3DOptions` y una orden nueva, `wireframe`, en `actions()` y en el menú.

Validación: con las opciones por defecto, la imagen es idéntica byte a byte a la de la `v0.1.29`; en alámbrico, el centro
de un cubo visto de frente es fondo y sus aristas de detrás se ven en perspectiva; cada grosor pinta más píxeles que el
anterior.

## Cambio 2026-12-25 (2): el sentido del giro con el ratón (RF-7)

[PEDIDO 2026-12-25 por la propietaria: en los dos programas, al girar la vista, el movimiento de izquierda a derecha es
natural y el de arriba abajo va invertido.]

RF-7 no decía el sentido del giro. En horizontal, la parte cercana de la escena seguía al cursor; en vertical iba al
revés: arrastrar hacia arriba levantaba el ojo, y lo cercano bajaba. Medido en perspectiva, en un panel de 640 × 480 px y
con un arrastre de 30 px: hacia la derecha, un punto cercano se movía 25 px con el cursor; hacia abajo, 28,8 px en contra.

- **RF-7** (ampliado): AL girar con el ratón, la parte de la escena más cercana al ojo seguirá al cursor en los dos ejes.
  Arrastrar hacia abajo levanta el ojo y enseña la escena desde arriba, hasta la planta, donde se para; arrastrar hacia
  arriba lo baja y la enseña desde debajo, hasta mirar en vertical hacia arriba, donde también se para.

Decisiones del cambio:

- **Referencia externa**: el estilo de ratón `vtkInteractorStyleTrackballCamera` de VTK gira en ese sentido en los dos ejes.
- **Sin opción para invertirlo**: nadie la ha pedido.
- No cambian la velocidad, el giro horizontal, los topes, el desplazamiento ni la rueda.
- Compatible: ningún nombre cambia. Cambia lo que hace el ratón en los dos programas, y se dice en `CHANGELOG.md`.

Validación: un punto cercano, proyectado antes y después, se mueve con el cursor en los cuatro sentidos; el ojo sube y baja
como el de VTK con los mismos arrastres; cada tope se alcanza en su sentido.

## Cambio 2026-12-28: la vista no atiende avisos mientras se pinta (RF-48)

[PEDIDO 2026-12-28 por la propietaria: corregir primero la ficha R03-53 de la Revisión 03 de OGR SupraBlock. En Mac, la
0.1.1 se cierra sola a los pocos segundos de abrirse.]

En macOS, `vtkCocoaRenderWindow::Render()` (VTK 9.7.3) pinta con su clase madre y, tras la primera imagen de cada ventana,
da una vuelta al bucle de avisos del sistema, para que un programa de VTK sin bucle propio llegue a enseñar su ventana.
Aquí el bucle es de Qt y a VTK se le llama desde `paintEvent`: entre esos avisos está el de repintar, Qt empieza otro
pintado con el primero a medias y el programa se cierra (`SIGSEGV`). Medido con la 0.1.1 de OGR SupraBlock y su proyecto
inicial, de tres vistas: 8 cierres de 8 arranques en macOS 26 y 8 de 8 en macOS 15; pintando con la clase madre, 0 de 8.

- **RF-48** (ubicuo), nuevo: EL SISTEMA no atenderá ningún aviso del sistema ni de la interfaz mientras pinta la vista, en
  la pantalla, en un PNG, en el portapapeles o en la imagen de un informe.

Decisiones del cambio:

- **Pintar con la clase madre de la ventana de VTK, solo en macOS.** Es lo mismo que hace VTK sin la vuelta final al bucle,
  así que la imagen no cambia. En Windows y en Linux la ventana de VTK no atiende avisos y se la llama como antes.
- **Descartado: hacer el primer dibujo fuera de `paintEvent`.** VTK seguiría atendiendo avisos en mitad de otra orden (el
  informe pide la imagen de una vista que quizá no se ha pintado nunca), y la vista saldría vacía al principio.
- El proceso hijo de RF-15 no cambia: no tiene interfaz a la que avisar.
- Compatible: ningún nombre cambia.

Validación: con una ventana que atiende avisos como la de macOS, ninguno se atiende al pintar la pantalla ni una imagen, y
la imagen sale; en macOS, el bucle del sistema no corre mientras se pinta, y sí con el `Render` propio de VTK.

## Cambio 2026-12-29: en Mac, lo que se sale de la vista no desaparece (RF-49 y RF-50)

> Estado: las caras, **aprobado** por la propietaria (2026-12-29), también que el arreglo vaya en todos los Mac. Las líneas
> («Ampliación a las líneas», abajo), **aprobado** por la propietaria el mismo día.

[PEDIDO 2026-12-29 por la propietaria: preparar la spec para arreglar el talud que falta en Mac.]

En una máquina con macOS 26, a la vista 3D le faltan caras del talud y no avisa: el bloque sale bien y el talud no está, o
está a trozos. Un informe con esa imagen engaña. Medido el 2026-12-29 con la `v0.1.33` (`tasks.md`, tercera medida), con un
talud de 70 m y un bloque de 1 m:

| Imágenes de informe con el talud incompleto o sin él | macOS 26 (ARM, una máquina) | macOS 15 (Intel, dos) |
|---|---|---|
| Perspectiva | 36 de 36 | 0 de 66 |
| Frente | 8 de 36 | 0 de 66 |
| Planta | 4 de 36 | 0 de 66 |

Lo que se sabe: faltan caras que cruzan el borde de lo que se ve, y ninguna de las que caben enteras; es cosa del dibujo con
OpenGL, no de los datos del programa. Lo que no se sabe: la causa exacta, si pasa en un Mac con tarjeta gráfica (las máquinas
medidas dibujan por software) y si le pasa también a un bloque al acercarse tanto que se sale de la vista.

- **RF-49** (condicional), nuevo: SI en macOS una cara de un bloque o de una superficie del contexto se sale de la vista, o
  sigue por detrás del ojo, ENTONCES EL SISTEMA dibujará completa la parte que se ve, desde la primera imagen, en la
  pantalla, en un PNG, en el portapapeles y en la imagen de un informe, con una vista o con cuatro.
- **RF-50** (ubicuo), nuevo: EL SISTEMA no cambiará con ello nada más de la imagen: ni los colores, ni los valores de los
  contornos, ni la transparencia, ni qué cara queda delante; no aparecerá ninguna línea en el borde de la vista; y elegir,
  encuadrar, las reglas y los datos que da el programa seguirán igual. En Windows y en Linux la imagen es la de antes.

**Rendimiento.** Valen los límites de «Rendimiento» de esta spec (30 imágenes por segundo con 200 bloques, 15 con 2000), con
el arreglo activado a propósito en el PC de desarrollo.

Decisiones del cambio:

- **Recortar cada cara a lo que se ve antes de dibujarla**, y solo las que cruzan el borde. Un ensayo en Windows, fuera del
  repositorio, da la misma imagen: cambia como mucho el 0,001 % de los píxeles con el talud de la medida. Para eso hay que
  conservar la profundidad de la escena entera; calculándola con lo recortado cambiaba el 0,9 %.
- **Descartado: partir las caras en trozos.** Medido con 20 × 20: en perspectiva siguen faltando trozos en 18 de 18.
- **Descartado: avisar de que la imagen puede estar incompleta.** El programa no sabe cuándo falta algo.
- **En todos los Mac, no solo en los que dibujan por software** [SIN FUENTE]. En los que tienen tarjeta gráfica no se sabe si
  falta, y una imagen de informe sin talud es peor que unos milisegundos más por imagen.
- Compatible: ningún nombre cambia.

Casos límite:

- Una cara que tapa toda la vista, sin ningún vértice dentro: se ve.
- El ojo dentro del macizo, con caras por detrás: se ve lo que queda delante.
- Una cara entera fuera de la vista: no se dibuja nada de ella.
- Una cara con un campo en los vértices: el valor en el corte es el de esa cara en ese punto.
- Modo alámbrico y contornos sin luz (RF-43, RF-45): las líneas del contexto siguen siendo las suyas, sin las del corte. No
  se ha medido si a las líneas les pasa lo mismo que a las caras; se mira en la primera medida (sí les pasa: abajo).

Validación:

1. **Antes de tocar el programa, una medida en Mac con el ensayo del recorte.** El ensayo solo se ha probado en Windows, que
   no tiene el fallo. Si en macOS 26 sigue faltando algo, se para y se vuelve a esta spec. La lanza quien implemente, con el
   sí de la propietaria.
2. Con el cambio, en macOS 26 y 15: ninguna imagen incompleta en las cuatro vistas, desde la primera de cada proceso, con la
   medida que hoy falla. La referencia es la geometría: el área que ocupa cada cara proyectada, calculada sin VTK.
3. En Windows, con el arreglo activado a propósito: la misma imagen que sin él y los tiempos de «Rendimiento».
4. En un Mac con tarjeta gráfica, cuando lo haya. No bloquea la publicación; hasta entonces se dice que no se ha probado.

El tiempo, que era el riesgo conocido, cabe: un segundo ensayo da por imagen, con el recorte, hasta 10 ms con 200 bloques
(límite, 33) y hasta 43 ms con 2000 (límite, 67), con una sola vista a 1366 × 768 en el PC de desarrollo.

### Ampliación a las líneas (2026-12-29)

[PEDIDO 2026-12-29 por la propietaria, al saber lo que midió T57: «Sí, amplía la spec».]

T57 (`tasks.md`, «Medida de T57») dice dos cosas que la spec no sabía. Un bloque que se sale de la vista también pierde caras y
se ve hueco: RF-49 ya lo cubre. Y las líneas gruesas también faltan, entre las dos máquinas con procesador ARM, en 24 de 24
imágenes de frente y 24 de 24 en perspectiva: de tres segmentos de 4 px, los que cruzan la vista de lado a lado o siguen por
detrás del ojo. En la máquina Intel y en Windows salen todos. Así pinta un programa sus pernos, y una imagen de informe sin
un perno engaña como una sin talud.

RF-49 y RF-50 quedan así:

- **RF-49** (condicional): SI en macOS una cara o una línea de la escena se sale de la vista, o sigue por detrás del ojo,
  ENTONCES EL SISTEMA dibujará completa la parte que se ve, desde la primera imagen, en la pantalla, en un PNG, en el
  portapapeles y en la imagen de un informe, con una vista o con cuatro. Las caras: de los bloques, del contexto y de las
  flechas. Las líneas: las aristas, el borde del bloque elegido, los segmentos y el elegido, y las del modo alámbrico y de los
  contornos sin luz, con cualquier grosor de los que admite la vista.
- **RF-50** (ubicuo): EL SISTEMA no cambiará con ello nada más de la imagen: ni los colores, ni los valores de los contornos,
  ni la transparencia, ni qué queda delante, ni el grosor de las líneas; una línea recortada no se apartará más de 1 px de la
  de antes; no aparecerá ninguna línea ni punta en el borde de la vista; y elegir, encuadrar, las reglas y los datos que da el
  programa seguirán igual. En Windows y en Linux la imagen es la de antes.

Decisiones de la ampliación:

- **Recortar también las líneas a lo que se ve.** Las rectas se recortan un poco por fuera de la vista, para que no se vea
  dónde acaban, y todas a la misma distancia. Un ensayo en Windows, fuera del repositorio, con 60 segmentos de 3 px, el bloque
  elegido y el modo alámbrico, cambia como mucho el 0,02 % de los píxeles y ninguna línea se aparta más de 1 px. Cortando cada
  una según su grosor, el borde del bloque elegido y la arista que tapa se mezclan (0,05 %).
- **Todas las líneas, no solo las gruesas** [SIN FUENTE]. Las de 1,5 px salieron en la medida, pero el usuario puede poner las
  aristas hasta 10 px y no se sabe desde qué grosor faltan.
- **Descartado: pintar los segmentos como tubos.** Serían caras y las cubriría el recorte, pero su grosor cambiaría con la
  distancia.
- **Descartado: dejar las líneas para otro cambio.** Usan los mismos planos que las caras; se publicaría un arreglo que aún
  deja imágenes de informe incompletas.
- Compatible: ningún nombre cambia.

Casos límite de las líneas:

- Una línea que cruza toda la vista, con sus dos extremos fuera: se ve de lado a lado.
- Una línea que sigue por detrás del ojo: se ve lo que queda delante.
- Una línea entera fuera de la vista: no se dibuja nada de ella.
- Una línea que va por el mismo borde de la vista: se ve la mitad de su grosor, como antes.
- Los contornos sin luz (RF-43) son caras de las que solo se pintan las líneas: se recortan como líneas, para que el corte de
  la cara no se vea.

Validación de la ampliación:

1. **Antes de programar las líneas, otra medida en Mac con su ensayo**, con el sí de la propietaria: segmentos, borde del bloque
   elegido, modo alámbrico, contornos sin luz y aristas de 1,5, 3 y 10 px, con el corte por fuera de la vista y en el borde. No
   se sabe si por fuera basta, porque una línea así todavía cruza el borde. Si con ninguno salen todas, se para y se vuelve aquí.
2. La validación del cambio, también con líneas: en macOS, ARM e Intel, ninguna falta; la referencia es la línea proyectada sin
   VTK. En Windows, con el arreglo activado a propósito, la misma imagen y los mismos tiempos límite.
3. En un Mac con tarjeta gráfica sigue sin probarse, y se dice.

Las caras (T58 y T59) no dependen de esa medida. Con esta ampliación aprobada se rehacen el plan y las tareas, y se piden de
nuevo.

### Ajustes de RF-50 tras medir las líneas (2026-12-29)

> Estado: **aprobados** por la propietaria (2026-12-29).

T63 (`tasks.md`, «Medida de T63») enseña dos cosas que RF-50 no preveía cuando pide que nada más cambie:

1. **El grosor.** Hoy, en los Mac medidos, una línea que se sale de la vista en perspectiva sale con un grosor que no es el suyo,
   hasta unas cuatro veces mayor, también en Intel. Al recortarla recupera el suyo, el mismo que en Windows. Es un cambio de la
   imagen en Mac, y es el correcto.
2. **La arista que comparten un bloque y una superficie del contexto.** Hoy la pinta el color de uno o de otra según la cámara, y
   en Mac a veces a trozos: están a la misma profundidad y decide el redondeo. Donde se recorta, será siempre la del bloque,
   entera. En Windows y en Linux sigue como hoy.

RF-50 queda con estas dos excepciones; lo demás no cambia.

## Dudas abiertas

Ninguna.
