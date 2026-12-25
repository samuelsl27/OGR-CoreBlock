<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

<div align="center">

# OGR CoreBlock

### part of the **OpenGeoRock** suite

**Open-source geotechnical software, built in the open.**

The shared core of the suite's rock-block programs. It holds everything that
is the same in a rock slope and around a tunnel: orientations and stereonets,
block theory, joint strength, rigid-block limit equilibrium, water, rock
support, design standards and probabilistic analysis, plus the interface
pieces both programs share. Written in Python, readable, tested and free.

[![release](https://img.shields.io/badge/release-v0.1.7-blue)](#install)
[![tests](https://img.shields.io/badge/tests-1202-brightgreen)](#tests)
[![specs](https://img.shields.io/badge/specs-17%20of%2017%20done-blue)](#how-it-is-built)
[![licence](https://img.shields.io/badge/licence-AGPL--3.0--or--later-blue)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.13-informational)](#install)

**English** · [Español](README.es.md)

[opengeorock.org](https://opengeorock.org) ·
[What it is](#what-it-is) ·
[What it includes](#what-it-includes) ·
[Validation](#validation) ·
[Install](#install) ·
[Using it](#using-it-from-python) ·
[Licence](#licence)

<img src="docs/images/stereonet-en.png" alt="The shared stereonet widget: two joint sets with their great circles, poles and Fisher samples, the slope face and the upper face, the intersection of the joints and a friction cone of 30 degrees, with the legend table beside it" width="720">

</div>

---

## Why it exists

Almost every program a geotechnical engineer depends on is closed, expensive
and opaque: a black box at the centre of decisions about dams, slopes,
tunnels and foundations. When a wedge comes out with a factor of safety of
1.3, there is no way to read *why*.

OpenGeoRock rebuilds those tools in the open: a computation core in plain
Python, a desktop interface and a test suite anyone can inspect. Results can
be checked instead of believed.

The rock-block family has two programs: one for **rock slopes** and one for
**wedges around underground openings**. Underneath, they solve the same
problem. Joint planes and free faces cut the rock into convex blocks. Block
theory says which of them can move (Goodman & Shi 1985), and rigid-block limit
equilibrium says whether they will (Hoek & Bray 1981; Wyllie & Mah 2004).
Writing that twice would mean validating it twice and fixing every bug twice.
**OGR CoreBlock** is the part written once.

---

## What it is

A Python library (`ogr-coreblock`, imported as `ogr_coreblock`) with three
layers:

| Layer | Install | What it holds | Depends on |
|---|---|---|---|
| **Calculation core** | `ogr-coreblock` | Orientations, stereonet geometry, blocks, strength, equilibrium, water, support, design, statistics, joint import, units | NumPy, SciPy |
| **Interface pieces** | `ogr-coreblock[gui]` | Stereonet widget, 3D block view, common editors, state and block colours, Spanish translations | PySide6, OGR GUI, VTK (pyvista), matplotlib |
| **Automation** | `ogr-coreblock[mcp]` | Coded messages, calls by name, long jobs, the window channel and the MCP server the programs expose | the MCP SDK |

It is a library, not a program: it has no window or project file of its own,
and it does not depend on `ogr-core`. Two programs use it, and each pins a
released tag:

| Program | Scope | Pins |
|---|---|---|
| **OGR SupraBlock** | Rock slopes: planar, wedge and toppling failure | `v0.1.7` |
| **OGR InfraBlock** | Wedges around tunnels of any axis and vertical shafts | `v0.1.7` |

What belongs to only one of them stays in that program: the slope geometry,
planar and toppling failure (SupraBlock), and the excavation section, end
wedges and in-situ stresses (InfraBlock). The core has what is common to both.

### Principles the code follows

- **Everything works in batches.** Every public calculation takes arrays of N
  cases and returns arrays whose first dimension is N. One block and ten
  thousand Monte Carlo samples use the same call, and a test checks that a
  batch gives, case by case, what the cases give one at a time.
- **No exceptions in the middle of a batch.** Every result carries `valid` and
  a `code` per case (parallel planes, an unbounded block, a dip out of range…).
  The batch goes on, and the program turns the code into a translated message.
- **Internal units, always:** m, kN, kPa, kN/m³ and degrees. No calculation
  converts. Six user unit systems live apart in `ogr_coreblock.units`, and
  the programs convert at their edge. Every public calculation states its
  units in its docstring, and a test checks they are there.
- **Axes:** x East, y North, z up. Planes are dip / dip direction and lines
  are trend / plunge, in degrees.
- **Every formula cites its source** (author and year) in its docstring.
- **Layers go one way.** Nothing outside `ogr_coreblock.ui` imports Qt or VTK,
  and no calculation module imports `units`, the interface or the automation.
  `tests/test_layers.py` enforces it.
- **A stable public interface.** All 298 public names (104 of them
  calculations) are declared in one table, `ogr_coreblock/public.py`. A
  breaking change follows the versioning rule and is announced one version
  ahead in the [`CHANGELOG.md`](CHANGELOG.md).

---

## What it includes

### Orientations and planes · `ogr_coreblock.orientation`

- Dip / dip direction and trend / plunge conventions, plane normals and poles,
  line vectors, lower-hemisphere reduction, strike by the right- or left-hand
  rule, magnetic declination and azimuth differences.
- Plane equations, the normal turned towards a point, apparent dip, the line
  of intersection of two planes, the point where three planes meet, angles
  between planes and lines, and projection onto a plane.
- Local axes of a line, and vectors, points, stress tensors and orientations
  moved between local and global axes.

### Stereographic projection · `ogr_coreblock.orientation`

- Equal-angle and equal-area projections in either hemisphere, with their
  inverses (also outside the disc).
- Great circles and their arcs, small circles and cones, and friction cones
  of poles and of planes.
- Polar, equatorial and custom-axis nets, border points and radial traces.
  Curves come as fixed-size polylines with NaN between segments, ready to draw.

### Blocks and block theory · `ogr_coreblock.geometry`

- Convex polyhedra as intersections of half-spaces, and blocks made of
  several convex parts (a re-entrant face). The result gives vertices, edges,
  faces, volume, centroid, face areas and centroids, and joint persistence.
- Cuts, trace lengths, apex height, extent, face angles and segment crossings
  (where a bolt enters and leaves a block).
- **Block theory** (Goodman & Shi 1985): joint codes (000–111) and their
  half-spaces, joint pyramids, finiteness and removability.
- **Block scaling**: trace length, persistence, volume, weight, exposed area,
  apex height or length. It is exact by homothety where the fixed faces pass
  through the centre and found by sweep and bisection where they do not; a
  wedge seated against a face is reduced up to a line.

### Joint shear strength · `ogr_coreblock.strength`

- **Mohr-Coulomb**, **Barton-Bandis** (Barton & Choubey 1977; Barton & Bandis
  1990) and the **power curve** (Miller 1988), each with an optional
  **waviness** angle. One batch can mix models.
- Shear strength τ(σn), the resisting and tensile force of a face in contact,
  instantaneous cohesion and friction, the τ–σn curve, and a table of models,
  parameters, ranges and defaults that the editors are built from.

### Rigid-block limit equilibrium · `ogr_coreblock.mechanics`

- Mode and direction of movement for a block of m faces (Goodman & Shi 1985,
  ch. 9): falls, lifts, slides on one face or along the intersection of two,
  or is stable.
- Normal forces (Hoek & Bray 1981). Three factors of safety: unsupported,
  supported and falling. The program gets the largest and which one governs;
  a stable block has an infinite FS.
- Active and passive forces, pseudo-static seismic load as a vector or along
  the sliding direction, partial factors on the strength of each face, the
  **support pressure needed** for a design factor of safety, and a filter of
  failure modes.

### Water pressure · `ogr_coreblock.water`

- Pressure from a water table with the Hu factor, from a water surface, or
  linear between points.
- The exact water force on a convex planar polygon from the pressure at its
  vertices, cut at zero pressure (no suction), or by subdivision for any
  pressure function. The result gives the centre of pressure, wetted area,
  mean and maximum pressure, and the face polygons of a block.

### Rock support · `ogr_coreblock.support`

- **Seven bolt types**: simple force, mechanically anchored, grouted dowel,
  cable bolt, split set, swellex and user-defined, each with its parameters
  and defaults.
- How a bolt crosses its block (embedded and anchored lengths, or why it does
  not act), its force diagram and tensile capacity, Windsor's (1996)
  deformation modes, cosine, linear or binary efficiency, the force it
  applies, its failure mode, and the active and passive sums for the
  equilibrium.
- **Shotcrete** (shear capacity and weight) and **support pressures** with a
  direction.

### Design standards · `ogr_coreblock.design`

- Fifteen partial factors with their symbol, group and direction.
- No standard, **Eurocode 7** DA1-C1, DA1-C2, DA2 and DA3 with the values of
  Annex A of EN 1997-1, and user standards saved in a versioned JSON file.
- Design values, in batches, for joints, weight, loads by class, water,
  seismic load, bolts and shotcrete.

### Distributions, sampling and probabilistic results · `ogr_coreblock.statistics`

- Normal, uniform, triangular, beta, exponential, lognormal and gamma
  distributions, truncated, with density, cumulative distribution, inverse,
  3σ limits and the Kolmogorov-Smirnov statistic.
- **Fisher** orientations from K or from a deviation, and dip and dip
  direction sampled separately.
- **Monte Carlo** or **Latin hypercube** sampling (McKay et al. 1979) with a
  fixed or clock seed, one sequence per variable, and rank correlation (Iman &
  Conover 1982).
- Summaries: statistics with the infinitely stable cases apart, probability
  of failure and of sliding, normal and lognormal reliability indices,
  histograms, percentiles and best fit.
- Joint set statistics: vector mean, Fisher K, cones of confidence and
  variability, and Terzaghi (1965) weights for a sampling line or plane.

### Joint import · `ogr_coreblock.io`

- Joint data from a stereonet program's project files and from CSV tables in
  English or Spanish, in dip / dip direction, right-hand strike or pole trend /
  plunge. It reads declination, quantities, traverses, named sets and user
  planes, and reports every skipped row with its line and reason.

### Units · `ogr_coreblock.units`

- Thirteen quantities and six systems: metric with MPa, kPa or tonnes, and
  imperial with tons/ft², ksf or psf. Factors are exact from the foot, the
  pound and standard gravity (NIST SP 811).
- Conversion in batches both ways, and formatting that writes numbers as the
  suite's interface does. The table is in [`docs/unidades.md`](docs/unidades.md).

### Interface pieces · `ogr_coreblock.ui` (extra `[gui]`)

- **Stereonet widget**: planes, poles coloured by set, intersections, lines,
  cones and clouds of poles. It has polar, equatorial and custom grids, failed
  elements marked, and a legend that moves. Planes can be edited by dragging
  a pole or a circle. It exports PNG, SVG and the clipboard, and changes theme
  and language live.
- **3D block view**: blocks with their faces coloured by joint, translucent
  context surfaces, bolts, arrows and scalar fields. It shows plan, front,
  side and perspective, or all four at once, with a view cube and a north
  arrow. Blocks can be separated, dragged and picked. Handles move bolt ends,
  rulers measure the orthogonal views, and it exports PNG. VTK paints off
  screen and Qt draws the rest.
- **Common editors**, each as a widget and as a modeless dialog: joint
  orientations (with pasting from a spreadsheet and distributions per row),
  joint properties with their τ–σn chart, bolts with their force diagram,
  shotcrete, the distribution of a value, and the design standard.
- State and block colours with ≥ 3:1 contrast (WCAG 2.1) and the Okabe & Ito
  (2008) palette, which readers with colour blindness can tell apart. Every
  visible text goes through `tr()` and has its Spanish entry.

<div align="center">
<img src="docs/images/wedge-3d-en.png" alt="The shared 3D view: a tetrahedral wedge sliding out of a translucent rock slope, with the view cube, the north arrow and the axes" width="720">
<br>
<img src="docs/images/joint-properties-en.png" alt="The shared joint properties editor: a Barton-Bandis joint with JRC 10, JCS 30000 kPa, residual friction 30 degrees and 5 degrees of waviness, and its shear strength against normal stress chart" width="720">
</div>

### Automation · `ogr_coreblock.automation` (extra `[mcp]` for the server)

What the programs need so an AI agent, a script or a batch can drive them:

- messages with a code, an English template and its translation;
- the catalogue a program declares, and calls to its operations by name with
  checked arguments;
- long jobs with a short wait, cancellation and the last 50 finished;
- a local channel between the open window and the MCP server (pipe or socket
  with a key);
- an MCP server that makes one tool per operation, with its schema,
  description and annotations, plus `server_info`, `job_*` and the guide as a
  resource.

The window side (`ui/agent_bridge.py`) makes every edit from an agent a step
the user can undo. An agent's request waits while the user computes, and an
agent's cancel never stops a calculation the user started. The operations and
their catalogue belong to each program.

### Testing tools · `ogr_coreblock.testing`

The test runner the three repositories share, and two project rules turned
into checks: the SPDX licence header on every file, and no versioned file
naming the reference program or its company. It needs only the standard
library.

---

## Validation

### Each calculation against an external reference

The tests check numbers against **published cases, closed-form solutions and
verification cases**, never against a snapshot of the library's own output:
a snapshot locks in whatever bug may be there. Where the behaviour reference
is a commercial program, its manuals and tutorials are read but not published
or named (a rule of the project), and formulas are cited by their original
scientific source.

| Area | Reference | Agreement |
|---|---|---|
| Orientations and intersections | Hoek & Bray (1981), app. 2; Wyllie & Mah (2004), app. III | closed form |
| Stereographic projection | Priest (1985) equations; Brady & Brown (2004) | 1e-12 on the disc |
| Block volumes and areas | closed-form solids; the default wedge of an independent wedge program (8262.8 m³, faces of 1018.1 and 1026.0 m²); Brady & Brown (2004); worked examples of a wedge theory manual | ±0.05 for the wedge |
| Joint strength | Hoek (2007), ch. 4, fig. 9; the 96 cases of Miller (1988) in two verification manuals | as published |
| Symmetric wedges | Kovari & Fritz (1976), closed form | 1e-9 relative |
| Wedges T30, Ankara castle and Dinar | Kumsar, Aydan & Ulusay (2000): FS 1.6325, 0.7123, 2.0203 | ±0.0001 |
| The same wedge, its equilibrium | FS 1.751, sliding along the intersection | ±0.001 |
| Underground starting case | six wedges: mode, direction, normal forces and FS of every one | as printed |
| Water forces | closed-form hydrostatics; Hoek (2007) Sau Mau Ping, with and without a tension crack; Wyllie & Mah (2004); 16 FS of a verification manual | as published |
| Bolts and shotcrete | the 18 FS of a verification table; a theory manual's §7 (FS 0.933) | as published |
| Eurocode 7 | EN 1997-1, Annex A (Frank et al. 2004); six FS with and without the standard from a design tutorial | ±0.0001 |
| Distributions and sampling | Hoek (2007), ch. 8 (Sau Mau Ping probabilistic: 1.34, 0.23, 6.4 %); Fisher (1953); McKay et al. (1979); Iman & Conover (1982); Massey (1951) | as published |
| Joint set statistics | a stereonet verification manual (65.4771 / 111.4391); seven sample files, 23 sets; Diederichs (1990); Terzaghi (1965) | sixth digit |
| Units | NIST SP 811 (2008); Wyllie & Mah (2004), app. IV | exact factors |
| Block scaling | a default planar block (27.67 m, 555.5 m³, 14 443.1 kN); a theory manual's wedge (5.208 m³, 5.103 m²) | as published |
| Stereonet widget | the functions of the projection, Priest (1985) eq. 12; WCAG 2.1 contrast | 1e-12; ≥ 3:1 |
| 3D view | the projection VTK paints | 0.5 px |
| Automation | the tools of both programs built from the core, compared with their own servers | identical schemas |

The tests that read the reference programs' own example files are skipped,
saying why, where those private files are not present. The transcribed
numbers run everywhere.

### Before every release

A tag is made only after **the full suites of both programs pass against
it**. Each entry of the [`CHANGELOG.md`](CHANGELOG.md) says whether the version
is compatible, which commits of each program were tested, and what failed and
why. [`docs/consumidores.md`](docs/consumidores.md) has the table of who pins
what, and [`docs/publicar.md`](docs/publicar.md) the release checklist.

### What it does not do

Out of scope in the 0.x series: non-convex blocks, coupled systems of blocks
(DDA, discrete elements), stress-strain analysis of the rock mass (that is
OGR FEM2D), and anything only one program uses.

As the licence says, **there is no warranty**: check results against an
independent calculation before basing a design on them. A project is signed
by a person, not by a program.

---

## Install

Python **3.11 to 3.13**. The core needs only NumPy and SciPy. Install from a
tag, never from a branch:

```bash
python -m pip install "ogr-coreblock @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
python -m pip install "ogr-coreblock[gui] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
python -m pip install "ogr-coreblock[gui,mcp] @ git+https://github.com/samuelsl27/OGR-CoreBlock@v0.1.7"
```

| Extra | Adds | For |
|---|---|---|
| — | NumPy, SciPy | every calculation |
| `[gui]` | PySide6, OGR GUI (pinned `v0.2.11`), pyvista, pyvistaqt, matplotlib | the widgets of `ogr_coreblock.ui` |
| `[mcp]` | the MCP SDK (`mcp>=2.1,<2.4`, MIT) | the server of `ogr_coreblock.automation.mcp` |

The programs pin OGR GUI only through this package, because pip does not
accept two git references to the same distribution.

### From the source code

```bash
git clone https://github.com/samuelsl27/OGR-CoreBlock.git
cd OGR-CoreBlock
python -m venv .venv
.venv/bin/python -m pip install -e ".[gui,mcp]"     # Windows: .venv\Scripts\python
.venv/bin/python tests/_runner.py
```

---

## Using it from Python

Three published wedges (Kumsar, Aydan & Ulusay 2000) in **one call**: the
normals of their joints, the line of intersection and the equilibrium of each
one.

```python
import numpy as np
from ogr_coreblock.orientation import plane_normal, intersection_line
from ogr_coreblock.strength import StrengthModel
from ogr_coreblock.mechanics import FailureMode, block_equilibrium

# dip / dip direction of the two joints of each wedge, and their friction angle
dip = np.array([[50.0, 50.0], [45.0, 70.0], [75.0, 75.0]])
dip_direction = np.array([[119.0, 241.0], [195.0, 105.0], [33.5, 248.0]])
friction = np.array([35.0, 30.0, 40.8])

up = plane_normal(dip.ravel(), dip_direction.ravel()).vector.reshape(3, 2, 3)
line = intersection_line(up[:, 0], up[:, 1])
params = np.zeros((3, 2, 4))
params[:, :, 1] = friction[:, None]                 # Mohr-Coulomb: c, φ, σt

result = block_equilibrium(-up, np.ones((3, 2)), StrengthModel.MOHR_COULOMB, params,
                           waviness=0.0, weight=np.full(3, 1000.0))
for k in range(3):
    print(f"line {line.trend[k]:6.1f}/{line.plunge[k]:4.1f}   "
          f"{FailureMode(result.mode[k]).name:<12} FS {result.fs[k]:.4f}")
```

```text
line  180.0/30.0   SLIDING_TWO  FS 1.6325
line  175.0/43.2   SLIDING_TWO  FS 0.7123
line  320.8/47.9   SLIDING_TWO  FS 2.0203
```

They are the three published values. The same call with N = 10 000 rows is a
probabilistic analysis: draw the orientations with `fisher_orientations` and
the strength with `Sampling`, and summarise the factors of safety with
`fs_statistics`.

Every public function documents its formula, its source, its arguments and
their units:

```python
help(block_equilibrium)
```

---

## Tests

```bash
python tests/_runner.py                  # the whole suite: the gate of every task
python tests/_runner.py --serial         # one process, one test after another
python tests/_runner.py --parallel       # parallel even if a serial run is due
python tests/_runner.py -j 8             # parallel with 8 processes
python tests/_runner.py --skip-timed     # without the timing tests (what CI runs)
```

- **Its own runner** (`ogr_coreblock.testing.runner`, the same one OGR
  SupraBlock and OGR InfraBlock use): **pytest is not needed**. Test files are
  `tests/test_<area>.py` with argument-less `test_*` functions.
- It runs in parallel by default, one process per file, using half the
  logical processors minus what is already busy. Every 100 commits it runs in
  series by itself.
- Each run starts with a `tree:` line and **refuses** (exit code 2) if the
  package does not resolve to this tree.
- Qt runs off screen. Preferences go to a temporary folder per process, the
  windows of each test are destroyed, and any modal dialog fails instead of
  waiting. Every test puts back what it changes.
- Interface tests are `tests/test_ui_*.py`. Without the `[gui]` extra they
  are skipped, each with its reason.
- The timing tests (each spec's «Performance») are declared in `TIMED` and
  run last, on their own. CI skips them because their limits are those of the
  development PC.

Besides the numbers, the suite enforces the project's rules: the one-way
layers, every public calculation stating its units, every batch equal to its
cases, every visible text translated, the SPDX header on every file, and
the reference programs never named.

**Continuous integration** runs the whole suite with `[gui,mcp]` on Ubuntu
and Windows with Python 3.11, 3.12 and 3.13 (on macOS with 3.12 only when
started by hand asking for it), and the calculation core again without extras, to show it installs and runs with no
Qt and no VTK.

At this commit: **1202 tests** in 100 files. Without the 33 timing tests,
1169 pass and 0 fail in about 50 seconds (7 processes on the development PC).
The package has about 25,700 lines and the tests about 24,100.

---

## Layout

| Path | Contents |
|---|---|
| `ogr_coreblock/orientation/` | Conventions, normals, intersections, local axes, stereographic projection (specs 002, 003) |
| `ogr_coreblock/geometry/` | Convex polyhedra, cuts, measures, traces, block theory codes (spec 004); block scaling (spec 013) |
| `ogr_coreblock/strength/` | Joint shear strength (spec 005) |
| `ogr_coreblock/mechanics/` | Rigid-block equilibrium, modes, FS, support pressure needed (spec 006) |
| `ogr_coreblock/water/` | Water pressure and forces on a joint (spec 007) |
| `ogr_coreblock/support/` | Bolts, shotcrete and pressure (spec 008) |
| `ogr_coreblock/design/` | Design standards and partial factors (spec 009) |
| `ogr_coreblock/statistics/` | Distributions, sampling, probabilistic results (spec 010); joint set statistics and Terzaghi weights (spec 011) |
| `ogr_coreblock/io/` | Joint import (spec 011) |
| `ogr_coreblock/units/` | User units: quantities, systems, conversion and formatting (spec 012) |
| `ogr_coreblock/automation/` | Messages, programs, calls, jobs and the window channel; the MCP server in `automation/mcp/` (spec 017) |
| `ogr_coreblock/testing/` | The shared test runner, rule 9 and the licence header (spec 001) |
| `ogr_coreblock/ui/` | **`[gui]` only**: `stereonet/` (spec 014), `view3d/` (spec 015), `editors/` (spec 016), `colours.py`, `i18n/`, `agent_bridge.py` (spec 017) |
| `ogr_coreblock/public.py` | The table of the public interface |
| `tests/` | `test_<area>.py`, the runner's entry point `_runner.py` |
| `docs/` | Decisions (ADR), consumers, release checklist, units table |
| `spec/` | Constitution and specifications; the finished ones in `spec/completed/` |

---

## How it is built

Spec-driven development
([hello-sdd](https://github.com/mouredev/hello-sdd)), like the rest of the
suite. Every feature is a written specification with requirements in EARS
form, then a plan, small tasks with tests first, and a validation report that
maps each requirement to its test. Each phase waits for the owner's approval.
A program that needs something from the core asks for it in writing. It never
edits or copies the core's code.

| Spec | What | Done |
|---|---|---|
| 001 | Skeleton, test runner and rules | 2026-12-06 |
| 002 | Orientations and planes | 2026-12-06 |
| 003 | Stereographic projection (geometry) | 2026-12-06 |
| 004 | Convex polyhedra and block theory | 2026-12-06 |
| 005 | Joint strength | 2026-12-07 |
| 006 | Rigid-block equilibrium | 2026-12-07 |
| 007 | Water pressure on a joint | 2026-12-07 |
| 008 | Support: bolts, shotcrete and pressure | 2026-12-07 |
| 009 | Design standards and partial factors | 2026-12-07 |
| 010 | Distributions, sampling and probabilistic results | 2026-12-07 |
| 011 | Joint import | 2026-12-07 |
| 012 | Units | 2026-12-07 |
| 013 | Block scaling | 2026-12-07 |
| 014 | Stereonet widget | 2026-12-07 |
| 015 | 3D block view | 2026-12-07 |
| 016 | Common editors (a: orientations and joints; b: bolts and shotcrete; c: distributions and standards) | 2026-12-08 |
| 017 | Common automation: messages, calls, jobs, window channel and MCP server | 2026-12-14 |

The specifications are in Spanish, in [`spec/completed/`](spec/completed/),
and the [`CHANGELOG.md`](CHANGELOG.md) has every release from `v0.1.0`
(2026-12-07) to `v0.1.7` (2026-12-14).

---

## The suite

OGR CoreBlock belongs to the **Block** family of OpenGeoRock:

| Program | Scope |
|---|---|
| **OGR CoreBlock** | Shared core of the rock-block programs |
| OGR SupraBlock | Rock slopes: planar, wedge and toppling failure |
| OGR InfraBlock | Wedges around underground excavations |

The rest of the suite: OGR Slip2D (2D slope stability, finite-element seepage
and probabilistic analysis), OGR Data (material properties), OGR FEM2D (2D
elastoplastic finite elements), OGR GUI (the common look of every window),
and OGR Slip3D and OGR FEM3D, planned.

---

## Contributing

Read [`AGENTS.md`](AGENTS.md) (in Spanish) before changing anything. It has
the stack, the commands, "one core and two programs", the ten rules, the
workflow and what not to do. The constitution is in
[`spec/constitution/`](spec/constitution/). The first rule matters most:
**numerical work is validated against something external**, never against a
snapshot of the current output. The most valuable contribution is a
validation case: a block whose factor of safety you know from a publication,
another program or a hand calculation.

AI-assisted code is accepted by the same standard as everything else: if you
cannot explain why a line is there, do not submit it.

---

## Licence

**GNU Affero General Public License v3.0 or later** (AGPL-3.0-or-later). The
full text is in [`LICENSE`](LICENSE).

In practice:

- You may use OGR CoreBlock freely, **including for professional engineering
  work**, and bill that work without paying or publishing anything.
- If you **modify** it and let others use your version **remotely over a
  network** (a web service or SaaS), you must offer them the source of your
  version.
- A program that includes it and is distributed is covered by the same
  licence.
- **There is no warranty of any kind.** Results must be checked against
  independent calculations before anything is based on them.

Every Python file carries its SPDX identifier, and a test fails if any is
missing.

---

## Team

**Samuel Sáez López**: author, copyright holder and maintainer. Mining
engineer and PhD candidate at the **Universidad Politécnica de Cartagena
(UPCT)**, in the *Technology and Modelling in Civil, Mining and Environmental
Engineering* programme.

**Prof. Emilio Trigueros Tornero**: academic supervisor of the doctoral
research at UPCT and collaborator in the scientific direction of the project.

Collaborators: **Universidad Politécnica de Cartagena** (academic framework)
and **IMGA S.L.P.**, Ingeniería Minera, Geológica y Ambiental (professional
collaborator).

---

## Citing

```bibtex
@software{ogr_coreblock,
  author  = {Sáez López, Samuel},
  title   = {{OGR CoreBlock}: open-source shared core for rock-block stability
             analysis ({OpenGeoRock} suite)},
  year    = {2026},
  version = {0.1.7},
  url     = {https://github.com/samuelsl27/OGR-CoreBlock},
  note    = {Universidad Politécnica de Cartagena. AGPL-3.0-or-later}
}
```

---

<div align="center">

**[opengeorock.org](https://opengeorock.org)**

© 2026 Samuel Sáez López, Universidad Politécnica de Cartagena ·
AGPL-3.0-or-later

</div>
