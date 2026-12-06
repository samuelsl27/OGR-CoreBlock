# Plan NNN — <Nombre de la funcionalidad>

Sin código. Cada apartado dice qué RF cubre.

## Decisiones

| Decisión | Alternativa descartada y por qué | RF |
|---|---|---|
| … | … | RF-1 |

## Capas y archivos

Respetando las capas de `AGENTS.md`: todo `ogr_coreblock` salvo `ui` sin Qt ni
VTK; `ui` importa el núcleo y `ogr_ui`; el núcleo nunca importa `ui`.

- `ogr_coreblock/<área>/…` — …
- `ogr_coreblock/ui/…` — solo si la spec es de interfaz
- Interfaz pública que cambia (por lotes) y su efecto en los dos programas

## Modelo de datos

Cambios en el formato de proyecto, en el intercambio con otros programas o
en las tablas de `ogr_coreblock/data/`, con ejemplo y compatibilidad con ficheros antiguos.

## Validación numérica

Contra qué referencia externa se comprueba cada fórmula (publicación,
solución cerrada, caso de verificación, el programa de referencia) y con qué tolerancia.

## Estrategia de tests

- Núcleo/API (sin Qt): …
- Ventana (offscreen): …
- Idioma y tema: …

## Riesgos

- …
