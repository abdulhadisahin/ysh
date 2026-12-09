"""Header-command sizing and distinct library-icon contracts."""

from pathlib import Path

from ui.assets import action_icon_fit_mode, action_icon_path


ROOT = Path(__file__).resolve().parents[1]


def test_library_commands_resolve_to_four_distinct_approved_paths() -> None:
    paths = {
        "library_materials": action_icon_path("library_materials"),
        "library_fluids": action_icon_path("library_fluids"),
        "library_engineering_constants": action_icon_path("library_engineering_constants"),
        "library_standards": action_icon_path("library_standards"),
    }
    assert None not in paths.values()
    assert len(set(paths.values())) == 4
    assert all(path.is_file() for path in paths.values() if path is not None)
    assert paths["library_materials"].name == "boru_malzemeleri.png"
    assert paths["library_fluids"].name == "akiskanlar.png"
    assert paths["library_engineering_constants"].name == "muhendislik_sabitleri.png"
    assert paths["library_standards"].name == "standartlar.png"
    assert all(action_icon_fit_mode(name) == "canvas" for name in paths)


def test_header_uses_distinct_library_keys_and_larger_fixed_command_surface() -> None:
    source = (ROOT / "ui/main_window.py").read_text(encoding="utf-8")
    for name in (
        "library_materials", "library_fluids",
        "library_engineering_constants", "library_standards",
    ):
        assert f'icon_name="{name}"' in source
    factory = source.split("def _create_header_button", 1)[1].split("def _add_header_logo", 1)[0]
    # One shared size for all nine toolbar icons (same asset geometry), ~10 % larger.
    assert "icon_size=TOOLBAR_ICON_SIZE" in factory
    assert "square_size=TOOLBAR_SQUARE_SIZE" in factory
    assert "TOOLBAR_ICON_SIZE = 86" in source
    assert "TOOLBAR_SQUARE_SIZE = 90" in source


def test_toolbar_icons_are_nine_files_with_one_canvas_and_distinct_paths() -> None:
    from PIL import Image

    from ui.assets import TOOLBAR_ICON_FILENAMES, TOOLBAR_ICON_FIT_MODE

    paths = [action_icon_path(name) for name in TOOLBAR_ICON_FILENAMES]
    assert len(paths) == 9 and None not in paths
    assert len({path for path in paths}) == 9
    assert all(path.is_file() for path in paths)
    assert all(action_icon_fit_mode(name) == TOOLBAR_ICON_FIT_MODE == "canvas"
               for name in TOOLBAR_ICON_FILENAMES)
    sizes = {Image.open(path).size for path in paths}
    assert len(sizes) == 1, "equal canvases keep every plate and label on one baseline"


def test_loader_cache_identity_keeps_path_and_fit_mode_separate() -> None:
    source = (ROOT / "ui/widgets/asset_loader.py").read_text(encoding="utf-8")
    assert "str(path.resolve())" in source
    assert "fit_mode, alpha_threshold, padding_percent" in source
