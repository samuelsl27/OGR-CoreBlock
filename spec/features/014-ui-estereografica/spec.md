# Spec 014 — Widget de estereográfica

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
| C-003 Proyección estereográfica (geometría) | este repositorio | **dura** | `003-proyeccion-estereografica` está en `spec/completed/` y marcada en el roadmap («Hecho») |

Externa: OGR-GUI (`ogr-gui`) en la etiqueta que fija el extra `[gui]` de OGR-CoreBlock.

La necesitan (dependencia dura): I-004, I-011, S-010.

Última reevaluación: ninguna todavía (se hace con `/sdd-clarify` antes del plan,
y otra vez si cambia alguna dependencia).

## Contexto y objetivo

Los dos programas enseñan la estereográfica como resultado y como entrada: el de taludes, en una
pestaña con los planos de la cara, la cara superior y cada orientación etiquetada con su análisis
(«Joint 1 - Wedge 45/125»), polos, intersecciones y roturas en rojo, leyenda y menú contextual
(análisis de interfaz, `../../SupraBlock/Referencias/`, capturas 062–064); el de túneles, en vivo
dentro del diálogo de juntas y como vista propia, con las juntas y el eje del túnel y la
orientación de cada junta editable en la misma vista (`../../InfraBlock/Referencias/`, `01` y
notas). Es una pieza idéntica en los dos: va en `ogr_coreblock.ui` sobre la geometría de la spec
003, con la apariencia de OGR-GUI.

## Usuarios / actores

- El geotécnico de taludes y de túneles, que mira y edita orientaciones.
- OGR SupraBlock y OGR InfraBlock, que colocan el widget en su ventana o en un diálogo y le pasan
  los datos.

## Historias de usuario

- H1: Como geotécnico quiero ver mis juntas, sus polos y sus intersecciones en la red, con nombre y
  orientación, para entender la cinemática de un vistazo.
- H2: Como geotécnico quiero cambiar la proyección, el hemisferio y la rejilla desde el menú
  contextual sin abrir diálogos.
- H3: Como geotécnico quiero arrastrar el polo o el círculo de una junta y ver su nueva orientación
  mientras la muevo, o teclearla en sus campos.
- H4: Como geotécnico quiero ver resaltadas las intersecciones y polos que dan rotura, con un
  símbolo además del color.
- H5: Como geotécnico quiero copiar la red como imagen para un informe.

## Requisitos funcionales (EARS)

Contenido:

- **RF-1** (ubicuo): EL SISTEMA dibujará la red con su círculo primitivo, marcas cada 10°, letras N,
  E, S, O (traducidas) y la proyección y el hemisferio escritos en una esquina.
- **RF-2** (ubicuo): EL SISTEMA dibujará los planos que le pase el programa como círculos máximos
  con su color y estilo de trazo, y una etiqueta con su nombre y su orientación (p. ej. «J1
  45/125»).
- **RF-3** (ubicuo): EL SISTEMA dibujará polos, intersecciones y líneas (eje del túnel, bulones,
  dirección de deslizamiento) con el símbolo y el color que se le pasen, y nubes de polos (las
  muestras del probabilístico) como puntos pequeños.
- **RF-4** (ubicuo): EL SISTEMA dibujará conos (de fricción, de confianza y variabilidad de una
  familia) con la geometría de la spec 003.
- **RF-5** (ubicuo): EL SISTEMA resaltará los elementos marcados como «rotura» con un color de
  estado fijo y un símbolo distinto, y lo dirá en la leyenda.
- **RF-6** (ubicuo): EL SISTEMA mostrará una leyenda movible con planos (nombre, color de borde,
  roturas, buzamiento, dirección de buzamiento), familias y símbolos, que no tape los datos al
  abrirse.

Opciones (menú contextual y diálogo de opciones):

- **RF-7** (ubicuo): EL SISTEMA ofrecerá en el menú contextual: mostrar u ocultar planos, polos,
  intersecciones y roturas; igual ángulo o igual área; hemisferio inferior o superior; leyenda;
  rejilla (ninguna, polar, ecuatorial, personalizada); copiar al portapapeles; opciones.
- **RF-8** (ubicuo): EL SISTEMA usará por defecto igual ángulo, hemisferio inferior, rejilla oculta y
  leyenda visible, como los programas de referencia.
- **RF-9** (evento): CUANDO cambie una opción, EL SISTEMA redibujará y emitirá una señal con las
  opciones nuevas para que el programa las guarde.

Lectura y edición:

- **RF-10** (estado): MIENTRAS el cursor esté sobre la red, EL SISTEMA mostrará en la barra de
  estado la orientación bajo el cursor como plano (dip/dip direction) y como polo o línea
  (trend/plunge).
- **RF-11** (opcional): DONDE el programa marque un plano como editable, EL SISTEMA permitirá
  arrastrar su polo o su círculo máximo, mostrará la orientación nueva mientras se arrastra, con
  paso de 1° por defecto (sin paso con una tecla modificadora), y emitirá la orientación al soltar.
- **RF-12** (opcional): DONDE el programa lo pida, EL SISTEMA mostrará junto a la red los campos de
  buzamiento y dirección de buzamiento de cada plano editable, con flechas de paso, sincronizados
  con el arrastre.
- **RF-13** (evento): CUANDO se pulse Escape durante un arrastre, EL SISTEMA lo cancelará y
  devolverá el plano a su orientación anterior, sin cerrar el diálogo que contenga el widget.
- **RF-14** (evento): CUANDO se haga clic en un plano, polo o intersección, EL SISTEMA emitirá su
  identificador para que el programa seleccione lo mismo en sus otras vistas.

Salida y tema:

- **RF-15** (ubicuo): EL SISTEMA copiará la red al portapapeles como imagen y la exportará a PNG y
  SVG con la leyenda, al tamaño y resolución pedidos.
- **RF-16** (ubicuo): EL SISTEMA tomará fondos, trazos de la red, texto y colores de estado del tema
  claro u oscuro de OGR-GUI y redibujará al cambiar de tema.
- **RF-17** (ubicuo): EL SISTEMA pasará todo texto visible por `tr()` con su traducción al español.

## Requisitos no funcionales

- **Rendimiento**: redibujar con 20 planos, 50 intersecciones y 10⁴ polos en menos de 100 ms;
  arrastre a 30 imágenes por segundo o más con 20 planos, en el PC de desarrollo.
- **Exactitud**: cada elemento se dibuja a menos de 1 píxel de la posición que da la spec 003 (test
  sobre la transformación, no sobre la imagen).
- **Idiomas**: inglés y español.
- Tests sin pantalla, sin bloquear y sin dejar ventanas abiertas (spec 001).

## UX

Reglas de la guía de interfaz (`spec/constitution/guia-de-interfaz.md`) que aplican: B2 (cada
cambio recalcula y se ve), B3 (la orientación de las juntas, a mano en la propia vista), B4 (los
colores de familias y de estados, los mismos que en la vista 3D y las tablas, y nunca solo el
color), B6 (lo deshabilitado dice por qué: p. ej. «Show failures» sin cálculo), B7 (las órdenes del
menú contextual están también en el menú del programa), B8 (los campos seleccionan al entrar;
Escape cancela solo el arrastre o el campo), B9 (cada edición se puede deshacer en el programa), B12
(unidades: grados).

Lista por pieza (al validar):

- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de vistas y se distinguen
      también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).
- [ ] La lista de OGR-GUI (`referencias-de-diseno.md` de ese repositorio).

## Casos límite

- Red muy pequeña (en un diálogo, 200 px): etiquetas que no caben se ocultan sin solaparse.
- Muchos planos con etiquetas cercanas: se separan o se abrevian, sin taparse.
- Arrastrar un polo hasta el borde y más allá (pasa al lado opuesto: buzamiento 90° y dirección
  invertida).
- Plano horizontal (su círculo es el primitivo) y vertical (un diámetro).
- Hemisferio superior con planos etiquetados (la etiqueta sigue al plano).
- Sin datos: la red vacía dice qué hacer («Add joints to see them here» / «Añade juntas para
  verlas aquí»).

## Fuera de alcance

- Contornos de densidad, ventanas de familias y análisis cinemático sobre la red.
- Guardar las opciones en el proyecto (cada programa, con la señal de RF-9).
- Deshacer: lo gestiona la pila de deshacer de cada programa con las señales del widget.

## Criterios de finalización

- [ ] Todos los RF con su test en verde y la suite entera en verde.
- [ ] La lista por pieza marcada, con capturas en los dos temas y los dos idiomas.
- [ ] Demostración manual de la edición por arrastre y por campos.

## Dudas abiertas

- [NECESITA ACLARACIÓN: ¿el widget dibuja con QPainter (como el lienzo de OGR Slip2D) o con
  matplotlib (propuesta de gráficas 2D del `tech-stack.md`)? Afecta al rendimiento del arrastre.]
- [NECESITA ACLARACIÓN: ¿la rejilla personalizada pide una orientación (spec 003, RF-13) desde el
  diálogo de opciones o desde el menú?]
- [NECESITA ACLARACIÓN: ¿se puede arrastrar también una intersección para mover a la vez sus dos
  planos? (Los programas de referencia no lo hacen.)]
