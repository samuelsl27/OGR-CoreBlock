# Registro de cambios

Una sección por versión publicada, la más reciente arriba, con su fecha y si
es **compatible** o **incompatible** con la anterior para los programas que
fijan el núcleo. Mientras la serie sea 0.x, un cambio incompatible sube el
segundo número y uno compatible el tercero; un cambio incompatible se anuncia
una versión antes (`AGENTS.md`, «Un núcleo y dos programas»). Lo comprueba
`tests/test_release.py` (spec 001, RF-24). La lista de publicación está en
[`docs/publicar.md`](docs/publicar.md).

## Sin publicar

- Spec 001: paquete `ogr-coreblock` con la versión escrita una vez
  (`ogr_coreblock.__version__`), el subpaquete `ogr_coreblock.ui` (solo con el
  extra `[gui]`) y la tabla de la interfaz pública (`ogr_coreblock.public`,
  vacía todavía).
- Spec 001: runner de tests propio, en paralelo por defecto y en serie cada
  100 commits; tests de capas, de independencia de `ogr-core`, de la regla 9,
  de licencia y de publicación; integración continua.
- La licencia en `pyproject.toml` como expresión SPDX (`license =
  "AGPL-3.0-or-later"`, setuptools 77 o posterior para construir).
