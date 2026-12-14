"""Monitor discovery through xrandr."""

import re
import subprocess

from nightlight import TEMP_DEFAULT


class Monitor:
    def __init__(self, name, active=True, edid=None):
        self.name = name                # xrandr output name, e.g. DisplayPort-0
        self.active = active
        self.edid = edid                # first 128 EDID bytes as hex, used by ddcutil
        self.alias = None
        self.software_brightness = 100
        self.hardware_brightness = 100
        self.night_light = False
        self.temperature = TEMP_DEFAULT
        self.preview = False

    def display_name(self):
        return self.alias or self.name


_OUTPUT_RE = re.compile(r"^(\S+) (connected|disconnected)\b")


def _edid_or_none(hexstr):
    return hexstr[:256] if len(hexstr) >= 256 else None


def parse_xrandr_verbose(text):
    monitors = []
    current = None
    in_edid = False
    edid = ""
    for line in text.splitlines():
        m = _OUTPUT_RE.match(line)
        if m:
            if current:
                current.edid = _edid_or_none(edid)
            current = Monitor(m.group(1), m.group(2) == "connected")
            monitors.append(current)
            in_edid, edid = False, ""
            continue
        stripped = line.strip()
        if stripped == "EDID:":
            in_edid = True
            continue
        if in_edid:
            if re.fullmatch(r"[0-9a-fA-F]+", stripped):
                edid += stripped.lower()
            else:
                in_edid = False
    if current:
        current.edid = _edid_or_none(edid)
    return monitors


def get_monitors():
    try:
        result = subprocess.run(
            ["xrandr", "--verbose"], capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"[ERROR] xrandr failed: {e}")
        return []
    return parse_xrandr_verbose(result.stdout)
