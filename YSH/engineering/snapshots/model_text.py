"""Readable name of the calculation model a record was made with.

The stored model version (PIPE_LEGACY_1, ENPY_SINGLE_SOURCE_1 ...) is an internal key and stays in the record unchanged;
the history and the Word report show the Turkish name instead.
"""
from __future__ import annotations

from collections.abc import Callable

MODEL_KEYS = ("PIPE_LEGACY_1", "PIPE_V2_CONFIGURED_1", "HYDRAULIC_COEFFICIENTS_1", "SUCTION_HYDRAULICS_1",
              "ENPY_SINGLE_SOURCE_1", "TRANSFER_VOLUME_TIME_1", "TRANSFER_OLS_VESSEL_REFERENCE_1")


def model_version_text(translate: Callable[..., str], version: object) -> str:
    """Name of the model for a known key; any other value (a fire workflow version, an older record) is shown as stored."""
    code = str(version)
    return translate("calculation.model." + code) if code in MODEL_KEYS else code
