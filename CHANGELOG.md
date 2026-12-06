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
- Spec 002: `ogr_coreblock.orientation`, el convenio de orientaciones de la
  suite de bloques (x Este, y Norte, z arriba; buzamiento/dirección de
  buzamiento y trend/plunge en grados) y sus operaciones por lotes: normales y
  polos, líneas, rumbo con la regla de la mano derecha o izquierda,
  declinación, diferencia de acimuts, ecuación del plano, normal orientada
  hacia un punto, buzamiento aparente, intersección de dos planos, punto de
  tres planos, ángulos, proyección sobre un plano y ejes locales de una línea
  (vectores, puntos, tensores y orientaciones). Cada resultado lleva `valid` y
  `code` (`Code`) por caso. Son las primeras entradas de `ogr_coreblock.public`.
- Spec 003: la proyección estereográfica (geometría) en
  `ogr_coreblock.orientation`: proyección de igual ángulo e igual área en los
  dos hemisferios y su inversa (también fuera del disco), círculos máximos,
  conos y conos de fricción como polilíneas de tamaño fijo con NaN entre
  tramos, circunferencias exactas en igual ángulo, redes de eje cualquiera
  (polar, ecuatorial, personalizada), puntos del borde y trazos radiales.
  Códigos nuevos al final de `Code` (20-24).
- La licencia en `pyproject.toml` como expresión SPDX (`license =
  "AGPL-3.0-or-later"`, setuptools 77 o posterior para construir).
