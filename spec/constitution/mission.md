# Misión

> Borrador (2026-12-06), pendiente de aprobación de la propietaria.

OGR-CoreBlock es el **núcleo compartido de los programas de bloques rígidos de
roca** de la suite OpenGeoRock: el cálculo y las piezas de interfaz que son
iguales en un talud y en una excavación subterránea, escritos una sola vez y
validados una sola vez.

Lo usan dos programas:

| Programa | Qué analiza |
|---|---|
| **OGR SupraBlock** | Taludes rocosos: rotura plana, en cuña y por vuelco sobre un único modelo de talud y juntas |
| **OGR InfraBlock** | Cuñas formadas por tres familias de juntas alrededor de una excavación subterránea (túnel de eje cualquiera o pozo) |

En los dos, un bloque es un poliedro convexo limitado por planos de junta y
por superficies libres; su estabilidad se decide por equilibrio límite de un
cuerpo rígido (Hoek y Bray 1981; Wyllie y Mah 2004) y su existencia y
movilidad por la teoría de bloques (Goodman y Shi 1985). Esa parte común es
este repositorio.

## Objetivos

1. **Orientaciones y planos**: convenios, normales, intersecciones (spec 002).
2. **Proyección estereográfica**: igual ángulo e igual área, polos, círculos
   máximos, conos (spec 003) y su widget (spec 014).
3. **Bloques como poliedros convexos**: recortes, volumen, áreas, trazas,
   altura de vértice, códigos de semiespacios (spec 004) y su escalado (spec 013).
4. **Resistencia de juntas**: Mohr-Coulomb, Barton-Bandis, curva potencial,
   ondulación (spec 005).
5. **Equilibrio de bloque rígido**: modos de rotura, fuerzas, FS con
   sostenimiento activo y pasivo, presión necesaria (spec 006).
6. **Agua** sobre una junta (spec 007), **sostenimiento** (spec 008),
   **normas de diseño** (spec 009).
7. **Probabilístico**: distribuciones, Fisher, Monte Carlo y Latin Hypercube,
   probabilidad de rotura (spec 010).
8. **Importación de juntas** (spec 011) y **unidades** (spec 012).
9. **Piezas de interfaz comunes**: estereográfica, vista 3D de bloques y
   editores (specs 014–016), sobre la apariencia de OGR-GUI.
10. **Automatización común** de los programas (spec 017; decisión de la
    propietaria del 2026-12-13): mensajes con código, llamadas a operaciones
    por nombre, trabajos largos, el canal local entre la ventana y el servidor
    MCP, el generador de herramientas MCP (extra `[mcp]`) y el lado de la
    ventana (extra `[gui]`). Las operaciones, su catálogo y sus mensajes son de
    cada programa.

## No objetivos

- Lo propio de cada programa: la geometría del talud y sus roturas plana y por
  vuelco (OGR SupraBlock); la sección de la excavación, las cuñas de frente y
  las tensiones de la sección (OGR InfraBlock); sus ventanas, proyectos y
  resultados, y las operaciones de su API (el objetivo 10 da solo la
  infraestructura que las expone).
- Nada de `ogr-core` (independiente, `tech-stack.md`).
- Bloques no convexos, sistemas de bloques acoplados (DDA, elementos
  discretos): fuera de la serie 0.x.

## Principios y UX

Los principios están en [`principles.md`](principles.md), el stack en
[`tech-stack.md`](tech-stack.md) y la guía de interfaz de Block en
[`guia-de-interfaz.md`](guia-de-interfaz.md).
