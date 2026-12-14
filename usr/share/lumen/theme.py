"""Window theme that matches the desktop.

PySide6 from pip ships Qt 6.8+, whose GTK platform theme reads the GTK colours.
PyQt6 in Ubuntu 24.04 / Linux Mint 22 uses Qt 6.4, which does not, so the window
would be light on a dark desktop. Lumen therefore reads the desktop theme with
gsettings and applies the Fusion style with a matching (Mint-Y) palette.

LUMEN_THEME=system (default) | dark | light | native (leave Qt defaults)
"""

import os
import subprocess

from qt_compat import QtGui, QtWidgets

QPalette = QtGui.QPalette
QColor = QtGui.QColor
Role = QPalette.ColorRole
Group = QPalette.ColorGroup


# Accent colours of the Mint-Y / Mint-L variants (approximate)
ACCENTS = {
    "aqua":   "#1f9ede",
    "blue":   "#0c75de",
    "brown":  "#aa876a",
    "grey":   "#70737a",
    "orange": "#ff7139",
    "pink":   "#e54980",
    "purple": "#8c5dd9",
    "red":    "#e82127",
    "sand":   "#c8ac69",
    "teal":   "#199ca8",
}
MINT_DEFAULT_ACCENT = "#35a854"   # "Mint-Y" without a colour suffix
GENERIC_ACCENT = "#3584e4"        # Adwaita and others


def _gsettings(schema, key):
    try:
        out = subprocess.run(
            ["gsettings", "get", schema, key],
            capture_output=True, text=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if out.returncode != 0:
        return ""
    return out.stdout.strip().strip("'\"")


def detect_desktop_theme():
    """Returns dict: gtk_theme, dark (bool), accent (hex), font (str or None)."""
    gtk_theme = (
        os.environ.get("GTK_THEME", "").split(":")[0]
        or _gsettings("org.cinnamon.desktop.interface", "gtk-theme")
        or _gsettings("org.gnome.desktop.interface", "gtk-theme")
        or _gsettings("org.mate.interface", "gtk-theme")
    )
    scheme = (
        _gsettings("org.x.apps.portal", "color-scheme")
        or _gsettings("org.gnome.desktop.interface", "color-scheme")
    )
    dark = "dark" in gtk_theme.lower() or "dark" in scheme.lower()

    name = gtk_theme.lower()
    accent = GENERIC_ACCENT
    if name.startswith("mint-"):
        accent = MINT_DEFAULT_ACCENT
        for suffix, color in ACCENTS.items():
            if name.endswith("-" + suffix):
                accent = color
                break

    font = (
        _gsettings("org.cinnamon.desktop.interface", "font-name")
        or _gsettings("org.gnome.desktop.interface", "font-name")
        or None
    )
    return {"gtk_theme": gtk_theme, "dark": dark, "accent": accent, "font": font}


def _font_from_string(spec):
    # "Ubuntu 10" -> QFont("Ubuntu", 10)
    parts = spec.rsplit(" ", 1)
    if len(parts) == 2:
        try:
            size = float(parts[1])
            font = QtGui.QFont(parts[0])
            font.setPointSizeF(size)
            return font
        except ValueError:
            pass
    return QtGui.QFont(spec)


def _build_palette(dark, accent):
    a = QColor(accent)
    p = QPalette()

    if dark:
        # Sampled from Mint-Y-Dark
        c = {
            Role.Window: "#2e2e33", Role.WindowText: "#dadada",
            Role.Base: "#26262b", Role.AlternateBase: "#333339",
            Role.Button: "#3a3a40", Role.ButtonText: "#dadada",
            Role.Text: "#dadada", Role.BrightText: "#ffffff",
            Role.ToolTipBase: "#222226", Role.ToolTipText: "#dadada",
            Role.Light: "#4a4a50", Role.Midlight: "#404046",
            Role.Mid: "#2a2a2f", Role.Dark: "#1e1e22", Role.Shadow: "#141416",
            Role.HighlightedText: "#ffffff",
            Role.PlaceholderText: "#8a8a8e",
        }
        disabled_text = "#77777b"
        disabled_button = "#333338"
    else:
        c = {
            Role.Window: "#f2f2f2", Role.WindowText: "#303030",
            Role.Base: "#ffffff", Role.AlternateBase: "#f6f6f6",
            Role.Button: "#fafafa", Role.ButtonText: "#303030",
            Role.Text: "#303030", Role.BrightText: "#000000",
            Role.ToolTipBase: "#fafafa", Role.ToolTipText: "#303030",
            Role.Light: "#ffffff", Role.Midlight: "#ececec",
            Role.Mid: "#c8c8c8", Role.Dark: "#a0a0a0", Role.Shadow: "#707070",
            Role.HighlightedText: "#ffffff",
            Role.PlaceholderText: "#8f8f8f",
        }
        disabled_text = "#a8a8a8"
        disabled_button = "#ececec"

    for role, color in c.items():
        p.setColor(role, QColor(color))

    p.setColor(Role.Highlight, a)
    p.setColor(Role.Link, a)
    p.setColor(Role.LinkVisited, a.darker(120))
    if hasattr(Role, "Accent"):          # Qt >= 6.6
        p.setColor(Role.Accent, a)

    for role in (Role.WindowText, Role.Text, Role.ButtonText, Role.HighlightedText):
        p.setColor(Group.Disabled, role, QColor(disabled_text))
    p.setColor(Group.Disabled, Role.Button, QColor(disabled_button))
    p.setColor(Group.Disabled, Role.Highlight, QColor(disabled_text))

    return p


def apply_theme(app):
    """Call right after creating the QApplication."""
    mode = os.environ.get("LUMEN_THEME", "system").strip().lower()
    if mode == "native":
        return None

    info = detect_desktop_theme()
    if mode == "dark":
        info["dark"] = True
    elif mode == "light":
        info["dark"] = False

    app.setStyle(QtWidgets.QStyleFactory.create("Fusion"))
    app.setPalette(_build_palette(info["dark"], info["accent"]))
    if info["font"]:
        app.setFont(_font_from_string(info["font"]))
    return info
