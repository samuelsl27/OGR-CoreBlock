# Consumidores de OGR-CoreBlock

Qué programas de Block usan el núcleo, qué etiqueta fija cada uno y desde
cuándo, y cómo se pide y se adopta un cambio. Las reglas están en
[`AGENTS.md`](../AGENTS.md) («Un núcleo y dos programas»); esto es el estado.
Lo comprueba `tests/test_release.py` (spec 001, RF-25).

## Programas

| Programa | Repositorio | Fija | Desde | Suite |
|---|---|---|---|---|
| OGR SupraBlock | samuelsl27/OGR-SupraBlock | `v0.1.34` | 2026-12-30, `fceb445` (unida a su `main` en `3395c1b`). Antes fijó la `v0.1.16` desde `de78e0d`, la `v0.1.17` desde `83f45bf`, la `v0.1.18` desde `8ce3b68`, la `v0.1.19` desde `7bb742a`, la `v0.1.24` desde `49dd563`, la `v0.1.27` desde `3ec718f`, la `v0.1.28` desde `43d6c80`, la `v0.1.29` desde `cbd543b`, la `v0.1.30` desde `cce5016`, la `v0.1.31` desde `60feabf`, la `v0.1.32` desde `903f010` (la 0.1.1) y la `v0.1.33` desde `2d365b6`. Adoptó la automatización común (spec 017) en `9579085`, su spec 019 | `python tests/_runner.py` |
| OGR InfraBlock | samuelsl27/OGR-InfraBlock | `v0.1.34` | 2026-12-30, `ee38105` (unida a su `main` en `61120fd`). Antes fijó la `v0.1.14` desde `a6baba8`, la `v0.1.19` desde `64c8b9b`, la `v0.1.24` desde `ccbda47`, la `v0.1.25` desde `323be58`, la `v0.1.27` desde `d632b74`, la `v0.1.31` desde `d445824`, la `v0.1.32` desde `7b8b708` y la `v0.1.33` desde `03b7432`. Adoptó la automatización común (spec 017) en `2531611`, su cambio de la spec 015 | `python tests/_runner.py` |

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

## La suite de un programa: `ogr_coreblock.testing`

Los dos programas prueban con lo mismo que el núcleo (spec 001, RF-32 a
RF-45), como el resto de la suite con su runner común: el runner, la regla 9 y
la cabecera de licencia viven en `ogr_coreblock.testing`, solo con la
biblioteca estándar y sin Qt. Cada programa tiene un `tests/_runner.py` fino
que dice lo suyo y llama a `runner.cli`:

```python
import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
_ROOT = _TESTS.parent
sys.path.insert(0, str(_ROOT))  # este árbol primero

from ogr_coreblock.testing import runner  # noqa: E402

CONFIG = {
    "own": ("ogr_suprablock",),          # sus paquetes: deben resolver dentro de _ROOT
    "shared": ("ogr_coreblock",),        # el núcleo, en la versión que fija
    "pinned": {"ogr_coreblock": runner.pinned_from_pyproject(_ROOT / "pyproject.toml", "ogr-coreblock")},
    "label": "ogr-suprablock",           # su registro de la serie, en su carpeta de git
    "run_folders": {"OGR_SETTINGS_DIR": "settings"},
    # "hooks": runner.Hooks(before_run=..., before_file=..., after_run=...),
}

if __name__ == "__main__":
    sys.exit(runner.cli(_TESTS, **CONFIG))
```

- Los procesos de la corrida en paralelo entran por ese mismo archivo, así que
  cada uno recibe la configuración y los `hooks`.
- Cada corrida empieza con `tree:` y `shared:`. Si un paquete propio resuelve
  fuera del repositorio, o el núcleo no tiene la versión fijada, no corre nada
  y sale con el código 2.
- `--dev-core` acepta el núcleo de un árbol que se está cambiando
  (`PYTHONPATH` en ese árbol) y dice `DEV CORE` antes y después de los totales:
  esa corrida no vale como evidencia de una versión.
- `--skip-timed` omite los tests de tiempos con su motivo: es lo que usa la
  integración continua del núcleo, porque los tiempos de las specs son los del
  PC de desarrollo.
- La regla 9: `rule9.versioned_files(root)`, `rule9.violations(root, files,
  rule9.binary_metadata)`. Para probar que el test de un programa la usa bien,
  `rule9.sample()` da un nombre inventado que la comprobación prohíbe: se
  escribe en un archivo de una carpeta temporal y `violations` lo tiene que
  encontrar. Nunca se escribe en un archivo versionado (la comprobación lo
  señala), ni se arma un nombre real a mano. La cabecera:
  `header.header_problems(root, files)`.
- Lo estable está en `CHANGELOG.md` y en el test de `tests/test_package.py`
  que lo exige; lo demás de `testing` es interno.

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
