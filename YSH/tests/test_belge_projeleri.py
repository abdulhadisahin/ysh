"""The two document projects: typed values, what the engines give for them, and the backup / command-line guards (no window needed)."""
from __future__ import annotations

import sys

import pytest

from tools import belge_projeleri as belge
from engineering.assumptions import DEFAULT_ASSUMPTIONS, EXCEL_ASSUMPTIONS
from tools.belge_projeleri import PROJECTS, backup_projects, compare, engine_values, loss_selection, number, total_k, write_report

PURIFIER, TRANSFER = PROJECTS


def test_sigma_k_is_what_the_document_adds_up() -> None:
    assert total_k(PURIFIER.suction.counts) == pytest.approx(103.2)
    assert total_k(PURIFIER.discharge.counts) == pytest.approx(103.2)
    assert total_k(TRANSFER.suction.counts) == pytest.approx(40.05)  # the 10-T count reproduces the document's h_l 17,428
    assert total_k(TRANSFER.discharge.counts) == pytest.approx(113.95)


def test_the_four_components_are_the_factory_ones_in_the_documents_order() -> None:
    assert [key for key, _ in loss_selection((1, 2, 3, 4))] == ["butterfly_valve", "elbow_90", "elbow_45", "tee"]


def test_projects_are_named_in_turkish_and_differ() -> None:
    assert len({project.name for project in PROJECTS}) == 2
    for project in PROJECTS:
        assert project.name.startswith("Belge - ") and "ü" in PURIFIER.name + TRANSFER.name
        assert "F-76" in project.description and "316L" in project.description


def test_the_local_loss_of_the_transfer_suction_line_is_the_documents_to_the_fourth_digit() -> None:
    # the documents were worked with the workbook method (6400, g = 9,81); the program default (exact SI) is 0,35 % lower
    values = engine_values(TRANSFER, EXCEL_ASSUMPTIONS)["Emme"]
    assert values["hl"] == pytest.approx(17.4289, abs=5e-5)  # document: 17,428
    default = engine_values(TRANSFER)["Emme"]
    assert default["hl"] == pytest.approx(17.4289 * DEFAULT_ASSUMPTIONS.local_loss_coefficient / 6400, abs=5e-5)


def test_the_small_flow_tables_are_reproduced_by_the_engine() -> None:
    purifier = engine_values(PURIFIER, EXCEL_ASSUMPTIONS)
    assert purifier["Emme"]["h"] == pytest.approx(0.67, abs=0.005)
    assert purifier["Basma"]["h"] == pytest.approx(0.29, abs=0.005)
    assert purifier["Basma"]["Hs"] == pytest.approx(35.29, abs=0.005)
    assert purifier["Basma"]["P"] == pytest.approx(2.93, abs=0.005)


def test_the_transfer_tables_are_close_and_below_the_documents_because_of_the_friction_factor() -> None:
    transfer = engine_values(TRANSFER, EXCEL_ASSUMPTIONS)
    assert transfer["Basma"]["f"] == pytest.approx(0.01554, abs=5e-5)  # exact Colebrook-White; the document reads 0,017 / 0,02 off the Moody chart
    assert transfer["Basma"]["h"] == pytest.approx(58.72, abs=0.01)
    assert transfer["Basma"]["Hs"] == pytest.approx(75.72, abs=0.01)
    assert transfer["Basma"]["P"] == pytest.approx(6.165, abs=0.002)
    assert transfer["Emme"]["h"] == pytest.approx(18.76, abs=0.01)
    assert transfer["Emme"]["ENPYM"] == pytest.approx(-10.331, abs=0.002)  # g = 9,81 as in the workbook
    for project in PROJECTS:  # "similar": every value the document prints for a line is within 4 %
        for line in (project.suction, project.discharge):
            for key, printed in line.printed.items():
                assert engine_values(project, EXCEL_ASSUMPTIONS)[line.label][key] == pytest.approx(printed, rel=0.04), (project.name, line.label, key)


def test_a_page_that_shows_something_else_than_the_engine_is_reported() -> None:
    engine = engine_values(PURIFIER)
    shown = {label: dict(values, roughness=0.015) for label, values in engine.items()}
    assert compare(engine, shown) == []
    shown["Basma"]["h"] += 0.01
    del shown["Emme"]["Re"]
    shown["Emme"]["roughness"] = 0.045
    findings = compare(engine, shown)
    assert any("Basma: h" in text for text in findings)
    assert any("Emme: sayfada Re yok" in text for text in findings)
    assert any("pürüzlülük" in text for text in findings)


def test_number_accepts_comma_and_dot() -> None:
    assert number("264,65") == number("264.65") == 264.65


def test_backup_copies_the_database_and_its_journal_files(tmp_path) -> None:
    source = tmp_path / "data" / "projects.db"
    source.parent.mkdir()
    source.write_bytes(b"x" * 100)
    (source.parent / "projects.db-wal").write_bytes(b"w" * 10)
    copied = backup_projects(source, tmp_path / "yedek")
    assert copied.read_bytes() == b"x" * 100
    assert (tmp_path / "yedek" / "projects.db-wal").read_bytes() == b"w" * 10
    assert source.read_bytes() == b"x" * 100  # the original is only read


def test_backup_stops_when_there_is_nothing_to_copy(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        backup_projects(tmp_path / "yok" / "projects.db", tmp_path / "yedek")
    assert not (tmp_path / "yedek").exists()


@pytest.mark.parametrize("arguments", [["--gercek"], ["--veri", "x", "--gercek"], []])
def test_the_real_data_needs_a_backup_folder_and_one_mode(monkeypatch, arguments) -> None:
    monkeypatch.setattr(sys, "argv", ["belge_projeleri.py", *arguments])
    ran = []
    monkeypatch.setattr(belge, "run", lambda *args: ran.append(args))
    with pytest.raises(SystemExit):
        belge.main()
    assert ran == []  # nothing was started, so nothing was deleted


def test_the_report_is_written_into_an_output_folder_that_does_not_exist_yet(tmp_path, capsys) -> None:
    """The first copy run ended with exit code 3 because the report folder was never created."""
    state = {"mod": "KOPYA", "removed": ["a"], "projects": [], "boxes": [], "dialogs": [], "logs": [], "errors": [], "notes": []}
    out = tmp_path / "yeni" / "rapor"
    assert write_report(out, state) == 0
    assert "SILINEN PROJELER (1): a" in (out / "belge_projeleri_raporu.txt").read_text(encoding="utf-8")
    state["errors"] = ["bir hata"]
    assert write_report(out, state) == 1
