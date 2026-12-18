"""No statement of the program may hide behind a comment, and the page loaders must restore what the pages save.

Python ends a line at the first ``#``, so ``a = 1  # note;b = 2`` never runs ``b = 2``. That is how the suction page lost
"Sistem akışkanı" when a project was opened (the call sat behind a comment on a long ``;``-joined line). Neither test needs a
window, so they also run where Tk is missing.
"""
from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
SOURCE_FOLDERS = ("core", "engineering", "i18n", "repositories", "services", "tools", "ui")
# "; name(" , "; name =" , "; self.name(" : a statement that follows a semicolon inside a comment
HIDDEN_STATEMENT = re.compile(r";\s*[A-Za-z_][\w.\[\]'\"]*\s*(\(|=(?!=))")


def source_files() -> list[Path]:
    return sorted(path for folder in SOURCE_FOLDERS for path in (APP / folder).rglob("*.py") if "__pycache__" not in path.parts)


def hidden_statements(text: str) -> list[tuple[int, str]]:
    """Comments that follow code on the same line and contain what looks like a further statement after a semicolon."""
    found = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type != tokenize.COMMENT:
            continue
        if token.line[: token.start[1]].strip() and HIDDEN_STATEMENT.search(token.string):
            found.append((token.start[0], token.string[:100]))
    return found


def test_the_detector_finds_a_statement_swallowed_by_a_comment() -> None:
    swallowed = "x = 1  # a note;self.restore(state)\n"
    assert hidden_statements(swallowed) == [(1, "# a note;self.restore(state)")]
    assert hidden_statements("x = 1;self.restore(state)  # a note\n") == []   # the comment after the code is harmless
    assert hidden_statements("# a note; names are kept\nx = 1\n") == []     # a comment line of its own is prose
    assert hidden_statements("x = 1  # same as before; see the table\n") == []


def test_no_comment_in_the_program_swallows_code() -> None:
    problems = []
    for path in source_files():
        for line, comment in hidden_statements(path.read_text(encoding="utf-8")):
            problems.append(f"{path.relative_to(APP)}:{line}: {comment}")
    assert problems == [], "\n".join(problems)


@pytest.mark.parametrize("page", ["suction_npsh_page", "discharge_head_loss_page"])
def test_the_page_restores_its_warning_fluid_when_a_project_is_opened(page: str) -> None:
    """``export_state`` saves the page's "Sistem akışkanı"; ``load_state`` must put it back (by the syntax tree, so a comment
    that swallows the call cannot hide from it)."""
    tree = ast.parse((APP / "ui" / "pages" / f"{page}.py").read_text(encoding="utf-8"))
    methods = {node.name: node for cls in ast.walk(tree) if isinstance(cls, ast.ClassDef) for node in cls.body
               if isinstance(node, ast.FunctionDef)}
    saves = any(isinstance(node, ast.Constant) and node.value == "warning_fluid" for node in ast.walk(methods["export_state"]))
    assert saves, "the page no longer saves its warning fluid"
    restores = [node for node in ast.walk(methods["load_state"])
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "_set_warning_fluid"]
    assert restores, "load_state never calls _set_warning_fluid"


def test_the_suction_page_saves_only_inputs_never_whether_a_result_exists() -> None:
    """A saved 'result exists' flag is wrong the moment the project is opened (results are cleared) and nothing reads it."""
    text = (APP / "ui" / "pages" / "suction_npsh_page.py").read_text(encoding="utf-8")
    assert "hydraulic_valid" not in text and "enpy_valid" not in text
