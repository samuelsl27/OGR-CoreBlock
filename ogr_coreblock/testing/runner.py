# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The test runner of the Block repositories (spec 001, RF-8 to RF-17, RF-27, RF-29 to RF-45).

One runner for OGR-CoreBlock, OGR SupraBlock and OGR InfraBlock, so that a run means the same in
the three. Each repository keeps a thin ``tests/_runner.py`` that says what it is and calls
:func:`cli`, the way the other programs of the suite use their common runner::

    import sys
    from pathlib import Path

    _TESTS = Path(__file__).resolve().parent
    sys.path.insert(0, str(_TESTS.parent))  # this tree first

    from ogr_coreblock.testing import runner

    CONFIG = {"own": ("ogr_suprablock",), "shared": ("ogr_coreblock",),
              "pinned": {"ogr_coreblock": runner.pinned_from_pyproject(
                  _TESTS.parent / "pyproject.toml", "ogr-coreblock")},
              "label": "ogr-suprablock"}

    if __name__ == "__main__":
        sys.exit(runner.cli(_TESTS, **CONFIG))

The keyword arguments are what the repository says of itself (RF-33):

``own``
    Its own packages. Every run opens with a ``tree:`` line naming where they resolve, and is
    refused (exit code 2, no test run) when one resolves outside the repository (RF-36, RF-37).
``shared``, ``pinned``
    The packages it takes from another tree (the core), and the version it pins of each
    (:func:`pinned_from_pyproject`). One ``shared:`` line each, with path, commit and version; a
    version that is not the pinned one, or no pin, refuses the run, unless ``--dev-core``.
``label``
    The name of its records on this machine: the last green serial run, kept in the git folder of
    its clone as ``<label>-serial-run.json`` (RF-39). Without it nothing is recorded, and the run
    is in parallel unless asked.
``serial_every``
    A serial run is due after this many commits since the last green one (100).
``run_folders``
    ``{variable: name}``: each variable gets an empty folder of its own in every process that runs
    tests, removed at the end. ``OGR_SETTINGS_DIR`` (the preferences of ``ogr_ui``) always does.
``hooks``
    A :class:`Hooks`: what the program adds before the run, before each file and at the end.

No pytest (AGENTS.md). In parallel by default, one process per test file, and in series once
every 100 commits; the timing tests at the end, on their own; the windows a test leaves destroyed
and every modal dialog failing instead of waiting.

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes
    python tests/_runner.py --dev-core   # against a tree of the core being changed
    python tests/_runner.py --skip-timed # the timing tests skipped: the continuous integration

``--dev-core`` accepts a shared package at the version it has, and says ``DEV CORE`` with both
versions before the first test and after the totals: such a run is no evidence of a version. The
processes it starts, and the runs a test starts inside it, accept it too (RF-38).

Stable for the repositories that pin the core (RF-45): the names this module documents as such.
Standard library only, and no Qt, VTK or ``ogr_ui`` (RF-35).
"""

from __future__ import annotations

import argparse
import importlib.util
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional

from ogr_coreblock.testing import _suite

#: the name of the script each test process enters through, in the repository's tests folder (RF-34)
ENTRY_NAME = "_runner.py"


@dataclass(frozen=True)
class Hooks:
    """What a program adds to a run (RF-33). Stable (RF-45).

    ``before_run`` is called once in every process that runs tests, before its first file;
    ``before_file`` before each file; ``after_run`` by :func:`cli`, in every process it runs, once
    everything is printed and the streams are empty, just before the process ends. The runner has
    no Qt and needs none of them: a program that needs its interface looked after (garbage of Qt
    objects freed on the main thread, windows deleted before the interpreter's shutdown) does it
    here. In a parallel run each test process enters through the repository's ``tests/_runner.py``,
    so each one gets the hooks (RF-34)."""

    before_run: Optional[Callable[[], None]] = None
    before_file: Optional[Callable[[], None]] = None
    after_run: Optional[Callable[[], None]] = None


#: the keys of the configuration a repository may give (RF-33)
_KEYS = ("own", "shared", "pinned", "label", "serial_every", "run_folders", "hooks")
#: the exit code of a run refused before any test: it would measure a tree it was not meant to (RF-37)
REFUSED = 2
#: set by a run with ``--dev-core`` for the processes it starts, and for the runs a test starts
#: inside it, which accept the core the same way (RF-38)
DEV_CORE_VARIABLE = "OGR_COREBLOCK_DEV_CORE"


def _config(config: dict) -> dict:
    unknown = sorted(set(config) - set(_KEYS))
    if unknown:
        raise TypeError(f"unknown key of the runner's configuration: {', '.join(unknown)} "
                        f"(the keys are {', '.join(_KEYS)})")
    hooks = config.get("hooks")
    if hooks is not None and not isinstance(hooks, Hooks):
        raise TypeError("hooks must be a runner.Hooks")
    return {"own": tuple(config.get("own") or ()), "shared": tuple(config.get("shared") or ()),
            "pinned": dict(config.get("pinned") or {}),
            "label": config.get("label"), "serial_every": int(config.get("serial_every") or _suite.SERIAL_EVERY),
            "run_folders": dict(config.get("run_folders") or {}), "hooks": hooks or Hooks()}


def _setup(config: dict) -> _suite.Setup:
    hooks = config["hooks"]
    return _suite.Setup(run_folders=config["run_folders"], before_run=hooks.before_run,
                        before_file=hooks.before_file)


# ------------------------------------------------------------ which trees (RF-36, RF-37)


def package_origins(names) -> dict[str, Optional[Path]]:
    """Where each named package would be imported from: its folder, or None when it cannot be
    found. ``find_spec`` resolves through the finders a real import would use, without running the
    package: nothing of the repository runs before the first test (rule 5)."""

    found = {}
    for name in names:
        try:
            spec = importlib.util.find_spec(name)
        except (ImportError, ValueError, AttributeError):
            spec = None
        origin = getattr(spec, "origin", None) if spec else None
        found[name] = Path(origin).resolve().parent if origin else None
    return found


def _head(folder: Path) -> str:
    try:
        done = subprocess.run(["git", "-C", str(folder), "rev-parse", "--short=12", "HEAD"], capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except OSError:
        return "(no git)"
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else "(no git)"


def declared_version(package_dir: Optional[Path]) -> Optional[str]:
    """The ``__version__`` written in a package's ``__init__.py``, read as text, not imported."""

    if package_dir is None:
        return None
    try:
        text = (package_dir / "__init__.py").read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(r"""^__version__\s*=\s*["']([^"']+)["']""", text, re.MULTILINE)
    return match.group(1) if match else None


def _canonical(name: str) -> str:
    # PEP 503: ogr_coreblock, OGR-CoreBlock and ogr.coreblock name one project
    return re.sub(r"[-_.]+", "-", name).lower()


def pinned_from_pyproject(pyproject: Path, dist: str) -> Optional[str]:
    """The exact version of ``dist`` that a ``pyproject.toml`` pins, or None. Stable (RF-45).

    Two forms are a pin: a git reference to a tag, ``ogr-coreblock @ git+https://…@v0.1.0`` (with
    or without the ``v``, with or without extras), and ``ogr-coreblock==0.1.0``. A range is no pin
    and gives None: a runner that accepted the lower bound of a range would accept trees the
    program never said it supports."""

    import tomllib  # Python 3.11, the floor of the suite

    try:
        data = tomllib.loads(Path(pyproject).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for requirement in data.get("project", {}).get("dependencies", []):
        match = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(.*)$", requirement)
        if not match or _canonical(match.group(1)) != _canonical(dist):
            continue
        rest = match.group(2).split(";", 1)[0].strip()
        tag = re.match(r"@\s*\S+@v?(\d+(?:\.\d+)*)$", rest)
        if tag:
            return tag.group(1)
        exact = re.match(r"==\s*(\d+(?:\.\d+)*)$", rest)
        return exact.group(1) if exact else None
    return None


def dev_core_run() -> bool:
    """Whether this process runs inside a run started with ``--dev-core`` (RF-38)."""

    return os.environ.get(DEV_CORE_VARIABLE) == "1"


def _trees(root: Path, config: dict, dev_core: bool = False) -> tuple[list[str], list[str], list[str]]:
    """(the lines that open the run, the reasons to refuse it, the ``DEV CORE`` notes) (RF-36 to
    RF-38). With ``dev_core`` a shared package is accepted at whatever version it has, and named
    with the pinned one: before the first tag the core's tree says 0.0.0, so accepting only a
    development version of a later release would refuse every run (spec 001, RF-38)."""

    own = package_origins(config["own"])
    count = len(own)
    lines = [f"tree: {root} @ {_head(root)}  ({count} own package{'' if count == 1 else 's'})"]
    refusals, notes = [], []
    for name, where in sorted(own.items()):
        if where is None:
            refusals.append(f"{name} cannot be found: run with the environment of this repository")
        elif root != where and root not in where.parents:
            refusals.append(f"{name} resolves to {where}, outside {root}: another tree would be measured "
                            "(an editable install of another clone?)")
    for name, where in sorted(package_origins(config["shared"]).items()):
        if where is None:
            lines.append(f"shared: {name} (cannot be found)")
            refusals.append(f"{name} cannot be found: run with the environment of this repository")
            continue
        have = declared_version(where)
        repo = where.parent if (where.parent / ".git").exists() else None
        lines.append(f"shared: {name} {have or '?'}  {where}  " + (f"@ {_head(repo)}" if repo else
                                                                   "(installed, no git tree)"))
        want = config["pinned"].get(name)
        if dev_core:
            notes.append(f"DEV CORE — {name} {have or '?'} runs in place of the pinned {want or '(none)'}; "
                         "not evidence of a version")
        elif not want:
            refusals.append(f"{name}: this repository pins no version of it (a tag or ==X.Y.Z in "
                            "pyproject.toml), so there is nothing to check it against")
        elif have != want:
            refusals.append(f"{name} is {have}, but this repository pins {want}: run with the environment "
                            "of this repository, or with --dev-core against a tree of the core that is "
                            "being changed")
    if dev_core and not config["shared"]:
        lines.append("--dev-core: this repository shares no package, so there is nothing to accept")
    return lines, refusals, notes


def _options(argv: list[str], prog: str) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=prog, description="Run the test suite of this repository.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--serial", action="store_true", help="one process, one test after another")
    mode.add_argument("--parallel", action="store_true", help="parallel even if a serial run is due")
    mode.add_argument("-j", "--jobs", type=int, metavar="N", help="parallel with N processes")
    parser.add_argument("--skip-timed", action="store_true",
                        help="skip the timing tests, with their reason: their times are those of the "
                             "development PC (for the continuous integration)")
    parser.add_argument("--dev-core", action="store_true",
                        help="accept the shared core at the version it has (a tree being changed); "
                             "such a run is no evidence of a version")
    # hidden and not stable: another folder of test files, for the runner's own tests (plan 001)
    parser.add_argument("--tests", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--worker", type=Path, nargs="+", help=argparse.SUPPRESS)  # files, for the parallel run
    parser.add_argument("--phase", choices=(_suite.ALL, _suite.NORMAL, _suite.TIMED), default=_suite.ALL,
                        help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    if options.jobs is not None and options.jobs < 1:
        parser.error("-j needs at least 1")
    return options


def cli(tests_dir: Path, argv: list[str] | None = None, **config) -> int:
    """The command line of a repository's ``tests/_runner.py``; returns the exit code. Stable (RF-45).

    ``tests_dir`` is the repository's tests folder, with its ``_runner.py``; ``config`` is what
    the repository says of itself (see the module's documentation; an unknown key is a
    ``TypeError``). The exit code is 0 without failures and 1 with any (RF-13). The caller ends the
    process with what this returns: ``sys.exit(runner.cli(_TESTS, **config))``."""

    config = _config(config)
    tests_dir = Path(tests_dir).resolve()
    options = _options(sys.argv[1:] if argv is None else list(argv), "python tests/_runner.py")
    if options.worker is not None:
        code = _suite.worker([path.resolve() for path in options.worker], options.phase, _setup(config))
    else:
        code = _run(tests_dir, (options.tests or tests_dir).resolve(), config, serial=options.serial,
                    parallel=options.parallel, jobs=options.jobs, dev_core=options.dev_core,
                    skip_timed=options.skip_timed)
    sys.stdout.flush()
    sys.stderr.flush()
    if config["hooks"].after_run is not None:
        config["hooks"].after_run()
    return code


def main(tests_dir: Path, *, serial: bool = False, parallel: bool = False, jobs: int | None = None,
         dev_core: bool = False, skip_timed: bool = False, **config) -> int:
    """One run of the suite of ``tests_dir``, as :func:`cli` would do it with those options, for a
    test that wants to drive one; returns the exit code. Stable (RF-45). ``after_run`` is
    :func:`cli`'s, not called here."""

    config = _config(config)
    tests_dir = Path(tests_dir).resolve()
    return _run(tests_dir, tests_dir, config, serial=serial, parallel=parallel, jobs=jobs, dev_core=dev_core,
                skip_timed=skip_timed)


def _run(tests_dir: Path, folder: Path, config: dict, *, serial: bool, parallel: bool, jobs: int | None,
         dev_core: bool = False, skip_timed: bool = False) -> int:
    """The run: the test files of ``folder``, each test process entering through the ``_runner.py``
    of ``tests_dir`` (the two differ only in the runner's own tests)."""

    dev_core = dev_core or dev_core_run()
    before = os.environ.get(DEV_CORE_VARIABLE)
    if dev_core:
        os.environ[DEV_CORE_VARIABLE] = "1"  # for the processes this run starts (RF-38)
    try:
        return _checked_run(tests_dir, folder, config, serial=serial, parallel=parallel, jobs=jobs,
                            dev_core=dev_core, skip_timed=skip_timed)
    finally:  # a test that drives a run with main() gets its environment back (rule 5)
        if before is None:
            os.environ.pop(DEV_CORE_VARIABLE, None)
        else:
            os.environ[DEV_CORE_VARIABLE] = before


def _checked_run(tests_dir: Path, folder: Path, config: dict, *, serial: bool, parallel: bool,
                 jobs: int | None, dev_core: bool, skip_timed: bool) -> int:
    out = sys.stdout
    out.reconfigure(encoding="utf-8", errors="replace")
    lines, refusals, notes = _trees(tests_dir.parent, config, dev_core)
    for line in lines + notes:
        print(line, file=out, flush=True)
    if refusals:
        print("\nNot run: " + "\n  ".join(["this run would not measure what this repository pins.", *refusals]),
              file=out, flush=True)
        return REFUSED
    files = _suite.suite_files(folder)
    asked = "serial" if serial else "parallel" if (parallel or jobs) else None
    label_of_records = config["label"]
    git_ok, commits = _suite.commits_since(folder, label_of_records)
    mode = _suite.decide_mode(asked, git_ok, commits, config["serial_every"], tracked=bool(label_of_records))
    print(mode.reason, file=out, flush=True)
    began = time.perf_counter()
    runnable, skipped, reason = _suite.split_interface_files(files)
    timed, count, problems = _suite.timing_tests(runnable)  # RF-29–RF-31
    skipped_timed = timed if skip_timed else []  # RF-46: not run at all, each one skipped with its reason
    if skip_timed:
        timed = []
        note = f"{count} timing tests skipped (--skip-timed)" if count else ""
    else:
        note = f"{count} timing tests at the end, on their own" if count else ""
    if note:
        print(note, file=out, flush=True)
    if mode.serial:
        label = "serial"
        result = _suite.run_serial(runnable, out, timed, _setup(config))
        if not result.failed and result.passed + result.skipped:  # RF-11: only a whole green run counts
            _suite.write_record(folder, label_of_records, result.durations)
    else:
        logical = os.cpu_count() or 1
        free = None if jobs else _suite.cpu_free_share()
        workers = _suite.worker_count(logical, free, len(runnable), jobs)
        label = _suite.workers_text(workers, logical, free, jobs)
        print(label, file=out, flush=True)
        result = _suite.ParallelRun(runnable, workers, out, tests_dir / ENTRY_NAME,
                                    _suite.read_record(folder, label_of_records).get("durations", {}), timed).run()
        _suite.save_durations(folder, label_of_records, result.durations)
    for name, trace in problems:
        result.add(_suite.FAIL, name, trace, out)
    _suite.skip_timing_tests(skipped_timed, result, out)  # RF-46
    _suite.skip_files(skipped, reason, result, out)  # RF-16
    if note:
        label = f"{label}; {note}"
    code = result.summary(out, label, time.perf_counter() - began)
    for note in notes:  # after the totals too: whoever reads only the end sees it (RF-38)
        print(note, file=out, flush=True)
    return code
