# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Spec 001: the continuous integration (RF-18, RF-19, RF-24, RF-53); spec 017: the [mcp] extra (R18).

The workflow is read as text (PyYAML is not a dependency): what it must say
is checked line by line, so a matrix cut to save minutes, a lost trigger or
a core job that quietly installs the extra fails here, before the push.
"""

from __future__ import annotations

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "tests.yml"


def _jobs(text: str) -> dict[str, str]:
    """The text of each job, by name (the keys indented two spaces under ``jobs:``)."""

    body = text.split("\njobs:\n", 1)[1]
    jobs, name = {}, None
    for line in body.splitlines():
        if line.startswith("  ") and not line.startswith("   ") and line.rstrip().endswith(":"):
            name = line.strip()[:-1]
            jobs[name] = ""
        elif name is not None:
            jobs[name] += line + "\n"
    return jobs


def test_it_runs_on_push_to_main_on_pull_requests_and_on_version_tags():
    text = WORKFLOW.read_text(encoding="utf-8")
    on = text.split("\non:\n", 1)[1].split("\njobs:\n", 1)[0]
    assert "  push:\n    branches: [main]\n" in on, on
    assert '    tags: ["v*"]\n' in on, on
    assert "  pull_request:\n" in on, on
    # RF-53 (change of 2026-12-16): by hand, with the box that asks for macOS too, off unless ticked
    assert "  workflow_dispatch:\n    inputs:\n      macos:\n" in on, on
    macos = on.split("      macos:\n", 1)[1]
    assert "        type: boolean\n" in macos and "        default: false\n" in macos, macos


def test_the_suite_job_covers_linux_and_windows_with_three_pythons():
    suite = _jobs(WORKFLOW.read_text(encoding="utf-8"))["suite"]
    assert "        os: [ubuntu-latest, windows-latest]\n" in suite, suite
    assert '        python: ["3.11", "3.12", "3.13"]\n' in suite, suite
    assert "macos" not in suite, suite  # RF-18 changed on 2026-12-16: macOS only by hand (RF-53)
    assert "fail-fast: false" in suite, suite
    # spec 017 (R18): the suite tests the three parts of the automation, so it installs [mcp] too
    assert 'python -m pip install -e ".[gui,mcp]"' in suite, suite
    assert "QT_QPA_PLATFORM: offscreen" in suite, suite
    assert "python tests/_runner.py --parallel --skip-timed" in suite, suite


def test_macos_runs_only_when_asked_by_hand():
    """RF-53 (change of 2026-12-16): the slowest job, often left without a machine, runs only when the
    workflow is started by hand with the box ticked: for a version of a program that ships an installer."""

    jobs = _jobs(WORKFLOW.read_text(encoding="utf-8"))
    macos = jobs["macos"]
    assert "    if: github.event_name == 'workflow_dispatch' && inputs.macos\n" in macos, macos
    assert "    runs-on: macos-15\n" in macos, macos
    assert 'python-version: "3.12"' in macos, macos
    assert 'python -m pip install -e ".[gui,mcp]"' in macos, macos
    assert "QT_QPA_PLATFORM: offscreen" in macos, macos
    assert "python tests/_runner.py --parallel --skip-timed" in macos, macos
    assert [name for name, text in jobs.items() if "macos" in text] == ["macos"], list(jobs)


def test_the_core_job_installs_without_the_extra_and_runs_the_suite():
    core = _jobs(WORKFLOW.read_text(encoding="utf-8"))["core"]
    assert 'python-version: "3.11"' in core, core
    assert "python -m pip install .\n" in core, core  # not editable, no extra
    assert "[gui" not in core and "mcp]" not in core, core
    assert "python tests/_runner.py --parallel --skip-timed" in core, core


def test_a_version_tag_must_match_the_version_of_the_package():
    core = _jobs(WORKFLOW.read_text(encoding="utf-8"))["core"]
    assert "if: startsWith(github.ref, 'refs/tags/v')" in core, core
    assert "GITHUB_REF_NAME" in core and "ogr_coreblock.__version__" in core, core


def test_the_mcp_extra_is_the_range_of_the_two_programs():
    # spec 017, plan: the SDK of MCP only in its extra, within the range OGR SupraBlock and OGR InfraBlock pin;
    # below 2.4 since 2026-12-19, because 2.4.0 drops the titles of the input schemas and changes the contract
    text = (WORKFLOW.parent.parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert 'mcp = ["mcp>=2.1,<2.4"]' in text, text
    dependencies = text.split("dependencies = [", 1)[1].split("]", 1)[0]
    assert "mcp" not in dependencies, dependencies
