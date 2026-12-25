"""A rule finding reads as a sentence with the numbers a person would write: comma, no "…", no raw codes."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from engineering.rule_presentation import finding_text
from i18n.translator import Translator

TR = Translator("tr").translate
EN = Translator("en").translate


def finding(**changes) -> SimpleNamespace:
    record = {"name": "D243 Seawater Velocity Criterion", "status": "OUT_OF_RANGE", "observed_value": 3.4, "unit": "m/s",
              "rule_nature": "RECOMMENDED_MAX", "hard_min": None, "hard_max": None, "recommended_min": None,
              "recommended_max": 3.0, "source_authority": "D243", "source_document": "", "verification": "VERIFIED"} | changes
    return SimpleNamespace(code="engineering.rule.X", rule_record_json=json.dumps(record), upper_bound=record["recommended_max"])


def lines(**changes) -> list[str]:
    return finding_text(finding(**changes), TR).split("\n")


def test_the_headline_says_which_side_and_how_far_instead_of_a_colour_word() -> None:
    assert lines()[0] == "D243 Deniz Suyu Hız Kriteri: değer referans aralığının üstünde."
    assert lines(status="WARNING")[0].endswith("biraz üstünde.")
    assert lines(status="CRITICAL", observed_value=30.0)[0].endswith("çok üstünde.")
    below = lines(status="OUT_OF_RANGE", observed_value=0.2, recommended_min=1.0, recommended_max=3.0)
    assert below[0].endswith("referans aralığının altında.")
    assert lines(status="SOURCE_REQUIRED")[0].endswith("bu kural için kaynak kaydı gerekli.")
    for text in lines():
        assert "Kırmızı" not in text and "Sarı" not in text and "Siyah" not in text


def test_numbers_use_the_decimal_comma_and_no_trailing_zeros() -> None:
    result = lines(observed_value=3.4)
    assert "Kullanılan Değer: 3,4 m/s" in result and "3.4" not in " ".join(result)
    assert "Kullanılan Değer: 8 m/s" in lines(observed_value=8.0)
    assert "Used Value: 3.4 m/s" in finding_text(finding(), EN).split("\n")


@pytest.mark.parametrize("low,high,expected", [(1.0, 6.0, "1 – 6 m/s"), (None, 7.0, "en çok 7 m/s"), (1.5, None, "en az 1,5 m/s")])
def test_the_reference_is_one_phrase_for_a_range_a_maximum_or_a_minimum(low, high, expected) -> None:
    assert f"Referans Aralığı: {expected}" in lines(recommended_min=low, recommended_max=high)


def test_a_rule_without_bounds_has_no_empty_reference_line() -> None:
    assert not any(line.startswith("Referans Aralığı") for line in lines(recommended_min=None, recommended_max=None))


def test_a_hard_limit_is_judged_by_its_hard_bounds() -> None:
    result = lines(rule_nature="HARD_LIMIT", hard_min=2.0, hard_max=5.0, recommended_min=None, recommended_max=None, observed_value=1.0)
    assert result[0].endswith("referans aralığının altında.") and "Referans Aralığı: 2 – 5 m/s" in result


def test_the_source_line_does_not_repeat_itself() -> None:
    assert "Kaynak: D243" in lines(source_document="D243") and "Kaynak: D243 · D243" not in lines(source_document="D243")
    assert "Kaynak: D243 · Yardımcı deniz suyu sistemi hesap belgesi, Tablo 4" in lines(
        source_document="Auxiliary seawater system calculation document, Table 4")


def test_no_raw_rule_code_reaches_the_person() -> None:
    from i18n.catalog_text import catalog_text
    note = catalog_text(TR, "Internal criterion; not a classification HARD_LIMIT. Does not prevent calculation.")
    assert "HARD_LIMIT" not in note and "sert sınırı değildir" in note
