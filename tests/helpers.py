"""Loads brother_ql/const.py and printer.py directly from disk.

custom_components/brother_ql/__init__.py imports Home Assistant, which we
don't want as a test dependency for exercising the pure rendering/printing
logic. Importing const.py and printer.py this way (under a synthetic parent
package so their internal `from .const import ...` relative imports resolve)
skips __init__.py entirely.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys
import types

COMPONENT_DIR = (
    pathlib.Path(__file__).resolve().parent.parent
    / "custom_components"
    / "brother_ql"
)

_PACKAGE_NAME = "_brother_ql_under_test"


def _load(name: str) -> types.ModuleType:
    full_name = f"{_PACKAGE_NAME}.{name}"
    if full_name in sys.modules:
        return sys.modules[full_name]

    if _PACKAGE_NAME not in sys.modules:
        package = types.ModuleType(_PACKAGE_NAME)
        package.__path__ = [str(COMPONENT_DIR)]
        sys.modules[_PACKAGE_NAME] = package

    spec = importlib.util.spec_from_file_location(
        full_name, COMPONENT_DIR / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    spec.loader.exec_module(module)
    return module


const = _load("const")
printer = _load("printer")
