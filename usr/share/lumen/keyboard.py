"""Keyboard backlight.

1. Kernel LED devices /sys/class/leds/*kbd_backlight* (laptops and keyboards with
   a kernel driver). Written without root through systemd-logind / elogind
   Session.SetBrightness("leds", name, value).
2. The Scroll Lock LED (xset): many cheap PC keyboards switch the backlight with it.
"""

import os
import re
import shutil
import subprocess

LEDS_DIR = "/sys/class/leds"


def _run(cmd, timeout=3):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stderr or r.stdout).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)


class KbdLed:
    def __init__(self, name):
        self.name = name
        self.path = os.path.join(LEDS_DIR, name)
        self.max = self._read_int("max_brightness", 1) or 1

    def _read_int(self, fname, default=0):
        try:
            with open(os.path.join(self.path, fname)) as f:
                return int(f.read().strip())
        except (OSError, ValueError):
            return default

    def label(self):
        # "tpacpi::kbd_backlight" -> "tpacpi"
        head = self.name.split("::")[0].split(":")[0]
        return head or self.name

    def get(self):
        return self._read_int("brightness")

    def set(self, value):
        """Returns (ok, error)."""
        value = max(0, min(self.max, int(value)))
        target = os.path.join(self.path, "brightness")

        if os.access(target, os.W_OK):          # root or a udev rule
            try:
                with open(target, "w") as f:
                    f.write(str(value))
                return True, ""
            except OSError as e:
                err = str(e)
        else:
            err = "no write access"

        # systemd-logind / elogind, no root needed
        if shutil.which("busctl"):
            ok, err = _run(["busctl", "call", "org.freedesktop.login1",
                            "/org/freedesktop/login1/session/auto",
                            "org.freedesktop.login1.Session", "SetBrightness",
                            "ssu", "leds", self.name, str(value)])
            if ok:
                return True, ""
        if shutil.which("gdbus"):
            ok, err = _run(["gdbus", "call", "--system",
                            "--dest", "org.freedesktop.login1",
                            "--object-path", "/org/freedesktop/login1/session/auto",
                            "--method", "org.freedesktop.login1.Session.SetBrightness",
                            "leds", self.name, str(value)])
            if ok:
                return True, ""
        return False, err


def find_kbd_leds():
    leds = []
    try:
        names = sorted(os.listdir(LEDS_DIR))
    except OSError:
        return leds
    for name in names:
        if "kbd_backlight" in name:
            leds.append(KbdLed(name))
    return leds


# --- Scroll Lock (X11) ----------------------------------------------------------

def scroll_lock_available():
    return bool(shutil.which("xset")) and bool(os.environ.get("DISPLAY"))


def get_scroll_lock():
    try:
        out = subprocess.run(["xset", "q"], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    m = re.search(r"Scroll Lock:\s*(on|off)", out)
    return bool(m and m.group(1) == "on")


def set_scroll_lock(on):
    cmd = ["xset", "led" if on else "-led", "named", "Scroll Lock"]
    return _run(cmd)

