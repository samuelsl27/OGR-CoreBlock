# Tests

The suite's own runner (`tests/_runner.py`, spec 001); no pytest. The logic
lives in `tests/_suite.py`.

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes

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
  the file is a failure.
- Every process runs with Qt off screen, the preferences of `ogr_ui` in a
  temporary folder of its own, the windows of each test destroyed before the
  next, and every modal dialog failing instead of waiting.
- A test restores what it changes (AGENTS.md, rule 5).
