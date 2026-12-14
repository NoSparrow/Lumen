# Lumen

**Monitor brightness, night light and keyboard backlight for Linux (X11).**

[Polska wersja](README.pl.md)

Lumen is a small Qt application that adjusts the brightness of every connected
monitor, both in software and in hardware, adds a per-monitor night light and
controls the keyboard backlight. It is made for Linux Mint and other Ubuntu and
Debian based systems and follows the desktop theme.

| Monitors | Keyboard |
|---|---|
| ![Monitors tab](screenshots/lumen-1.png) | ![Keyboard tab](screenshots/lumen-2.png) |

## Features

- **Software brightness** (5–100%) through the monitor gamma ramp
- **Hardware brightness** (0–100%) through DDC/CI (`ddcutil`); each monitor is
  addressed by its EDID, so it works with several monitors
- **Night light**, 1700–6500 K, with a 5-second preview, set separately for each monitor
- Brightness and colour temperature share one gamma ramp, so you can dim and
  warm the screen at the same time, in any order
- Warns when another night light is active (Cinnamon, GNOME, redshift, gammastep)
  and can switch off the Cinnamon / GNOME one
- **Keyboard backlight**
  - laptops and keyboards with a kernel driver (`/sys/class/leds/*kbd_backlight*`),
    without root, through systemd-logind / elogind
  - PC keyboards whose backlight is switched by the **Scroll Lock** LED
  - **Prevent the backlight from turning off**: while Lumen runs, it switches the
    backlight back on after idle, suspend or a console switch
- Remembers settings, custom monitor names, English and Polish interface

## Installation

### Ubuntu 24.04, Linux Mint 22.x (PPA)

```bash
sudo add-apt-repository ppa:nosparrow/lumen
sudo apt update
sudo apt install lumen
```

Lumen appears in the menu under *Accessories / Preferences*, or run `lumen`.

### From a downloaded package

```bash
sudo apt install ./lumen_1.1.0-1_all.deb
```

`apt` (unlike `dpkg -i`) also installs the dependencies.

### Run from source

```bash
sudo apt install python3-pyqt6 ddcutil x11-xserver-utils
git clone https://github.com/NoSparrow/Lumen.git
cd Lumen/usr/share/lumen
python3 main.py
```

## Requirements

- An **X11** session (Wayland is not supported)
- Python 3.12 or newer with **PyQt6** (`python3-pyqt6`) or PySide6
- `x11-xserver-utils` (xrandr, xset), `libx11-6`, `libxrandr2`
- `ddcutil` for hardware brightness: enable DDC/CI in the monitor menu; the
  `i2c-dev` kernel module must be loaded (`sudo modprobe i2c-dev`)
- Recommended: `qt6-gtk-platformtheme` (native file dialogs and icons),
  `libglib2.0-bin` (gsettings, used to read the desktop theme)

## Usage notes

- Settings are saved in `~/.config/lumen/settings.json` when
  *Remember settings* is checked, and applied the next time Lumen starts.
- Brightness and colour temperature stay applied after Lumen is closed; they are
  reset when you log out.
- Use one night light at a time: turn off the Cinnamon night light
  (*System Settings → Night Light*) or press *Disable* in Lumen's warning.
- *Prevent the backlight from turning off* works only while Lumen is running.
  Switching the backlight off with a key is undone as well, so switch it off in Lumen.
- Some keyboards control their backlight only with their own keys (for example
  A4Tech Fstyler: Fn + ◄ / ▶) and do not offer any control to the computer.

### Command line

```
lumen [--terminal] [--version] [--help]
```

| Variable | Values | Meaning |
|---|---|---|
| `LUMEN_QT` | `pyqt6`, `pyside6` | force the Qt bindings |
| `LUMEN_THEME` | `system`, `dark`, `light`, `native` | window theme |
| `LUMEN_DEBUG` | `1` | print Qt backend and detected theme |

## Uninstalling

```bash
sudo apt purge lumen
```

Removing the package also deletes `~/.config/lumen` of all users and the
`/usr/share/lumen` directory, so nothing is left behind.

## Building

```bash
sudo apt install build-essential debhelper dh-python devscripts lintian dput
scripts/build-deb.sh            # local .deb in the parent directory
scripts/build-ppa.sh noble      # signed source package, uploaded to the PPA
```

## Project layout

```
usr/bin/lumen                 launcher
usr/share/lumen/              application (Python)
usr/share/applications/       desktop entry
usr/share/metainfo/           AppStream metadata
usr/share/icons/hicolor/      icons (SVG source in scalable/)
man/lumen.1                   manual page
debian/                       Debian / Launchpad packaging
scripts/                      build scripts
```

## License

[MIT](LICENSE) © 2025–2026 Marcin Wróblewski
