# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""What the test suites of the Block repositories share (spec 001, RF-32 to RF-45).

OGR-CoreBlock, OGR SupraBlock and OGR InfraBlock run their tests with one runner and check the
rules of the suite with one set of functions, so that three copies cannot drift apart:

- ``rule9``: no versioned file names the company of the reference program or its programs
  (rule 9 of ``AGENTS.md``), with the one list of names, assembled from fragments;
- ``header``: every Python file and every YAML file of the continuous integration starts with the
  licence and the copyright of the suite (rule 4).

Standard library only, and no Qt, VTK or ``ogr_ui`` (RF-35): a repository installed without the
``[gui]`` extra imports this subpackage the same. Importing it imports none of its modules.
"""
