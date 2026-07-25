"""Rendering and printing logic for the Brother QL Label Printer integration.

This module is synchronous (it performs blocking network I/O via the
``brother_ql`` package) and must always be called from a Home Assistant
executor job, never from the event loop.
"""
from __future__ import annotations

import logging
import os

from PIL import Image, ImageDraw, ImageFont
from brother_ql import BrotherQLRaster, create_label
from brother_ql.backends.helpers import send
from brother_ql.labels import ALL_LABELS, Color, FormFactor, Label

from .const import (
    DEFAULT_ALIGN,
    DEFAULT_CUT,
    DEFAULT_FONT,
    DEFAULT_LABEL_COUNT,
    DEFAULT_MARGIN,
    DEFAULT_ORIENTATION,
    DEFAULT_THRESHOLD,
    FONT_FILES,
)

_LOGGER = logging.getLogger(__name__)

FONT_DIR = os.path.join(os.path.dirname(__file__), "fonts")


class BrotherQLPrintError(Exception):
    """Raised when a label could not be rendered or printed."""


def _get_label(label_size: str) -> Label:
    for label in ALL_LABELS:
        if label.identifier == label_size:
            return label
    raise BrotherQLPrintError(f"Unknown label size '{label_size}'")


def _scale_margin(font_size: int, margin: int) -> int:
    return int(font_size * margin / 100.0)


def _canvas_size(label: Label, orientation: str) -> tuple[int, int]:
    width, height = label.dots_printable
    if height > width:
        width, height = height, width
    if orientation == "rotated":
        height, width = width, height
    return width, height


def _measure_text(text: str, font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    probe = Image.new("L", (20, 20), "white")
    left, top, right, bottom = ImageDraw.Draw(probe).multiline_textbbox(
        (0, 0), text, font=font
    )
    return right - left, bottom - top


def _get_font_file(font: str) -> str:
    try:
        return FONT_FILES[font]
    except KeyError:
        raise BrotherQLPrintError(f"Unknown font '{font}'") from None


def _create_label_image(
    text: str,
    label: Label,
    font_size: int,
    margin: int,
    align: str,
    orientation: str,
    font: str,
) -> Image.Image:
    font_file = ImageFont.truetype(os.path.join(FONT_DIR, _get_font_file(font)), font_size)

    # Empty lines are dropped by Pillow's bounding-box calculation; keep them
    # as visible blank lines instead.
    lines = [line if line else " " for line in text.splitlines()] or [" "]
    text = "\n".join(lines)

    margin_scaled = _scale_margin(font_size, margin)
    width, height = _canvas_size(label, orientation)
    text_width, text_height = _measure_text(text, font_file)

    if label.form_factor == FormFactor.ENDLESS:
        if orientation == "standard":
            height = text_height + 2 * margin_scaled
        else:
            width = text_width + 2 * margin_scaled

    if orientation == "standard":
        vertical_offset = (
            (height - text_height) // 2
            if label.form_factor in (FormFactor.DIE_CUT, FormFactor.ROUND_DIE_CUT)
            else margin_scaled
        )
        horizontal_offset = max((width - text_width) // 2, 0)
    else:
        vertical_offset = (height - text_height) // 2
        horizontal_offset = (
            max((width - text_width) // 2, 0)
            if label.form_factor in (FormFactor.DIE_CUT, FormFactor.ROUND_DIE_CUT)
            else margin_scaled
        )
    vertical_offset = max(int(vertical_offset), 0)
    horizontal_offset = max(int(horizontal_offset), 0)

    width, height = max(int(width), 1), max(int(height), 1)
    fill_color = (255, 0, 0) if label.color == Color.BLACK_RED_WHITE else (0, 0, 0)

    image = Image.new("RGB", (width, height), "white")
    ImageDraw.Draw(image).multiline_text(
        (horizontal_offset, vertical_offset), text, fill_color, font=font_file, align=align
    )
    return image


def print_text(
    host: str,
    port: int,
    model: str,
    label_size: str,
    text: str,
    font_size: int,
    margin: int = DEFAULT_MARGIN,
    align: str = DEFAULT_ALIGN,
    orientation: str = DEFAULT_ORIENTATION,
    threshold: int = DEFAULT_THRESHOLD,
    label_count: int = DEFAULT_LABEL_COUNT,
    cut: bool = DEFAULT_CUT,
    font: str = DEFAULT_FONT,
) -> None:
    """Render text and print it on the given Brother QL printer. Blocking."""
    try:
        label = _get_label(label_size)
        image = _create_label_image(
            text, label, font_size, margin, align, orientation, font
        )

        if label.form_factor == FormFactor.ENDLESS:
            rotate: int | str = 0 if orientation == "standard" else 90
        else:
            rotate = "auto"

        qlr = BrotherQLRaster(model)
        qlr.exception_on_warning = True
        create_label(
            qlr,
            image,
            label_size,
            red=label.color == Color.BLACK_RED_WHITE,
            threshold=threshold,
            cut=cut,
            rotate=rotate,
        )
    except BrotherQLPrintError:
        raise
    except Exception as err:  # noqa: BLE001 - surfaced to the user as a service error
        raise BrotherQLPrintError(f"Could not render the label: {err}") from err

    try:
        for copy_number in range(1, max(label_count, 1) + 1):
            _LOGGER.debug(
                "Sending label %d/%d (%d bytes) to %s:%s",
                copy_number,
                label_count,
                len(qlr.data),
                host,
                port,
            )
            status = send(
                instructions=qlr.data,
                printer_identifier=f"tcp://{host}:{port}",
                backend_identifier="network",
                blocking=True,
            )
            if status.get("outcome") == "error":
                raise BrotherQLPrintError(f"Printer reported an error: {status}")
    except BrotherQLPrintError:
        raise
    except OSError as err:
        raise BrotherQLPrintError(
            f"Could not connect to printer at {host}:{port}: {err}"
        ) from err
