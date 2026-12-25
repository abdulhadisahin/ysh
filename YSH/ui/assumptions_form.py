"""What the Hesap Kabulleri window shows and checks; no Tk, so it is tested without a window.

The window edits a copy: nothing reaches the project until ``parsed()`` is handed to the main window. Three assumptions are typed
numbers (dot or comma): gravity, the wanted ENPY safety margin and the CuNi10Fe allowable stress. The head-loss method is one of the
two ``LOSS_*`` choices. ``None`` coefficients mean the typed gravity cannot be used yet, and the window then shows a dash.
"""
from __future__ import annotations

from dataclasses import fields

from engineering.assumptions import (
    DEFAULT_ASSUMPTIONS,
    EXCEL_ASSUMPTIONS,
    LOSS_EXCEL,
    LOSS_METHODS,
    LOSS_SI,
    CalculationAssumptions,
)
from engineering.input_parsing import parse_engineering_float
from engineering.validation import ValidationError, ValidationIssue
from ui.formatting import format_input_number, format_user_number

GRAVITY = "gravity"
NPSH_MARGIN = "npsh_margin"
CUNI_STRESS = "cuni_stress"
NUMBER_ROWS = (GRAVITY, NPSH_MARGIN, CUNI_STRESS)
# row -> (field of CalculationAssumptions, field key naming the row in messages)
ROW_FIELDS = {GRAVITY: ("gravity_m_s2", "assumption.gravity"),
              NPSH_MARGIN: ("npsh_margin_m", "assumption.npsh_margin"),
              CUNI_STRESS: ("cuni_stress_mpa", "assumption.cuni_stress")}
GRAVITY_FIELD_KEY = ROW_FIELDS[GRAVITY][1]


def _shown(value: float) -> str:
    """A number as typed into an entry: 68 not 68,0; the decimal comma otherwise."""
    return format_input_number(int(value) if float(value).is_integer() else value)


class AssumptionsForm:
    """The window's state: the typed numbers, the chosen method, and how they compare with the project's saved set."""

    __slots__ = ("start", "texts", "method")

    def __init__(self, assumptions: CalculationAssumptions) -> None:
        self.start = assumptions
        self.texts = {row: _shown(getattr(assumptions, name)) for row, (name, _key) in ROW_FIELDS.items()}
        self.method = assumptions.loss_method

    # -- edits ---------------------------------------------------------------------------------------------------
    def edit(self, row: str, text: str) -> None:
        if row not in ROW_FIELDS:
            raise ValueError(f"Unknown row: {row!r}")
        self.texts[row] = text

    def reset_row(self, row: str) -> None:
        self.texts[row] = _shown(getattr(DEFAULT_ASSUMPTIONS, ROW_FIELDS[row][0]))

    def choose_method(self, method: str) -> None:
        if method not in LOSS_METHODS:
            raise ValueError(f"Unknown loss method: {method!r}")
        self.method = method

    def use_workbook(self) -> None:
        """The values of the Excel workbook the program was checked against: g 9,81 and Cl 6400 (the other rows stay as they are)."""
        self.texts[GRAVITY] = _shown(EXCEL_ASSUMPTIONS.gravity_m_s2)
        self.method = EXCEL_ASSUMPTIONS.loss_method

    def reset_all(self) -> None:
        for row in NUMBER_ROWS:
            self.reset_row(row)
        self.method = DEFAULT_ASSUMPTIONS.loss_method

    # -- reading -------------------------------------------------------------------------------------------------
    def _number(self, row: str) -> float:
        value = parse_engineering_float(self.texts[row], field_name=ROW_FIELDS[row][1], field_key=ROW_FIELDS[row][1])
        assert value is not None
        return value

    def parsed(self) -> CalculationAssumptions:
        """The assumptions the window now describes; a ValidationError says which entry is wrong."""
        return CalculationAssumptions(
            **{ROW_FIELDS[row][0]: self._number(row) for row in NUMBER_ROWS}, loss_method=self.method)

    def row_problem(self, row: str) -> ValidationIssue | None:
        """What is wrong with one typed number, or None. Each row is checked on its own against its limits."""
        try:
            number = self._number(row)
            CalculationAssumptions(**{ROW_FIELDS[row][0]: number})
        except ValidationError as error:
            return error.issue
        return None

    def problem(self) -> ValidationIssue | None:
        """The first problem of the entries (rows in window order), or None when they can be applied."""
        for row in NUMBER_ROWS:
            issue = self.row_problem(row)
            if issue is not None:
                return issue
        return None

    def row_is_default(self, row: str) -> bool:
        """True while the typed number is the default one; unreadable text is not."""
        try:
            return self._number(row) == getattr(DEFAULT_ASSUMPTIONS, ROW_FIELDS[row][0])
        except ValidationError:
            return False

    def is_workbook(self) -> bool:
        try:
            used = self.parsed()
        except ValidationError:
            return False
        return used.gravity_m_s2 == EXCEL_ASSUMPTIONS.gravity_m_s2 and used.loss_method == EXCEL_ASSUMPTIONS.loss_method

    def is_default(self) -> bool:
        try:
            return self.parsed() == DEFAULT_ASSUMPTIONS
        except ValidationError:
            return False

    def changed(self) -> bool:
        """Whether Tamam would change the project. Unreadable text counts as changed (Tamam then refuses it)."""
        try:
            return self.parsed() != self.start
        except ValidationError:
            return True

    def coefficients(self, method: str) -> tuple[float, float] | None:
        """Cl and Cf the method would give with the typed gravity; None when the gravity cannot be used."""
        try:
            if method == LOSS_EXCEL:  # the workbook's numbers do not depend on g
                used = CalculationAssumptions(loss_method=method)
            else:
                used = CalculationAssumptions(gravity_m_s2=self._number(GRAVITY), loss_method=method)
        except ValidationError:
            return None
        return used.local_loss_coefficient, used.pipe_loss_coefficient


def coefficient_text(coefficients: tuple[float, float] | None) -> tuple[str, str]:
    """Cl and Cf as shown on screen (Turkish grouping, two decimals); dashes when there are none."""
    if coefficients is None:
        return "—", "—"
    return format_user_number(coefficients[0]), format_user_number(coefficients[1])


assert {name for name, _key in ROW_FIELDS.values()} <= {f.name for f in fields(CalculationAssumptions)}
__all__ = ["AssumptionsForm", "NUMBER_ROWS", "ROW_FIELDS", "GRAVITY", "NPSH_MARGIN", "CUNI_STRESS", "GRAVITY_FIELD_KEY",
           "LOSS_EXCEL", "LOSS_SI", "coefficient_text"]
