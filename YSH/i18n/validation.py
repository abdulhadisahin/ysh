"""Render semantic validation issues through the active YSH translator."""

from __future__ import annotations

from engineering.validation import ValidationIssue
from i18n.translator import Translator


def render_validation_issue(issue: ValidationIssue, translator: Translator | object) -> str:
    """Resolve one issue using the language active when presentation occurs."""
    translate = getattr(translator, "translate")
    if issue.code == "dependency_required":
        return translate("validation.suction_loss_required")
    key = f"validation.{issue.code}"
    arguments = {name: _shown(value, translator) for name, value in (issue.params or {}).items()}
    if issue.field_key is not None:
        arguments["field_name"] = translate(issue.field_key)
    return translate(key, **arguments)


def _shown(value: object, translator: Translator | object) -> object:
    """A number parameter as the person reads it: short, with the decimal comma when the language is Turkish."""
    if isinstance(value, float):
        text = f"{value:g}"
        return text.replace(".", ",") if getattr(translator, "language", None) == "tr" else text
    return value
