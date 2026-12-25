"""What the Hesap Kabulleri window shows and checks; no Tk, so it is tested without a window.

The window edits a copy: nothing reaches the project until ``parsed()`` is handed to the main window. The gravity is
typed text (dot or comma); the head-loss method is one of the two ``LOSS_*`` choices. ``None`` coefficients mean the typed
gravity cannot be used yet, and the window then shows a dash instead of a number.
"""
from __future__ import annotations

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

GRAVITY_FIELD_KEY = "assumption.gravity"


class AssumptionsForm:
    """The window's state: typed gravity, chosen method, and how they compare with the project's saved set."""

    __slots__ = ("start", "gravity_text", "method")

    def __init__(self, assumptions: CalculationAssumptions) -> None:
        self.start = assumptions
        self.gravity_text = format_input_number(assumptions.gravity_m_s2)
        self.method = assumptions.loss_method

    # -- edits ---------------------------------------------------------------------------------------------------
    def edit_gravity(self, text: str) -> None:
        self.gravity_text = text

    def choose_method(self, method: str) -> None:
        if method not in LOSS_METHODS:
            raise ValueError(f"Unknown loss method: {method!r}")
        self.method = method

    def reset_gravity(self) -> None:
        self.gravity_text = format_input_number(DEFAULT_ASSUMPTIONS.gravity_m_s2)

    def use_workbook(self) -> None:
        """The values of the Excel workbook the program was checked against: g 9,81 and Cl 6400."""
        self.gravity_text = format_input_number(EXCEL_ASSUMPTIONS.gravity_m_s2)
        self.method = EXCEL_ASSUMPTIONS.loss_method

    def reset_all(self) -> None:
        self.gravity_text = format_input_number(DEFAULT_ASSUMPTIONS.gravity_m_s2)
        self.method = DEFAULT_ASSUMPTIONS.loss_method

    # -- reading -------------------------------------------------------------------------------------------------
    def parsed(self) -> CalculationAssumptions:
        """The assumptions the window now describes; a ValidationError says which entry is wrong."""
        gravity = parse_engineering_float(self.gravity_text, field_name=GRAVITY_FIELD_KEY, field_key=GRAVITY_FIELD_KEY)
        assert gravity is not None
        return CalculationAssumptions(gravity_m_s2=gravity, loss_method=self.method)

    def problem(self) -> ValidationIssue | None:
        """What is wrong with the entries now, or None when they can be applied."""
        try:
            self.parsed()
        except ValidationError as error:
            return error.issue
        return None

    def gravity_is_default(self) -> bool:
        """True while the typed gravity is the standard one; unreadable text is not."""
        try:
            return self.parsed().gravity_m_s2 == DEFAULT_ASSUMPTIONS.gravity_m_s2
        except ValidationError:
            return False

    def is_workbook(self) -> bool:
        try:
            return self.parsed() == EXCEL_ASSUMPTIONS
        except ValidationError:
            return False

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
                gravity = parse_engineering_float(self.gravity_text, field_name=GRAVITY_FIELD_KEY, field_key=GRAVITY_FIELD_KEY)
                assert gravity is not None
                used = CalculationAssumptions(gravity_m_s2=gravity, loss_method=method)
        except ValidationError:
            return None
        return used.local_loss_coefficient, used.pipe_loss_coefficient


def coefficient_text(coefficients: tuple[float, float] | None) -> tuple[str, str]:
    """Cl and Cf as shown on screen (Turkish grouping, two decimals); dashes when there are none."""
    if coefficients is None:
        return "—", "—"
    return format_user_number(coefficients[0]), format_user_number(coefficients[1])


__all__ = ["AssumptionsForm", "GRAVITY_FIELD_KEY", "LOSS_EXCEL", "LOSS_SI", "coefficient_text"]
