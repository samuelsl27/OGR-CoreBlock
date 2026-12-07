# Tests

The runner of `ogr_coreblock.testing` (spec 001), shared with OGR SupraBlock
and OGR InfraBlock; `tests/_runner.py` only says what this repository is
(`own`, `label`) and calls `runner.cli`. No pytest.

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes
    python tests/_runner.py --skip-timed # the timing tests skipped, with their reason

- Test files are `test_<area>.py` with argument-less `test_*` functions, run
  in alphabetical order. A test is skipped by raising `unittest.SkipTest`
  with its reason.
- Interface tests are the files `test_ui_*.py`. Without the `[gui]` extra the
  runner does not load them and reports each of their tests as skipped.
- Parallel by default, one process per file; serial every 100 commits since
  the last green serial run of this clone (recorded in its git folder).
- Tests that measure time are named in their file in
  `TIMED = ("test_…",)`: the runner runs them at the end, in one process with
  nothing else running, in both modes; a name in `TIMED` that is not a test of
  the file is a failure. The continuous integration skips them (`--skip-timed`):
  their times are those of the development PC (spec 001, RF-46).
- Every process runs with Qt off screen, the preferences of `ogr_ui` in a
  temporary folder of its own, the windows of each test destroyed before the
  next, and every modal dialog failing instead of waiting.
- Every run opens with a `tree:` line: the folder this repository's package
  resolves to, which must be this one (the run is refused, code 2, if not).
- A test restores what it changes (AGENTS.md, rule 5).
- Rule 9 and the licence header are checked with `ogr_coreblock.testing.rule9`
  and `ogr_coreblock.testing.header`, the same functions the programs call.
