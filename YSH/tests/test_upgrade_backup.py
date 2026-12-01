import sqlite3

from database.library_database import LibraryDatabase
from database.project_database import ProjectDatabase


def _library_at_version(path, version):
    """Build a real library, then step it back to an older version number (data stays valid)."""
    LibraryDatabase(path).initialize()
    with sqlite3.connect(path) as c:
        c.execute("UPDATE schema_version SET version=?", (version,))
    return path


def test_old_library_is_backed_up_before_upgrade(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    path.parent.mkdir()
    _library_at_version(path, 14)
    with sqlite3.connect(path) as c:
        c.execute("INSERT INTO materials(id,name,designation,standard,yield_strength_mpa,roughness_mm,description,source,"
                  "is_system,created_at,modified_at) VALUES('m1','AISI 304L','AISI 304L','',190,0.015,'','YSH Version 1 default',1,'t','t')")
    LibraryDatabase(path).initialize()
    backups = list((tmp_path / "backups").glob("libraries-v14-*.db"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as old, sqlite3.connect(path) as new:
        assert old.execute("SELECT version FROM schema_version").fetchone()[0] == 14
        assert old.execute("SELECT yield_strength_mpa FROM materials WHERE name='AISI 304L'").fetchone()[0] == 190
        assert new.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION
        assert new.execute("SELECT yield_strength_mpa FROM materials WHERE name='AISI 304L'").fetchone()[0] == 180


def test_current_or_new_database_is_not_backed_up(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    LibraryDatabase(path).initialize()          # new file
    LibraryDatabase(path).initialize()          # already current
    assert not (tmp_path / "backups").exists()


def test_only_the_newest_backups_are_kept(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    path.parent.mkdir()
    for number in range(8):
        _library_at_version(path, 14)
        database = LibraryDatabase(path)
        database._database_path = path
        # distinct names: pretend each run happened at a different second
        import database.base_database as base
        original = base.datetime
        class Fake(original):
            @classmethod
            def now(cls, tz=None):
                return original(2026, 12, 1, 9, 0, number)
        base.datetime = Fake
        try:
            database.initialize()
        finally:
            base.datetime = original
    assert len(list((tmp_path / "backups").glob("libraries-v*.db"))) == 5


def test_projects_database_backs_up_nothing_when_current(tmp_path):
    path = tmp_path / "data" / "projects.db"
    ProjectDatabase(path).initialize()
    ProjectDatabase(path).initialize()
    assert not (tmp_path / "backups").exists()


def test_log_is_rotating_and_error_handler_installed():
    """app.py needs tkinter to import, so the wiring is checked from its source text."""
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "RotatingFileHandler(" in source and "LOG_MAX_BYTES = 1_000_000" in source
    assert "self._root.report_callback_exception = self._report_callback_exception" in source
    assert "def _report_callback_exception" in source
