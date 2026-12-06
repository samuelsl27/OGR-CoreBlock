# OGR CoreBlock

Shared core of the **rock block** programs of the
[OpenGeoRock](https://opengeorock.org) suite: plane orientations and
stereographic projection, convex polyhedra and block theory, joint shear
strength, rigid-block limit equilibrium, water pressure, rock support, design
standards, probability distributions and sampling, units, and the user
interface pieces both programs share (stereonet, 3D block view, editors).

It is used by:

- **OGR SupraBlock** — rock slopes: planar, wedge and toppling failure;
- **OGR InfraBlock** — wedges around underground excavations (tunnels and shafts).

> **Status:** specification. Nothing is implemented yet; the work is defined
> in `spec/` and done one approved specification at a time (spec-driven
> development).

## Install (once released)

```bash
python -m pip install "ogr-coreblock @ git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z"
python -m pip install "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@vX.Y.Z"
```

The core has no Qt dependency; the `[gui]` extra adds PySide6, OGR-GUI and
VTK (pyvista) for the shared widgets.

## For contributors

Read [`AGENTS.md`](AGENTS.md) (in Spanish) before changing anything, and the
constitution in [`spec/constitution/`](spec/constitution/).

## License

AGPL-3.0-or-later. © 2026 Samuel Sáez López (UPCT).
