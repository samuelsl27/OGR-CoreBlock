# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Test runner of OGR-CoreBlock: discovers tests/test_*.py, runs them, reports.

No pytest (AGENTS.md). Spec 001: in parallel by default, one process per
test file. The logic lives in ``tests/_suite.py``.

    python tests/_runner.py              # serial or parallel, as due
    python tests/_runner.py --serial     # one process, one test after another
    python tests/_runner.py --parallel   # parallel even if a serial run is due
    python tests/_runner.py -j 8         # parallel with 8 processes
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _suite  # noqa: E402  (beside this file)


def _options(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the OGR-CoreBlock test suite (spec 001).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--serial", action="store_true", help="one process, one test after another")
    mode.add_argument("--parallel", action="store_true", help="parallel even if a serial run is due")
    mode.add_argument("-j", "--jobs", type=int, metavar="N", help="parallel with N processes")
    parser.add_argument("--tests", type=Path, default=Path(__file__).resolve().parent,
                        help="the folder of the test files (the runner's own tests use a fake one)")
    parser.add_argument("--worker", type=Path, nargs="+", help=argparse.SUPPRESS)  # files, for the parallel run
    parser.add_argument("--phase", choices=(_suite.ALL, _suite.NORMAL, _suite.TIMED), default=_suite.ALL,
                        help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    if options.jobs is not None and options.jobs < 1:
        parser.error("-j needs at least 1")
    return options


def main(argv: list[str] | None = None) -> int:
    options = _options(argv)
    if options.worker is not None:
        return _suite.worker([path.resolve() for path in options.worker], options.phase)
    out = sys.stdout
    out.reconfigure(encoding="utf-8", errors="replace")
    tests = options.tests.resolve()
    files = _suite.suite_files(tests)
    asked = "serial" if options.serial else "parallel" if (options.parallel or options.jobs) else None
    git_ok, commits = _suite.commits_since(tests)
    mode = _suite.decide_mode(asked, git_ok, commits)
    print(mode.reason, file=out, flush=True)
    began = time.perf_counter()
    runnable, skipped, reason = _suite.split_interface_files(files)
    timed, count, problems = _suite.timing_tests(runnable)  # RF-29–RF-31
    note = f"{count} timing tests at the end, on their own" if count else ""
    if note:
        print(note, file=out, flush=True)
    if mode.serial:
        label = "serial"
        result = _suite.run_serial(runnable, out, timed)
        if not result.failed and result.passed + result.skipped:  # RF-11: only a whole green run counts
            _suite.write_record(tests, result.durations)
    else:
        logical = os.cpu_count() or 1
        free = None if options.jobs else _suite.cpu_free_share()
        workers = _suite.worker_count(logical, free, len(runnable), options.jobs)
        label = _suite.workers_text(workers, logical, free, options.jobs)
        print(label, file=out, flush=True)
        result = _suite.ParallelRun(runnable, workers, out, _suite.read_record(tests).get("durations", {}),
                                    timed).run()
        _suite.save_durations(tests, result.durations)
    for name, trace in problems:
        result.add(_suite.FAIL, name, trace, out)
    _suite.skip_files(skipped, reason, result, out)  # RF-16
    if note:
        label = f"{label}; {note}"
    return result.summary(out, label, time.perf_counter() - began)


if __name__ == "__main__":
    raise SystemExit(main())
