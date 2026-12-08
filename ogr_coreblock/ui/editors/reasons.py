# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""Why a datum of an editor is refused, in words of the active language (spec 016, RF-2, RF-7, RF-15,
RF-19, RF-21).

The core gives codes and keys, never texts (rule 2 of AGENTS.md): these functions say them with
``tr()``. A code or key without its text here is said by its name, so nothing is ever hidden.
"""

from __future__ import annotations

from ogr_ui.i18n import tr

from ogr_coreblock.orientation import Code


def code_text(code: int) -> str:
    """The reason of a code of the core that an editor can meet."""

    texts = {
        Code.STRENGTH_MODEL_UNKNOWN: tr("Unknown strength model"),
        Code.FRICTION_ANGLE_NOT_FINITE: tr("The friction angle must be a number"),
        Code.FRICTION_ANGLE_OUT_OF_RANGE: tr("The friction angle must be from 0° to less than 90°"),
        Code.COHESION_INVALID: tr("The cohesion must be 0 or greater"),
        Code.TENSILE_STRENGTH_INVALID: tr("The tensile strength must be 0 or greater"),
        Code.JRC_INVALID: tr("JRC must be 0 or greater"),
        Code.JCS_INVALID: tr("JCS must be greater than 0"),
        Code.RESIDUAL_FRICTION_ANGLE_INVALID: tr("The residual friction angle must be from 0° to less than 90°"),
        Code.POWER_A_INVALID: tr("a must be 0 or greater"),
        Code.POWER_B_INVALID: tr("b must be greater than 0"),
        Code.POWER_D_INVALID: tr("d must be 0 or greater"),
        Code.WAVINESS_INVALID: tr("The waviness angle must be from 0° to less than 90°"),
        Code.STRESS_RANGE_INVALID: tr("The range of normal stress must go from a smaller to a larger value"),
        Code.BOLT_TYPE_UNKNOWN: tr("Unknown bolt type"),
        Code.BOLT_PARAMETER_INVALID: tr("A capacity, bond strength or length of the bolt is negative or not a number"),
        Code.BOLT_TABLE_INVALID: tr("The table needs at least two points, with growing distances and no negative value"),
        Code.BOLT_LENGTH_INVALID: tr("The bolt length must be greater than 0"),
        Code.EFFICIENCY_METHOD_UNKNOWN: tr("Unknown efficiency method"),
        Code.FACTOR_INVALID: tr("A partial factor must be a number greater than 0"),
        Code.DISTRIBUTION_UNKNOWN: tr("Unknown distribution"),
        Code.DISTRIBUTION_PARAMETER_NOT_FINITE: tr("Every parameter must be a number"),
        Code.RELATIVE_LIMIT_NEGATIVE: tr("The relative limits must be 0 or greater"),
        Code.STANDARD_DEVIATION_INVALID: tr("The standard deviation must be greater than 0"),
        Code.MEAN_NOT_POSITIVE: tr("This distribution needs a mean greater than 0"),
        Code.TRIANGULAR_MODE_OUTSIDE: tr("The mode of the triangular, 3 × mean − minimum − maximum, falls outside its "
                                         "limits: move the mean or the limits"),
        Code.BETA_MOMENTS_INVALID: tr("No beta distribution has this mean and deviation within its limits: lower the "
                                      "deviation or widen the limits"),
        Code.TRUNCATION_EMPTY: tr("The limits leave no probability of the distribution between them"),
        Code.FISHER_DISPERSION_INVALID: tr("The Fisher dispersion must be a number greater than 0"),
    }
    try:
        code = Code(int(code))
    except ValueError:
        return str(code)
    return texts.get(code, code.name)


def paste_text(reason: str) -> str:
    """Why a pasted line was not taken (RF-7)."""

    texts = {
        "not_numeric": tr("a cell is not a number"),
        "dip_out_of_range": tr("the dip is not from 0° to 90°"),
        "out_of_range": tr("a value is out of its range"),
        "unknown_choice": tr("the property or option is not in the list"),
    }
    return texts.get(reason, reason)


def table_text(reason: str) -> str:
    """Why the table of a user-defined bolt is bad (RF-15)."""

    texts = {
        "too_few_points": tr("The table needs at least two points"),
        "not_finite": tr("Every distance and capacity must be a number"),
        "negative_value": tr("No distance or capacity can be negative"),
        "distances_not_growing": tr("Each distance must be greater than the one before"),
    }
    return texts.get(reason, reason)


def table_file_text(reason: str, line: int | None) -> str:
    """Why a CSV of a user-defined bolt cannot be read (RF-15)."""

    texts = {
        "empty": tr("The file has no rows"),
        "not_numeric": tr("Line %s: a value is not a number"),
        "too_few_columns": tr("Line %s: a distance and a capacity are needed"),
    }
    text = texts.get(reason, reason)
    return text % line if "%s" in text else text


def standard_file_text(reason: str) -> str:
    """Why a file of design standards is refused (spec 009, RF-17)."""

    texts = {
        "not_json": tr("The file is not a file of design standards (it is not JSON)"),
        "unknown_format": tr("The file is not a file of design standards"),
        "newer_version": tr("The file was written by a newer version: update the program"),
        "bad_structure": tr("The file of design standards is damaged"),
        "missing_name": tr("A standard of the file has no name"),
        "unknown_factor": tr("A standard of the file has a partial factor this version does not know"),
        "missing_factor": tr("A standard of the file lacks a partial factor"),
        "invalid_factor": tr("A partial factor of the file is not a number greater than 0"),
    }
    return texts.get(reason, reason)
