# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, the test runner (RF-8 to RF-17, RF-27).

The runner is run for real, as a process, on fake test folders built in a
temporary directory: none of these tests runs the real suite. Every
temporary folder is removed when its test ends (rule 5).
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import contextmanager
from pathlib import Path

RUNNER = Path(__file__).with_name("_runner.py")


@contextmanager
def fake_tests(files: dict[str, str]):
    """A temporary folder with the given test files (name -> source)."""

    with tempfile.TemporaryDirectory(prefix="ogr-coreblock-fake-tests-") as folder:
        root = Path(folder)
        for name, source in files.items():
            (root / name).write_text(textwrap.dedent(source), encoding="utf-8")
        yield root


def run(folder: Path, *args: str, flags: tuple[str, ...] = (), env: dict | None = None,
        drop: tuple[str, ...] = ()) -> tuple[int, str]:
    """Run the runner on ``folder``; (exit code, everything it printed). ``drop`` names variables
    of this environment the runner must not inherit."""

    environment = {k: v for k, v in os.environ.items() if k not in drop}
    done = subprocess.run(
        [sys.executable, *flags, str(RUNNER), "--tests", str(folder), *args],
        capture_output=True, env={**environment, "PYTHONIOENCODING": "utf-8", **(env or {})},
        timeout=300)
    text = done.stdout.decode("utf-8", errors="replace") + done.stderr.decode("utf-8", errors="replace")
    return done.returncode, text


def report(out: str) -> str:
    """What the runner printed after the lines that name its trees (RF-36), which open every run."""

    lines = out.splitlines()
    while lines and lines[0].startswith(("tree: ", "shared: ")):
        lines.pop(0)
    return "\n".join(lines)


def needs_gui() -> None:
    """Skip a test that runs Qt in its fake files when the [gui] extra is not installed (RF-16)."""

    from ogr_coreblock.testing import _suite

    missing = _suite.missing_gui_modules()
    if missing:
        raise unittest.SkipTest(f"the [gui] extra is not installed (missing: {', '.join(missing)})")


MIXED = {
    "test_mixed.py": """
        import unittest

        def test_pass():
            assert 1 + 1 == 2

        def test_fail():
            assert 1 + 1 == 3, "arithmetic is broken"

        def test_skip():
            raise unittest.SkipTest("nothing to check here")
        """,
}


# ------------------------------------------------------------ T2: serial run (RF-8, RF-13)


def test_serial_run_reports_each_test_and_the_totals():
    with fake_tests(MIXED) as folder:
        code, out = run(folder, "--serial")
    assert code == 1, out
    assert "ok   test_mixed.py::test_pass" in out, out
    assert "FAIL test_mixed.py::test_fail" in out, out
    assert "SKIP test_mixed.py::test_skip: nothing to check here" in out, out
    assert "Passed: 1  Failed: 1  Skipped: 1" in out, out
    assert "arithmetic is broken" in out, out  # the detail of the failure
    assert "serial (asked)" in out, out  # the mode, once, at the start
    assert " min " in out and out.rstrip().endswith(" s"), out  # the duration, last


def test_a_green_run_exits_with_zero():
    with fake_tests({"test_ok.py": "def test_one():\n    pass\n"}) as folder:
        code, out = run(folder, "--serial")
    assert code == 0, out
    assert "Passed: 1  Failed: 0  Skipped: 0" in out, out


def test_a_file_that_does_not_load_is_one_failure():
    files = {"test_broken.py": "def test_x(:\n    pass\n", "test_ok.py": "def test_one():\n    pass\n"}
    with fake_tests(files) as folder:
        code, out = run(folder, "--serial")
    assert code == 1, out
    assert "FAIL test_broken.py::<load>" in out, out
    assert "SyntaxError" in out, out
    assert "Passed: 1  Failed: 1  Skipped: 0" in out, out


def test_an_empty_folder_fails_instead_of_passing():
    with fake_tests({}) as folder:
        code, out = run(folder, "--serial")
    assert code == 1, out
    assert "no tests found" in out, out


def test_files_without_tests_fail_too():
    with fake_tests({"test_nothing.py": "VALUE = 1\n"}) as folder:
        code, out = run(folder, "--serial")
    assert code == 1, out
    assert "no tests found" in out, out


def test_only_test_files_and_argumentless_test_functions_run():
    files = {
        "helper.py": "def test_never():\n    raise AssertionError('not a test file')\n",
        "test_some.py": """
            def test_counted():
                pass

            def helper_test():
                raise AssertionError("not a test")

            TEST_VALUE = 3
            """,
    }
    with fake_tests(files) as folder:
        code, out = run(folder, "--serial")
    assert code == 0, out
    assert "Passed: 1  Failed: 0  Skipped: 0" in out, out


# ------------------------------------------------------------ T3: parallel run (RF-9, RF-10, RF-13)

TWO_FILES = {
    **MIXED,
    "test_second.py": """
        def test_a():
            pass

        def test_b():
            raise ValueError("second file fails")
        """,
}


def _lines(out: str, prefix: str) -> list[str]:
    return sorted(line for line in out.splitlines() if line.startswith(prefix))


def test_parallel_gives_the_same_report_as_serial():
    with fake_tests(TWO_FILES) as folder:
        serial_code, serial = run(folder, "--serial")
        parallel_code, parallel = run(folder, "--parallel")
    assert serial_code == parallel_code == 1, (serial, parallel)
    for prefix in ("ok   ", "FAIL ", "SKIP ", "Passed: "):
        assert _lines(serial, prefix) == _lines(parallel, prefix), (prefix, serial, parallel)
    assert "second file fails" in parallel, parallel
    assert "Passed: 2  Failed: 2  Skipped: 1" in parallel, parallel


def test_each_file_is_reported_in_one_block():
    with fake_tests(TWO_FILES) as folder:
        _, out = run(folder, "-j", "2")
    labels = [line[5:].split("::")[0] for line in out.splitlines()
              if line[:5] in ("ok   ", "FAIL ", "SKIP ")]
    blocks = [name for i, name in enumerate(labels) if i == 0 or labels[i - 1] != name]
    assert sorted(blocks) == ["test_mixed.py", "test_second.py"], out


def test_jobs_must_be_at_least_one():
    with fake_tests(MIXED) as folder:
        code, out = run(folder, "-j", "0")
    assert code == 2, out
    assert "-j needs at least 1" in out, out


def test_the_modes_cannot_be_combined():
    with fake_tests(MIXED) as folder:
        code, out = run(folder, "--serial", "--parallel")
    assert code == 2, out
    assert "not allowed with argument" in out, out


def test_asked_jobs_are_used():
    with fake_tests(TWO_FILES) as folder:
        _, out = run(folder, "-j", "1")
    assert "parallel: 1 processes (asked)" in out, out


# ------------------------------------------------------------ T4: how many processes (RF-9, RF-10)


def test_worker_count_follows_half_the_logical_processors_and_the_free_share():
    from ogr_coreblock.testing import _suite

    assert _suite.worker_count(32, 1.0, 100) == 16  # free
    assert _suite.worker_count(32, 0.5, 100) == 8  # half busy
    assert _suite.worker_count(32, 0.0, 100) == 1  # full: at least one
    assert _suite.worker_count(32, 1.0, 3) == 3  # never more than the files
    assert _suite.worker_count(1, 1.0, 100) == 1  # one logical processor
    assert _suite.worker_count(32, 0.1, 100, requested=4) == 4  # asked wins
    assert _suite.worker_count(32, None, 100) == 16  # not measured: taken as free


def test_the_mode_line_says_how_many_and_why():
    from ogr_coreblock.testing import _suite

    assert _suite.workers_text(8, 32, 0.5, None) == (
        "parallel: 8 processes (half of 32 logical processors; CPU 50 % busy)")
    assert "CPU load not measured here" in _suite.workers_text(16, 32, None, None)
    assert _suite.workers_text(4, 32, None, 4) == "parallel: 4 processes (asked)"


def test_the_free_share_is_measured_where_the_system_tells_it():
    from ogr_coreblock.testing import _suite

    share = _suite.cpu_free_share(0.1)
    if sys.platform in ("win32", "linux"):
        assert share is not None and 0.0 <= share <= 1.0, share
    else:
        assert share is None


def test_a_real_parallel_run_states_its_processes_and_reason():
    with fake_tests(TWO_FILES) as folder:
        _, out = run(folder, "--parallel")
    assert report(out).splitlines()[1].startswith("parallel: "), out  # after the mode, before any test
    assert "logical processors; CPU" in report(out).splitlines()[1], out


# ------------------------------------------------------------ T5: a process that dies (RF-14, RF-27)

DYING = {
    "test_dies.py": """
        import os
        import sys

        def test_a_first():
            pass

        def test_b_dies():
            print("about to die", file=sys.stderr, flush=True)
            os._exit(3)

        def test_c_never_runs():
            pass
        """,
    "test_exits_badly.py": """
        import atexit
        import os

        atexit.register(lambda: os._exit(5))  # after its tests, as Qt sometimes does on Windows

        def test_fine():
            pass
        """,
}


def test_a_process_that_dies_halfway_is_a_failure_with_its_last_test():
    with fake_tests(DYING) as folder:
        code, out = run(folder, "--parallel")
    assert code == 1, out
    assert "ok   test_dies.py::test_a_first" in out, out
    assert "FAIL test_dies.py::<process>" in out, out
    assert "last test started: test_dies.py::test_b_dies" in out, out
    assert "about to die" in out, out  # its error output
    assert "test_c_never_runs" not in out, out


def test_a_process_that_exits_badly_after_its_tests_is_a_warning():
    with fake_tests({"test_exits_badly.py": DYING["test_exits_badly.py"]}) as folder:
        code, out = run(folder, "--parallel")
    assert code == 0, out
    assert "ok   test_exits_badly.py::test_fine" in out, out
    assert "Passed: 1  Failed: 0  Skipped: 0" in out, out
    assert ("warning: test_exits_badly.py: the process exited with code 5 after finishing its tests"
            in out), out


# ------------------------------------------------------------ T6: the serial run every 100 commits (RF-10, RF-11, RF-12)


def test_decide_mode():
    from ogr_coreblock.testing import _suite

    assert _suite.decide_mode(None, True, None).serial  # no record
    assert not _suite.decide_mode(None, True, 99).serial
    assert _suite.decide_mode(None, True, 100).serial
    nogit = _suite.decide_mode(None, False, None)
    assert not nogit.serial and "git is not available" in nogit.reason
    assert _suite.decide_mode("serial", True, 5).serial
    asked = _suite.decide_mode("parallel", True, 100)
    assert not asked.serial and "a serial run is due" in asked.reason
    assert _suite.decide_mode("parallel", True, 3).reason == "parallel (asked)"


_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def _git(folder: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(folder), "-c", "commit.gpgsign=false", *args],
                          capture_output=True, text=True, env={**os.environ, **_GIT_ENV}, check=True)
    return done.stdout.strip()


def _commits(folder: Path, n: int) -> None:
    for i in range(n):
        _git(folder, "commit", "--allow-empty", "-q", "-m", f"c{i}")


def _record(folder: Path) -> Path:
    return Path(folder, _git(folder, "rev-parse", "--git-path", "ogr-coreblock-serial-run.json"))


def test_a_green_serial_run_is_recorded_and_due_again_after_100_commits():
    with fake_tests({"test_ok.py": "def test_one():\n    pass\n"}) as folder:
        _git(folder, "init", "-q")
        _commits(folder, 1)
        code, out = run(folder)  # nothing recorded yet: serial
        assert code == 0 and report(out).startswith("serial: no serial run recorded on this machine"), out
        record = _record(folder)
        assert record.exists(), out
        assert _git(folder, "rev-parse", "HEAD") in record.read_text(encoding="utf-8")
        assert "serial-run" not in _git(folder, "status", "--porcelain", "--ignored")  # never in the tree

        _commits(folder, 99)
        _, out = run(folder)
        assert report(out).startswith("parallel: 99 commits since the last serial run"), out

        _commits(folder, 1)
        _, out = run(folder)
        assert report(out).startswith("serial: 100 commits since the last serial run"), out


def test_a_record_out_of_the_history_makes_the_serial_run_due():
    with fake_tests({"test_ok.py": "def test_one():\n    pass\n"}) as folder:
        _git(folder, "init", "-q")
        _commits(folder, 1)
        _record(folder).write_text('{"commit": "' + "1" * 40 + '"}', encoding="utf-8")
        _, out = run(folder)
    assert report(out).startswith("serial: no serial run recorded on this machine"), out


def test_a_serial_run_with_failures_is_not_recorded():
    with fake_tests({"test_bad.py": "def test_one():\n    raise AssertionError\n"}) as folder:
        _git(folder, "init", "-q")
        _commits(folder, 1)
        code, _ = run(folder, "--serial")
        assert code == 1
        assert not _record(folder).exists()


def test_parallel_asked_says_when_a_serial_run_is_due():
    with fake_tests({"test_ok.py": "def test_one():\n    pass\n"}) as folder:
        _git(folder, "init", "-q")
        _commits(folder, 1)
        _, out = run(folder, "--parallel")
    assert report(out).startswith("parallel (asked); a serial run is due"), out


def test_without_git_it_runs_in_parallel_and_says_why():
    with fake_tests({"test_ok.py": "def test_one():\n    pass\n"}) as folder:
        code, out = run(folder, env={"GIT_DIR": str(folder / "no-git-here")})
    assert code == 0, out
    assert report(out).startswith("parallel: git is not available here"), out


# ------------------------------------------------------------ T7: interface tests that never block (RF-15, RF-17)

QT_FILES = {
    "test_windows.py": '''
        import sys

        from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QMainWindow, QToolBar,
                                       QVBoxLayout, QWidget)

        KEEP = []

        def _app():
            return QApplication.instance() or QApplication([])

        def test_a_leaves_a_window_open():
            app = _app()
            window = QMainWindow()
            window.show()
            KEEP.append(window)  # a reference survives the test, as in a real leak
            # change of 2026-12-14 (RF-52): a window with the popups it owns, which Qt lists as
            # top-level too: a toolbar that does not fit, a menu bar, a combo box opened once
            charts = QMainWindow()
            charts.resize(200, 200)
            page = QWidget()
            toolbar = QToolBar()
            QVBoxLayout(page).addWidget(toolbar)
            for i in range(8):
                toolbar.addAction(f"Action number {i}")
            charts.setCentralWidget(page)
            charts.menuBar().addMenu("File").addAction("Open")
            combo = QComboBox()
            combo.addItems(["a", "b"])
            toolbar.addWidget(combo)
            charts.show()
            app.processEvents()
            combo.showPopup()
            combo.hidePopup()
            dialog = QDialog(charts)  # a dialog with a window as its parent
            dialog.show()
            app.processEvents()
            KEEP.extend([charts, dialog])
            owned = [w for w in QApplication.topLevelWidgets() if w.parent() is not None]
            assert len(owned) >= 3, owned  # the case exists: menus owned by a window

        def test_b_finds_no_window_left():
            _app()
            assert QApplication.topLevelWidgets() == [], QApplication.topLevelWidgets()
        ''',
    "test_modal.py": '''
        from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

        def _app():
            return QApplication.instance() or QApplication([])

        def test_message_box():
            _app()
            QMessageBox.information(None, "Title", "This would wait for a click")

        def test_dialog_exec():
            _app()
            QDialog().exec()
        ''',
    "test_modal_inside.py": '''
        def test_qt_imported_inside_the_test_then_a_modal():
            # RF-35: the runner imports no Qt, so the guard is put when the test loads it
            from PySide6.QtWidgets import QApplication, QDialog

            QApplication.instance() or QApplication([])
            QDialog().exec()
        ''',
    "test_settings.py": '''
        import os
        from pathlib import Path

        from ogr_ui.user_prefs import Preferences

        def test_preferences_go_to_the_run_folder():
            folder = os.environ["OGR_SETTINGS_DIR"]
            print("settings folder:", folder)
            Preferences("OGR CoreBlock test", "coreblock-test").save_theme("dark")
            assert Path(folder, "coreblock-test.ini").exists()

        def test_the_platform_is_offscreen():
            assert os.environ["QT_QPA_PLATFORM"] == "offscreen"
        ''',
    "test_without_qt.py": '''
        import sys

        def test_a_plain():
            pass

        def test_b_qt_was_not_loaded():
            assert not any(name.startswith("PySide6") for name in sys.modules)
        ''',
}


def _settings_folders(out: str) -> list[Path]:
    return [Path(line.split("settings folder:", 1)[1].strip())
            for line in out.splitlines() if "settings folder:" in line]


def test_windows_left_open_are_destroyed_before_the_next_test():
    needs_gui()
    with fake_tests({"test_windows.py": QT_FILES["test_windows.py"]}) as folder:
        for mode in ("--serial", "--parallel"):
            code, out = run(folder, mode)
            assert code == 0, out
            assert "Passed: 2  Failed: 0" in out, out


def test_a_modal_dialog_fails_the_test_instead_of_waiting():
    needs_gui()
    with fake_tests({"test_modal.py": QT_FILES["test_modal.py"]}) as folder:
        code, out = run(folder, "--parallel")
    assert code == 1, out
    assert "FAIL test_modal.py::test_message_box" in out, out
    assert "FAIL test_modal.py::test_dialog_exec" in out, out
    assert "a modal dialog was opened in a test: QMessageBox.information" in out, out
    assert "a modal dialog was opened in a test: QDialog.exec" in out, out


def test_a_modal_opened_by_a_test_that_imports_qt_itself_fails_too():
    # RF-35, RF-17: Qt loaded for the first time inside the test function, then a modal dialog
    needs_gui()
    with fake_tests({"test_modal_inside.py": QT_FILES["test_modal_inside.py"]}) as folder:
        for mode in ("--serial", "--parallel"):
            code, out = run(folder, mode)
            assert code == 1, out
            assert "FAIL test_modal_inside.py::test_qt_imported_inside_the_test_then_a_modal" in out, out
            assert "a modal dialog was opened in a test: QDialog.exec" in out, out


def test_settings_go_to_a_temporary_folder_and_the_platform_is_offscreen():
    needs_gui()
    with fake_tests({"test_settings.py": QT_FILES["test_settings.py"]}) as folder:
        for mode in ("--serial", "--parallel"):
            code, out = run(folder, mode, drop=("QT_QPA_PLATFORM", "OGR_SETTINGS_DIR"))
            assert code == 0, out
            used = _settings_folders(out)
            assert len(used) == 1, out
            assert Path(tempfile.gettempdir()).resolve() in used[0].resolve().parents, used
            assert not used[0].exists(), used  # removed at the end


def test_a_process_without_qt_does_not_load_it():
    with fake_tests({"test_without_qt.py": QT_FILES["test_without_qt.py"]}) as folder:
        for mode in ("--serial", "--parallel"):
            code, out = run(folder, mode)
            assert code == 0, out


# ------------------------------------------------------------ T8: without the [gui] extra (RF-16)

UI_FILES = {
    "test_ui_fake.py": """
        import PySide6

        def test_one():
            pass

        def test_two():
            pass
        """,
    "test_plain.py": "def test_core():\n    pass\n",
}


def test_interface_tests_are_skipped_without_the_extra():
    # -S leaves site-packages out of the runner's path: as an environment without the extra
    with fake_tests(UI_FILES) as folder:
        for mode in ("--serial", "--parallel"):
            code, out = run(folder, mode, flags=("-S",))
            assert code == 0, out
            assert "Passed: 1  Failed: 0  Skipped: 2" in out, out
            assert "SKIP test_ui_fake.py::test_one: the [gui] extra is not installed" in out, out


def test_interface_tests_run_with_the_extra():
    needs_gui()
    with fake_tests(UI_FILES) as folder:
        code, out = run(folder, "--parallel")
    assert code == 0, out
    assert "Passed: 3  Failed: 0  Skipped: 0" in out, out


# ------------------------------------------------------------ T21: the timing tests, at the end and alone (RF-29–RF-31)


def _logging_test(name: str, seconds: float) -> str:
    return textwrap.dedent(f'''
        def {name}():
            _log("start {name}")
            time.sleep({seconds})
            _log("end {name}")
        ''')


_LOGGING = textwrap.dedent("""
    import os
    import time

    def _log(event):
        # one file per process: appends of two processes to one file are not atomic on Windows,
        # and a lost line failed this test now and then (2026-12-07)
        with open(f"{os.environ['OGR_FAKE_LOG']}.{os.getpid()}", "a", encoding="utf-8") as log:
            log.write(f"{time.time():.6f} {event}\\n")
    """)

TIMED_SUITE = {
    "test_alpha.py": _LOGGING + 'TIMED = ("test_alpha_timed",)\n' + _logging_test("test_alpha_quick", 0.4)
    + _logging_test("test_alpha_timed", 0.2),
    "test_beta.py": _LOGGING + "TIMED = ['test_beta_timed']\n" + _logging_test("test_beta_quick", 0.6)
    + _logging_test("test_beta_timed", 0.2) + _logging_test("test_beta_zz_after", 0.1),
}


def _intervals(log: Path) -> dict[str, tuple[float, float]]:
    times: dict[str, list[float]] = {}
    lines = [line for part in sorted(log.parent.glob(log.name + ".*"))
             for line in part.read_text(encoding="utf-8").splitlines()]
    for line in lines:
        stamp, event, name = line.split()
        times.setdefault(name, [0.0, 0.0])[0 if event == "start" else 1] = float(stamp)
    return {name: (a, b) for name, (a, b) in times.items()}


def test_the_timing_tests_run_at_the_end_with_nothing_else_running():
    """RF-30, in both modes: the tests of TIMED come after every other one in the report, and none of
    them runs while another test is running; the report is the same in series and in parallel."""

    outputs = {}
    for mode in ("--serial", "--parallel"):
        with fake_tests(TIMED_SUITE) as folder, tempfile.TemporaryDirectory() as logs:
            log = Path(logs) / "log.txt"
            code, out = run(folder, mode, env={"OGR_FAKE_LOG": str(log)})
            spans = _intervals(log)
        assert code == 0, out
        assert "2 timing tests at the end, on their own" in out, out
        results = [line for line in out.splitlines() if line.startswith("ok   ")]
        assert [r.split("::")[1] for r in results[-2:]] == ["test_alpha_timed", "test_beta_timed"], out
        assert len(results) == 5, out
        assert len(spans) == 5 and all(a and b for a, b in spans.values()), spans
        timed = [spans["test_alpha_timed"], spans["test_beta_timed"]]
        others = [span for name, span in spans.items() if not name.endswith("_timed")]
        for start, end in timed:
            assert all(o_end <= start for _, o_end in others), (mode, spans)
        outputs[mode] = sorted(results)
    assert outputs["--serial"] == outputs["--parallel"]


def test_a_suite_without_timing_tests_says_nothing_about_them():
    with fake_tests(MIXED) as folder:
        _, out = run(folder, "--parallel")
    assert "timing tests" not in out, out


BAD_TIMED = {
    "test_missing.py": """
        TIMED = ("test_there", "test_not_there")

        def test_there():
            pass
        """,
    "test_badly_declared.py": """
        TIMED = "test_one"

        def test_one():
            pass
        """,
    "test_broken.py": """
        TIMED = ("test_never",)
        raise RuntimeError("this file does not load")

        def test_never():
            pass
        """,
}


def test_a_timing_test_that_does_not_exist_or_a_bad_declaration_is_a_failure():
    """RF-31; a file that does not load is one failure, in the normal phase, and its timing tests are
    skipped with that reason."""

    for mode in ("--serial", "--parallel"):
        with fake_tests(BAD_TIMED) as folder:
            code, out = run(folder, mode)
        assert code == 1, out
        assert "FAIL test_missing.py::test_not_there" in out, out
        assert "declared in TIMED but the file has no test of that name" in out, out
        assert "ok   test_missing.py::test_there" in out, out
        assert "FAIL test_badly_declared.py::TIMED" in out, out
        assert out.count("FAIL test_broken.py::<load>") == 1, out
        assert "SKIP test_broken.py::test_never" in out, out
        assert "Passed: 2  Failed: 3  Skipped: 1" in out, (mode, out)


# ------------------------------------------------------------ T32: --skip-timed (RF-46)


SKIPPED_TIMING = "timing test, skipped (--skip-timed): the times of the specs are those of the development PC"


def test_skip_timed_leaves_the_timing_tests_out_with_their_reason():
    for mode in ("--serial", "--parallel"):
        with fake_tests(TIMED_SUITE) as folder, tempfile.TemporaryDirectory() as logs:
            log = Path(logs) / "log.txt"
            code, out = run(folder, mode, "--skip-timed", env={"OGR_FAKE_LOG": str(log)})
            ran = {line.split()[2] for part in log.parent.glob(log.name + ".*")
                   for line in part.read_text(encoding="utf-8").splitlines()}
        assert code == 0, out
        assert "Passed: 3  Failed: 0  Skipped: 2" in out, (mode, out)
        assert f"SKIP test_alpha.py::test_alpha_timed: {SKIPPED_TIMING}" in out, out
        assert f"SKIP test_beta.py::test_beta_timed: {SKIPPED_TIMING}" in out, out
        assert "2 timing tests skipped (--skip-timed)" in out and "at the end, on their own" not in out, out
        assert ran == {"test_alpha_quick", "test_beta_quick", "test_beta_zz_after"}, ran  # never started
    with fake_tests(TIMED_SUITE) as folder, tempfile.TemporaryDirectory() as logs:  # without it: as before
        code, out = run(folder, "--parallel", env={"OGR_FAKE_LOG": str(Path(logs) / "log.txt")})
    assert code == 0 and "Passed: 5  Failed: 0  Skipped: 0" in out, out


def test_skip_timed_still_fails_a_bad_declaration():
    with fake_tests(BAD_TIMED) as folder:
        code, out = run(folder, "--serial", "--skip-timed")
    assert code == 1, out
    assert "FAIL test_missing.py::test_not_there" in out and "FAIL test_badly_declared.py::TIMED" in out, out
    assert f"SKIP test_missing.py::test_there: {SKIPPED_TIMING}" in out, out
