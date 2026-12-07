# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001, the runner as a piece of the package for other repositories (RF-32 to RF-39).

Each case builds a fake repository in a temporary folder, as OGR SupraBlock or OGR InfraBlock is
laid out: a git clone with its own ``tests/_runner.py`` that says what the repository is and calls
``ogr_coreblock.testing.runner.cli``, its test files, and, for the shared core, a fake core in
another folder with its own version. Every key of the configuration is shown to move something
(rule 7). No network: git runs on local folders only.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}

#: the fake repository's tests/_runner.py: {config} is the keyword arguments of cli, as Python text
WRAPPER = '''
import os
import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(_TESTS.parent))
sys.path.insert(1, {core!r})  # OGR-CoreBlock, as an installed core would be found

from ogr_coreblock.testing import runner


def _mark(what):
    log = os.environ.get("OGR_FAKE_MARKS")
    if log:
        with open(f"{{log}}.{{os.getpid()}}", "a", encoding="utf-8") as marks:
            marks.write(what + "\\n")


HOOKS = runner.Hooks(before_run=lambda: _mark("before_run"), before_file=lambda: _mark("before_file"),
                     after_run=lambda: _mark("after_run"))

if __name__ == "__main__":
    sys.exit(runner.cli(_TESTS, **{config}))
'''


def _git(folder: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(folder), "-c", "commit.gpgsign=false", *args],
                          capture_output=True, text=True, env={**os.environ, **_GIT_ENV}, check=True)
    return done.stdout.strip()


def _commits(folder: Path, n: int) -> None:
    for i in range(n):
        _git(folder, "commit", "--allow-empty", "-q", "-m", f"c{i}")


@contextmanager
def fake_repo(tests: dict[str, str], config: str = "dict()", files: dict[str, str] | None = None,
              git: bool = True):
    """A fake repository: ``tests/`` with ``tests`` (name -> source) and the wrapper, the other
    ``files`` (relative path -> text) and, with ``git``, a clone with one commit."""

    with tempfile.TemporaryDirectory(prefix="ogr-coreblock-fake-repo-") as folder:
        repo = Path(folder) / "repo"
        (repo / "tests").mkdir(parents=True)
        (repo / "tests" / "_runner.py").write_text(WRAPPER.format(core=str(ROOT), config=config),
                                                   encoding="utf-8")
        for name, source in tests.items():
            (repo / "tests" / name).write_text(textwrap.dedent(source), encoding="utf-8")
        for name, text in (files or {}).items():
            path = Path(folder) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")
        if git:
            _git(repo, "init", "-q")
            _commits(repo, 1)
        yield repo


def run(repo: Path, *args: str, env: dict | None = None) -> tuple[int, str]:
    """Run the fake repository's own tests/_runner.py; (exit code, everything it printed)."""

    done = subprocess.run([sys.executable, str(repo / "tests" / "_runner.py"), *args], capture_output=True,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})}, timeout=300)
    return done.returncode, done.stdout.decode("utf-8", errors="replace") + done.stderr.decode(
        "utf-8", errors="replace")


def _marks(log: Path) -> list[list[str]]:
    """The marks of the hooks, one list per process."""

    return [part.read_text(encoding="utf-8").split() for part in sorted(log.parent.glob(log.name + ".*"))]


TWO_FILES = {"test_a.py": "def test_one():\n    pass\n", "test_b.py": "def test_two():\n    pass\n"}


# ------------------------------------------------------------ T26: label, serial_every, run_folders, hooks


def test_the_label_names_the_record_in_the_git_folder_of_the_clone():
    with fake_repo(TWO_FILES, 'dict(label="fake-program")') as repo:
        code, out = run(repo, "--serial")
        assert code == 0, out
        record = Path(repo, _git(repo, "rev-parse", "--git-path", "fake-program-serial-run.json"))
        assert record.is_file(), out
        assert _git(repo, "rev-parse", "HEAD") in record.read_text(encoding="utf-8")
        assert not Path(repo, _git(repo, "rev-parse", "--git-path", "ogr-coreblock-serial-run.json")).exists()


def test_without_a_label_nothing_is_recorded_and_the_run_says_so():
    with fake_repo(TWO_FILES) as repo:
        code, out = run(repo)
        assert code == 0, out
        assert "parallel: no label is given, so the serial run every 100 commits is not tracked" in out, out
        assert not list(Path(repo, ".git").glob("*serial-run.json")), out


def test_serial_every_moves_when_the_serial_run_is_due():
    for every, due_after in ((2, 2), (100, None)):
        with fake_repo(TWO_FILES, f'dict(label="fake", serial_every={every})') as repo:
            run(repo, "--serial")  # recorded at the first commit
            _commits(repo, 1)
            _, out = run(repo)
            assert f"parallel: 1 commits since the last serial run (serial every {every})" in out, out
            _commits(repo, 1)
            _, out = run(repo)
            if due_after == 2:
                assert f"serial: 2 commits since the last serial run (one every {every})" in out, out
            else:
                assert f"parallel: 2 commits since the last serial run (serial every {every})" in out, out


RUN_FOLDER_TEST = """
    import os
    from pathlib import Path

    def test_the_folder_is_new():
        # new: nothing in it but what the tests of this run wrote (one process may run both files)
        folder = Path(os.environ["FAKE_CACHE_DIR"])
        assert folder.is_dir() and {{p.name for p in folder.iterdir()}} <= {{"a.txt", "b.txt"}}, folder
        (folder / "{name}.txt").write_text("x")
        print("cache folder:", folder)
        assert os.environ["OGR_SETTINGS_DIR"] != str(folder)
    """


def test_each_run_folder_is_new_for_each_process_and_removed_at_the_end():
    tests = {"test_a.py": RUN_FOLDER_TEST.format(name="a"), "test_b.py": RUN_FOLDER_TEST.format(name="b")}
    with fake_repo(tests, 'dict(label="fake", run_folders={"FAKE_CACHE_DIR": "cache"})') as repo:
        for mode in ("--serial", "--parallel"):
            code, out = run(repo, mode)
            assert code == 0 and "Passed: 2  Failed: 0" in out, out
            folders = {line.split("cache folder:", 1)[1].strip() for line in out.splitlines()
                       if "cache folder:" in line}
            assert len(folders) == (1 if mode == "--serial" else 2), out
            assert not any(Path(f).exists() for f in folders), folders
    with fake_repo(tests, 'dict(label="fake")') as repo:  # not asked: not given
        code, out = run(repo, "--serial")
        assert code == 1 and "KeyError: 'FAKE_CACHE_DIR'" in out, out


def test_the_hooks_are_called_in_every_process_that_runs_tests():
    with fake_repo(TWO_FILES, 'dict(label="fake", hooks=HOOKS)') as repo, \
            tempfile.TemporaryDirectory() as logs:
        log = Path(logs) / "marks"
        code, out = run(repo, "--serial", env={"OGR_FAKE_MARKS": str(log)})
        assert code == 0, out
        assert _marks(log) == [["before_run", "before_file", "before_file", "after_run"]], _marks(log)
        for part in log.parent.glob(log.name + ".*"):
            part.unlink()
        code, out = run(repo, "--parallel", env={"OGR_FAKE_MARKS": str(log)})
        assert code == 0, out
        marks = sorted(_marks(log))
        # the two test processes, and the process that started them, which runs no test
        assert marks == [["after_run"], ["before_run", "before_file", "after_run"],
                         ["before_run", "before_file", "after_run"]], marks
    with fake_repo(TWO_FILES, 'dict(label="fake")') as repo, tempfile.TemporaryDirectory() as logs:
        log = Path(logs) / "marks"
        code, out = run(repo, "--serial", env={"OGR_FAKE_MARKS": str(log)})
        assert code == 0 and _marks(log) == [], out  # no hooks given: none called


def test_an_unknown_key_of_the_configuration_is_a_mistake_of_the_caller():
    from ogr_coreblock.testing import runner

    for call in (lambda: runner.cli(ROOT / "tests", ["--serial"], lables="x"),
                 lambda: runner.main(ROOT / "tests", lables="x")):
        try:
            call()
        except TypeError as error:
            assert "lables" in str(error), error
        else:
            raise AssertionError("an unknown key was accepted")


def test_main_runs_a_suite_for_a_test_that_drives_one():
    from ogr_coreblock.testing import runner

    with fake_repo(TWO_FILES, 'dict(label="fake")') as repo:
        done = subprocess.run(
            [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
             "from ogr_coreblock.testing import runner; "
             "sys.exit(runner.main(sys.argv[2], serial=True, label='fake'))", str(ROOT), str(repo / "tests")],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Passed: 2  Failed: 0  Skipped: 0" in done.stdout, done.stdout
    assert runner.main.__doc__ and runner.cli.__doc__


# ------------------------------------------------------------ T27: own, shared, pinned (RF-36, RF-37)

FAKE_CORE = {"core/fake_core/__init__.py": '__version__ = "0.1.0"\n'}
OWN = {"repo/fake_prog/__init__.py": "\n"}
ONE_TEST = {"test_a.py": "def test_one():\n    pass\n"}
CHECKED = ('dict(label="fake", own=("fake_prog",), shared=("fake_core",), '
           'pinned={{"fake_core": runner.pinned_from_pyproject(_TESTS.parent / "pyproject.toml", "fake-core")}})')


def _pyproject(pin: str) -> dict[str, str]:
    return {"repo/pyproject.toml": f'[project]\nname = "fake"\ndependencies = ["numpy", "{pin}"]\n'}


def _with_core(repo: Path) -> dict:
    core = repo.parent / "core"
    _git(core, "init", "-q")
    _git(core, "add", ".")
    _git(core, "commit", "-q", "-m", "core")
    return {"PYTHONPATH": str(core)}


def test_the_run_names_its_tree_and_its_shared_core():
    files = {**FAKE_CORE, **OWN, **_pyproject("fake-core @ git+https://example.invalid/core@v0.1.0")}
    with fake_repo(ONE_TEST, CHECKED.replace("{{", "{").replace("}}", "}"), files) as repo:
        env = _with_core(repo)
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "files")
        code, out = run(repo, "--serial", env=env)
        head, core_head = _git(repo, "rev-parse", "--short=12", "HEAD"), _git(repo.parent / "core", "rev-parse",
                                                                                 "--short=12", "HEAD")
    assert code == 0 and "Passed: 1  Failed: 0" in out, out
    lines = out.splitlines()
    assert lines[0] == f"tree: {repo.resolve()} @ {head}  (1 own package)", out
    assert lines[1] == f"shared: fake_core 0.1.0  {(repo.parent / 'core' / 'fake_core').resolve()}  @ {core_head}", out


def test_a_shared_core_at_another_version_is_refused_before_any_test():
    files = {**FAKE_CORE, **OWN, **_pyproject("fake-core==0.2.0")}
    with fake_repo(ONE_TEST, CHECKED.replace("{{", "{").replace("}}", "}"), files) as repo:
        code, out = run(repo, "--serial", env=_with_core(repo))
    assert code == 2, out
    assert "Passed:" not in out and "ok   " not in out, out
    assert "fake_core is 0.1.0, but this repository pins 0.2.0" in out, out
    assert "--dev-core" in out, out  # how to go on


def test_a_shared_core_not_pinned_is_refused():
    files = {**FAKE_CORE, **OWN, **_pyproject("fake-core>=0.1")}  # a range is no pin
    with fake_repo(ONE_TEST, CHECKED.replace("{{", "{").replace("}}", "}"), files) as repo:
        code, out = run(repo, "--serial", env=_with_core(repo))
    assert code == 2 and "Passed:" not in out, out
    assert "fake_core: this repository pins no version of it" in out, out


def test_an_own_package_outside_the_repository_is_refused():
    files = {**FAKE_CORE, "elsewhere/fake_prog/__init__.py": "\n",
             **_pyproject("fake-core @ git+https://example.invalid/core@0.1.0")}
    with fake_repo(ONE_TEST, CHECKED.replace("{{", "{").replace("}}", "}"), files) as repo:
        env = _with_core(repo)
        env["PYTHONPATH"] += os.pathsep + str(repo.parent / "elsewhere")
        code, out = run(repo, "--parallel", env=env)
    assert code == 2 and "Passed:" not in out, out
    assert f"fake_prog resolves to {(repo.parent / 'elsewhere' / 'fake_prog').resolve()}, outside {repo.resolve()}" \
        in out, out
    with fake_repo(ONE_TEST, 'dict(own=("no_such_package",))') as repo:
        code, out = run(repo, "--serial")
    assert code == 2 and "no_such_package cannot be found" in out, out


def test_the_pin_is_read_from_a_tag_or_an_exact_version_only():
    from ogr_coreblock.testing.runner import pinned_from_pyproject

    cases = {
        "ogr-coreblock @ git+https://github.com/x/OGR-CoreBlock@v0.1.0": "0.1.0",
        "ogr-coreblock @ git+https://github.com/x/OGR-CoreBlock@0.2.3": "0.2.3",
        "ogr-coreblock[gui] @ git+https://github.com/x/OGR-CoreBlock@v1.0.0": "1.0.0",
        "OGR_CoreBlock==0.4.1": "0.4.1",
        "ogr-coreblock>=0.1": None,
        "ogr-coreblock": None,
        "numpy==1.26.0": None,  # another distribution
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "pyproject.toml"
        for requirement, expected in cases.items():
            path.write_text(f'[project]\nname = "p"\ndependencies = ["{requirement}"]\n', encoding="utf-8")
            assert pinned_from_pyproject(path, "ogr-coreblock") == expected, (requirement, expected)
        assert pinned_from_pyproject(Path(tmp) / "missing.toml", "ogr-coreblock") is None


# ------------------------------------------------------------ T28: --dev-core (RF-38)

INNER_RUN = '''
    import os
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    def test_a_run_started_inside_accepts_the_core_too():
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "test_inner.py").write_text("def test_inner():\\n    pass\\n")
            done = subprocess.run([sys.executable, str(Path(__file__).with_name("_runner.py")), "--tests", folder,
                                   "--serial"], capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0, done.stdout + done.stderr
        assert "DEV CORE" in done.stdout and "Passed: 1  Failed: 0" in done.stdout, done.stdout
    '''


def test_dev_core_accepts_another_version_and_says_so_before_and_after_the_totals():
    files = {**FAKE_CORE, **OWN, **_pyproject("fake-core==0.2.0")}
    with fake_repo({**ONE_TEST, "test_inner.py": INNER_RUN}, CHECKED.replace("{{", "{").replace("}}", "}"),
                   files) as repo:
        env = _with_core(repo)
        _git(repo, "add", ".")
        _git(repo, "commit", "-q", "-m", "files")
        for mode in ("--serial", "--parallel"):
            code, out = run(repo, mode, "--dev-core", env=env)
            assert code == 0 and "Passed: 2  Failed: 0" in out, out
            note = "DEV CORE — fake_core 0.1.0 runs in place of the pinned 0.2.0; not evidence of a version"
            lines = out.splitlines()
            where = [i for i, line in enumerate(lines) if line == note]
            first_test = min(i for i, line in enumerate(lines) if line.startswith("ok   "))
            totals = next(i for i, line in enumerate(lines) if line.startswith("Passed: "))
            assert len(where) == 2 and where[0] < first_test and where[1] > totals, out
        code, out = run(repo, "--serial", env=env)  # without it, refused as before
        assert code == 2, out


def test_dev_core_without_a_shared_core_has_nothing_to_accept():
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "test_a.py").write_text("def test_one():\n    pass\n", encoding="utf-8")
        done = subprocess.run([sys.executable, str(ROOT / "tests" / "_runner.py"), "--tests", folder, "--serial",
                               "--dev-core"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "--dev-core: this repository shares no package, so there is nothing to accept" in done.stdout, done.stdout
    assert "DEV CORE —" not in done.stdout, done.stdout
