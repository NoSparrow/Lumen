# Changelog

## 1.1.0 – 2026-12-14

### Added
- Night light: colour temperature 1700–6500 K with an on/off switch and a
  5-second preview, set separately for each monitor.
- Software brightness and colour temperature are combined into one gamma ramp
  (libXrandr), so dimming and warming work together in any order.
- Warning about other night lights (Cinnamon, GNOME, redshift, gammastep) with a
  button that switches off the Cinnamon / GNOME one.
- Keyboard backlight: kernel LED devices (laptops) without root through
  systemd-logind / elogind, the Scroll Lock LED for PC keyboards, and
  "Prevent the backlight from turning off".
- Monitors and Keyboard tabs.
- `--version` and `--help` options; `LUMEN_QT`, `LUMEN_THEME`, `LUMEN_DEBUG`.
- New application icon (SVG and PNG in all standard sizes).

### Changed
- Uses PyQt6 (or PySide6) from the distribution instead of PySide6 installed
  with pip into a virtual environment: nothing is downloaded during
  installation and about 600 MB of disk space is saved. The old virtual
  environment is removed on upgrade.
- The window follows the desktop theme (colours, accent and font) also with
  the older Qt in Ubuntu 24.04 / Linux Mint 22.
- Hardware brightness is sent only after the slider stops moving.

### Fixed
- Hardware brightness reached only the first monitor; each monitor is now
  selected by its EDID.
- Custom monitor names were saved but never shown.

## 1.0.0 – 2025-10-12

- First release: software (xrandr) and hardware (DDC/CI) brightness,
  multiple monitors, remembered settings, English and Polish interface.
