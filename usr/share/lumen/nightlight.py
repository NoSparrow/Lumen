"""Night light: colour temperature to RGB multipliers, and detection of other
programs that change the screen gamma (Cinnamon, GNOME, redshift, gammastep).
"""

import subprocess

TEMP_MIN = 1700      # K, warmest
TEMP_MAX = 6500      # K, neutral (no change)
TEMP_DEFAULT = 4000


def _planck_xy(t):
    """Planckian locus chromaticity (Kim et al., 2002), valid for 1667-25000 K."""
    t = max(1667.0, min(25000.0, float(t)))
    if t <= 4000:
        x = -0.2661239e9 / t**3 - 0.2343589e6 / t**2 + 0.8776956e3 / t + 0.179910
    else:
        x = -3.0258469e9 / t**3 + 2.1070379e6 / t**2 + 0.2226347e3 / t + 0.240390
    if t <= 2222:
        y = -1.1063814 * x**3 - 1.34811020 * x**2 + 2.18555832 * x - 0.20219683
    elif t <= 4000:
        y = -0.9549476 * x**3 - 1.37418593 * x**2 + 2.09137015 * x - 0.16748867
    else:
        y = 3.0817580 * x**3 - 5.87338670 * x**2 + 3.75112997 * x - 0.37001483
    return x, y


def _linear_srgb(t):
    x, y = _planck_xy(t)
    X, Y, Z = x / y, 1.0, (1.0 - x - y) / y
    return (
        3.2406 * X - 1.5372 * Y - 0.4986 * Z,
        -0.9689 * X + 1.8758 * Y + 0.0415 * Z,
        0.0557 * X - 0.2040 * Y + 1.0570 * Z,
    )


_REF = _linear_srgb(TEMP_MAX)


def temperature_to_rgb(kelvin):
    """Channel multipliers 0..1 for the gamma ramp; 6500 K gives (1, 1, 1)."""
    if kelvin >= TEMP_MAX:
        return (1.0, 1.0, 1.0)
    lin = [max(0.0, c / r) for c, r in zip(_linear_srgb(kelvin), _REF)]
    m = max(lin)
    # The ramp works on encoded values, hence the sRGB-like gamma 2.2.
    return tuple((c / m) ** (1 / 2.2) for c in lin)


def temperature_to_hex(kelvin):
    return "#%02x%02x%02x" % tuple(round(c * 255) for c in temperature_to_rgb(kelvin))


# --- Other programs that change the gamma ------------------------------------

_GSETTINGS_NIGHT_LIGHT = {
    "Cinnamon": "org.cinnamon.settings-daemon.plugins.color",
    "GNOME": "org.gnome.settings-daemon.plugins.color",
}
_PROCESSES = ["redshift", "redshift-gtk", "gammastep", "gammastep-indicator", "sct", "sctd"]


def _gsettings_get(schema, key):
    try:
        r = subprocess.run(["gsettings", "get", schema, key],
                           capture_output=True, text=True, timeout=2)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def external_night_lights():
    """List of (name, can_be_disabled) for active night lights of other programs."""
    found = []
    for name, schema in _GSETTINGS_NIGHT_LIGHT.items():
        if _gsettings_get(schema, "night-light-enabled") == "true":
            found.append((name, True))
    for proc in _PROCESSES:
        try:
            if subprocess.run(["pgrep", "-x", proc], capture_output=True).returncode == 0:
                found.append((proc, False))
        except OSError:
            break
    return found


def disable_external_night_light(name):
    schema = _GSETTINGS_NIGHT_LIGHT.get(name)
    if not schema:
        return False
    try:
        return subprocess.run(["gsettings", "set", schema, "night-light-enabled", "false"],
                              capture_output=True, timeout=3).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False
