# Spec 015 — Vista 3D de bloques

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

Fase 3 del roadmap de Block (`../../00_ROADMAP.md` desde la carpeta del
repositorio; no se versiona).

| Dependencia | Dónde | Tipo | Hecha cuando |
|---|---|---|---|
| C-004 Poliedros convexos y teoría de bloques | este repositorio | **dura** | `004-poliedros-convexos` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock.

La necesitan (dependencia dura): I-011, S-010.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas de referencia enseñan el resultado en 3D: el de taludes, el talud translúcido con
el bloque opaco, cubo de vista, ejes y bloques que se arrastran para separarlos (análisis de
interfaz, `../../SupraBlock/Referencias/`, capturas 001, 060, 140); el de túneles, cuatro vistas
(planta, perspectiva, alzado frontal y lateral) con cada cuña en su color y su número junto al
vértice, flecha de norte y un deslizador que saca las cuñas de su hueco
(`../../InfraBlock/Referencias/`, `04`). En el de túneles las etiquetas de las vistas salen
corruptas; la guía de interfaz (B10) recoge lo que se toma y lo que no.

La vista es la misma pieza en los dos programas: va en `ogr_coreblock.ui`, con VTK por pyvista y
pyvistaqt (decisión del 2026-12-06), y recibe del programa la geometría (bloques de la spec 004,
mallas de la masa de roca, del talud o de la excavación, segmentos y flechas) con sus colores.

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

Contenido:

- **RF-1** (ubicuo): EL SISTEMA dibujará las superficies de contexto que le pase el programa (masa de
  roca, talud, excavación) translúcidas, con opacidad por defecto 0,3 y ajustable.
- **RF-2** (ubicuo): EL SISTEMA dibujará cada bloque opaco con su color y sus aristas, y una etiqueta
  con su número junto a su vértice más visible.
- **RF-3** (ubicuo): EL SISTEMA dibujará capas opcionales que le pase el programa: segmentos
  (bulones, con color por modo de fallo), flechas (fuerzas, dirección de deslizamiento) y valores
  escalares por cara o por vértice (presión de agua) con la leyenda de color de OGR-GUI.
- **RF-4** (ubicuo): EL SISTEMA mostrará siempre los ejes (Este, Norte, arriba), una flecha de norte
  y un cubo de vista con caras etiquetadas (traducidas) que lleva a la vista de cada cara al pulsarla.

Vistas:

- **RF-5** (ubicuo): EL SISTEMA ofrecerá las vistas planta, alzado frontal, alzado lateral y
  perspectiva, con dirección de mirada definida por el programa (p. ej. el eje del túnel o la
  dirección de buzamiento del talud), y una disposición de cuatro vistas a la vez.
- **RF-6** (evento): CUANDO cambie la geometría o se pida «encuadrar», EL SISTEMA encuadrará todo lo
  visible conservando la dirección de mirada.
- **RF-7** (ubicuo): EL SISTEMA permitirá girar, desplazar y acercar con el ratón como en la vista
  3D de la suite, y volver a la vista anterior.

Separar y seleccionar:

- **RF-8** (ubicuo): EL SISTEMA trasladará los bloques fuera de su posición con un deslizador
  (0 = en su sitio), cada uno en la dirección que le pase el programa (por defecto, la de
  deslizamiento o la normal exterior de su cara libre), sin cambiar la geometría calculada.
- **RF-9** (opcional): DONDE el programa lo permita, EL SISTEMA dejará arrastrar un bloque con el
  ratón a lo largo de su dirección de separación.
- **RF-10** (evento): CUANDO se haga clic en un bloque, EL SISTEMA lo resaltará con contraste
  suficiente en los dos temas y emitirá su identificador; CUANDO se haga clic en el vacío, quitará
  la selección.
- **RF-11** (estado): MIENTRAS el cursor esté sobre un bloque, EL SISTEMA mostrará un dato rápido con
  lo que el programa le pase (nombre, FS, peso).
- **RF-12** (ubicuo): EL SISTEMA permitirá ocultar y mostrar cada capa y cada bloque.

Salida y tema:

- **RF-13** (ubicuo): EL SISTEMA copiará la vista al portapapeles y la guardará como PNG al tamaño
  pedido, con fondo del tema o transparente.
- **RF-14** (ubicuo): EL SISTEMA tomará el fondo, el texto y los colores de estado del tema claro u
  oscuro de OGR-GUI y redibujará al cambiar de tema.
- **RF-15** (no deseado): SI no hay aceleración 3D o VTK no puede crear su contexto, ENTONCES EL
  SISTEMA mostrará en el sitio de la vista un mensaje que lo diga y qué hacer, sin cerrar el
  programa.
- **RF-16** (ubicuo): EL SISTEMA pasará todo texto visible por `tr()` con su traducción al español.

## Requisitos no funcionales

- **Rendimiento** (PC de desarrollo): primera imagen en menos de 1 s; girar a 30 imágenes por
  segundo o más con 200 bloques de hasta 12 caras y una superficie de contexto de 5000 triángulos;
  a 15 o más con 2000 bloques; actualizar la geometría de un bloque en menos de 100 ms
  [NECESITA ACLARACIÓN: objetivos aceptados].
- **Idiomas**: inglés y español, también en el cubo de vista y en las etiquetas de las vistas.
- **Tests**: sin pantalla, con renderizado fuera de pantalla; si el entorno no lo permite, se
  omiten con su motivo (spec 001, RF-16).
- Licencias de VTK, pyvista y pyvistaqt compatibles con AGPL (`tech-stack.md`).

## UX

Reglas de la guía de interfaz: B4 (los colores de cada bloque, los mismos que en la tabla, la
estereográfica y el informe; estados con color y con texto), B5 (el bloque crítico destacado y su FS
en el título de la vista), B6 (lo deshabilitado dice por qué), B7 (cada orden de la vista también en
el menú), B10 (translúcido lo que contiene y opaco lo que se mueve; separar bloques; cubo, norte y
ejes siempre visibles; etiquetas legibles; encuadre automático), B12 (unidades en los datos rápidos).

Lista por pieza (al validar):

- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea (deslizador y opacidad).
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).
- [ ] La lista de OGR-GUI.

## Casos límite

- Ningún bloque (vista con el contexto solo y un mensaje de estado vacío).
- Bloques diminutos junto a una masa enorme (encuadre a lo visible, no a la masa).
- Bloques degenerados o infinitos (spec 004): no se dibujan y se dice cuántos.
- Ventana muy pequeña o muy grande; pantallas de alta densidad.
- Cambio de tema o de idioma con la vista abierta.

## Fuera de alcance

- Construir la geometría (cada programa y spec 004) y calcular colores por resultado (cada
  programa).
- Exportar la geometría 3D (DXF u otros formatos) y la animación de la caída.
- Cortes y secciones 2D acotadas (cada programa).

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] Medida de rendimiento con los números de arriba, apuntada en la validación.
- [ ] La lista por pieza marcada, con capturas en los dos temas y los dos idiomas.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿la disposición de cuatro vistas es parte de la pieza común o la monta cada
  programa con cuatro instancias? (El de taludes no la tiene.)]
- [NECESITA ACLARACIÓN: color por defecto de un bloque cuando el programa no lo da: ¿paleta fija de
  la suite o por estado (estable, desliza, cae)?]
- [NECESITA ACLARACIÓN: ¿la integración continua puede renderizar 3D sin pantalla (spec 001, duda
  de la CI)?]
