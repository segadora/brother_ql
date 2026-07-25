"""Tests for the label rendering and printing logic in printer.py.

Rendering is exercised against the real `brother_ql` library (it's cheap,
pure computation). Only the network send is faked, since that's the one
part that would otherwise talk to a real printer.
"""
from __future__ import annotations

import pytest

from .helpers import const, printer

MODEL = "QL-800"


# ---------------------------------------------------------------------------
# Small pure helpers
# ---------------------------------------------------------------------------


def test_get_label_known_size() -> None:
    label = printer._get_label("62")
    assert label.identifier == "62"


def test_get_label_unknown_size_raises() -> None:
    with pytest.raises(printer.BrotherQLPrintError, match="Unknown label size"):
        printer._get_label("does-not-exist")


def test_get_font_file_known() -> None:
    assert printer._get_font_file("sans_bold") == const.FONT_FILES["sans_bold"]


def test_get_font_file_unknown_raises() -> None:
    with pytest.raises(printer.BrotherQLPrintError, match="Unknown font"):
        printer._get_font_file("comic-sans")


@pytest.mark.parametrize(
    "font_size, margin, expected",
    [(90, 10, 9), (100, 50, 50), (200, 0, 0)],
)
def test_scale_margin(font_size: int, margin: int, expected: int) -> None:
    assert printer._scale_margin(font_size, margin) == expected


# ---------------------------------------------------------------------------
# Image rendering
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("label_size", ["62", "62red", "29x90", "d24"])
@pytest.mark.parametrize("orientation", ["standard", "rotated"])
@pytest.mark.parametrize("font", list(const.FONT_FILES))
def test_create_label_image_renders_for_every_combination(
    label_size: str, orientation: str, font: str
) -> None:
    label = printer._get_label(label_size)
    image = printer._create_label_image(
        "Hello æøå\nSecond line", label, 60, 10, "center", orientation, font
    )
    assert image.width > 0
    assert image.height > 0


def test_create_label_image_keeps_blank_lines_visible() -> None:
    label = printer._get_label("62")
    with_blank = printer._create_label_image(
        "one\n\ntwo", label, 60, 10, "center", "standard", "sans"
    )
    without_blank = printer._create_label_image(
        "one\ntwo", label, 60, 10, "center", "standard", "sans"
    )
    # The blank middle line should still take up vertical space on an
    # endless label, so the rendered image should be taller.
    assert with_blank.height > without_blank.height


# ---------------------------------------------------------------------------
# print_text (network layer faked)
# ---------------------------------------------------------------------------


class _FakeSend:
    def __init__(self, outcome: str = "ok") -> None:
        self.calls: list[dict] = []
        self.outcome = outcome

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        return {"outcome": self.outcome}


def test_print_text_sends_one_label_per_copy(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_send = _FakeSend()
    monkeypatch.setattr(printer, "send", fake_send)

    printer.print_text(
        host="192.0.2.1",
        port=9100,
        model=MODEL,
        label_size="62",
        text="Hello",
        font_size=60,
        label_count=3,
    )

    assert len(fake_send.calls) == 3
    assert all(
        call["printer_identifier"] == "tcp://192.0.2.1:9100" for call in fake_send.calls
    )


def test_print_text_unknown_label_size_never_sends(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _fail_if_called(**_kwargs):
        raise AssertionError("send() should not be called when rendering fails")

    monkeypatch.setattr(printer, "send", _fail_if_called)

    with pytest.raises(printer.BrotherQLPrintError, match="Unknown label size"):
        printer.print_text(
            host="192.0.2.1",
            port=9100,
            model=MODEL,
            label_size="does-not-exist",
            text="Hello",
            font_size=60,
        )


def test_print_text_unknown_font_never_sends(monkeypatch: pytest.MonkeyPatch) -> None:
    def _fail_if_called(**_kwargs):
        raise AssertionError("send() should not be called when rendering fails")

    monkeypatch.setattr(printer, "send", _fail_if_called)

    with pytest.raises(printer.BrotherQLPrintError, match="Unknown font"):
        printer.print_text(
            host="192.0.2.1",
            port=9100,
            model=MODEL,
            label_size="62",
            text="Hello",
            font_size=60,
            font="comic-sans",
        )


def test_print_text_raises_on_printer_error_outcome(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(printer, "send", _FakeSend(outcome="error"))

    with pytest.raises(printer.BrotherQLPrintError, match="Printer reported an error"):
        printer.print_text(
            host="192.0.2.1",
            port=9100,
            model=MODEL,
            label_size="62",
            text="Hello",
            font_size=60,
        )


def test_print_text_wraps_connection_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise_oserror(**_kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(printer, "send", _raise_oserror)

    with pytest.raises(printer.BrotherQLPrintError, match="Could not connect"):
        printer.print_text(
            host="192.0.2.1",
            port=9100,
            model=MODEL,
            label_size="62",
            text="Hello",
            font_size=60,
        )
