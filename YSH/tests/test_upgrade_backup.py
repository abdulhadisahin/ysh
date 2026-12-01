import sqlite3
from contextlib import closing

from database.base_database import BaseDatabase
from database.library_database import LibraryDatabase
from database.project_database import ProjectDatabase


def _library_at_version(path, version):
    """Build a real library, then step it back to an older version number (data stays valid)."""
    LibraryDatabase(path).initialize()
    with closing(sqlite3.connect(path)) as c:
        c.execute("UPDATE schema_version SET version=?", (version,))
        c.commit()
    return path


def test_older_library_is_retired_to_backups_and_replaced_by_a_new_one(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    path.parent.mkdir()
    _library_at_version(path, 14)
    with closing(sqlite3.connect(path)) as c:
        c.execute("INSERT INTO materials(id,name,designation,standard,yield_strength_mpa,roughness_mm,description,source,"
                  "is_system,created_at,modified_at) VALUES('m1','Eski','Eski','',190,0.015,'','user',0,'t','t')")
        c.commit()
    LibraryDatabase(path).initialize()
    backups = list((tmp_path / "backups").glob("libraries-v14-*.db"))
    assert len(backups) == 1
    with closing(sqlite3.connect(backups[0])) as old, closing(sqlite3.connect(path)) as new:
        assert old.execute("SELECT version FROM schema_version").fetchone()[0] == 14
        assert old.execute("SELECT name FROM materials").fetchone()[0] == "Eski"
        assert new.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION
        assert new.execute("SELECT count(*) FROM materials").fetchone()[0] == 0
        assert new.execute("SELECT count(*) FROM fluids").fetchone()[0] > 0


def test_unversioned_legacy_library_is_retired_too(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    path.parent.mkdir()
    with closing(sqlite3.connect(path)) as c:
        c.execute("CREATE TABLE materials (id TEXT)")
        c.execute("INSERT INTO materials VALUES ('x')")
        c.commit()
    LibraryDatabase(path).initialize()
    assert len(list((tmp_path / "backups").glob("libraries-v0-*.db"))) == 1
    with closing(sqlite3.connect(path)) as new:
        assert new.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION


def test_current_or_new_or_empty_library_is_not_retired(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    LibraryDatabase(path).initialize()          # new file
    LibraryDatabase(path).initialize()          # already current
    empty = tmp_path / "data" / "empty.db"
    sqlite3.connect(empty).close()
    LibraryDatabase(empty).initialize()         # empty file is simply filled
    assert not (tmp_path / "backups").exists()


def test_newer_library_is_rejected_and_left_in_place(tmp_path):
    path = tmp_path / "data" / "libraries.db"
    path.parent.mkdir()
    _library_at_version(path, LibraryDatabase.SCHEMA_VERSION + 1)
    try:
        LibraryDatabase(path).initialize()
    except Exception as error:
        assert "Unsupported schema version" in str(error.__cause__ or error)
    else:
        raise AssertionError("a newer library must be rejected")
    assert not (tmp_path / "backups").exists()
    with closing(sqlite3.connect(path)) as c:
        assert c.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION + 1


class _Tiny(BaseDatabase):
    SCHEMA_VERSION = 2

    def create_schema(self, connection):
        connection.execute("UPDATE schema_version SET version=2")


def test_only_the_newest_backups_are_kept(tmp_path):
    import database.base_database as base
    path = tmp_path / "data" / "tiny.db"
    path.parent.mkdir()
    original = base.datetime
    try:
        for number in range(8):
            with closing(sqlite3.connect(path)) as c:
                c.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
                c.execute("DELETE FROM schema_version")
                c.execute("INSERT INTO schema_version VALUES (1)")
                c.commit()

            class Fake(original):  # distinct names: pretend each run happened at a different second
                @classmethod
                def now(cls, tz=None, number=number):
                    return original(2026, 12, 1, 9, 0, number)
            base.datetime = Fake
            _Tiny(path).initialize()
    finally:
        base.datetime = original
    assert len(list((tmp_path / "backups").glob("tiny-v*.db"))) == 5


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
