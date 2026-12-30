"""The approved workbook example: the calculators give the workbook's results, and the tool only adds a project."""
from __future__ import annotations

from pathlib import Path

import pytest

from engineering.assumptions import EXCEL_ASSUMPTIONS
from engineering.pipe_design.calculator import PipeDesignCalculator
from engineering.pipe_design.models import PipeDiameterInput, WallThicknessInput
from tools import excel_projesi as tool
from tools.belge_projeleri import engine_values, number


def shown_values() -> dict[str, float]:
    pipe = {key: number(value) for key, value in tool.PIPE.items()}
    calculator = PipeDesignCalculator()
    engine = engine_values(tool.PUMPS, EXCEL_ASSUMPTIONS)
    discharge, suction = engine["Basma"], engine["Emme"]
    required = number(tool.FUEL_M3) / number(tool.TARGET_HOURS)
    return {
        "Gerekli iç çap [mm]": calculator.calculate_diameter(PipeDiameterInput(pipe["q"], pipe["v"])).diameter_mm,
        "Minimum et kalınlığı [mm]": calculator.calculate_wall_thickness(WallThicknessInput(
            pipe["da"], pipe["pc"], pipe["rp"], pipe["sf"], pipe["wf"], pipe["c"], True, pipe["r"])).final_wall_thickness_mm,
        "12 saatte boşaltma debisi [m³/h]": required, "%115 debi [m³/h]": 1.15 * required,
        "Basma yerel kayıp [m]": discharge["hl"], "Basma sürtünme kaybı [m]": discharge["hbs"], "Basma toplam kayıp [m]": discharge["h"],
        "Hs [m]": discharge["Hs"], "Basınç [bar]": discharge["P"], "Emme toplam kayıp [m]": suction["h"], "ENPY [m]": suction["ENPYM"],
    }


def test_the_calculators_reproduce_the_approved_workbook() -> None:
    assert tool.differences(shown_values()) == []


def test_a_wrong_or_missing_value_is_reported() -> None:
    values = shown_values()
    values["Hs [m]"] += 1.0
    del values["ENPY [m]"]
    assert len(tool.differences(values)) == 2


def test_the_tool_never_deletes_a_project() -> None:
    assert ".delete(" not in Path(tool.__file__).read_text(encoding="utf-8")


def test_a_lost_project_makes_the_report_fail() -> None:
    result = {"name": "x", "saved": True, "shown": {}, "excel": [], "failed": [], "reopen": []}
    state = {"boxes": [], "errors": [], "logs": [], "notes": []}
    assert tool.report_lines(result, ["a"], ["a", "x"], state)[1] == 0
    assert tool.report_lines(result, ["a", "b"], ["a", "x"], state)[1] == 1


@pytest.mark.parametrize("arguments", (["--gercek"], []))
def test_real_data_needs_a_backup_folder(arguments, monkeypatch) -> None:
    monkeypatch.setattr("sys.argv", ["excel_projesi.py", *arguments])
    with pytest.raises(SystemExit):
        tool.main()
