"""Lumen entry point."""

import os
import sys

from version import VERSION

USAGE = """Usage: lumen [--terminal] [--version] [--help]

Monitor brightness, night light and keyboard backlight control.

Environment variables:
  LUMEN_QT=pyqt6|pyside6               force the Qt bindings
  LUMEN_THEME=system|dark|light|native  window theme (native = Qt defaults)
  LUMEN_DEBUG=1                        print backend and theme information
"""


def main():
    if "--version" in sys.argv[1:]:
        print(f"Lumen {VERSION}")
        return 0
    if {"--help", "-h"} & set(sys.argv[1:]):
        print(USAGE)
        return 0

    from qt_compat import QT_API, QT_VERSION, QtGui, QtWidgets
    from theme import apply_theme
    from gui import LumenWindow
    from monitors import get_monitors

    monitors = get_monitors()
    if not monitors:
        print("[ERROR] No monitors found (Lumen needs an X11 session with xrandr).")
        return 1

    # argv[0] becomes the X11 WM_CLASS instance, so the window matches lumen.desktop.
    app = QtWidgets.QApplication(["lumen"] + sys.argv[1:])
    app.setApplicationName("Lumen")
    app.setApplicationVersion(VERSION)
    app.setDesktopFileName("lumen")
    app.setWindowIcon(QtGui.QIcon.fromTheme("lumen"))
    theme = apply_theme(app)

    if os.environ.get("LUMEN_DEBUG"):
        print(f"[DEBUG] Lumen {VERSION}, {QT_API}, Qt {'.'.join(map(str, QT_VERSION))}, "
              f"Python {sys.version.split()[0]}")
        print(f"[DEBUG] Theme: {theme}")

    window = LumenWindow(monitors)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
