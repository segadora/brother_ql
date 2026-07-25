"""Constants for the Brother QL Label Printer integration."""

DOMAIN = "brother_ql"

CONF_MODEL = "model"
CONF_LABEL_SIZE = "label_size"

DEFAULT_PORT = 9100
DEFAULT_LABEL_SIZE = "62"

SERVICE_PRINT_TEXT = "print_text"

ATTR_DEVICE_ID = "device_id"
ATTR_TEXT = "text"
ATTR_FONT = "font"
ATTR_FONT_SIZE = "font_size"
ATTR_ALIGN = "align"
ATTR_ORIENTATION = "orientation"
ATTR_MARGIN = "margin"
ATTR_THRESHOLD = "threshold"
ATTR_LABEL_COUNT = "label_count"
ATTR_CUT = "cut"

DEFAULT_FONT_SIZE = 90
DEFAULT_MARGIN = 10
DEFAULT_THRESHOLD = 70
DEFAULT_ALIGN = "center"
DEFAULT_ORIENTATION = "standard"
DEFAULT_LABEL_COUNT = 1
DEFAULT_CUT = True

# Maps a font identifier (used in the print_text action) to the bundled
# TrueType file. All fonts are DejaVu family, covered by the single license
# in fonts/LICENSE.txt.
FONT_FILES = {
    "sans": "DejaVuSans.ttf",
    "sans_bold": "DejaVuSans-Bold.ttf",
    "serif": "DejaVuSerif.ttf",
    "serif_bold": "DejaVuSerif-Bold.ttf",
    "mono": "DejaVuSansMono.ttf",
    "mono_bold": "DejaVuSansMono-Bold.ttf",
}

DEFAULT_FONT = "sans_bold"
