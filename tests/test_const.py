"""Regression guard: every configured font must actually exist on disk."""
from .helpers import COMPONENT_DIR, const


def test_font_files_exist_on_disk() -> None:
    for font_id, filename in const.FONT_FILES.items():
        path = COMPONENT_DIR / "fonts" / filename
        assert path.is_file(), f"font '{font_id}' points to missing file {path}"


def test_default_font_is_a_valid_choice() -> None:
    assert const.DEFAULT_FONT in const.FONT_FILES
