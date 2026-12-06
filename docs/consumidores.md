# Consumidores de OGR-CoreBlock

Qué programas de Block usan el núcleo, qué etiqueta fija cada uno y desde
cuándo, y cómo se pide y se adopta un cambio. Las reglas están en
[`AGENTS.md`](../AGENTS.md) («Un núcleo y dos programas»); esto es el estado.
Lo comprueba `tests/test_release.py` (spec 001, RF-25).

## Programas

| Programa | Repositorio | Fija | Desde | Suite |
|---|---|---|---|---|
| OGR SupraBlock | samuelsl27/OGR-SupraBlock | — (sin versión todavía) | — | `python tests/_runner.py` |
| OGR InfraBlock | samuelsl27/OGR-InfraBlock | — (sin versión todavía) | — | `python tests/_runner.py` |

- **La verdad es el `pyproject.toml` de cada programa**
  (`ogr-coreblock @ git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z`,
  con el extra `[gui]` si usa las piezas de interfaz). Esta tabla la repite para
  que se vea quién se queda atrás, y se corrige aquí cuando un programa sube su
  fijación.
- **«Desde»**: la fecha y el commit del programa en que empezó a fijar esa
  etiqueta.
- **«Suite»**: el comando que el `AGENTS.md` del programa da para su suite
  entera, con el Python de su `.venv` y desde su carpeta. Es el que pide el paso
  2 de [`publicar.md`](publicar.md) antes de etiquetar.
- **OGR-GUI** no se fija en los programas: lo fija solo este repositorio, en su
  extra `[gui]`, y los programas lo reciben por él (pip no admite dos referencias
  git a la misma distribución; decisión de la propietaria del 2026-12-06).

## Cómo pide un programa un cambio

El código de `ogr_coreblock` solo se cambia en este repositorio. La sesión de un
programa que necesita algo del núcleo **no lo edita ni lo copia**: deja la
petición por escrito en la carpeta de prompts de Block
(`AAAA_MM_DD_<programa>_pide_<tema>.md`), con lo que necesita, para qué spec y la
evidencia. La sesión de OGR-CoreBlock la convierte en una spec nueva o en un
cambio de spec (primero la spec), la implementa en una rama corta con su PR y
responde en el mismo archivo con la versión que la trae.

## Cómo sube un programa la versión que fija

En un commit suyo y a propósito; nunca fija una rama.

1. `pyproject.toml`: `ogr-coreblock @ git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z`
   (o `ogr-coreblock[gui] @ …`).
2. Su entorno, que no se entera solo:

   ```bash
   .venv/Scripts/python -m pip install --force-reinstall "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z"
   ```

3. Lo que el [`CHANGELOG.md`](../CHANGELOG.md) de esa versión le pida (si es
   incompatible, dice qué cambiar).
4. Su suite entera.
5. Su fila de la tabla de arriba, que se corrige en este repositorio.
