# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""The logic of the test runner (spec 001): discover, run, report.

``ogr_coreblock.testing.runner`` reads the options and the configuration of a
repository; everything else is here, so that the runner's own tests can test
it without running a real suite. It came from OGR Data's runner (its spec
035), which this repository brought in and adapted (spec 001, RF-8 to
RF-31), and moved into the package so that OGR SupraBlock and OGR InfraBlock
run their suites with it (RF-32). Internal: what the programs may rely on is
in ``runner`` (RF-45). Standard library only.
"""

from __future__ import annotations

import ast
import datetime as _dt
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import unittest
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, TextIO

OK, FAIL, SKIP = "ok", "FAIL", "SKIP"
#: marks the worker's own lines among whatever the tests print
MARK = "@@ogr-suite "
#: what the [gui] extra brings, and the files of the tests that need it (RF-16)
GUI_MODULES = ("PySide6", "ogr_ui", "pyvista", "pyvistaqt")
UI_PREFIX = "test_ui_"
#: a serial run is due after this many commits since the last green one (RF-12)
SERIAL_EVERY = 100
#: the record of the last green serial run, inside the clone's git folder (RF-11): its name is
#: the repository's label followed by this (RF-39)
RECORD_SUFFIX = "-serial-run.json"
#: the folder every test process gets for the preferences of ``ogr_ui``, whatever it is told (RF-17)
SETTINGS = {"OGR_SETTINGS_DIR": "settings"}
#: the constant a test file names its timing tests in (RF-29), and the phases of a run (RF-30):
#: everything, all but the timing tests, only the timing tests
TIMED_NAME = "TIMED"
ALL, NORMAL, TIMED = "all", "normal", "timed"

Report = Callable[[str, str, str], None]  # (status, "file::test", trace or reason)


# ------------------------------------------------------------ a process that runs tests (RF-15, RF-17, RF-35)

#: the Qt module whose windows and dialogs the runner looks after; it is never imported here (RF-35)
QT_WIDGETS = "PySide6.QtWidgets"


@dataclass(frozen=True)
class Setup:
    """What a repository adds to each process that runs tests (RF-33): the variables that get an
    empty folder of their own, and the hooks called before the run and before each file."""

    run_folders: Mapping[str, str] = field(default_factory=dict)
    before_run: Callable[[], None] | None = None
    before_file: Callable[[], None] | None = None


def prepare_process(setup: Setup = Setup()) -> list[str]:
    """Make this process fit to run tests; returns its folders, to remove at the end.

    No screen (Qt off screen, matplotlib without windows) unless the caller chose otherwise; the
    preferences of ``ogr_ui`` in an INI file of a temporary folder of its own, never the user's
    (RF-17, rule 5); and one more empty folder for each variable of ``setup.run_folders`` (RF-33).
    From here on, a test that loads Qt gets the modal guard as it loads it (RF-35)."""

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("MPLBACKEND", "Agg")
    folders = []
    for variable, name in {**SETTINGS, **setup.run_folders}.items():
        folder = tempfile.mkdtemp(prefix=f"ogr-test-{name}-")
        os.environ[variable] = folder
        folders.append(folder)
    _watch_qt()
    if setup.before_run is not None:
        setup.before_run()
    return folders


def end_process(folders: list[str]) -> None:
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)


def _qt_widgets():
    """``PySide6.QtWidgets`` if a test has loaded it, else None: the runner itself never imports
    Qt (RF-2, RF-4, RF-35), it only looks after the Qt a test brought."""

    return sys.modules.get(QT_WIDGETS)


def _windows_to_delete() -> list:
    """The windows the cleanup deletes: the top-level widgets without a parent (RF-15, RF-52).

    Qt also lists as top-level the popups a window owns (the menus of its menu bar, the list of a
    combo box, the menu of a toolbar that does not fit), in no fixed order. Qt keeps bare pointers
    to some of them, so deleting one before its window can make Qt touch freed memory when the
    window goes (notice of OGR SupraBlock, 2026-12-14). Each one goes with its window instead: an
    object deletes its children (Qt, «Object Trees & Ownership»)."""

    widgets = _qt_widgets()
    if widgets is None or widgets.QApplication.instance() is None:
        return []
    return [w for w in widgets.QApplication.topLevelWidgets() if w.parent() is None]


def cleanup_windows() -> None:
    """Destroy the windows a test left open, before the next one (RF-15).

    They are hidden and deleted, never closed: closing a main window may ask about unsaved
    changes. Only the windows without a parent are deleted; what they own goes with them (RF-52).
    A process that has not loaded Qt or pyvista does not load them here."""

    pyvista = sys.modules.get("pyvista")
    if pyvista is not None:
        pyvista.close_all()
    widgets = _qt_widgets()
    core = sys.modules.get("PySide6.QtCore")  # loaded with QtWidgets, which needs it
    if widgets is None or core is None:
        return
    app = widgets.QApplication.instance()
    if app is None:
        return
    for widget in _windows_to_delete():
        widget.hide()
        widget.deleteLater()
    core.QCoreApplication.sendPostedEvents(None, core.QEvent.Type.DeferredDelete)
    app.processEvents()


#: the static functions that open a modal dialog and wait for the user
_MODAL_STATICS = {
    "QMessageBox": ("information", "warning", "critical", "question", "about", "aboutQt"),
    "QFileDialog": ("getOpenFileName", "getOpenFileNames", "getSaveFileName", "getExistingDirectory",
                    "getOpenFileUrl", "getOpenFileUrls", "getSaveFileUrl", "getExistingDirectoryUrl"),
    "QInputDialog": ("getText", "getInt", "getDouble", "getItem", "getMultiLineText"),
    "QColorDialog": ("getColor",),
    "QFontDialog": ("getFont",),
}
_guarded = False


def _blocked(where: str) -> Callable:
    def blocked(*args, **kwargs):
        raise RuntimeError(f"a modal dialog was opened in a test: {where}; it would wait for a user "
                           "who is not there (AGENTS.md: no modal dialogs in tested code)")
    return blocked


def guard_modal_dialogs(widgets=None) -> None:
    """Once Qt is loaded, make every modal dialog fail the test instead of waiting (RF-17).

    ``exec`` of every dialog class and the static functions of the standard dialogs are replaced
    for the rest of the process, which only ever runs tests. ``widgets`` is the module just loaded,
    when the watch of ``_watch_qt`` calls this; otherwise it is taken from ``sys.modules``."""

    global _guarded
    widgets = widgets if widgets is not None else _qt_widgets()
    if _guarded or widgets is None:
        return
    for name in dir(widgets):
        cls = getattr(widgets, name)
        if isinstance(cls, type) and issubclass(cls, widgets.QDialog):
            for method in ("exec", "exec_"):
                if method in vars(cls):
                    setattr(cls, method, _blocked(f"{name}.{method}"))
            for method in _MODAL_STATICS.get(name, ()):
                if hasattr(cls, method):
                    setattr(cls, method, _blocked(f"{name}.{method}"))
    widgets.QMenu.exec = _blocked("QMenu.exec")
    _guarded = True


class _GuardWhenQtLoads:
    """A finder at the head of ``sys.meta_path`` that finds nothing itself: when a test asks for
    ``PySide6.QtWidgets``, it lets the usual finders find it and puts the modal guard as soon as
    the module has loaded (RF-35). A test that imports Qt inside its own function and opens a
    dialog there fails like any other, instead of hanging the suite; and the runner still never
    imports Qt (plan 001, «Cambio del 2026-12-07»)."""

    def find_spec(self, name, path=None, target=None):
        if name != QT_WIDGETS or _guarded:
            return None
        for finder in sys.meta_path:
            find = getattr(finder, "find_spec", None)
            if finder is self or find is None:
                continue
            spec = find(name, path, target)
            if spec is not None:
                break
        else:
            return None
        loader = spec.loader
        if loader is None or not hasattr(loader, "exec_module"):
            return spec
        exec_module = loader.exec_module

        def exec_and_guard(module):
            exec_module(module)
            guard_modal_dialogs(module)

        loader.exec_module = exec_and_guard
        return spec


def _watch_qt() -> None:
    if _qt_widgets() is not None:  # already loaded (a test that drives a run): guard it now
        guard_modal_dialogs()
    elif not any(isinstance(finder, _GuardWhenQtLoads) for finder in sys.meta_path):
        sys.meta_path.insert(0, _GuardWhenQtLoads())


# ------------------------------------------------------------ discovering and running one file (RF-8)


def suite_files(tests: Path) -> list[Path]:
    return sorted(tests.glob("test_*.py"))


def missing_gui_modules() -> list[str]:
    """The modules of the [gui] extra this interpreter cannot find, without importing them."""

    return [name for name in GUI_MODULES if importlib.util.find_spec(name) is None]


def split_interface_files(files: list[Path]) -> tuple[list[Path], list[Path], str]:
    """(files to run, interface files to skip, reason): all run when the extra is there (RF-16).

    Interface tests are the files ``test_ui_*.py``. They are not loaded without the extra: an
    ``ImportError`` caught while loading would also hide a real error of ``ogr_coreblock.ui``."""

    missing = missing_gui_modules()
    if not missing:
        return files, [], ""
    reason = f"the [gui] extra is not installed (missing: {', '.join(missing)})"
    return ([p for p in files if not p.name.startswith(UI_PREFIX)],
            [p for p in files if p.name.startswith(UI_PREFIX)], reason)


#: why a timing test is skipped with --skip-timed (RF-46)
SKIP_TIMED_REASON = "timing test, skipped (--skip-timed): the times of the specs are those of the development PC"


def skip_timing_tests(files: list[Path], result: "Result", out: TextIO) -> None:
    """Report the timing tests of ``files`` as skipped, without running them (RF-46): only the names
    of ``TIMED`` that are tests of their file (the others are failures, RF-31)."""

    for path in files:
        tests = set(declared_tests(path))
        for name in declared_timed(path)[0]:
            if name in tests:
                result.add(SKIP, f"{path.name}::{name}", SKIP_TIMED_REASON, out)


def skip_files(files: list[Path], reason: str, result: "Result", out: TextIO) -> None:
    for path in files:
        for name in declared_tests(path):
            result.add(SKIP, f"{path.name}::{name}", reason, out)


def _load(path: Path):
    # the folder of the file first, so a test file can import the helpers beside it
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _test_functions(module) -> list[tuple[str, Callable]]:
    """The module's own ``test_*`` functions, by name (AGENTS.md: argument-less functions)."""

    found = []
    for name in sorted(vars(module)):
        fn = vars(module)[name]
        if name.startswith("test_") and callable(fn) and getattr(fn, "__module__", None) == module.__name__:
            found.append((name, fn))
    return found


def declared_tests(path: Path) -> list[str]:
    """The names of the top-level ``test_*`` functions of a file, read without running it."""

    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError, ValueError):
        return []
    return sorted(node.name for node in tree.body
                  if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"))


def declared_timed(path: Path) -> tuple[list[str], str | None]:
    """The names a file gives in ``TIMED`` (RF-29), read without running it, and what is wrong with
    the declaration (None when it is a tuple or list of texts, or there is none)."""

    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (OSError, SyntaxError, ValueError):
        return [], None
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == TIMED_NAME for t in node.targets):
            value = node.value
            if isinstance(value, (ast.Tuple, ast.List)) and all(
                    isinstance(item, ast.Constant) and isinstance(item.value, str) for item in value.elts):
                return [item.value for item in value.elts], None
            return [], f"{TIMED_NAME} must be a tuple of the names of test functions of the file"
    return [], None


def timing_tests(files: list[Path]) -> tuple[list[Path], int, list[tuple[str, str]]]:
    """The files with timing tests, how many there are, and the failures of their declarations
    (RF-30, RF-31): a ``TIMED`` that is not a tuple of texts, or a name that is not a test of the
    file (a file that does not load is not looked at here: its ``<load>`` failure says it)."""

    with_timed, count, problems = [], 0, []
    for path in files:
        names, problem = declared_timed(path)
        if problem:
            problems.append((f"{path.name}::{TIMED_NAME}", problem + "\n"))
        tests = set(declared_tests(path))
        real = [name for name in names if name in tests]
        for name in names:
            if name not in tests:
                problems.append((f"{path.name}::{name}",
                                 f"declared in {TIMED_NAME} but the file has no test of that name\n"))
        if real:
            with_timed.append(path)
            count += len(real)
    return with_timed, count, problems


def run_file(path: Path, report: Report, start: Callable[[str], None] = lambda _: None, phase: str = ALL,
             before_file: Callable[[], None] | None = None) -> None:
    """Run the tests of one file in this process, in alphabetical order: all of them, all but its
    timing tests (``NORMAL``) or only them (``TIMED``; RF-30).

    ``report`` gets ok, FAIL or SKIP. A file that cannot be loaded is one failure, ``<load>``; one
    that raises ``unittest.SkipTest`` while loading skips each of its tests. In the ``TIMED`` phase a
    file that does not load skips its timing tests: its failure was told in the ``NORMAL`` one."""

    timed = set(declared_timed(path)[0])

    def chosen(name: str) -> bool:
        return phase == ALL or (name in timed) == (phase == TIMED)

    if phase == TIMED and not timed:
        return
    if before_file is not None:
        before_file()
    try:
        module = _load(path)
    except unittest.SkipTest as skip:
        for name in declared_tests(path):
            if chosen(name):
                report(SKIP, f"{path.name}::{name}", str(skip))
        return
    except BaseException as exc:  # noqa: BLE001  (a SystemExit while loading is a failure too)
        if isinstance(exc, KeyboardInterrupt):
            raise
        if phase == TIMED:
            for name in declared_tests(path):
                if chosen(name):
                    report(SKIP, f"{path.name}::{name}", f"{path.name} does not load (its <load> failure above)")
        else:
            report(FAIL, f"{path.name}::<load>", traceback.format_exc())
        return
    for name, fn in _test_functions(module):
        if not chosen(name):
            continue
        label = f"{path.name}::{name}"
        start(label)
        guard_modal_dialogs()
        try:
            try:
                fn()
            finally:
                guard_modal_dialogs()  # Qt may have been loaded by the test itself
                cleanup_windows()
        except unittest.SkipTest as skip:
            report(SKIP, label, str(skip))
        except Exception:  # noqa: BLE001
            report(FAIL, label, traceback.format_exc())
        else:
            report(OK, label, "")


# ------------------------------------------------------------ the report (RF-13)


@dataclass
class Result:
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    durations: dict[str, float] = field(default_factory=dict)

    def add(self, status: str, label: str, trace: str, out: TextIO) -> None:
        if status == OK:
            self.passed += 1
            print(f"ok   {label}", file=out)
        elif status == SKIP:
            self.skipped += 1
            print(f"SKIP {label}: {trace}", file=out)
        else:
            self.failed += 1
            self.failures.append(f"{label}\n{trace}")
            print(f"FAIL {label}", file=out)

    def summary(self, out: TextIO, mode: str, seconds: float) -> int:
        """Totals, failures, warnings, mode and time; the exit code (0 green, 1 with failures)."""

        if self.passed + self.failed + self.skipped == 0:
            # a suite that finds nothing must not pass (spec 001, edge cases)
            self.failed += 1
            self.failures.append("<suite>\nno tests found: no test_*.py file with a test_* function\n")
        print(f"\nPassed: {self.passed}  Failed: {self.failed}  Skipped: {self.skipped}", file=out)
        if self.failures:
            print("\n" + "\n".join(self.failures), file=out)
        for warning in self.warnings:
            print(f"warning: {warning}", file=out)
        minutes, rest = divmod(round(seconds), 60)
        print(f"{mode}; {minutes} min {rest:02d} s", file=out)
        out.flush()
        return 1 if self.failed else 0


# ------------------------------------------------------------ serial


def run_serial(files: list[Path], out: TextIO, timed: list[Path] = (), setup: Setup = Setup()) -> Result:
    """Every test in this process, one after another, file by file; the timing tests of ``timed``
    at the end (RF-30)."""

    result = Result()
    folders = prepare_process(setup)
    try:
        _run_files(files, result, out, NORMAL, setup.before_file)
        for path in timed:
            run_file(path, lambda status, label, trace: (result.add(status, label, trace, out), out.flush()),
                     phase=TIMED, before_file=setup.before_file)
    finally:
        end_process(folders)
    return result


def _run_files(files: list[Path], result: Result, out: TextIO, phase: str = ALL,
               before_file: Callable[[], None] | None = None) -> None:
    for path in files:
        began = time.perf_counter()
        run_file(path, lambda status, label, trace: (result.add(status, label, trace, out), out.flush()),
                 phase=phase, before_file=before_file)
        result.durations[path.name] = round(time.perf_counter() - began, 1)


# ------------------------------------------------------------ how many processes (RF-9, RF-10)


def worker_count(logical: int, free_share: float | None, files: int, requested: int | None = None) -> int:
    """Processes at a time: half the logical processors, times the free share of the CPU (RF-9).

    Half the logical processors is one per physical core on a machine with two per core.
    ``requested`` wins (RF-10). At least one, and never more than there are files."""

    if requested is not None:
        n = requested
    else:
        n = round(max(1, logical // 2) * (1.0 if free_share is None else free_share))
    return max(1, min(n, max(1, files)))


def _cpu_times() -> tuple[float, float] | None:
    """(idle, total) processor time since boot, or None where it cannot be read (macOS)."""

    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        idle, kernel, user = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
            return None

        def value(t) -> float:
            return float((t.dwHighDateTime << 32) | t.dwLowDateTime)

        # the kernel time includes the idle time
        return value(idle), value(kernel) + value(user)
    try:
        fields = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
    except (OSError, IndexError):
        return None
    numbers = [float(x) for x in fields]
    return numbers[3] + (numbers[4] if len(numbers) > 4 else 0.0), sum(numbers)


def cpu_free_share(interval: float = 0.5) -> float | None:
    """The share of the processor that is free, measured over ``interval`` seconds (RF-9).

    Through the operating system's own idle time, with no new dependency (OGR Data found the
    Windows performance counters translated, and unusable, on the development PC). None where it
    cannot be measured."""

    first = _cpu_times()
    if first is None:
        return None
    time.sleep(interval)
    second = _cpu_times()
    if second is None:
        return None
    total = second[1] - first[1]
    if total <= 0:
        return None
    return min(1.0, max(0.0, (second[0] - first[0]) / total))


def workers_text(n: int, logical: int, free_share: float | None, requested: int | None) -> str:
    if requested is not None:
        return f"parallel: {n} processes (asked)"
    if free_share is None:
        busy = "CPU load not measured here, taken as free"
    else:
        busy = f"CPU {round(100 * (1 - free_share))} % busy"
    return f"parallel: {n} processes (half of {logical} logical processors; {busy})"


# ------------------------------------------------------------ serial or parallel (RF-10, RF-12)


@dataclass(frozen=True)
class Mode:
    serial: bool
    reason: str


def decide_mode(asked: str | None, git_ok: bool, commits: int | None, every: int = SERIAL_EVERY,
                tracked: bool = True) -> Mode:
    """``asked`` is "serial", "parallel" or None; ``commits`` since the last green serial run on this
    machine, None when there is none (or it is not in the current history). Without a label
    (``tracked`` false) there is no record, and the run is parallel unless asked (RF-39)."""

    if not tracked:
        if asked == "serial":
            return Mode(True, "serial (asked)")
        if asked == "parallel":
            return Mode(False, "parallel (asked)")
        return Mode(False, f"parallel: no label is given, so the serial run every {every} commits is not tracked")

    due = git_ok and (commits is None or commits >= every)
    since = "no serial run recorded on this machine" if commits is None else (
        f"{commits} commits since the last serial run")
    if asked == "serial":
        return Mode(True, "serial (asked)")
    if asked == "parallel":
        if due:
            return Mode(False, f"parallel (asked); a serial run is due: {since} (one every {every})")
        return Mode(False, "parallel (asked)")
    if not git_ok:
        return Mode(False, "parallel: git is not available here, so the serial run every "
                           f"{every} commits cannot be checked")
    if due:
        return Mode(True, f"serial: {since} (one every {every})")
    return Mode(False, f"parallel: {since} (serial every {every})")


# ------------------------------------------------------------ the record of the serial run (RF-11, RF-12)


def _git(where: Path, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError:  # no git
        return None


def record_path(where: Path, label: str | None) -> Path | None:
    """Where the record of the repository called ``label`` lives: inside the git folder of the
    clone, so it is never versioned (RF-11, RF-39). None without a label or without git."""

    if not label:
        return None
    done = _git(where, "rev-parse", "--git-path", label + RECORD_SUFFIX)
    if done is None or done.returncode != 0 or not done.stdout.strip():
        return None
    path = Path(done.stdout.strip())
    return path if path.is_absolute() else (where / path).resolve()


def read_record(where: Path, label: str | None) -> dict:
    """The record, or an empty one when there is none or it cannot be read (RF-39)."""

    path = record_path(where, label)
    if path is None or not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write(where: Path, label: str | None, data: dict) -> None:
    path = record_path(where, label)
    if path is not None and path.parent.is_dir():
        path.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")


def write_record(where: Path, label: str | None, durations: dict[str, float]) -> None:
    """After a whole serial run without failures (RF-11)."""

    head = _git(where, "rev-parse", "HEAD")
    if head is None or head.returncode != 0:
        return
    data = read_record(where, label)
    data.update(commit=head.stdout.strip(), date=_dt.date.today().isoformat())
    data["durations"] = {**data.get("durations", {}), **durations}
    _write(where, label, data)


def save_durations(where: Path, label: str | None, durations: dict[str, float]) -> None:
    """The times of a parallel run, for the order of the next one; the serial commit is kept."""

    data = read_record(where, label)
    data["durations"] = {**data.get("durations", {}), **durations}
    _write(where, label, data)


def commits_since(where: Path, label: str | None) -> tuple[bool, int | None]:
    """(git usable, commits since the recorded serial run or None)."""

    head = _git(where, "rev-parse", "HEAD")
    if head is None or head.returncode != 0:
        return False, None
    commit = read_record(where, label).get("commit")
    if not isinstance(commit, str) or not commit:
        return True, None
    # a rewritten history (amend, rebase) may have dropped it: then there is none
    ancestor = _git(where, "merge-base", "--is-ancestor", commit, "HEAD")
    if ancestor is None or ancestor.returncode != 0:
        return True, None
    count = _git(where, "rev-list", "--count", f"{commit}..HEAD")
    if count is None or count.returncode != 0:
        return True, None
    return True, int(count.stdout.strip())


# ------------------------------------------------------------ the worker: one file, in its own process


def worker(paths: list[Path], phase: str = ALL, setup: Setup = Setup()) -> int:
    """Run files (one, or the timing tests of several) and say how it goes on stdout, line by line,
    for the parallel run."""

    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    failed = 0

    def start(label: str) -> None:
        print(f"{MARK}start {label}", flush=True)

    def report(status: str, label: str, trace: str) -> None:
        nonlocal failed
        failed += status == FAIL
        lines = [f"{MARK}{status} {label}"] + [f"{MARK}| {line}" for line in trace.splitlines()]
        print("\n".join(lines), flush=True)

    folders = prepare_process(setup)
    try:
        for path in paths:
            run_file(path, report, start, phase, setup.before_file)
    finally:
        end_process(folders)
    print(f"{MARK}done", flush=True)
    return 1 if failed else 0


# ------------------------------------------------------------ parallel (RF-9, RF-13, RF-14, RF-27)


def _order(files: list[Path], durations: dict[str, float]) -> list[Path]:
    """Longest first by the last times; files without one go first (they may be long)."""

    return sorted(files, key=lambda p: (p.name in durations, -durations.get(p.name, 0.0), p.name))


def _hex(code: int) -> str:
    return f"{code} (0x{code & 0xFFFFFFFF:08X})" if code < 0 or code > 255 else str(code)


class ParallelRun:
    """One process per test file, ``workers`` at a time; each file printed when it ends."""

    def __init__(self, files: list[Path], workers: int, out: TextIO, entry: Path,
                 durations: dict[str, float] | None = None, timed: list[Path] = ()) -> None:
        self.entry = entry  # the repository's tests/_runner.py: each process enters through it (RF-34)
        self.files = _order(files, durations or {})
        self.timed = list(timed)
        self.workers = workers
        self.out = out
        self.result = Result()
        self._procs: set[subprocess.Popen] = set()
        self._lock = threading.Lock()

    def _one(self, paths: list[Path], phase: str):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        began = time.perf_counter()
        proc = subprocess.Popen([sys.executable, str(self.entry), "--phase", phase, "--worker", *map(str, paths)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        with self._lock:
            self._procs.add(proc)
        try:
            out, err = proc.communicate()
        finally:
            with self._lock:
                self._procs.discard(proc)
        name = paths[0].name if phase == NORMAL else "the timing tests"
        return name, proc.returncode, out, err, time.perf_counter() - began

    def _take(self, name: str, code: int, out: bytes, err: bytes, seconds: float) -> None:
        if name.endswith(".py"):
            self.result.durations[name] = round(seconds, 1)
        status = label = None
        trace: list[str] = []
        last_start = None
        done = False

        def flush() -> None:
            if status is not None:
                self.result.add(status, label, "\n".join(trace) + ("\n" if trace and status == FAIL else ""),
                                self.out)

        for line in out.decode("utf-8", errors="replace").splitlines():
            if not line.startswith(MARK):
                print(line, file=self.out)  # what the tests print
                continue
            word, _, rest = line[len(MARK):].partition(" ")
            if word == "|":
                trace.append(rest)
                continue
            flush()
            status = label = None
            trace = []
            if word == "start":
                last_start = rest
            elif word in (OK, FAIL, SKIP):
                status, label = word, rest
            elif word == "done":
                done = True
        flush()
        error_tail = "\n".join(err.decode("utf-8", errors="replace").splitlines()[-40:])
        if code in (0, 1) and done:
            pass
        elif done:  # RF-27: it ended badly after finishing its tests; their results count
            self.result.warnings.append(f"{name}: the process exited with code {_hex(code)} after "
                                        f"finishing its tests; their results count\n{error_tail}")
        else:  # RF-14: it died before finishing
            started = last_start or "none (while loading the file)"
            self.result.add(FAIL, f"{name}::<process>",
                            f"the process ended with code {_hex(code)} before finishing its tests; "
                            f"last test started: {started}\n{error_tail}\n", self.out)
        self.out.flush()

    def _stop(self) -> None:
        with self._lock:
            procs = list(self._procs)
        for proc in procs:
            try:
                proc.kill()
            except OSError:
                pass

    def run(self) -> Result:
        pool = ThreadPoolExecutor(self.workers)
        try:
            pending = {pool.submit(self._one, [path], NORMAL) for path in self.files}
            while pending:
                finished, pending = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED)
                for future in finished:
                    self._take(*future.result())
            if self.timed:  # RF-30: one process, with nothing else running
                self._take(*self._one(self.timed, TIMED))
        except BaseException:
            # never leave test processes behind (Ctrl+C included)
            self._stop()
            raise
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        return self.result
