# Cómo se publica una versión

La lista de publicación de OGR-CoreBlock (spec 001, RF-24 y RF-26). Una
versión es una etiqueta `vX.Y.Z` sobre un commit de `main`; los programas la
fijan en su `pyproject.toml` y nunca fijan una rama (`AGENTS.md`, «Un núcleo y
dos programas»). La publica la propietaria, o un agente cuando ella lo pide.

1. **La suite entera de aquí, en serie**, con el `.venv` del repositorio:
   `QT_QPA_PLATFORM=offscreen .venv/Scripts/python tests/_runner.py --serial`.
   `Failed: 0`.
2. **La suite entera de cada programa** de la tabla de
   [`docs/consumidores.md`](consumidores.md) que vaya a fijar esta versión,
   instalada contra el commit que se va a etiquetar (no contra una rama):
   en el `.venv` del programa,
   `python -m pip install --no-deps --force-reinstall "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@<commit>"`
   y su comando de la columna «Suite». Si alguno falla, no se etiqueta: se
   arregla aquí o se avisa al programa. Mientras ningún programa fije el
   núcleo, el paso no tiene a quién aplicarse, y se dice al publicar.
3. **Número de versión** en `ogr_coreblock/__init__.py` (`__version__`; el
   único sitio donde se escribe). Un cambio incompatible sube el segundo
   número (serie 0.x) y debe haberse anunciado una versión antes.
4. **`CHANGELOG.md`**: la sección «Sin publicar» pasa a
   `## vX.Y.Z — AAAA-MM-DD — compatible` (o `incompatible`, con lo que tiene
   que cambiar cada programa), y se abre una «Sin publicar» vacía.
5. Commit de los pasos 3 y 4, en su PR, con la integración continua en verde.
6. **Etiqueta** sobre ese commit, ya en `main`: `git tag vX.Y.Z` y
   `git push origin vX.Y.Z`. La integración continua comprueba que la etiqueta
   es `v` + `__version__`.
7. **`docs/consumidores.md`**: cuando un programa sube su fijación, se corrige
   su fila (versión, fecha y commit en «Desde»).
