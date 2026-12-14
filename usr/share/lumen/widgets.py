"""Custom widgets: Cinnamon-style switch and colour temperature slider.
"""

from qt_compat import QtCore, QtGui, QtWidgets
from nightlight import TEMP_MIN, TEMP_MAX, temperature_to_hex

Qt = QtCore.Qt
Role = QtGui.QPalette.ColorRole


def _is_dark(palette):
    return palette.color(Role.Window).lightness() < 128


class ToggleSwitch(QtWidgets.QAbstractButton):
    """On/off switch (a checkable button)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Fixed, QtWidgets.QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QtCore.QSize(50, 26)

    def paintEvent(self, event):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        dark = _is_dark(pal)
        on = self.isChecked()

        r = QtCore.QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = r.height() / 2

        if on:
            track = QtGui.QColor(pal.color(Role.Highlight))
            knob = QtGui.QColor("#26262b" if dark else "#ffffff")
        else:
            track = QtGui.QColor("#4a4a50" if dark else "#c8c8c8")
            knob = QtGui.QColor("#bebec0" if dark else "#ffffff")
        if not self.isEnabled():
            track.setAlphaF(0.4)
            knob.setAlphaF(0.6)

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, radius, radius)

        d = r.height() - 6
        x = r.right() - 3 - d if on else r.left() + 3
        p.setBrush(knob)
        p.drawEllipse(QtCore.QRectF(x, r.top() + 3, d, d))

        if on:   # check mark on the left
            pen = QtGui.QPen(QtGui.QColor("#ffffff"), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            cx, cy = r.left() + radius, r.center().y()
            path = QtGui.QPainterPath(QtCore.QPointF(cx - 4, cy))
            path.lineTo(cx - 1, cy + 3)
            path.lineTo(cx + 4, cy - 3)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)
        p.end()


def make_temperature_slider():
    """Left = 6500 K (white), right = 1700 K (warm), as in Linux Mint."""
    s = QtWidgets.QSlider(Qt.Orientation.Horizontal)
    s.setRange(TEMP_MIN, TEMP_MAX)
    s.setSingleStep(50)
    s.setPageStep(500)
    s.setInvertedAppearance(True)
    s.setInvertedControls(True)

    # Gradient built from the real colours of these temperatures
    temps = [6500, 5500, 4500, 3500, 2700, 2000, 1700]
    stops = ", ".join(
        f"stop:{(TEMP_MAX - t) / (TEMP_MAX - TEMP_MIN):.3f} {temperature_to_hex(t)}" for t in temps
    )
    pal = QtWidgets.QApplication.palette()
    handle_bg = pal.color(Role.Window).name()
    handle_border = pal.color(Role.WindowText).name()
    s.setStyleSheet(f"""
        QSlider::groove:horizontal {{
            height: 8px; border-radius: 4px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, {stops});
        }}
        QSlider::groove:horizontal:disabled {{ background: #77777b; }}
        QSlider::handle:horizontal {{
            background: {handle_bg}; border: 2px solid {handle_border};
            width: 14px; height: 14px; margin: -5px 0; border-radius: 9px;
        }}
    """)
    return s
