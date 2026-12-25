"""The history and the report name the calculation model in Turkish; the stored key does not change."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from engineering.snapshots.model_text import MODEL_KEYS, model_version_text
from i18n.translator import Translator


@pytest.mark.parametrize("language", ["tr", "en"])
def test_every_known_model_key_has_a_readable_name_without_a_code(language):
    tr = Translator(language).translate
    for key in MODEL_KEYS:
        text = model_version_text(tr, key)
        assert text and text != key and not re.search(r"[A-Z]{3,}_[A-Z0-9_]+", text), (key, text)


def test_an_unknown_or_fire_version_is_shown_as_stored():
    tr = Translator("tr").translate
    assert model_version_text(tr, "fire.foam.workflow.v1") == "fire.foam.workflow.v1"
    assert model_version_text(tr, "SOMETHING_ELSE_9") == "SOMETHING_ELSE_9"


def test_the_builders_only_produce_keys_that_have_a_name():
    source = Path(__file__).resolve().parents[1].joinpath("engineering", "snapshots", "builders.py").read_text(encoding="utf-8")
    used = set(re.findall(r"'([A-Z][A-Z0-9_]+_\d+)'", source))
    assert used and used <= set(MODEL_KEYS), used - set(MODEL_KEYS)
