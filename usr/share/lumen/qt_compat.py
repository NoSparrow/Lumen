"""Qt bindings: PyQt6 from the distribution or PySide6 (e.g. from pip).

Set LUMEN_QT=pyqt6 or LUMEN_QT=pyside6 to force one of them.
"""

import os

_order = ["pyqt6", "pyside6"]
_forced = os.environ.get("LUMEN_QT", "").strip().lower()
if _forced in _order:
    _order.remove(_forced)
    _order.insert(0, _forced)

QT_API = None
_errors = []

for _api in _order:
    try:
        if _api == "pyside6":
            from PySide6 import QtCore, QtGui, QtWidgets
        else:
            from PyQt6 import QtCore, QtGui, QtWidgets
        QT_API = _api
        break
    except ImportError as e:
        _errors.append(f"{_api}: {e}")

if QT_API is None:
    raise ImportError(
        "Lumen needs PyQt6 or PySide6.\n"
        "  Debian / Ubuntu / Linux Mint:  sudo apt install python3-pyqt6\n  "
        + "\n  ".join(_errors)
    )

QT_VERSION = tuple(int(x) for x in QtCore.qVersion().split(".")[:3])

__all__ = ["QtCore", "QtGui", "QtWidgets", "QT_API", "QT_VERSION"]
