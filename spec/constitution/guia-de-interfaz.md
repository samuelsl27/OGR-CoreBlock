# Guía de interfaz de los programas de bloques

> Borrador (2026-12-06), pendiente de aprobación de la propietaria. Parte de la
> constitución de OGR-CoreBlock y, por referencia, de OGR SupraBlock y OGR
> InfraBlock: se consulta antes de diseñar o revisar cualquier pantalla,
> diálogo, menú, vista 3D o mensaje de los tres. No sustituye a las reglas de
> `AGENTS.md`: las concreta para la interfaz.

## Cómo se usa

1. **Mandan las reglas del proyecto** (`AGENTS.md`). Si una buena práctica
   choca con una regla, gana la regla.
2. **La base es la de la suite**: la estética de OGR Slip2D, recogida en
   OGR-GUI (`spec/constitution/referencias-de-diseno.md` de ese repositorio,
   aprobada el 2026-11-24, con la lista de comprobación de una pieza). Un
   ingeniero que sabe usar OGR Slip2D sabe moverse por estos programas.
3. **Esta guía concreta esa base para bloques en 3D** (estereográfica, vista
   3D, tablas de juntas y de bloques) y recoge lo aprendido al evaluar los dos
   programas de referencia el 2026-12-06 (análisis privado en
   `../Referencias/` de cada programa).
4. Una mejora de una pieza común de la suite se pide a OGR-GUI; una de una
   pieza común de Block, a este repositorio. Nunca en una copia.
5. Cada tarea de interfaz cierra con la «Lista por pieza» del final, además de
   la de OGR-GUI y de sus tests.

## Las fuentes

Se citan y se enlazan; **no se copia su texto** (Laws of UX es CC BY-NC-ND 4.0
y Growth.Design se reserva los derechos). Lo de abajo es nuestra lectura.

| Fuente | Qué es | Para qué la usamos en Block |
|---|---|---|
| [Laws of UX](https://lawsofux.com/articles/) (Jon Yablonski) | Leyes de psicología aplicada al diseño: Jakob, Fitts, Hick, Miller, Tesler, Doherty, Postel, Peak-End, Von Restorff, Zeigarnik, Gestalt | Agrupar datos de junta y de bloque, número de opciones por diálogo, respuesta inmediata al cambiar una orientación |
| [Fluent 2](https://fluent2.microsoft.design/) (Microsoft) | Sistema de diseño de Windows: color, tipografía, espaciado de 4 px, accesibilidad, esperas | Windows es la plataforma principal; contraste WCAG 2.1 AA también en los colores de bloques y familias |
| [Checklist Design](https://www.checklist.design/) | Listas de comprobación por componente, pantalla y flujo | La estructura de la «Lista por pieza»; estados vacío, sin resultados y error |
| [Autodesk HIG / Weave](https://github.com/Autodesk/hig) (Apache-2.0) | Sistema de diseño de un fabricante de ingeniería: entrada numérica, árbol, tablas, densidad alta | Entradas numéricas con unidades y paso; tablas densas de orientaciones y de resultados; vista 3D con cubo de orientación |
| [Humane by Design](https://humanebydesign.com/) | Principios que respetan a la persona: control, fin, inclusión, transparencia | Cancelar siempre un probabilístico o un barrido; avisar de lo que favorece el FS sin estar del lado de la seguridad |
| [Growth.Design, psicología](https://growth.design/psychology) | Sesgos cognitivos | El sesgo del valor por defecto (un modelo de partida válido), revelación progresiva (opciones avanzadas plegadas), reconocer frente a recordar |
| [GoodUI](https://goodui.org/) | Patrones contrastados | Deshacer en lugar de confirmar, validación en línea, atajos, mostrar el estado del cálculo |
| [Deceptive Patterns](https://deceptive.design/) (Harry Brignull) | Catálogo de patrones engañosos | Lo que **nunca** se hace |

## Principios aplicados a bloques

### B1. Un modelo válido desde el primer segundo (valor por defecto, Jakob)

Un proyecto nuevo abre un caso **completo y calculado** (un talud con juntas
que dan cada rotura; una sección de túnel típica), no un lienzo vacío. El
usuario edita en vez de construir. (Los dos programas de referencia difieren:
uno arranca así y el otro vacío; se toma el primero.)

### B2. Cada cambio recalcula y se ve (Doherty)

Cambiar una orientación, una propiedad o el eje del túnel recalcula y redibuja
sin botón «Calcular» (< 400 ms en determinista). Lo que tarda más
(probabilístico, barridos) va en segundo plano con progreso y **Cancelar** que
para de verdad (`ogr_ui.background`).

### B3. El dato que más mueve el resultado, siempre a mano (Fitts, Tesler)

La orientación del eje del túnel, las orientaciones de las juntas: editables en
un panel lateral fijo, con flechas de paso, sin abrir diálogos.

### B4. Los mismos bloques, los mismos colores en todas partes (Gestalt: semejanza)

Cada bloque y cada familia tiene un color que se repite en la vista 3D, la
estereográfica, la tabla de resultados, la lista de bloques y el informe. Los
colores de estado (estable, desliza, vuelca, cae) son fijos y con suficiente
contraste en los dos temas; nunca el color solo: también texto o símbolo.

### B5. Resultado a la vista y crítico destacado (Von Restorff)

El FS mínimo (o la probabilidad de rotura) de cada análisis va en la barra de
estado y en el título de su vista; la tabla muestra todos los bloques y
destaca el crítico. La unidad y el criterio (FS determinista, PoF, percentil)
van escritos al lado del número.

### B6. Nada gris sin decir por qué (transparencia)

Toda orden deshabilitada dice por qué en la barra de estado
(`ogr_ui.disabled_reasons`): «solo en análisis probabilístico», «dibuja antes
la sección», «solo en la ventana de un análisis». Los programas de referencia
dejan muchas órdenes grises sin explicación.

### B7. Una orden, un sitio fiable (regla 3 de la suite)

Toda acción está en la barra de menús y en el buscador de órdenes; la barra de
herramientas, la cinta o el menú contextual son atajos. Ninguna orden depende
del foco: en un programa de referencia los botones dejaban de responder tras
cerrar un diálogo.

### B8. Entradas tolerantes y seguras (Postel)

Una entrada numérica selecciona su contenido al recibir el foco (en un
programa de referencia, teclear un radio «5» sobre «1» daba 15); acepta coma y
punto según el idioma; valida en línea con el motivo; Escape cancela solo el
editor abierto, no el diálogo entero.

### B9. Deshacer antes que confirmar (GoodUI)

Toda edición del modelo se deshace; solo se confirma lo irreversible (borrar un
fichero). Abrir otro proyecto no lanza otra copia del programa.

### B10. La vista 3D es para entender, no para decorar

Translúcido lo que contiene y opaco lo que se mueve; los bloques se pueden
separar (traslación) para verlos; cubo de orientación, norte y ejes siempre
visibles; las etiquetas de las vistas legibles (en un programa de referencia
salen corruptas). Encuadre automático al cambiar la geometría.

### B11. Avisar de lo que no está del lado de la seguridad

Lo que solo puede subir el FS (tensiones in situ que confinan la cuña,
sostenimiento pasivo, cohesión) se marca en el resultado y en el informe; los
bloques infinitamente estables no deforman las estadísticas (un programa de
referencia recorta su FS a 100 y lo mete en la media).

### B12. Unidades coherentes

Una sola elección de unidades para todo el programa, escrita junto a cada
número (los programas de referencia usan kN y kPa en uno y MN y MPa en otro).

## Lo que no se hace (Deceptive Patterns)

- Ocultar que un resultado depende de un valor por defecto que lo cambia.
- Presentar un FS sin decir qué fuerzas favorables incluye.
- Confirmaciones que culpabilizan, preguntas con la respuesta preseleccionada
  en contra del usuario, ventanas que no se pueden cerrar mientras calcula.
- Llamadas de red, telemetría o publicidad.

## Lista por pieza

Además de la de OGR-GUI:

- [ ] La acción está en un menú y en el buscador de órdenes.
- [ ] Lo deshabilitado dice por qué.
- [ ] Los colores de bloques, familias y estados coinciden con el resto de
      vistas y se distinguen también sin color.
- [ ] Cada número lleva su unidad o criterio.
- [ ] Cambiar un dato recalcula y redibuja (o muestra progreso y Cancelar).
- [ ] Las entradas numéricas seleccionan al entrar y validan en línea.
- [ ] Escape cierra solo el editor activo; todo se deshace.
- [ ] Se lee entero en español e inglés a 1366×768, en tema claro y oscuro.
- [ ] Ningún nombre del programa de referencia (regla 9).
